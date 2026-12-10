"""Narration with free Edge TTS (expressive storytelling) and slowed sentence-by-sentence Kokoro backup."""
import asyncio
import os
import re
import subprocess
import tempfile
import wave

import numpy as np

from . import config

SR = 24000
EDGE_DEFAULT_VOICE = os.environ.get("EDGE_VOICE", "en-US-AndrewMultilingualNeural").strip() or "en-US-AndrewMultilingualNeural"
EDGE_RATE = os.environ.get("EDGE_RATE", "-4%").strip() or "-4%"


def _write_wav(path, audio, sr=SR):
    a = np.clip(audio, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def _read_wav(path):
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0


def _clean_word(t):
    return re.sub(r"[^\w'’-]", "", t)


def _split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def _pause_after(sentence):
    s = (sentence or "").strip()
    if s.endswith(("...", "—", "?")):
        return 0.24
    return 0.15


def deepen(path):
    """Lower the pitch (VOICE_PITCH < 1) while keeping the same length, so word timings stay valid."""
    p = config.VOICE_PITCH
    if abs(p - 1.0) < 0.01:
        return
    tmp = str(path) + ".deep.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(path), "-af",
         f"asetrate={SR}*{p},aresample={SR},atempo={1 / p:.5f}", "-ar", str(SR), "-ac", "1", tmp],
        check=True,
    )
    os.replace(tmp, path)


def whisper_words(path):
    """Fallback word timings with faster-whisper (CPU)."""
    from faster_whisper import WhisperModel

    model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(path), word_timestamps=True)
    out = []
    for s in segs:
        for w in s.words or []:
            out.append({"word": w.word.strip(), "start": float(w.start), "end": float(w.end)})
    return out


async def _edge_synth_one(text, mp3_path, voice_name, rate):
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice_name, rate=rate, boundary="WordBoundary")
    word_events = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                st = float(chunk["offset"]) / 1e7
                du = float(chunk.get("duration") or 0) / 1e7
                word_events.append({
                    "word": str(chunk["text"]).strip(),
                    "start": st,
                    "end": max(st + 0.05, st + du),
                })
    return word_events


def _edge_tts_segments(segments, out_wav):
    """Synthesize a list of text segments with Edge TTS and return (words, total_dur, segment_timings)."""
    import edge_tts  # noqa: F401

    chunks, words, seg_timings = [], [], []
    offset = 0.0
    with tempfile.TemporaryDirectory() as tmpdir:
        for i, seg in enumerate(segments):
            txt = (seg or "").strip()
            if not txt:
                seg_timings.append({"start": round(offset, 3), "end": round(offset + 0.3, 3)})
                continue
            mp3_p = os.path.join(tmpdir, f"seg_{i}.mp3")
            wav_p = os.path.join(tmpdir, f"seg_{i}.wav")
            wevents = asyncio.run(_edge_synth_one(txt, mp3_p, EDGE_DEFAULT_VOICE, EDGE_RATE))
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", mp3_p, "-ar", str(SR), "-ac", "1", wav_p],
                check=True,
            )
            audio = _read_wav(wav_p)
            seg_dur = len(audio) / SR
            seg_start = offset
            for w in wevents:
                if _clean_word(w["word"]):
                    words.append({
                        "word": w["word"],
                        "start": round(offset + w["start"], 3),
                        "end": round(offset + min(seg_dur, w["end"]), 3),
                    })
            chunks.append(audio)
            offset += seg_dur
            pause = _pause_after(txt) if i < len(segments) - 1 else 0.0
            if pause > 0:
                chunks.append(np.zeros(int(pause * SR), dtype=np.float32))
                offset += pause
            seg_timings.append({"start": round(seg_start, 3), "end": round(offset, 3)})

    full = np.concatenate(chunks) if chunks else np.zeros(SR, dtype=np.float32)
    _write_wav(out_wav, full)
    return words, len(full) / SR, seg_timings


def _kokoro_tts_segments(segments, out_wav):
    """Slowed, sentence-by-sentence Kokoro TTS with natural pauses between sentences."""
    from kokoro import KPipeline

    pipe = KPipeline(lang_code="a")
    slow_speed = min(float(config.VOICE_SPEED), 0.96)
    chunks, words, seg_timings = [], [], []
    offset = 0.0

    for i, seg in enumerate(segments):
        txt = (seg or "").strip()
        if not txt:
            seg_timings.append({"start": round(offset, 3), "end": round(offset + 0.3, 3)})
            continue
        seg_start = offset
        for res in pipe(txt, voice=config.VOICE, speed=slow_speed, split_pattern=r"\n+"):
            audio = res.audio.detach().cpu().numpy() if hasattr(res.audio, "detach") else np.asarray(res.audio)
            glue = False
            for tok in (getattr(res, "tokens", None) or []):
                w = _clean_word(getattr(tok, "text", ""))
                st, en = getattr(tok, "start_ts", None), getattr(tok, "end_ts", None)
                if w and st is not None and en is not None:
                    if glue and words:
                        words[-1]["word"] += tok.text.strip()
                        words[-1]["end"] = round(offset + float(en), 3)
                    else:
                        words.append({
                            "word": tok.text.strip(),
                            "start": round(offset + float(st), 3),
                            "end": round(offset + float(en), 3),
                        })
                glue = not getattr(tok, "whitespace", " ") and bool(w)
            chunks.append(audio)
            offset += len(audio) / SR
        pause = _pause_after(txt) if i < len(segments) - 1 else 0.0
        if pause > 0:
            chunks.append(np.zeros(int(pause * SR), dtype=np.float32))
            offset += pause
        seg_timings.append({"start": round(seg_start, 3), "end": round(offset, 3)})

    full = np.concatenate(chunks) if chunks else np.zeros(SR, dtype=np.float32)
    _write_wav(out_wav, full)
    deepen(out_wav)
    return words, len(full) / SR, seg_timings


def kokoro_tts(text, path):
    """Returns list of {word, start, end} in seconds and writes a 24 kHz wav."""
    segments = _split_sentences(text) or [text]
    words, dur, _ = _kokoro_tts_segments(segments, path)
    return words, dur


def fake_tts(text, path):
    """Offline stand-in used only for local testing: a quiet hum with estimated timings."""
    words, t = [], 0.3
    for raw in text.split():
        syl = max(1, len(re.findall(r"[aeiouy]+", raw.lower())))
        d = 0.12 + 0.13 * syl
        words.append({"word": raw, "start": t, "end": t + d})
        t += d + (0.35 if raw[-1] in ".!?" else 0.12 if raw[-1] == "," else 0.04)
    dur = t + 0.4
    n = int(dur * SR)
    tt = np.arange(n) / SR
    audio = np.zeros(n)
    for w in words:
        a, b = int(w["start"] * SR), int(w["end"] * SR)
        seg = tt[a:b]
        env = np.sin(np.linspace(0, np.pi, b - a))
        audio[a:b] += 0.25 * env * np.sin(2 * np.pi * 140 * seg) * (1 + 0.3 * np.sin(2 * np.pi * 6 * seg))
    _write_wav(path, audio)
    return words, dur


def narrate(text, path, fake=False):
    if fake:
        return fake_tts(text, path)
    segments = _split_sentences(text) or [text]
    try:
        words, dur, _ = _edge_tts_segments(segments, path)
        print(f"[Voice] Edge TTS ok ({EDGE_DEFAULT_VOICE}, {len(words)} words, {dur:.1f}s)", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[Voice] Edge TTS failed ({e}); falling back to Kokoro", flush=True)
        words, dur, _ = _kokoro_tts_segments(segments, path)
    if len(words) < len(text.split()) * 0.6:
        words = whisper_words(path)
    return words, dur


def narrate_beats(beats, path, fake=False):
    """Narrate each beat in sequence so every scene switch matches the exact spoken sentence."""
    segments = [b.get("spoken", "").strip() for b in beats]
    full_text = " ".join(s for s in segments if s)
    if fake:
        words, dur = fake_tts(full_text, path)
        return words, dur, None
    try:
        words, dur, seg_timings = _edge_tts_segments(segments, path)
        print(f"[Voice] Edge TTS beats ok ({EDGE_DEFAULT_VOICE}, {len(segments)} beats, {dur:.1f}s)", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[Voice] Edge TTS failed ({e}); falling back to Kokoro", flush=True)
        words, dur, seg_timings = _kokoro_tts_segments(segments, path)
    if len(words) < len(full_text.split()) * 0.6:
        words = whisper_words(path)
    return words, dur, seg_timings
