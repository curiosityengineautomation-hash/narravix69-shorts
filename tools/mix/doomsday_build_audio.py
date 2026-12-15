"""Build synced audio + Whisper ASS captions + dtime.ts for DoomsdayLong / DoomsdayShort1 / DoomsdayShort2."""
import argparse
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import sound, voice  # noqa: E402

SCRIPT_JSON = ROOT / "animated/src/videos/doomsday/doomsday_script.json"
DTIME_TS = ROOT / "animated/src/videos/doomsday/dtime.ts"
OUT_DIR = ROOT / "out"
OUT_DIR.mkdir(exist_ok=True)
MIX_WAV = OUT_DIR / "doomsday_mix.wav"
CAPS_ASS = OUT_DIR / "doomsday_caps.ass"
SR = 24000


def _write_ass(words, is_vert: bool):
    w, h = (1080, 1920) if is_vert else (1920, 1080)
    fs = 74 if is_vert else 60
    mv = 240 if is_vert else 72
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {w}",
        f"PlayResY: {h}",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,Arial Black,{fs},&H00FFFFFF,&H0000FF00,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,{mv},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    def fmt(sec):
        cs = max(0, int(round(sec * 100)))
        h_, rem = divmod(cs, 360000)
        m_, rem = divmod(rem, 6000)
        s_, c_ = divmod(rem, 100)
        return f"{h_}:{m_:02d}:{s_:02d}.{c_:02d}"

    # Group 3 words at a time for crisp readability
    clean = [wd for wd in words if str(wd.get("word", "")).strip()]
    for i in range(0, len(clean), 3):
        chunk = clean[i:i + 3]
        t0 = chunk[0]["start"]
        t1 = chunk[-1]["end"] + 0.05
        txt = " ".join(w_["word"].strip().upper() for w_ in chunk)
        lines.append(f"Dialogue: 0,{fmt(t0)},{fmt(t1)},Default,,0,0,0,,{txt}")
    CAPS_ASS.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp", default="DoomsdayLong")
    args = ap.parse_args()

    variant = "short1" if args.comp == "DoomsdayShort1" else ("short2" if args.comp == "DoomsdayShort2" else "long")
    is_vert = variant != "long"
    data = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    beats = data[variant]["beats"]

    inbox = ROOT / "inbox"
    cands = [inbox / f"doomsday_{variant}.mp3", inbox / f"doomsday_{variant}.wav", inbox / "voice.mp3", inbox / "voice.wav"]
    src_audio = next((c for c in cands if c.exists()), None)
    vwav = OUT_DIR / f"doomsday_{variant}_voice.wav"

    if src_audio:
        print(f"[DoomsdayAudio] Using custom audio: {src_audio.name}")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_audio), "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", str(vwav)], check=True)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(vwav)], capture_output=True, text=True, check=True)
        vdur = float(probe.stdout.strip())
        words = voice.whisper_words(vwav)
        counts = [max(1, len(str(b.get("spoken", "")).split())) for b in beats]
        tot = sum(counts)
        scenes = []
        cur = 0.0
        for c in counts:
            scenes.append(round(cur, 2))
            cur += vdur * (c / tot)
    else:
        print("[DoomsdayAudio] No custom MP3 found; generating Edge TTS fallback")
        words, vdur, timings = voice.narrate_beats(beats, vwav, fake=False)
        scenes = [round(t_["start"], 2) for t_ in timings]

    total_s = round(vdur + 2.5, 2)
    timed_beats = [{"start": scenes[i], "fx": beats[i].get("fx", ["whoosh"])} for i in range(len(beats))]
    sound.mix(vwav, timed_beats, total_s, MIX_WAV, mood="mystery", seed=42)
    _write_ass(words, is_vert)

    # Patch dtime.ts for this variant
    txt = DTIME_TS.read_text(encoding="utf-8")
    block = f"  {variant}: {{\n    totalS: {total_s},\n    scenes: {json.dumps(scenes)},\n  }},"
    txt = re.sub(rf"  {variant}: \{{[\s\S]*?\}},", block, txt, count=1)
    DTIME_TS.write_text(txt, encoding="utf-8")
    print(f"[DoomsdayAudio] Synced {variant}: {total_s}s, {len(scenes)} scenes, {len(words)} words")


if __name__ == "__main__":
    main()
