import json
import random
import re
import time
import requests
from pipeline import config

DIRECTOR_URL = "https://raw.githubusercontent.com/lemomo-ai/lemo-opuscar/main/DIRECTOR.md"

STYLES = {
    "claude_explainer": (
        "Dark slate/charcoal background (#0d1117), crisp vector geometry, glowing accent cards, "
        "expressive stick figures with bold outlines, clean UI meters, smooth spring transitions."
    ),
    "whiteboard_sketch": (
        "Warm off-white paper (#faf7f0) with subtle grid, hand-drawn ink lines (#1e1e1e), "
        "highlighter yellow/coral/cyan accents, sketchy arrows, doodles, and bold marker labels."
    ),
    "blueprint_cutaway": (
        "Deep blueprint navy (#0a192f) with faint coordinate grid, glowing cyan/white technical "
        "line-art, callout leader lines, cross-section cutaways, and monospace spec readouts."
    ),
    "retro_pixel": (
        "Deep midnight arcade background, crisp 16-bit blocky pixel-style shapes, health/mana bars, "
        "pixel hearts/coins, RPG dialogue boxes, and vibrant neon highlights."
    ),
    "neon_arcade": (
        "Pure black & synthwave purple (#090414), glowing neon cyan/magenta/gold strokes (shadowBlur), "
        "perspective grid floor, HUD counters, and energetic kinetic bursts."
    ),
    "vox_papercut": (
        "Textured warm editorial paper tones (#f4efe6 & #1a1a1a), bold layered paper-cut silhouettes "
        "with drop shadows, red string/arrow connectors, newspaper/chart cutouts, and punchy sans titles."
    ),
}

# Weighted mix: ~65% fictional scenarios/stories, ~25% real-world mysteries, ~10% weird facts
ARCHETYPES = [
    ("scenario", "A strange fictional town with 3 survival rules ('In this town, never...') and a twist on rule #3"),
    ("scenario", "A 5-second survival choice between 4 doors/worlds in a 2x2 grid, visiting each catch and rewarding the best pick"),
    ("scenario", "A first-person sci-fi/time-loop scenario ('You wake up and...') with escalating stakes"),
    ("scenario", "A mysterious button, deal, or object dilemma where the catch changes everything at the end"),
    ("scenario", "A creepy late-night job/shift with bizarre instructions and an unexpected payoff"),
    ("scenario", "A '100 people trapped in a...' survival scenario testing who figures out the hidden rule"),
    ("mystery", "An eerie real-world unsolved mystery, strange historical disappearance, or unexplained signal/phenomenon"),
    ("mystery", "A bizarre real-world historical case or strange documented event that still baffles investigators"),
    ("mystery", "A real-world location or artifact with a disturbing documented backstory"),
    ("fact", "A mind-bending, slightly creepy real-world science, space, or nature fact"),
]

SHORTS_HOOKS = """
SHORTS-NATIVE HOOKS (pick ONE that fits—first sentence MUST hook in under 1.5 seconds):
- Mid-action rule: "Whatever you do, don't open your eyes if the streetlights turn green."
- Instant countdown: "You have five seconds to pick one of these four doors before the floor drops."
- Immediate contradiction: "Everyone in this town smiles at 3 AM—and that's how you know you're in danger."
- Mystery cold-open: "In 1977, a radio telescope caught a signal that nobody has explained since."
NEVER start with "Did you know", "In this video", or "Have you ever wondered".
"""


def _fetch_text(url, max_chars=5500):
    try:
        r = requests.get(url, timeout=15)
        if r.ok and r.text.strip():
            return r.text[:max_chars]
    except Exception:  # noqa: BLE001
        pass
    return ""


def call_gemini(prompt, json_mode=False, temperature=0.8):
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing")
    models = []
    for m in (config.GEMINI_MODEL, "gemini-2.5-flash", "gemini-2.5-flash-lite"):
        if m and m not in models:
            models.append(m)
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature},
    }
    if json_mode:
        body["generationConfig"]["responseMimeType"] = "application/json"

    last_err = "unknown error"
    for model in models:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={config.GEMINI_API_KEY}"
        )
        for wait in (5, 15, 30, 0):
            try:
                r = requests.post(url, json=body, timeout=120)
                if r.ok:
                    print(f"[2D] Gemini ok via {model}", flush=True)
                    return r.json()["candidates"][0]["content"]["parts"][0]["text"]
                last_err = f"Gemini ({model}) {r.status_code}: {r.text[:300]}"
                if r.status_code not in (429, 500, 502, 503, 504):
                    break
            except Exception as e:  # noqa: BLE001
                last_err = f"Gemini ({model}) request error: {e}"
            if wait:
                time.sleep(wait)
    raise RuntimeError(last_err)


def build_plan(custom_topic, style):
    if custom_topic:
        kind = "custom"
        topic_line = f"USER TOPIC / CONCEPT: {custom_topic}"
    else:
        kind, desc = random.choice(ARCHETYPES)
        topic_line = f"CATEGORY: {kind.upper()} -> {desc}"
    print(f"[2D] Story mode: {kind}", flush=True)

    prompt = f"""You are directing a viral YouTube Short for "Curiosity Engine".
{topic_line}
Visual style: {style} ({STYLES.get(style, STYLES['claude_explainer'])})

{SHORTS_HOOKS}

Script rules:
- 115 to 145 words total. Short, punchy spoken sentences. No stage directions in the script.
- Vary your pacing and structure to match the story—do not sound like a generic essay.
- NEVER copy prompt instructions word-for-word; write natural spoken dialogue.

Return ONLY valid JSON with this exact schema:
{{
  "topic": "short 3-6 word topic label",
  "format": "what_if",
  "title": "punchy YouTube Shorts title under 60 chars",
  "title_lines": ["LINE 1", "LINE 2"],
  "description": "1-2 engaging sentences for YouTube description",
  "hashtags": ["shorts", "curiosity", "storytime"],
  "beats": [
    {{
      "sentence": "Exact spoken sentence for this beat.",
      "visual": "Detailed 2D visual description of what happens on screen during this sentence (layout, characters, meters, countdowns, props, camera).",
      "fx": ["whoosh"]
    }}
  ]
}}
Rules for beats:
- Join all beats[i].sentence with spaces to form the full 115-145 word script.
- Every beat must have a distinct, concrete visual matched directly to what is being spoken.
- For each beat's "fx", choose ["whoosh"], ["pop"], or ["impact"] to match the beat's energy.
- Keep title_lines to 2 short uppercase lines (max 14 chars each).
"""
    raw = call_gemini(prompt, json_mode=True, temperature=0.9)
    plan = json.loads(raw)
    plan["script"] = " ".join(b["sentence"].strip() for b in plan["beats"])
    return plan


def group_word_timings(words, beats, duration):
    """Map each beat's sentence proportionally to exact start/end seconds from Kokoro."""
    counts = [max(1, len(b["sentence"].split())) for b in beats]
    total = max(1, sum(counts))
    n = len(words)
    starts, cum = [], 0
    for c in counts:
        i = min(n - 1, int(round(cum * n / total))) if n else 0
        starts.append(max(0.0, words[i]["start"] - 0.1) if n else cum / total * duration)
        cum += c
    if starts:
        starts[0] = 0.0
    timed = []
    for idx, b in enumerate(beats):
        st = starts[idx]
        en = starts[idx + 1] if idx + 1 < len(starts) else duration
        timed.append({
            "idx": idx,
            "start": round(st, 3),
            "end": round(max(en, st + 0.35
