import argparse
import datetime as dt
import json
import os
import random
import subprocess
import sys
import time
import traceback

import numpy as np

from . import config, main as base_main, sound, upload, voice
from engine2d import generate2d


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

        timed_beats = generate2d.group_word_timings(words, plan["beats"])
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
        sound.mix(vwav, timed_beats, duration, mixwav, music=True, mood="what_if", seed=seed)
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
