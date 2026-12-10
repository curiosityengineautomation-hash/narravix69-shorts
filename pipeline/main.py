"""One run = one short: topic -> script -> voice -> animation -> sound -> checks -> post -> log."""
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

from . import config, render3d, script, sound, upload, voice

HISTORY_PATH = config.ROOT / "story_history.json"


def log(msg):
    print(f"[{dt.datetime.now(dt.timezone.utc):%H:%M:%S}] {msg}", flush=True)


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
        f"Format: {plan.get('format', '')}\n"
        f"Hashtags: {' '.join(plan.get('hashtags', []))}\n\n"
        f"--- SCRIPT ---\n{plan.get('script', '')}\n"
    )
    (config.OUT / f"{name}_script.txt").write_text(script_text)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as f:
                f.write(
                    f"## {plan.get('title', '3D Short')}\n"
                    f"- **Topic:** {plan.get('topic', '')}\n"
                    f"- **Format:** `{plan.get('format', '')}`\n\n"
                    f"### Script\n~~~\n{plan.get('script', '')}\n~~~\n\n"
                )
        except Exception:  # noqa: BLE001
            pass


def _record_history(history, series_chain, plan, yt_url):
    story_id = _next_story_id(history)
    series_id = (series_chain[0].get("series_id") or series_chain[0]["id"]) if series_chain else story_id
    part_num = (max(p.get("part", 1) for p in series_chain) + 1) if series_chain else 1
    history.append({
        "id": story_id,
        "series_id": series_id,
        "part": part_num,
        "title": plan["title"],
        "topic": plan["topic"],
        "visual_style": "3d",
        "youtube_url": yt_url,
        "video_id": _extract_yt_id(yt_url),
        "script": plan["script"],
    })
    HISTORY_PATH.write_text(json.dumps(history[-100:], indent=2))
    return story_id, series_id, part_num


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def quality_checks(path, samples):
    info = probe(path)
    dur = float(info["format"]["duration"])
    types = [s["codec_type"] for s in info["streams"]]
    v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    problems = []
    if not 30 <= dur <= 150:
        problems.append(f"duration {dur:.1f}s outside 30-150s")
    if "audio" not in types:
        problems.append("no audio")
    if (v["width"], v["height"]) != (1080, 1920):
        problems.append(f"resolution {v['width']}x{v['height']}")
    for fi, arr in samples.items():
        if arr.std() < 8:
            problems.append(f"frame {fi} looks blank")
    if path.stat().st_size > 100 * 1024 * 1024:
        problems.append("file over 100 MB")
    return problems, dur


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:50]


def should_skip_slot():
    """With POSTS_PER_DAY=3 the earliest daily run is skipped."""
    return config.POSTS_PER_DAY <= 3 and dt.datetime.now(dt.timezone.utc).hour == 16


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="upload to YouTube as Unlisted only")
    ap.add_argument("--sample", action="store_true", help="use the built-in sample script (no Gemini)")
    ap.add_argument("--fake-voice", action="store_true", help="offline placeholder voice for local tests")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--scheduled", action="store_true")
    a = ap.parse_args()
    dry = a.dry_run or config.DRY_RUN
    if a.scheduled and should_skip_slot():
        log("POSTS_PER_DAY=3: skipping this time slot")
        return 0
    config.OUT.mkdir(exist_ok=True)
    config.DATA.mkdir(parents=True, exist_ok=True)
    used_path = config.DATA / "topics_used.json"
    used = json.loads(used_path.read_text()) if used_path.exists() else []
    history = _load_history()
    used_topics = [u["topic"] if isinstance(u, dict) else u for u in used]
    for h in history:
        if isinstance(h, dict) and h.get("topic"):
            used_topics.append(h["topic"])
    continue_ref = config.env("CONTINUE_STORY")
    seed = int(time.time()) % 100000
    random.seed(seed)
    try:
        series_chain = _find_series_chain(history, continue_ref) if continue_ref else None
        log(f"writing script (continue={bool(series_chain)})")
        last_fmts = [u.get("format") for u in used[-2:] if isinstance(u, dict)]
        fmt = None
        if len(last_fmts) == 2 and last_fmts[0] == last_fmts[1]:
            fmt = "why_it_sucks" if last_fmts[0] == "what_if" else "what_if"
        plan = script.sample_plan() if a.sample else script.write_plan(
            used_topics, fmt, series_chain=series_chain)
        log(f"topic: {plan['topic']} | title: {plan['title']}")
        name = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d_%H%M}_{slug(plan['title'])}"
        _save_script_and_summary(plan, name)
        vwav = config.OUT / f"{name}_voice.wav"
        log("recording voice")
        if hasattr(voice, "narrate_beats"):
            sents = script.split_sentences(plan["script"])
            words, vdur, beat_timings = voice.narrate_beats(
                [{"spoken": s} for s in sents], vwav, fake=a.fake_voice
            )
        else:
            words, vdur = voice.narrate(plan["script"], vwav, fake=a.fake_voice)
            beat_timings = None
        duration = vdur + 2.2
        log(f"voice {vdur:.1f}s, {len(words)} timed words; rendering")
        silent = config.OUT / f"{name}_silent.mp4"
        scenes, samples = render3d.render_video(
            plan, words, duration, silent, seed=seed, progress=log, beat_timings=beat_timings
        )
        log("mixing sound")
        mixwav = config.OUT / f"{name}_mix.wav"
        sound.mix(vwav, scenes, duration, mixwav, music=not a.no_music, mood=plan["format"], seed=seed)
        final = config.OUT / f"{name}.mp4"
        sound.mux(silent, mixwav, final)
        for f in (silent, mixwav, vwav):
            f.unlink(missing_ok=True)
        problems, dur = quality_checks(final, samples)
        if problems:
            raise RuntimeError("quality check failed: " + "; ".join(problems))
        log(f"video ready: {final.name} ({dur:.1f}s)")

        if dry:
            res = upload.youtube(final, plan, privacy="unlisted")
            log(res["msg"])
            story_id, series_id, part_num = _record_history(history, series_chain, plan, res.get("url", ""))
            used.append({"topic": plan["topic"], "format": plan["format"], "title": plan["title"],
                         "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")})
            used_path.write_text(json.dumps(used, indent=1))
            part_tag = f" | Part {part_num} of {series_id}" if part_num > 1 else ""
            upload.notify(f"🧪 3D Unlisted [{story_id}{part_tag}]: **{plan['title']}**\n{res['msg']} {res.get('url', '')}")
            return 0

        results = {}
        for plat, fn in (("youtube", upload.youtube), ("instagram", upload.instagram), ("tiktok", upload.tiktok)):
            try:
                results[plat] = fn(final, plan)
            except Exception as e:  # noqa: BLE001
                results[plat] = {"ok": False, "msg": f"{plat} failed: {e}"}
            log(f"{plat}: {results[plat]['msg']}")

        yt_url = results.get("youtube", {}).get("url", "")
        story_id, series_id, part_num = _record_history(history, series_chain, plan, yt_url)
        used.append({"topic": plan["topic"], "format": plan["format"], "title": plan["title"],
                     "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")})
        used_path.write_text(json.dumps(used, indent=1))
        with open(config.DATA / "post_log.jsonl", "a") as f:
            f.write(json.dumps({"date": dt.datetime.now(dt.timezone.utc).isoformat(), "title": plan["title"], "results": results}) + "\n")
        part_tag = f" | Part {part_num} of {series_id}" if part_num > 1 else ""
        lines = [f"🎬 [{story_id}{part_tag}] **{plan['title']}**"]
        for plat, r in results.items():
            mark = "✅" if r.get("ok") else ("⏭️" if r.get("skipped") else "❌")
            lines.append(f"{mark} {r['msg']} {r.get('url', '')}")
        days = upload.instagram_token_days_left()
        if days is not None and days < 10:
            lines.append(f"⚠️ Instagram token expires in {days:.0f} days — make a new one and update IG_ACCESS_TOKEN.")
        if not any(r.get("ok") for r in results.values()):
            lines.append("The video is saved in this run's artifacts so you can post it by hand.")
        upload.notify("\n".join(lines))
        return 0
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        upload.notify(f"❌ Shorts pipeline run failed, nothing was posted: {e}"[:1900])
        return 1


if __name__ == "__main__":
    sys.exit(main())
