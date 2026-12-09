import json
import random
import re
import time
import requests
from pipeline import config

DIRECTOR_URL = "https://raw.githubusercontent.com/lemomo-ai/lemo-opuscar/main/DIRECTOR.md"

STYLES = {
    "claude_explainer": (
        "Dark obsidian background (#0b0f17), luminous neon cyan/amber/rose SVG vector art, "
        "glowing radial gradients, bold Anton kinetic headlines, Poppins UI badges, and spring transitions."
    ),
    "whiteboard_sketch": (
        "Warm cream paper (#faf7f0) with subtle grid, hand-drawn SVG ink paths (#1e1e1e), "
        "highlighter yellow/coral/cyan accents, sketchy arrows, and bold marker labels."
    ),
    "blueprint_cutaway": (
        "Deep blueprint navy (#0a192f) with coordinate grid, glowing cyan/white technical SVG line-art, "
        "callout leader lines, cross-section cutaways, and monospace spec readouts."
    ),
    "retro_pixel": (
        "Deep midnight arcade (#0d081d), crisp 16-bit blocky SVG shapes, health/mana bars, "
        "pixel hearts/coins, RPG dialogue boxes, and vibrant neon highlights."
    ),
    "neon_arcade": (
        "Pure black & synthwave purple (#090414), glowing neon cyan/magenta/gold SVG strokes, "
        "perspective grid floor, HUD counters, and energetic kinetic bursts."
    ),
    "vox_papercut": (
        "Textured warm editorial paper tones (#f4efe6 & #1a1a1a), bold layered SVG paper-cut silhouettes "
        "with drop shadows, red string/arrow connectors, and punchy sans titles."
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


def _fetch_text(url, max_chars=4500):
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
    for m in (config.GEMINI_MODEL, "gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite"):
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

    prompt = f"""You are directing a viral, high-retention YouTube Short for "Curiosity Engine".
{topic_line}
Visual style: {style} ({STYLES.get(style, STYLES['claude_explainer'])})

{SHORTS_HOOKS}

SCRIPT & SUSPENSE RULES:
- 115 to 145 words total. Short, punchy spoken sentences. Zero stage directions.
- Mandatory tension curve:
  1. Beats 0-1 (0-3s): Instant cold-open hook with immediate stakes.
  2. Beats 2-8: Escalating danger, rules, or choices—raise the stakes every 2 seconds.
  3. Beats 9-11: The fake-out or hidden catch ("You think you survived—until...").
  4. Beats 12-14: Jaw-drop twist payoff whose final line loops cleanly back into Beat 0.
- NEVER copy prompt instructions word-for-word; write an original, gripping story.
- Split the narration into 12 to 15 rapid-fire visual beats ("beats", ~2-3.5 seconds each) so the screen NEVER sits still:
  - "spoken": exact substring of the script in order (joining all "spoken" must reconstruct the full script cleanly).
  - "headline": 2 to 4 punchy uppercase words for screen display (e.g. "RULE #1: DON'T BLINK", "DOOR 3: THE TRAP").
  - "visual": concrete custom SVG scene (e.g. "4 glowing numbered portals with pulsing red countdown", "emerald streetlamp casting long shadow over silhouetted watcher").
  - "fx": list with 1 sound cue from ["whoosh", "impact", "pop"].

Return strict JSON:
{{
  "topic": "short 3-5 word topic",
  "title": "catchy YouTube Shorts title under 65 chars",
  "description": "1-2 sentence YouTube description + 3 hashtags",
  "script": "full spoken script",
  "beats": [
    {{"spoken": "...", "headline": "...", "visual": "...", "fx": ["whoosh"]}}
  ]
}}"""

    raw = call_gemini(prompt, json_mode=True, temperature=0.85)
    plan = json.loads(raw)
    if not plan.get("beats"):
        raise RuntimeError("Gemini returned empty beats")
    if not plan.get("script"):
        plan["script"] = " ".join(b["spoken"] for b in plan["beats"])
    return plan


def group_word_timings(word_timings, beats, duration):
    n_beats = len(beats)
    if n_beats == 0:
        return []

    total_words = len(word_timings) if word_timings else 0
    beat_word_counts = [max(1, len(b.get("spoken", "").split())) for b in beats]
    sum_counts = sum(beat_word_counts)

    timed = []
    if total_words >= n_beats:
        cursor = 0
        for i, b in enumerate(beats):
            if i == n_beats - 1:
                end_idx = total_words - 1
            else:
                share = round(total_words * (beat_word_counts[i] / sum_counts))
                end_idx = min(total_words - (n_beats - i), cursor + max(1, share) - 1)
            st = float(word_timings[cursor].get("start", 0.0))
            en = float(word_timings[end_idx].get("end", st + 0.8))
            timed.append({
                "idx": i,
                "start": round(st, 3),
                "end": round(max(en, st + 0.35), 3),
                "headline": b.get("headline", ""),
                "spoken": b.get("spoken", ""),
                "visual": b.get("visual", ""),
                "fx": b.get("fx", ["whoosh"]),
            })
            cursor = end_idx + 1
    else:
        t_cur = 0.0
        for i, b in enumerate(beats):
            seg = duration * (beat_word_counts[i] / sum_counts)
            st = t_cur
            en = duration if i == n_beats - 1 else t_cur + seg
            timed.append({
                "idx": i,
                "start": round(st, 3),
                "end": round(max(en, st + 0.35), 3),
                "headline": b.get("headline", ""),
                "spoken": b.get("spoken", ""),
                "visual": b.get("visual", ""),
                "fx": b.get("fx", ["whoosh"]),
            })
            t_cur = en
    return timed


def _clean_html(raw):
    m = re.search(r"```(?:html)?\s*(<!DOCTYPE[\s\S]*?</html>)\s*```", raw, re.I)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"(<!DOCTYPE[\s\S]*?</html>)", raw, re.I)
    if m2:
        return m2.group(1).strip()
    return raw.strip()


def generate_scene_code(plan, timed_beats, duration, style, err_feedback=None):
    director_notes = _fetch_text(DIRECTOR_URL)
    print(f"[2D] Lemo-Opuscar DIRECTOR.md loaded: {bool(director_notes)}", flush=True)

    style_desc = STYLES.get(style, STYLES["claude_explainer"])
    beats_json = json.dumps(timed_beats, indent=2)

    storyboard = ""
    if not err_feedback:
        sb_prompt = f"""You are a motion graphics director designing a viral 1080x1920 HTML5/SVG Short.
Topic: {plan.get('title', '')}
Style: {style} ({style_desc})
Beats ({len(timed_beats)} rapid cuts):
{beats_json}

For each beat (0 to {len(timed_beats)-1}), specify:
1. Background atmosphere & accent color shift (radial gradients, grids, stars, scanlines—no flat black voids).
2. Bespoke multi-layered inline SVG illustration (exact shapes, portals, figures, dials, maps, rays—NO plain rounded-rectangle cards or stick figures).
3. Continuous motion inside the beat (SVG stroke-dashoffset line drawing, pulsing rings, swinging doors, rising gauges, countdowns).
4. Camera & transition (slide-up, iris-zoom, wipe-left, impact shake).

Keep it dense and concrete (under 500 words)."""
        try:
            storyboard = call_gemini(sb_prompt, json_mode=False, temperature=0.7)
        except Exception as e:  # noqa: BLE001
            print(f"[2D] Storyboard pass skipped: {e}", flush=True)

    feedback_block = (
        f"\nPREVIOUS ATTEMPT FAILED VALIDATION WITH THIS ERROR — FIX IT:\n{err_feedback}\n"
        if err_feedback
        else ""
    )

    coder_prompt = f"""Write a complete, self-contained HTML5 + inline SVG + CSS animation file (450-750 lines) for a 1080x1920 vertical YouTube Short.

STYLE: {style} — {style_desc}
DURATION: {duration:.2f} seconds
TIMED BEATS:
{beats_json}

VISUAL STORYBOARD:
{storyboard or "Use rich, bespoke multi-layer SVG illustrations per beat with glowing gradients, atmospheric backgrounds, and kinetic typography."}

DIRECTOR NOTES (motion & composition principles):
{director_notes[:1800] if director_notes else "Use strong visual hierarchy, focal contrast, spring easing, and clear breathing room."}
{feedback_block}

STRICT TECHNICAL CONTRACT (MUST FOLLOW):
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>. No markdown fences or commentary.
2. Viewport is 1080x1920. Body/stage must be width:1080px; height:1920px; overflow:hidden; margin:0; position:relative.
3. Include Google Fonts in <head>:
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@500;700;800&display=swap" rel="stylesheet">
   Use 'Anton', Impact, sans-serif for bold headlines and 'Poppins', system-ui, sans-serif for labels/subtitles.
4. DETERMINISTIC RENDERING: Do NOT rely on wall-clock CSS @keyframes or requestAnimationFrame!
   Instead, implement `window.__setTime = function(t) {{ ... }}` which updates ALL visual state purely from `t` (seconds, 0 to {duration:.2f}):
   - Compute active beat index `idx` and local beat progress `p` (0..1) from the TIMED BEATS table.
   - Drive camera zoom/pan (`#camera` transform scale 1.0->1.08 + micro-pan + impact shake at beat cuts), smooth beat transitions (slide/scale/opacity cross-transition—only active + outgoing beat visible), and SVG element animations (transform, opacity, stroke-dashoffset, gauges, countdowns).
   - NEVER use `Math.random()` inside `window.__setTime(t)`.
5. ZERO external images (`<img>` with http URLs) — draw ALL illustrations with inline `<svg>` (`<defs>`, `<linearGradient>`, `<radialGradient>`, `<filter>` glow, `<path>`, `<circle>`, `<rect>`, `<polygon>`).
6. SAFE MARGINS: Keep all important text and focal graphics inside x: 90..990, y: 180..1600 (bottom 320px is reserved for YouTube Shorts UI).
7. Include:
   - Top thin progress bar (`#progress-fill`) showing `t / {duration:.2f}`.
   - Subtle radial vignette overlay.
   - Distinct, rich custom `<svg>` scene inside each `<section class="beat" data-idx="...">` with bold `Anton` kinetic headline and `Poppins` badge/caption."""

    raw = call_gemini(coder_prompt, json_mode=False, temperature=0.35)
    html = _clean_html(raw)
    if "window.__setTime" not in html:
        raise RuntimeError("Generated HTML missing window.__setTime")
    return html


def build_html(plan, timed_beats, words, duration, scene_code):
    return scene_code
