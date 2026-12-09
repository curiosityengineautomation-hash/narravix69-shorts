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

    coder_prompt = f"""Write a complete, self-contained HTML5 + inline SVG + CSS animation file (500-800 lines) for a 1080x1920 vertical YouTube Short.

STYLE: {style} — {style_desc}
DURATION: {duration:.2f} seconds
TIMED BEATS:
{beats_json}

VISUAL STORYBOARD:
{storyboard or "Use rich, bespoke multi-layer SVG illustrations per beat with glowing gradients, atmospheric backgrounds, and kinetic typography."}

DIRECTOR NOTES:
{director_notes[:1600] if director_notes else "Use strong visual hierarchy, focal contrast, spring easing, and clear breathing room."}
{feedback_block}

STRICT TECHNICAL & QUALITY CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>. No markdown fences or commentary.
2. Viewport is 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts:
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@500;700;800&display=swap" rel="stylesheet">
   Use 'Anton', Impact, sans-serif for headlines (78-110px uppercase, tight tracking, text-shadow) and 'Poppins', system-ui, sans-serif for badges/captions.
3. SVG DETAIL FLOOR (CRITICAL):
   - Every `<section class="beat" data-idx="...">` MUST contain a bespoke `<svg viewBox="0 0 900 900">` (at least 760x760px centered) with AT LEAST 12 layered SVG elements (`<defs>` gradients/glow filters, background grid/halo, midground props/architecture/silhouettes, foreground hero object, and `data-anim="..."` parts that move/draw/pulse with `p`).
   - BANNED: plain rounded-rectangle cards (`<rect>` boxes with text inside) and basic stick figures. Draw real silhouettes, doors with light spills, radar sweeps, clocks, eyes, maps, gauges, lightning, etc.
4. DETERMINISTIC `window.__setTime(t)` ENGINE (follow this exact pattern—no CSS @keyframes, no requestAnimationFrame, no Math.random()):
   - Embed `const BEATS = {beats_json};`
   - Inside `window.__setTime = function(t) {{ ... }}`:
     * Find active beat `idx` (`t >= b.start && t <= b.end`, fallback to nearest) and normalized progress `p = Math.max(0, Math.min(1, (t - b.start) / Math.max(0.1, b.end - b.start)))`.
     * Update `#progress-fill` width to `(t / {duration:.2f} * 100) + '%'`.
     * Drive `#camera` transform: continuous zoom `1 + 0.06 * p`, micro-pan `Math.sin(t * 1.4) * 10`, and impact shake for `p < 0.15` when `b.fx` contains `"impact"`.
     * Smoothly cross-transition `.beat` elements (active beat scales from `0.94 -> 1.0` & slides up `40px -> 0` with spring ease; previous beat fades/slides out; all others `opacity: 0; pointer-events: none`).
     * Animate each beat's `[data-anim]` SVG elements purely from `p` (e.g., `strokeDashoffset`, `transform: rotate(...)`, `scale(...)`, pulsing glow opacity, rising bar heights).
5. ZERO external images (`<img>` with http URLs).
6. SAFE MARGINS: Keep all text and focal SVG graphics inside `x: 90..990, y: 180..1580` (bottom 340px reserved for YouTube Shorts UI)."""

    raw = call_gemini(coder_prompt, json_mode=False, temperature=0.35)
    html = _clean_html(raw)
    if "window.__setTime" not in html:
        raise RuntimeError("Generated HTML missing window.__setTime")
    return html


def build_html(plan, timed_beats, words, duration, scene_code):
    return scene_code


def build_fallback_html(plan, timed_beats, duration, style):
    beats_json = json.dumps(timed_beats)
    dur_str = f"{duration:.2f}"
    sections = []
    for b in timed_beats:
        idx = b["idx"]
        headline = (b.get("headline") or "").replace("&", "&").replace("<", "<").replace(">", ">")
        spoken = (b.get("spoken") or "").replace("&", "&").replace("<", "<").replace(">", ">")
        sections.append(
            f'<section class="beat" data-idx="{idx}">'
            f'<svg class="art" viewBox="0 0 900 900">'
            f'<defs><radialGradient id="g{idx}" cx="50%" cy="50%" r="50%">'
            f'<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>'
            f'<stop offset="100%" stop-color="#0b0f17" stop-opacity="0"/></radialGradient></defs>'
            f'<circle cx="450" cy="450" r="360" fill="url(#g{idx})"/>'
            f'<circle cx="450" cy="450" r="240" fill="none" stroke="#1e293b" stroke-width="14"/>'
            f'<circle class="ring" cx="450" cy="450" r="240" fill="none" stroke="#38bdf8" stroke-width="14" '
            f'stroke-dasharray="1508" stroke-dashoffset="1508" stroke-linecap="round" transform="rotate(-90 450 450)"/>'
            f'<polygon class="diamond" points="450,270 590,450 450,630 310,450" fill="none" stroke="#f59e0b" stroke-width="8"/>'
            f'</svg>'
            f'<div class="badge">BEAT {idx + 1} / {len(timed_beats)}</div>'
            f'<h1>{headline}</h1>'
            f'<p>{spoken}</p>'
            f'</section>'
        )

    template = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@500;700;800&display=swap" rel="stylesheet">
<style>
  html, body { margin: 0; padding: 0; width: 1080px; height: 1920px; overflow: hidden; background: #0b0f17; color: #f8fafc; font-family: 'Poppins', system-ui, sans-serif; }
  #progress { position: absolute; top: 0; left: 0; width: 1080px; height: 10px; background: rgba(255,255,255,0.08); z-index: 20; }
  #progress-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #38bdf8, #f59e0b); }
  #camera { position: absolute; inset: 0; transform-origin: 540px 960px; }
  .beat { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 180px 90px 340px; box-sizing: border-box; text-align: center; opacity: 0; }
  .art { width: 720px; height: 720px; margin-bottom: 24px; }
  .badge { font-size: 26px; font-weight: 800; letter-spacing: 3px; color: #38bdf8; margin-bottom: 18px; }
  h1 { font-family: 'Anton', Impact, sans-serif; font-size: 92px; line-height: 1.02; margin: 0 0 24px; letter-spacing: 2px; text-transform: uppercase; text-shadow: 0 8px 30px rgba(0,0,0,0.7); }
  p { font-size: 36px; line-height: 1.35; font-weight: 600; color: #cbd5e1; margin: 0; max-width: 860px; }
  #vignette { position: absolute; inset: 0; pointer-events: none; background: radial-gradient(circle, transparent 52%, rgba(0,0,0,0.65) 100%); z-index: 15; }
</style>
</head>
<body>
<div id="progress"><div id="progress-fill"></div></div>
<div id="camera">__SECTIONS__</div>
<div id="vignette"></div>
<script>
const BEATS = __BEATS__;
const DUR = __DUR__;
const els = Array.from(document.querySelectorAll(".beat"));
const cam = document.getElementById("camera");
const fill = document.getElementById("progress-fill");
window.__setTime = function(t) {
  fill.style.width = Math.min(100, Math.max(0, (t / DUR) * 100)) + "%";
  let idx = 0;
  for (let i = 0; i < BEATS.length; i++) {
    if (t >= BEATS[i].start) idx = i;
  }
  const b = BEATS[idx] || { start: 0, end: DUR };
  const p = Math.min(1, Math.max(0, (t - b.start) / Math.max(0.1, b.end - b.start)));
  const zoom = 1 + 0.06 * p;
  const panX = Math.sin(t * 1.4) * 10;
  cam.style.transform = "translateX(" + panX.toFixed(1) + "px) scale(" + zoom.toFixed(4) + ")";
  els.forEach((el, i) => {
    if (i === idx) {
      const enter = Math.min(1, p / 0.18);
      el.style.opacity = enter.toFixed(3);
      el.style.transform = "translateY(" + ((1 - enter) * 36).toFixed(1) + "px) scale(" + (0.95 + 0.05 * enter).toFixed(4) + ")";
      const ring = el.querySelector(".ring");
      if (ring) ring.style.strokeDashoffset = (1508 * (1 - p)).toFixed(1);
      const dia = el.querySelector(".diamond");
      if (dia) dia.setAttribute("transform", "rotate(" + (p * 90).toFixed(1) + " 450 450)");
    } else {
      el.style.opacity = "0";
    }
  });
};
</script>
</body>
</html>"""
    return (
        template.replace("__SECTIONS__", "".join(sections))
        .replace("__BEATS__", beats_json)
        .replace("__DUR__", dur_str)
    )
