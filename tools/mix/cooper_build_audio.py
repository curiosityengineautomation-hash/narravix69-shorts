"""Generate synced Edge TTS narration, ctime.ts lip-sync/timings, SFX + mystery bed, and 16:9 captions for CooperLong."""
import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import voice  # noqa: E402

SCRIPT_JSON = ROOT / "animated/src/videos/cooper/cooper_script.json"
CTIME_TS = ROOT / "animated/src/videos/cooper/ctime.ts"
OUT_DIR = ROOT / "out"
VOICE_WAV = OUT_DIR / "cooper_voice.wav"
MIX_WAV = OUT_DIR / "cooper_mix.wav"
CAPS_ASS = OUT_DIR / "cooper_caps.ass"

SR = 48000
FPS = 24
rng = np.random.default_rng(71)


def _read_wav_48k(path: Path) -> np.ndarray:
    tmp = OUT_DIR / "_tmp_48k.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(path), "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as w:
        raw = w.readframes(w.getnframes())
    tmp.unlink(missing_ok=True)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _write_wav_16(path: Path, samples: np.ndarray):
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _t(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR), dtype=np.float32) / SR


def _lp(x: np.ndarray, k: int) -> np.ndarray:
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k, dtype=np.float32) / k, mode="same")


def _sfx(kind: str) -> np.ndarray:
    if kind == "impact":
        x = _t(0.55)
        boom = np.sin(2 * np.pi * (88 * np.exp(-x * 5.0) + 32) * x) * np.exp(-x * 6.5) * 0.55
        hit = _lp(rng.standard_normal(len(x)).astype(np.float32), 6) * np.exp(-x * 18.0) * 0.35
        return boom + hit
    if kind == "whoosh":
        x = _t(0.38)
        n = rng.standard_normal(len(x)).astype(np.float32)
        env = np.sin(np.pi * x / 0.38) ** 1.4
        return (_lp(n, 3) - _lp(n, 16)) * env * 0.30
    if kind == "thunder":
        x = _t(1.4)
        n = _lp(rng.standard_normal(len(x)).astype(np.float32), 28)
        env = np.minimum(1.0, x / 0.08) * np.exp(-x * 1.6)
        return n * env * 0.45
    if kind == "chime":
        x = _t(0.65)
        return (np.sin(2 * np.pi * 880 * x) + 0.5 * np.sin(2 * np.pi * 1320 * x)) * np.exp(-x * 6.0) * 0.18
    if kind == "cash":
        x = _t(0.28)
        n = rng.standard_normal(len(x)).astype(np.float32)
        return (_lp(n, 2) - _lp(n, 8)) * np.exp(-x * 12.0) * 0.25
    if kind == "alarm":
        x = _t(0.75)
        pulse = (np.sin(2 * np.pi * 6.0 * x) > 0).astype(np.float32)
        return np.sin(2 * np.pi * 740 * x) * pulse * np.exp(-x * 1.5) * 0.18
    # pop
    x = _t(0.12)
    return np.sin(2 * np.pi * (420 + 500 * np.exp(-x * 30.0)) * x) * np.exp(-x * 26.0) * 0.22


def _mystery_bed(dur: float) -> np.ndarray:
    x = _t(dur + 1.0)
    drone = 0.035 * np.sin(2 * np.pi * 55.0 * x) + 0.022 * np.sin(2 * np.pi * 82.41 * x)
    pulse = 0.5 + 0.5 * np.sin(2 * np.pi * 0.45 * x)
    pad = 0.018 * np.sin(2 * np.pi * 164.81 * x) * pulse
    fade = np.minimum(1.0, x / 1.5) * np.minimum(1.0, np.maximum(0.0, (dur + 0.8 - x) / 1.5))
    return (drone + pad) * fade


def _ass_ts(s: float) -> str:
    s = max(0.0, s)
    return f"{int(s // 3600)}:{int((s % 3600) // 60):02d}:{s % 60:05.2f}"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    beats = data["beats"]

    words, dur, seg_timings = voice.narrate_beats(beats, VOICE_WAV)
    if not seg_timings:
        step = dur / max(1, len(beats))
        seg_timings = [{"start": i * step, "end": (i + 1) * step} for i in range(len(beats))]

    scenes = [round(float(s["start"]), 3) for s in seg_timings]
    quotes = [
        [round(float(seg_timings[i]["start"]), 3), round(float(seg_timings[i]["end"]), 3)]
        for i, b in enumerate(beats)
        if b.get("quote") and i < len(seg_timings)
    ]

    popup_map = {
        1: "10,000 FEET",
        2: "50+ YEARS UNSOLVED",
        9: "I HAVE A BOMB.",
        11: "$200,000 CASH",
        14: "4 PARACHUTES",
        18: "REAR STAIRS OPEN",
        25: "9 YEARS LATER",
        26: "$6,000 IN THE SAND",
    }
    popups = []
    for idx, label in popup_map.items():
        if idx < len(seg_timings):
            t0 = round(float(seg_timings[idx]["start"]) + 0.2, 3)
            t1 = round(min(float(seg_timings[idx]["end"]), t0 + 4.2), 3)
            if t1 > t0:
                popups.append({"t0": t0, "t1": t1, "text": label})

    v_samples = _read_wav_48k(VOICE_WAV)
    total_s = round(max(dur, len(v_samples) / SR) + 0.6, 3)
    n_frames = int(np.ceil(total_s * FPS))
    sp_frame = SR // FPS
    mouth_chars = []
    for fi in range(n_frames):
        sl = v_samples[fi * sp_frame : (fi + 1) * sp_frame]
        rms = float(np.sqrt(np.mean(sl * sl))) if len(sl) else 0.0
        mouth_chars.append("1" if rms > 0.02 else "0")
    mouth_str = "".join(mouth_chars)

    ctime_src = (
        "// Auto-generated by tools/mix/cooper_build_audio.py\n"
        f"export const TOTAL_S = {total_s};\n"
        f"export const SCENES = {json.dumps(scenes)};\n"
        f"export const MOUTH = {json.dumps(mouth_str)};\n"
        f"export const QUOTES: [number, number][] = {json.dumps(quotes)};\n"
        f"export const POPUPS: {{ t0: number; t1: number; text: string }}[] = {json.dumps(popups)};\n"
    )
    CTIME_TS.write_text(ctime_src, encoding="utf-8")

    mix = _mystery_bed(total_s)
    n_mix = len(mix)
    n_v = min(len(v_samples), n_mix)
    mix[:n_v] += v_samples[:n_v] * 1.15

    for i, b in enumerate(beats):
        if i >= len(seg_timings):
            break
        t0 = float(seg_timings[i]["start"])
        for fx_name in b.get("fx") or []:
            fx_arr = _sfx(fx_name)
            idx0 = int(t0 * SR)
            idx1 = min(n_mix, idx0 + len(fx_arr))
            if idx1 > idx0:
                mix[idx0:idx1] += fx_arr[: idx1 - idx0]

    _write_wav_16(MIX_WAV, mix)

    # 1920x1080 widescreen ASS captions (2-3 words at a time)
    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: W,Montserrat ExtraBold,72,&H00FFFFFF,&H00FFFFFF,&H00121212,&H90000000,1,0,0,0,100,100,1,0,1,6,2,2,120,120,76,1",
        "Style: M,Montserrat ExtraBold,26,&H70FFFFFF,&H70FFFFFF,&H70000000,&H00000000,1,0,0,0,100,100,1,0,1,2,0,3,40,40,28,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    chunks, cur = [], []
    for w_obj in words:
        w_txt = str(w_obj.get("word", "")).strip()
        if not w_txt:
            continue
        a = float(w_obj.get("start", 0.0))
        b = float(w_obj.get("end", a + 0.2))
        cur.append((w_txt, a, b))
        if len(cur) >= 3 or re.search(r'[.,!?…"]$', w_txt):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    for i, ch in enumerate(chunks):
        a = ch[0][1]
        end = chunks[i + 1][0][1] if i + 1 < len(chunks) else ch[-1][2] + 0.4
        end = min(end, ch[-1][2] + 0.45)
        txt = " ".join(re.sub(r'^[".…]+|[".,!?…]+$', "", w).strip().upper() for w, _, _ in ch).strip()
        if txt:
            ass.append(f"Dialogue: 0,{_ass_ts(a)},{_ass_ts(end)},W,,0,0,0,,{txt}")
    ass.append(f"Dialogue: 0,{_ass_ts(0)},{_ass_ts(total_s)},M,,0,0,0,,narravix69")
    CAPS_ASS.write_text("\n".join(ass) + "\n", encoding="utf-8")

    print(f"[CooperAudio] Built ctime.ts ({total_s:.1f}s, {len(scenes)} scenes), {MIX_WAV}, {CAPS_ASS}", flush=True)


if __name__ == "__main__":
    main()
