"""Render a custom Python engine3d scene script using the classic renderer.html WebGL2 engine."""
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import traceback

import numpy as np

from . import director, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine3d"
FPS = 30


def _hero(sc, pos, yaw=0, pose=None, face='neutral', scale=1.0, **kw):
    cfg = dict(director.OUTFITS['hero'])
    cfg['extra'] = director.drip
    cfg.update(kw)
    return engine.character(sc, pos, yaw=yaw, pose=pose, face=face, scale=scale, **cfg)


def _compile_scene_fn(scene_code):
    ns = {
        "__builtins__": __builtins__,
        "math": math,
        "np": np,
        "engine": engine,
        "Scene": engine.Scene,
        "box": engine.box,
        "rot": engine.rot,
        "M4": engine.M4,
        "C": engine.C,
        "character": engine.character,
        "hero": _hero,
        "MAT": engine.MAT,
    }
    exec(compile(scene_code, "<engine3d-scene>", "exec"), ns)
    fn = ns.get("build_frame")
    if not callable(fn):
        raise RuntimeError("<script id='engine3d-scene'> must define build_frame(sc, bi, t, bt, p, dur, state)")
    return fn


def render_custom_engine3d(scene_code, meta, timed_beats, words, duration, out_mp4, vw=1080, vh=1920, progress=print):
    work = ROOT / "out" / "work_custom3d"
    if work.exists():
        shutil.rmtree(work)
    (work / "tex").mkdir(parents=True, exist_ok=True)
    outdir = work / "data"
    outdir.mkdir(parents=True, exist_ok=True)

    os.environ["TEX_DIR"] = str(work / "tex")
    engine.TEXDIR = str(work / "tex")
    engine._texcache.clear()
    engine._SROWS.clear()

    build_frame = _compile_scene_fn(scene_code)
    state = {}

    words_clean = [w for w in words if re.search(r"[A-Za-z0-9]", w.get("word", ""))]
    keys = {re.sub(r"[^a-z0-9]", "", str(k).lower()) for k in meta.get("keywords", [])}
    title_lines = meta.get("title_lines") or [meta.get("title", "")[:24]]
    end_text = "SUBSCRIBE FOR MORE" if vw > vh else "FOLLOW FOR PART 2"

    # Quick 4-frame sanity check before full export
    for sample_t in (0.0, min(1.0, duration * 0.25), duration * 0.5, max(0.0, duration - 0.5)):
        bi = 0
        for idx, b in enumerate(timed_beats):
            if sample_t >= b["start"]:
                bi = idx
        b = timed_beats[bi]
        bt = max(0.0, sample_t - b["start"])
        bp = min(1.0, bt / max(0.1, b["end"] - b["start"]))
        engine.TIME[0] = sample_t
        sc = engine.Scene()
        build_frame(sc, bi, sample_t, bt, bp, duration, state)
        engine.export(sc, [])

    progress(f"exporting {len(timed_beats)} classic engine3d beat shots ({duration:.1f}s @ {FPS}fps)")
    names = []
    for i, b in enumerate(timed_beats):
        f0 = round(b["start"] * FPS)
        f1 = round((timed_beats[i + 1]["start"] if i + 1 < len(timed_beats) else duration) * FPS)
        texlist, frames, blobs, off = [], [], [], 0
        fx = meta["beats"][i].get("fx", []) if i < len(meta.get("beats", [])) else []
        for fi in range(f0, max(f0 + 1, f1)):
            gt = fi / FPS
            lt = max(0.0, gt - b["start"])
            bp = min(1.0, lt / max(0.1, b["end"] - b["start"]))
            engine.TIME[0] = gt
            sc = engine.Scene()
            build_frame(sc, i, gt, lt, bp, duration, state)
            arr, fmeta = engine.export(sc, texlist)
            fmeta["o"] = off
            fmeta["n"] = len(arr)
            off += arr.size

            cut = max(0.0, 1.0 - lt / 0.12) if i > 0 else max(0.0, 1.0 - lt / 0.35)
            impact = 1.0 if ("impact" in fx and lt < 0.35) else 0.0
            fmeta["post"] = dict(
                exp=0.97,
                zb=0.35 * cut + 0.15 * impact,
                vig=0.36,
                tint=[1, 1, 1],
                tint_a=0.0,
                flash=0.12 * cut,
                ca=0.0,
                grain=0.025,
                sat=1.18,
                dark=0.0,
                bloom=0.75,
            )
            txt, age, is_key = director.caption_at(words_clean, gt, keys)
            if txt:
                fmeta["cap"] = dict(
                    t=txt.upper() if is_key else txt,
                    col=[255, 255, 255],
                    pop=1.0 + (0.55 if is_key else 0.30) * math.exp(-age * 16),
                    st=1,
                )
            if title_lines and gt < 2.2:
                fmeta["title"] = dict(
                    lines=title_lines,
                    a=min(1.0, gt / 0.2) * min(1.0, (2.2 - gt) / 0.25),
                    hl="#ffd84a",
                )
            if duration - gt < 2.0 and end_text:
                fmeta["end"] = dict(
                    text=end_text,
                    a=min(1.0, (2.0 - (duration - gt)) / 0.35),
                    t=2.0 - (duration - gt),
                )
            frames.append(fmeta)
            blobs.append(arr)

        name = f"s{i:03d}"
        np.concatenate([bl.reshape(-1) for bl in blobs]).astype(np.float32).tofile(outdir / f"{name}.bin")
        (outdir / f"{name}.json").write_text(json.dumps(dict(frames=frames, textures=texlist)))
        names.append(name)

    rw, rh = (1280, 720) if vw > vh else (720, 1280)
    nproc = max(1, min(3, (os.cpu_count() or 2) // 2))
    groups = [names[i::nproc] for i in range(nproc)]
    progress(f"rendering {len(names)} classic engine3d shots at {rw}x{rh} with {nproc} worker(s)")
    node_env = {**os.environ, "NODE_PATH": str(ROOT / "engine2d" / "node_modules")}
    procs = [
        subprocess.Popen(
            ["node", str(ENGINE / "drive.js"), str(work), ",".join(g), "--w", str(rw), "--h", str(rh)],
            env=node_env,
        )
        for g in groups if g
    ]
    for pr in procs:
        if pr.wait() != 0:
            raise RuntimeError("classic engine3d renderer failed")

    lst = work / "list.txt"
    lst.write_text("".join(f"file '{work / 'vid' / (n + '.mp4')}'\n" for n in names))
    joined = work / "joined.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
    tmp = pathlib.Path(str(out_mp4) + ".tmp.mp4")
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(joined),
            "-vf", f"scale={vw}:{vh}:flags=lanczos",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), str(tmp),
        ],
        check=True,
    )
    tmp.rename(out_mp4)
