import pathlib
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

import numpy as np
import requests

from . import config, main as base_main, sound, upload, voice
from engine2d import generate2d

HISTORY_PATH = config.ROOT / "story_history.json"


def _load_history():
    if HISTORY_PATH.exists():
        try:
            data = json.loads(HISTORY_PATH.read_text())
            if isinstance(data, list):
                return data
        except Exception:  # noqa: BLE001
            pass
    return []


def _extract_yt_id(text):
    m = re.search(r"(?:shorts/|youtu\.be/|v=)([A-Za-z0-9_-]{11})", text)
    return m.group(1) if m else ""


def _find_series_chain(history, ref):
    q = ref.strip()
    if not q:
        return None
    yt_id = _extract_yt_id(q)
    q_low = q.lower()
    match = None
    for item in reversed(history):
        if item.get("id", "").lower() == q_low:
            match = item
            break
        if yt_id and (_extract_yt_id(item.get("youtube_url", "")) == yt_id or item.get("video_id") == yt_id):
            match = item
            break
    if not match:
        raise RuntimeError(f"Could not find '{ref}' in story_history.json")
    sid = match.get("series_id") or match["id"]
    chain = [it for it in history if (it.get("series_id") or it.get("id")) == sid]
    chain.sort(key=lambda x: x.get("part", 1))
    return chain


def _next_story_id(history):
    max_num = 0
    for it in history:
        m = re.match(r"S-(\d+)$", str(it.get("id", "")), re.I)
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"S-{max_num + 1:03d}"


def _save_script_and_summary(plan, name):
    (config.OUT / f"{name}.json").write_text(json.dumps(plan, indent=2))
    script_text = (
        f"Title: {plan.get('title', '')}\n"
        f"Topic: {plan.get('topic', '')}\n"
        f"Style: {plan.get('visual_style', '')}\n"
        f"Hashtags: {' '.join(plan.get('hashtags', []))}\n\n"
        f"--- SCRIPT ---\n{plan.get('script', '')}\n"
    )
    (config.OUT / f"{name}_script.txt").write_text(script_text)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as f:
                f.write(
                    f"## {plan.get('title', '2D Short')}\n"
                    f"- **Topic:** {plan.get('topic', '')}\n"
                    f"- **Style:** `{plan.get('visual_style', '')}`\n\n"
                    f"### Script\n~~~\n{plan.get('script', '')}\n~~~\n\n"
                )
        except Exception:  # noqa: BLE001
            pass


def _is_valid_audio(path):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-t", "0.3", "-f", "null", "-"],
        capture_output=True,
    )
    return r.returncode == 0


def fetch_openverse_audio(query, category, dest_path, min_ms=0, max_ms=60000):
    try:
        r = requests.get(
            "https://api.openverse.org/v1/audio/",
            params={"q": query, "category": category, "license": "cc0,pdm", "page_size": 15},
            headers={"User-Agent": "curiosity-engine-2d/1.0"},
            timeout=15,
        )
        if not r.ok:
            base_main.log(f"[Openverse] {category} '{query}' HTTP {r.status_code}")
            return None
        results = r.json().get("results", [])
        candidates = [
            it for it in results
            if it.get("url")
            and (it.get("duration") is None or (it["duration"] >= min_ms and it["duration"] <= max_ms))
        ]
        random.shuffle(candidates)
        for item in candidates[:5]:
            url = item["url"]
            try:
                dl = requests.get(url, headers={"User-Agent": "curiosity-engine-2d/1.0"}, timeout=20)
                ctype = dl.headers.get("Content-Type", "")
                if dl.ok and len(dl.content) > 2000 and ("audio" in ctype or "octet-stream" in ctype or url.endswith((".mp3", ".wav", ".ogg", ".flac"))):
                    dest_path.write_bytes(dl.content)
                    if _is_valid_audio(dest_path):
                        base_main.log(f"[Openverse] {category} loaded: {item.get('title', 'untitled')[:40]}")
                        return dest_path
            except Exception:  # noqa: BLE001
                continue
    except Exception as e:  # noqa: BLE001
        base_main.log(f"[Openverse] {category} error: {e}")
    return None


def mix_with_openverse(vwav, timed_beats, duration, out_wav, seed, custom_music=None):
    sfx_dir = config.OUT / "sfx_tmp"
    sfx_dir.mkdir(exist_ok=True)
    rng = np.random.default_rng(seed)

    mood_q = random.choice(["dark suspense synth", "cinematic tension", "mysterious ambient", "dark electronic", "sci fi drone"])
    whoosh = fetch_openverse_audio("whoosh", "sound_effect", sfx_dir / "whoosh.audio", 150, 2200)
    pop = fetch_openverse_audio("pop click", "sound_effect", sfx_dir / "pop.audio", 50, 1200)
    impact = fetch_openverse_audio("boom impact", "sound_effect", sfx_dir / "impact.audio", 200, 3000)
    music = custom_music if (custom_music and pathlib.Path(custom_music).exists()) else fetch_openverse_audio(mood_q, "music", sfx_dir / "music.audio", 15000, 300000)

    if not whoosh:
        whoosh = sfx_dir / "whoosh_syn.wav"
        sound._write_wav(whoosh, sound.whoosh(rng))
    if not pop:
        pop = sfx_dir / "pop_syn.wav"
        sound._write_wav(pop, sound.pop())
    if not impact:
        impact = sfx_dir / "impact_syn.wav"
        sound._write_wav(impact, sound.impact(rng))
    if not music:
        music = sfx_dir / "music_syn.wav"
        sound._write_wav(music, sound.music_bed(duration + 1.0, mood="mystery", seed=seed) * 0.45)

    inputs = ["-i", str(vwav), "-stream_loop", "-1", "-i", str(music)]
    filters = [
        f"[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,apad=whole_dur={duration:.2f}[v]",
        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,atrim=0:{duration:.2f},volume=0.16[m]",
    ]
    mix_labels = ["[v]", "[m]"]
    idx = 2

    inputs += ["-i", str(impact)]
    filters.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,volume=0.35[s{idx}]")
    mix_labels.append(f"[s{idx}]")
    idx += 1

    for b in timed_beats[1:16]:
        fx_tags = set(b.get("fx") or ["whoosh"])
        sfx_file = impact if "impact" in fx_tags else (pop if "pop" in fx_tags else whoosh)
        ms = max(0, int((b["start"] - 0.08) * 1000))
        inputs += ["-i", str(sfx_file)]
        filters.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,adelay={ms}:all=1,volume=0.40[s{idx}]")
        mix_labels.append(f"[s{idx}]")
        idx += 1

    filters.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[out]")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", str(out_wav)],
        check=True,
    )


def sample_frames(mp4_path, duration):
    samples = {}
    for t in (1.0, duration / 2, max(1.5, duration - 1.0)):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(mp4_path),
             "-frames:v", "1", "-vf", "scale=108:192", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True,
        ).stdout
        samples[round(t, 1)] = np.frombuffer(raw, np.uint8)
    return samples


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    dry = a.dry_run or config.DRY_RUN
    custom_topic = config.env("CUSTOM_TOPIC")
    continue_ref = config.env("CONTINUE_STORY")
    style = config.env("STYLE_2D", "auto")

    config.OUT.mkdir(exist_ok=True)
    seed = int(time.time()) % 100000
    random.seed(seed)

    try:
        history = _load_history()
        series_chain = _find_series_chain(history, continue_ref) if continue_ref else None
        base_main.log(f"2D mode | style={style} | custom_topic={bool(custom_topic)} | continue={bool(series_chain)}")

        plan = generate2d.build_plan(custom_topic, style, series_chain=series_chain)
        base_main.log(f"topic: {plan['topic']} | title: {plan['title']}")

        name = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d_%H%M}_{base_main.slug(plan['title'])}_2d"
        _save_script_and_summary(plan, name)

        vwav = config.OUT / f"{name}_voice.wav"
        base_main.log("recording voice")
        if hasattr(voice, "narrate_beats"):
            words, vdur, beat_timings = voice.narrate_beats(plan["beats"], vwav, fake=False)
        else:
            words, vdur = voice.narrate(plan["script"], vwav, fake=False)
            beat_timings = None
        duration = vdur + 2.2

        timed_beats = generate2d.group_word_timings(words, plan["beats"], duration, beat_timings=beat_timings)
        html_path = config.OUT / f"{name}_scene.html"
        drive_js = config.ROOT / "engine2d" / "drive2d.js"

        err_feedback = None
        for attempt in range(3):
            base_main.log(f"generating custom 2D scene code (attempt {attempt + 1}/3)")
            try:
                js_code = generate2d.generate_scene_code(plan, timed_beats, duration, style, err_feedback)
                html_path.write_text(generate2d.build_html(plan, timed_beats, words, duration, js_code))
                chk = subprocess.run(
                    ["node", str(drive_js), "--validate", str(html_path), "unused.mp4", f"{duration:.2f}", str(config.FPS)],
                    capture_output=True, text=True,
                )
                if chk.returncode == 0:
                    if attempt < 2:
                        val_frames = [config.OUT / f"val_{i}.jpg" for i in range(4)]
                        critique = generate2d.review_frames_visually(plan, val_frames)
                        if critique:
                            base_main.log(f"visual review requested fixes: {critique[:300]}")
                            err_feedback = critique
                            continue
                    break
                err_feedback = (chk.stderr or chk.stdout)[-800:]
            except Exception as ex:  # noqa: BLE001
                err_feedback = str(ex)[-800:]
            base_main.log(f"scene validation failed: {err_feedback}")
        else:
            if os.environ.get("ALLOW_2D_FALLBACK", "0") != "1":
                raise RuntimeError(
                    f"Custom 2D failed all 3 attempts ({err_feedback}); "
                    "aborting instead of falling back to static template (set ALLOW_2D_FALLBACK=1 to allow fallback)."
                )
            base_main.log("using guaranteed fallback HTML5/SVG template")
            html_path.write_text(generate2d.build_fallback_html(plan, timed_beats, duration, style))

        silent = config.OUT / f"{name}_silent.mp4"
        base_main.log(f"rendering 2D video ({duration:.1f}s @ {config.FPS}fps)")
        subprocess.run(
            ["node", str(drive_js), str(html_path), str(silent), f"{duration:.2f}", str(config.FPS)],
            check=True,
        )

        mixwav = config.OUT / f"{name}_mix.wav"
        base_main.log("mixing Openverse audio")
        mix_with_openverse(vwav, timed_beats, duration, mixwav, seed)
        final = config.OUT / f"{name}.mp4"
        sound.mux(silent, mixwav, final)

        for f in (silent, mixwav, vwav):
            f.unlink(missing_ok=True)

        samples = sample_frames(final, duration)
        problems, dur = base_main.quality_checks(final, samples)
        if problems:
            raise RuntimeError("quality check failed: " + "; ".join(problems))

        base_main.log(f"2D video ready: {final.name} ({dur:.1f}s)")

        privacy = "unlisted" if dry else "public"
        plan.setdefault("hashtags", ["shorts", "curiosity", "storytime"])
        res = upload.youtube(final, plan, privacy=privacy)
        base_main.log(res["msg"])

        story_id = _next_story_id(history)
        series_id = (series_chain[0].get("series_id") or series_chain[0]["id"]) if series_chain else story_id
        part_num = (max(p.get("part", 1) for p in series_chain) + 1) if series_chain else 1
        yt_url = res.get("url", "")
        history.append({
            "id": story_id,
            "series_id": series_id,
            "part": part_num,
            "title": plan["title"],
            "topic": plan["topic"],
            "visual_style": plan.get("visual_style", "bxfmJLSHLCg"),
            "youtube_url": yt_url,
            "video_id": _extract_yt_id(yt_url),
            "script": plan["script"],
        })
        HISTORY_PATH.write_text(json.dumps(history[-100:], indent=2))

        tag = "🧪 2D Unlisted" if dry else "🎬 2D Short"
        part_tag = f" | Part {part_num} of {series_id}" if part_num > 1 else ""
        upload.notify(f"{tag} [{story_id}{part_tag}]: **{plan['title']}**\n{res['msg']} {yt_url}")
        return 0
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        upload.notify(f"❌ 2D test run failed: {e}"[:1900])
        return 1


if __name__ == "__main__":
    sys.exit(main())
