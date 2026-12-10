"""3D render step: custom continuous Three.js 3D world with Vision review, motion check, and guarded fallback."""
import os
import pathlib
import re
import shutil
import subprocess

import numpy as np

from engine3d import generate3d

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine3d"


def _build_timed_beats(plan, words, duration):
    sents = [p for p in re.split(r"(?<=[.!?])\s+", plan["script"].strip()) if p.strip()]
    scenes = plan.get("scenes") or []
    counts = [max(1, len(s.split())) for s in sents] or [1]
    total = sum(counts)
    n_words = len(words)
    timed = []
    cur_w = 0
    t_cur = 0.0
    for i, sent in enumerate(sents):
        sc = scenes[i] if i < len(scenes) else (scenes[-1] if scenes else {})
        if n_words >= len(sents):
            end_w = n_words - 1 if i == len(sents) - 1 else min(n_words - (len(sents) - i), cur_w + max(1, round(n_words * counts[i] / total)) - 1)
            st = float(words[cur_w]["start"])
            en = float(words[end_w]["end"])
            cur_w = end_w + 1
        else:
            seg = duration * (counts[i] / total)
            st = t_cur
            en = duration if i == len(sents) - 1 else t_cur + seg
            t_cur = en
        timed.append({
            "idx": i,
            "start": round(st, 3),
            "end": round(max(en, st + 0.4), 3),
            "text": sent,
            "stage": sc.get("stage", "city_day"),
            "shots": sc.get("shots", ["wide", "track"]),
            "characters": sc.get("characters", []),
            "props": sc.get("props", []),
            "fx": sc.get("fx", []),
            "custom_3d": sc.get("custom_3d", []),
        })
    return timed


def _sample_frames(out_mp4, duration):
    samples = {}
    for t in (1.0, duration / 2, max(1.5, duration - 1.0)):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(out_mp4), "-frames:v", "1",
             "-vf", "scale=108:192", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True,
        ).stdout
        samples[round(t, 1)] = np.frombuffer(raw, np.uint8)
    return samples


def _verify_mp4_motion(out_mp4, duration):
    """Fail if adjacent rendered frames inside the final MP4 are frozen/static."""
    for t in (max(0.5, duration * 0.25), max(1.0, duration * 0.55)):
        frames = []
        for dt in (0.0, 0.25):
            raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-ss", f"{t + dt:.2f}", "-i", str(out_mp4), "-frames:v", "1",
                 "-vf", "scale=64:114", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                capture_output=True, check=True,
            ).stdout
            frames.append(np.frombuffer(raw, np.uint8).astype(np.int16))
        if len(frames) == 2 and len(frames[0]) == len(frames[1]) and len(frames[0]) > 0:
            diff = float(np.abs(frames[0] - frames[1]).mean())
            if diff < 0.8:
                raise RuntimeError(f"Final MP4 appears frozen at t={t:.2f}s (mean pixel diff={diff:.2f} < 0.8)")


def render_video(plan, words, duration, out_mp4, seed=0, progress=print, workdir=None):
    work = pathlib.Path(workdir or (ROOT / "out" / "work3d"))
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    timed_beats = _build_timed_beats(plan, words, duration)
    html_path = work / "custom3d.html"
    stem = pathlib.Path(out_mp4).stem
    saved_html = ROOT / "out" / f"{stem}_scene.html"
    driver = ENGINE / "drive_custom3d.js"

    err_feedback = None
    for attempt in range(3):
        progress(f"generating continuous 3D scene code (attempt {attempt + 1}/3)")
        try:
            html = generate3d.generate_3d_html(plan, timed_beats, words, duration, err_feedback)
            html_path.write_text(html)
            saved_html.parent.mkdir(parents=True, exist_ok=True)
            saved_html.write_text(html)
            chk = subprocess.run(
                ["node", str(driver), "--validate", str(html_path), "unused.mp4", f"{duration:.2f}", "30"],
                capture_output=True, text=True,
            )
            if chk.returncode == 0:
                val_frames = [work / f"val_{i}.jpg" for i in range(4)]
                for i, vf in enumerate(val_frames):
                    if vf.exists():
                        shutil.copy2(vf, ROOT / "out" / f"{stem}_val_{i}.jpg")
                if attempt < 2:
                    critique = generate3d.review_frames_visually(plan, val_frames)
                    if critique:
                        progress(f"3D visual review requested fixes: {critique[:300]}")
                        err_feedback = critique
                        continue
                progress(f"rendering continuous 3D world ({duration:.1f}s @ 30fps)")
                subprocess.run(
                    ["node", str(driver), str(html_path), str(out_mp4), f"{duration:.2f}", "30"],
                    check=True,
                )
                _verify_mp4_motion(out_mp4, duration)
                samples = _sample_frames(out_mp4, duration)
                scenes = [{"start": b["start"], "idx": b["idx"], "fx": b.get("fx", [])} for b in timed_beats]
                return scenes, samples
            err_feedback = (chk.stderr or chk.stdout)[-800:]
        except Exception as ex:  # noqa: BLE001
            err_feedback = str(ex)[-800:]
        progress(f"custom 3D validation failed: {err_feedback}")

    if os.environ.get("ALLOW_3D_FALLBACK", "0") != "1":
        raise RuntimeError(
            f"Custom 3D failed all 3 attempts ({err_feedback}); "
            "aborting instead of falling back to classic director (set ALLOW_3D_FALLBACK=1 to allow fallback)."
        )

    progress("falling back to classic 3D director")
    (work / "tex").mkdir(parents=True, exist_ok=True)
    os.environ["TEX_DIR"] = str(work / "tex")
    from engine3d import director
    director.engine.TEXDIR = str(work / "tex")

    names, shots = director.export_all(
        plan, words, duration, str(work / "data"), seed=seed, hud=None,
        title_lines=plan.get("title_lines"), end_text="FOLLOW FOR PART 2",
    )
    w, h = int(os.environ.get("RENDER_W", 720)), int(os.environ.get("RENDER_H", 1280))
    nproc = max(1, min(3, (os.cpu_count() or 2) // 2))
    groups = [names[i::nproc] for i in range(nproc)]
    progress(f"rendering {len(names)} fallback shots at {w}x{h} with {nproc} worker(s)")
    procs = [subprocess.Popen(["node", str(ENGINE / "drive.js"), str(work), ",".join(g), "--w", str(w), "--h", str(h)])
             for g in groups if g]
    for p in procs:
        if p.wait() != 0:
            raise RuntimeError("3D renderer failed")
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{work / 'vid' / (n + '.mp4')}'\n" for n in names))
    joined = work / "joined.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
    tmp = pathlib.Path(str(out_mp4) + ".tmp.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(joined), "-vf", "scale=1080:1920:flags=lanczos",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", str(tmp)],
        check=True,
    )
    tmp.rename(out_mp4)

    samples = _sample_frames(out_mp4, duration)
    scenes, seen = [], set()
    for s in shots:
        if s["sentence"] not in seen:
            seen.add(s["sentence"])
            scenes.append(dict(start=s["start"], idx=s["sentence"], fx=s.get("fx", [])))
    return scenes, samples
