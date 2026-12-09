import argparse
import datetime as dt
import json
import random
import subprocess
import sys
import time
import traceback

import numpy as np
import requests

from . import config, main as base_main, sound, upload, voice
from engine2d import generate2d


def fetch_openverse_audio(query, category, dest_path, min_ms=0, max_ms=60000):
    try:
        r = requests.get(
            "https://api.openverse.org/v1/audio/",
            params={"q": query, "category": category, "license": "cc0", "page_size": 8},
            headers={"User-Agent": "curiosity-engine-2d/1.0"},
            timeout=15,
        )
        if not r.ok:
            return None
        for item in r.json().get("results", []):
            dur = item.get("duration") or 0
            url = item.get("url")
            if not url or (min_ms and dur < min_ms) or (max_ms and dur > max_ms):
                continue
            dl = requests.get(url, headers={"User-Agent": "curiosity-engine-2d/1.0"}, timeout=20)
            ctype = dl.headers.get("Content-Type", "")
            if dl.ok and len(dl.content) > 2000 and ("audio" in ctype or "octet-stream" in ctype or url.endswith((".mp3", ".wav", ".ogg"))):
                dest_path.write_bytes(dl.content)
                return dest_path
    except Exception:  # noqa: BLE001
        pass
    return None


def mix_with_openverse(vwav, timed_beats, duration, out_wav, seed):
    try:
        sfx_dir = config.OUT / "sfx_tmp"
        sfx_dir.mkdir(exist_ok=True)
        whoosh = fetch_openverse_audio("whoosh transition", "sound_effect", sfx_dir / "whoosh.audio", 150, 2500)
        music = fetch_openverse_audio("ambient electronic loop", "music", sfx_dir / "music.audio", 15000, 300000)

        if not whoosh and not music:
            raise RuntimeError("No Openverse assets available")

        inputs = ["-i", str(vwav)]
        filters = [f"[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,apad=whole_dur={duration:.2f}[v]"]
        mix_labels = ["[v]"]
        idx = 1

        if music:
            inputs += ["-stream_loop", "-1", "-i", str(music)]
            filters.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,atrim=0:{duration:.2f},volume=0.14[m]")
            mix_labels.append("[m]")
            idx += 1

        if whoosh:
            for b in timed_beats[1:]:
                ms = max(0, int((b["start"] - 0.12) * 1000))
                inputs += ["-i", str(whoosh)]
                filters.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=mono,adelay={ms}:all=1,volume=0.35[s{idx}]")
                mix_labels.append(f"[s{idx}]")
                idx += 1

        filters.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[out]")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", str(out_wav)],
            check=True,
        )
    except Exception as e:  # noqa: BLE001
        base_main.log(f"Openverse mix fallback ({e}); using built-in sound.mix")
        sound.mix(vwav, timed_beats, duration, out_wav, music=True, mood="what_if", seed=seed)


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
    style = config.env("STYLE_2D", "claude_explainer")

    config.OUT.mkdir(exist_ok=True)
    seed = int(time.time()) % 100000
    random.seed(seed)

    try:
        base_main.log(f"2D mode | style={style} | custom_topic={bool(custom_topic)}")
        plan = generate2d.build_plan(custom_topic, style)
        base_main.log(f"topic: {plan['topic']} | title: {plan['title']}")

        name = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d_%H%M}_{base_main.slug(plan['title'])}_2d"
        vwav = config.OUT / f"{name}_voice.wav"
        base_main.log("recording voice")
        words, vdur = voice.narrate(plan["script"], vwav, fake=False)
        duration = vdur + 1.8

        timed_beats = generate2d.group_word_timings(words, plan["beats"], duration)
        html_path = config.OUT / f"{name}_scene.html"
        drive_js = config.ROOT / "engine2d" / "drive2d.js"

        err_feedback = None
        for attempt in range(3):
            base_main.log(f"generating custom 2D scene code (attempt {attempt + 1}/3)")
            js_code = generate2d.generate_scene_code(plan, timed_beats, duration, style, err_feedback)
            html_path.write_text(generate2d.build_html(plan, timed_beats, words, duration, js_code))
            chk = subprocess.run(
                ["node", str(drive_js), "--validate", str(html_path), "unused.mp4", f"{duration:.2f}", str(config.FPS)],
                capture_output=True, text=True,
            )
            if chk.returncode == 0:
                break
            err_feedback = (chk.stderr or chk.stdout)[-800:]
            base_main.log(f"scene validation failed: {err_feedback}")
        else:
            raise RuntimeError(f"2D scene failed validation after 3 attempts: {err_feedback}")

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

        (config.OUT / f"{name}.json").write_text(json.dumps(plan, indent=2))
        base_main.log(f"2D video ready: {final.name} ({dur:.1f}s)")

        if dry:
            upload.notify(f"🧪 2D Test video ready (not posted): **{plan['title']}**")
            return 0

        res = upload.youtube(final, plan)
        base_main.log(res["msg"])
        upload.notify(f"🎬 2D Short: **{plan['title']}**\n{res['msg']} {res.get('url', '')}")
        return 0
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        upload.notify(f"❌ 2D test run failed: {e}"[:1900])
        return 1


if __name__ == "__main__":
    sys.exit(main())
