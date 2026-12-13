"""Step 2: Validate, voice, render, mix Openverse SFX, quality-check, and upload inbox/job.html."""
import argparse
import datetime as dt
import json
import os
import random
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

import requests

from . import config, main as base_main, main_2d, sound, upload, voice
from engine2d import generate2d
from engine3d import custom_director

DEFAULT_JOB = config.ROOT / "inbox" / "job.html"


def _extract_engine3d_scene(html_text):
    m = re.search(
        r'<script[^>]*id=["\']engine3d-scene["\'][^>]*>([\s\S]*?)</script>',
        html_text,
        re.I,
    )
    return m.group(1).strip() if m else None



def _find_custom_audio():
    inbox = config.ROOT / "inbox"
    for cand in (inbox / "voice.mp3", inbox / "voice.wav", inbox / "voice.m4a"):
        if cand.exists():
            return cand
    found = sorted(list(inbox.glob("*.mp3")) + list(inbox.glob("*.wav")) + list(inbox.glob("*.m4a")))
    return found[0] if found else None


def _load_custom_audio(src_audio, beats, vwav):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_audio), "-ac", "1", "-ar", "24000", "-sample_fmt", "s16", str(vwav)],
        check=True,
    )
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(vwav)],
        capture_output=True, text=True, check=True,
    )
    vdur = float(probe.stdout.strip())
    words = voice.whisper_words(vwav)
    # Build beat_timings proportionally by word counts per beat
    counts = [max(1, len(str(b.get("spoken", "")).split())) for b in beats]
    total_c = sum(counts)
    beat_timings = []
    cur = 0.0
    for c in counts:
        seg = vdur * (c / total_c)
        beat_timings.append({"start": cur, "end": cur + seg})
        cur += seg
    return words, vdur, beat_timings

def _pick_custom_music(seed, music_pref=None):
    music_dir = config.ROOT / "assets" / "music"
    tracks = sorted(
        list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
    ) if music_dir.exists() else []
    if not tracks:
        return None
    if music_pref:
        for tr in tracks:
            if music_pref.lower() in tr.stem.lower():
                return tr
    return random.Random(seed).choice(tracks)


def _parse_job_html(html_text):
    m = re.search(
        r'<script[^>]*id=["\']job-meta["\'][^>]*>([\s\S]*?)</script>',
        html_text,
        re.I,
    )
    if not m:
        raise RuntimeError(
            "inbox/job.html is missing <script id=\"job-meta\" type=\"application/json\">...</script>"
        )
    meta = json.loads(m.group(1).strip())
    if not meta.get("beats"):
        raise RuntimeError("job-meta must contain a non-empty 'beats' list")
    if not meta.get("script"):
        meta["script"] = " ".join(
            str(b.get("spoken", "")).strip() for b in meta["beats"] if b.get("spoken")
        )
    meta.setdefault("title", "Curiosity Short")
    meta.setdefault("topic", meta["title"])
    meta.setdefault("mode", "3d" if ("three.min.js" in html_text or "THREE." in html_text) else "2d")
    meta.setdefault("style", "custom")
    meta.setdefault("hashtags", ["shorts", "storytime", "animation"])
    return meta


def _inject_timings(html_text, timed_beats, words, duration, meta):
    title_lines = meta.get("title_lines") or [meta.get("title", "")[:24]]
    inject = (
        "<script>\n"
        f"window.__TIMED_BEATS__ = {json.dumps(timed_beats)};\n"
        f"window.__WORDS__ = {json.dumps(words)};\n"
        f"window.__DUR__ = {duration:.2f};\n"
        f"window.__TITLE_LINES__ = {json.dumps(title_lines)};\n"
        "</script>\n"
    )
    if "</head>" in html_text:
        return html_text.replace("</head>", inject + "</head>", 1)
    return inject + html_text


def _try_gemini_fix(html_text, err_text):
    if not config.GEMINI_API_KEY:
        return None
    prompt = (
        "Fix ONLY the JavaScript/HTML error below in this animation HTML file. "
        "Keep <script id=\"job-meta\"> and the entire visual scene intact. "
        "Return ONLY the complete fixed HTML starting with <!DOCTYPE html>.\n\n"
        f"ERROR:\n{err_text[:1000]}\n\nHTML:\n{html_text}"
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.GEMINI_MODEL or 'gemini-flash-latest'}:generateContent?key={config.GEMINI_API_KEY}"
    )
    try:
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=90)
        if not r.ok:
            base_main.log(f"[CustomRunner] Optional Gemini auto-fix skipped (HTTP {r.status_code})")
            return None
        cands = r.json().get("candidates") or []
        if not cands:
            return None
        raw = "".join(p.get("text", "") for p in (cands[0].get("content") or {}).get("parts", []))
        m = re.search(r"((?:<!DOCTYPE|<html)[\s\S]*?</html>)", raw, re.I)
        return m.group(1).strip() if m else None
    except Exception as e:  # noqa: BLE001
        base_main.log(f"[CustomRunner] Optional Gemini auto-fix skipped ({e})")
        return None


def _write_summary_error(title, err_msg):
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as f:
                f.write(
                    f"## ❌ Custom Scene Validation Failed ({title})\n"
                    f"Paste this exact error back into your AI chat to get a quick fix:\n\n"
                    f"~~~~text\n{err_msg}\n~~~~\n"
                )
        except Exception:  # noqa: BLE001
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", default=str(DEFAULT_JOB))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    job_path = Path(a.job)
    if not job_path.exists():
        raise RuntimeError(f"Job file not found: {job_path}")

    raw_html = job_path.read_text(encoding="utf-8")
    meta = _parse_job_html(raw_html)
    if "PLACEHOLDER" in meta.get("title", "").upper():
        base_main.log("Placeholder job.html detected; nothing to render yet.")
        return 0

    dry = bool(a.dry_run or config.DRY_RUN or meta.get("dry_run", False))
    fmt = str(meta.get("format", "short")).lower()
    is_long = fmt == "long"
    vw, vh = (1920, 1080) if is_long else (1080, 1920)
    mode = str(meta.get("mode", "2d")).lower()
    style = meta.get("style", "custom")

    config.OUT.mkdir(exist_ok=True)
    config.DATA.mkdir(parents=True, exist_ok=True)
    used_path = config.DATA / "topics_used.json"
    used = json.loads(used_path.read_text()) if used_path.exists() else []
    history = main_2d._load_history()
    series_chain = main_2d._find_series_chain(history, meta["series_id"]) if meta.get("series_id") else None

    seed = int(time.time()) % 100000
    random.seed(seed)

    try:
        base_main.log(f"Custom format={fmt} | mode={mode} | style={style} | dry={dry} | title={meta['title']}")
        name = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d_%H%M}_{base_main.slug(meta['title'])}_{mode}"
        main_2d._save_script_and_summary({**meta, "visual_style": style}, name)

        vwav = config.OUT / f"{name}_voice.wav"
        use_custom_audio = os.environ.get("USE_CUSTOM_AUDIO", "").strip().lower() in ("1", "true", "yes")
        if use_custom_audio:
            custom_audio = _find_custom_audio()
            if not custom_audio:
                raise RuntimeError("use_custom_audio is checked, but no .mp3/.wav file was found in inbox/ (expected inbox/voice.mp3)")
            base_main.log(f"using custom uploaded audio: {custom_audio.name}")
            words, vdur, beat_timings = _load_custom_audio(custom_audio, meta["beats"], vwav)
        else:
            base_main.log("recording Edge TTS voiceover")
            words, vdur, beat_timings = voice.narrate_beats(meta["beats"], vwav, fake=False)
        duration = vdur + 2.2
        timed_beats = generate2d.group_word_timings(words, meta["beats"], duration, beat_timings=beat_timings)

        silent = config.OUT / f"{name}_silent.mp4"
        engine3d_code = _extract_engine3d_scene(raw_html)
        if engine3d_code:
            base_main.log(f"detected classic engine3d scene -> rendering via renderer.html ({duration:.1f}s)")
            try:
                custom_director.render_custom_engine3d(
                    engine3d_code, meta, timed_beats, words, duration, silent,
                    vw=vw, vh=vh, progress=base_main.log,
                )
            except Exception as e3d:
                _write_summary_error(meta["title"], traceback.format_exc()[-1500:])
                raise RuntimeError(f"Classic engine3d scene failed: {e3d}") from e3d
        else:
            html_path = config.OUT / f"{name}_scene.html"
            html_with_timings = _inject_timings(raw_html, timed_beats, words, duration, meta)
            html_path.write_text(html_with_timings, encoding="utf-8")

            drive_js = config.ROOT / "engine2d" / "drive2d.js"
            dim_args = ["--width", str(vw), "--height", str(vh)]
            base_main.log("running 4-frame + freeze safety check")
            chk = subprocess.run(
                ["node", str(drive_js), "--validate", *dim_args, str(html_path), "unused.mp4", f"{duration:.2f}", str(config.FPS)],
                capture_output=True, text=True,
            )
            if chk.returncode != 0:
                err1 = (chk.stderr or chk.stdout)[-1000:]
                base_main.log(f"validation failed: {err1}")
                fixed = _try_gemini_fix(html_with_timings, err1)
                if fixed:
                    html_path.write_text(fixed, encoding="utf-8")
                    chk2 = subprocess.run(
                        ["node", str(drive_js), "--validate", *dim_args, str(html_path), "unused.mp4", f"{duration:.2f}", str(config.FPS)],
                        capture_output=True, text=True,
                    )
                    if chk2.returncode != 0:
                        err2 = (chk2.stderr or chk2.stdout)[-1000:]
                        _write_summary_error(meta["title"], err2)
                        raise RuntimeError(f"Scene validation failed after Gemini fix attempt: {err2}")
                    base_main.log("Gemini auto-fix passed validation!")
                else:
                    _write_summary_error(meta["title"], err1)
                    raise RuntimeError(f"Scene validation failed: {err1}")

            base_main.log(f"rendering {mode.upper()} {fmt} video ({duration:.1f}s @ {config.FPS}fps)")
            run_env = {**os.environ, "MAX_RENDER_MINUTES": "120" if is_long else os.environ.get("MAX_RENDER_MINUTES", "45")}
            subprocess.run(
                ["node", str(drive_js), *dim_args, str(html_path), str(silent), f"{duration:.2f}", str(config.FPS)],
                check=True,
                env=run_env,
            )

        mixwav = config.OUT / f"{name}_mix.wav"
        music_mode = os.environ.get("MUSIC_MODE", "original_roblox").strip().lower()
        if music_mode == "original_roblox":
            base_main.log("mixing original Roblox music + procedural SFX (sound.mix)")
            sound.mix(vwav, timed_beats, duration, mixwav, mood="what_if", seed=seed)
        elif music_mode == "indian_tabla":
            tabla = config.ROOT / "assets" / "music" / "indian_tabla.mp3"
            custom_bgm = tabla if tabla.exists() else _pick_custom_music(seed, meta.get("music"))
            base_main.log(f"mixing Indian tabla track: {custom_bgm.name if custom_bgm else 'fallback'}")
            main_2d.mix_with_openverse(vwav, timed_beats, duration, mixwav, seed, custom_music=custom_bgm)
        elif music_mode == "custom_folder":
            custom_bgm = _pick_custom_music(seed, meta.get("music"))
            base_main.log(f"mixing custom folder music: {custom_bgm.name if custom_bgm else 'fallback'}")
            main_2d.mix_with_openverse(vwav, timed_beats, duration, mixwav, seed, custom_music=custom_bgm)
        else:
            base_main.log("mixing Openverse + procedural SFX & music")
            main_2d.mix_with_openverse(vwav, timed_beats, duration, mixwav, seed, custom_music=None)
        final = config.OUT / f"{name}.mp4"
        sound.mux(silent, mixwav, final)

        for f in (silent, mixwav, vwav):
            f.unlink(missing_ok=True)

        samples = main_2d.sample_frames(final, duration)
        problems, dur = base_main.quality_checks(final, samples)
        if dur >= 15:
            problems = [p for p in problems if not p.startswith("duration ")]
        if is_long:
            problems = [p for p in problems if not p.startswith("resolution ") and p != "file over 100 MB"]
            if final.stat().st_size > 500 * 1024 * 1024:
                problems.append("file over 500 MB")
        if problems:
            raise RuntimeError("quality check failed: " + "; ".join(problems))
        base_main.log(f"video ready: {final.name} ({dur:.1f}s)")

        if dry:
            res = upload.youtube(final, meta, privacy="unlisted")
            base_main.log(res["msg"])
            if not res.get("ok"):
                upload.notify(f"❌ Custom {mode.upper()} Unlisted upload failed: {res['msg']}")
                return 1
            story_id, series_id, part_num = base_main._record_history(history, series_chain, meta, res.get("url", ""))
            used.append({"topic": meta["topic"], "format": style, "title": meta["title"],
                         "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")})
            used_path.write_text(json.dumps(used, indent=1))
            part_tag = f" | Part {part_num} of {series_id}" if part_num > 1 else ""
            upload.notify(f"🧪 Custom {mode.upper()} Unlisted [{story_id}{part_tag}]: **{meta['title']}**\n{res['msg']} {res.get('url', '')}")
            return 0

        results = {}
        plats = (("youtube", upload.youtube),) if is_long else (("youtube", upload.youtube), ("instagram", upload.instagram), ("tiktok", upload.tiktok))
        for plat, fn in plats:
            try:
                results[plat] = fn(final, meta)
            except Exception as e:  # noqa: BLE001
                results[plat] = {"ok": False, "msg": f"{plat} failed: {e}"}
            base_main.log(f"{plat}: {results[plat]['msg']}")

        with open(config.DATA / "post_log.jsonl", "a") as f:
            f.write(json.dumps({"date": dt.datetime.now(dt.timezone.utc).isoformat(), "title": meta["title"], "results": results}) + "\n")

        yt_ok = bool(results.get("youtube", {}).get("ok"))
        yt_url = results.get("youtube", {}).get("url", "")
        if not yt_ok:
            lines = [f"❌ Custom {mode.upper()} upload failed for **{meta['title']}** (video saved in Artifacts)"]
            for plat, r in results.items():
                mark = "✅" if r.get("ok") else ("⏭️" if r.get("skipped") else "❌")
                lines.append(f"{mark} {r['msg']} {r.get('url', '')}")
            upload.notify("\n".join(lines))
            return 1

        story_id, series_id, part_num = base_main._record_history(history, series_chain, meta, yt_url)
        used.append({"topic": meta["topic"], "format": style, "title": meta["title"],
                     "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")})
        used_path.write_text(json.dumps(used, indent=1))
        part_tag = f" | Part {part_num} of {series_id}" if part_num > 1 else ""
        lines = [f"🎬 Custom {mode.upper()} [{story_id}{part_tag}] **{meta['title']}**"]
        for plat, r in results.items():
            mark = "✅" if r.get("ok") else ("⏭️" if r.get("skipped") else "❌")
            lines.append(f"{mark} {r['msg']} {r.get('url', '')}")
        upload.notify("\n".join(lines))
        return 0
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        upload.notify(f"❌ Custom {mode.upper()} run failed: {e}"[:1900])
        return 1


if __name__ == "__main__":
    sys.exit(main())
