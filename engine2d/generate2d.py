import json
import random
import re
import time
import requests
from pipeline import config

MROMIDEV_STYLE_URL = "https://raw.githubusercontent.com/mromidev/claude-animated-shorts/main/STYLE_BIBLE.md"
MROMIDEV_SKILL_URL = "https://raw.githubusercontent.com/mromidev/claude-animated-shorts/main/SKILL.md"

STYLES = {
    "bxfmJLSHLCg": (
        "Full-screen 2D animated cartoon storytelling: rich painted environments (bedrooms, dark hallways, "
        "rainy streets, glowing phone screens, doorways), expressive 2D characters with bold #1a1a1a ink outlines, "
        "colored shadows, parallax depth layers, and dramatic lighting."
    ),
    "mromidev": (
        "2D ink-outline bean-head cartoon characters inside a colourful painted 3D Three.js world: "
        "saturated sky, painted 3D buildings/trees/props with dark outlines, gliding 3D camera, "
        "depth fog, and colored shadows."
    ),
}

# ~65% fleshed-out POV horror/scenarios (bxfmJLSHLCg), ~35% historical/true-crime/mysteries (mromidev)
ARCHETYPES = [
    ("scenario", "bxfmJLSHLCg", "First-person POV doppelganger/imposter horror (e.g. someone is in your room, then your phone buzzes with a text from them saying they are outside)"),
    ("scenario", "bxfmJLSHLCg", "Apartment blackout POV horror: all lights die at 2 AM, an emergency alert tells you not to open your door, then you hear a slow knock"),
    ("scenario", "bxfmJLSHLCg", "Creepy late-night shift or house-sitting POV with bizarre escalating rules and a chilling cliffhanger twist"),
    ("scenario", "bxfmJLSHLCg", "First-person sci-fi/time-loop scenario ('You wake up and one detail in your room is wrong') with escalating dread"),
    ("scenario", "bxfmJLSHLCg", "A high-stakes survival dilemma or mysterious midnight visitor where every choice has a hidden catch"),
    ("scenario", "bxfmJLSHLCg", "A '100 people trapped' or survival-rule thriller built so it can continue into Part 2"),
    ("mystery", "mromidev", "An eerie real-world unsolved historical mystery, strange disappearance, or unexplained event"),
    ("mystery", "mromidev", "A bizarre real-world true-crime case or documented phenomenon that still baffles investigators"),
    ("mystery", "mromidev", "A real-world town, ship, or landmark with a disturbing documented historical backstory"),
]

SHORTS_HOOKS = """
SHORTS-NATIVE HOOKS (first sentence MUST hook in under 1.5 seconds):
- POV contradiction: "My girlfriend was asleep right next to me—until my phone buzzed with a text from her saying she's locked outside."
- Instant dread: "Every light in my apartment died at 2:17 AM, and then something knocked from inside the hallway."
- Mystery cold-open: "In 1959, nine hikers cut their own tent open from the inside and ran into freezing darkness."
NEVER start with "Did you know", "In this video", or "Have you ever wondered".
"""


def _fetch_text(url, max_chars=4000):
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


def _resolve_style(requested_style, default_style):
    if requested_style in ("mromidev", "bxfmJLSHLCg"):
        return requested_style
    return default_style


def build_plan(custom_topic, style, series_chain=None):
    continuation_block = ""
    if series_chain:
        kind = "continuation"
        next_part = max(p.get("part", 1) for p in series_chain) + 1
        visual_style = _resolve_style(style, series_chain[0].get("visual_style", "bxfmJLSHLCg"))
        recap = "\n\n".join(
            f"PART {p.get('part', 1)} ({p.get('title', '')}):\n{p.get('script', '')}"
            for p in series_chain
        )
        topic_line = f"CONTINUE THIS SERIES AS PART {next_part}:\n{recap}"
        if custom_topic:
            topic_line += f"\n\nUSER DIRECTION FOR PART {next_part}: {custom_topic}"
        continuation_block = f"""
CONTINUATION RULES:
- This is PART {next_part} of the series above. Keep the EXACT same characters, setting, and rules.
- Pick up immediately from where Part {next_part - 1} left off (hook in under 1.5s without wasting time recapping).
- Escalate the stakes, reveal a new layer or twist, and include "(Part {next_part})" in the title."""
    elif custom_topic:
        kind = "custom"
        is_hist = any(k in custom_topic.lower() for k in ("history", "mystery", "crime", "true", "19", "18", "case", "disappear"))
        visual_style = _resolve_style(style, "mromidev" if is_hist else "bxfmJLSHLCg")
        topic_line = f"USER TOPIC / CONCEPT: {custom_topic}"
    else:
        pool = [a for a in ARCHETYPES if a[1] == style] if style in ("mromidev", "bxfmJLSHLCg") else ARCHETYPES
        kind, default_vs, desc = random.choice(pool)
        visual_style = _resolve_style(style, default_vs)
        topic_line = f"CATEGORY: {kind.upper()} -> {desc}"

    print(f"[2D] Story mode: {kind} | Visual style: {visual_style}", flush=True)

    prompt = f"""You are directing a viral, high-retention YouTube Short for "Curiosity Engine".
{topic_line}
Visual style: {visual_style} ({STYLES[visual_style]})
{continuation_block}

{SHORTS_HOOKS}

SCRIPT & SUSPENSE RULES:
- 115 to 145 words total. Short, punchy, cinematic spoken sentences. Zero stage directions.
- Mandatory tension curve:
  1. Beats 0-1 (0-3s): Instant cold-open hook in the middle of the action.
  2. Beats 2-8: Fleshed-out, escalating scene progression (specific details: glowing phone text, hallway shadow, footsteps, breathing, clue).
  3. Beats 9-11: The fake-out ("I thought I was safe—until...").
  4. Beats 12-14: Chilling twist or cliffhanger payoff that leaves room for a next part.
- NEVER copy prompt instructions word-for-word; write an original, gripping story.
- Split the narration into 12 to 15 rapid-fire visual beats ("beats", ~2-3.5 seconds each):
  - "spoken": exact substring of the script in order (joining all "spoken" reconstructs the full script).
  - "headline": 2 to 4 punchy uppercase words for screen display (e.g. "2:17 AM", "DON'T LOOK BACK").
  - "visual": concrete full-screen animated scene with environment + character action.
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
    if not plan.get("hashtags"):
        plan["hashtags"] = ["shorts", "curiosity", "storytime", "mystery"]
    plan["visual_style"] = visual_style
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
    visual_style = plan.get("visual_style") or _resolve_style(style, "bxfmJLSHLCg")
    beats_json = json.dumps(timed_beats, indent=2)

    mromidev_notes = ""
    if visual_style == "mromidev":
        mromidev_notes = _fetch_text(MROMIDEV_STYLE_URL) or _fetch_text(MROMIDEV_SKILL_URL)
        print(f"[2D] mromidev STYLE_BIBLE loaded: {bool(mromidev_notes)}", flush=True)

    feedback_block = (
        f"\nPREVIOUS ATTEMPT FAILED VALIDATION WITH THIS ERROR — FIX IT:\n{err_feedback}\n"
        if err_feedback
        else ""
    )

    if visual_style == "mromidev":
        coder_prompt = f"""Write a complete, self-contained HTML5 + Three.js (r128) file (450-750 lines) for a 1080x1920 vertical YouTube Short in the exact "2D ink-outline characters in a colourful painted 3D world" style.

DURATION: {duration:.2f} seconds
TITLE: {plan.get('title', '')}
TIMED BEATS:
{beats_json}

STYLE BIBLE NOTES:
{mromidev_notes[:2200] if mromidev_notes else "Flat bean-head 2D cartoon characters drawn on CanvasTexture billboards with bold #1a1a1a ink outlines, inside a colourful painted 3D Three.js world (buildings, trees, ground, props), saturated sky gradient, exponential distance fog, colored shadows, and smooth gliding 3D camera."}
{feedback_block}

STRICT TECHNICAL CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>.
2. Viewport 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts (`Anton` + `Poppins`):
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@600;800&display=swap" rel="stylesheet">
3. Load Three.js r128 synchronously via:
   <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
4. Build a rich 3D world (`THREE.Scene`, `THREE.FogExp2`, sky dome/gradient, textured/painted 3D buildings, ground path, lamps, props) + 2D cartoon character cards (`THREE.Sprite` or `PlaneGeometry` using `CanvasTexture` with bold `#1a1a1a` ink outlines, expressive eyes/mouth/poses).
5. DETERMINISTIC `window.__setTime(t)` (NO requestAnimationFrame loop, NO Math.random() inside `__setTime`):
   - Embed `const BEATS = {beats_json};`
   - Inside `window.__setTime = function(t) {{ ... }}`:
     * Glide camera position & lookAt smoothly across the 3D scene per active beat `idx` and progress `p` (0..1).
     * Animate character bobbing/turning/entering, flickering lights, and call `renderer.render(scene, camera)`.
     * Update HUD overlay: top `#progress-fill`, bold `Anton` `#headline` and `#caption` inside safe margins (`top: 160px..1540px`, bottom 360px clear).
6. ZERO external images (`<img>` or external texture URLs)."""
    else:
        coder_prompt = f"""Write a complete, self-contained HTML5 + full-bleed inline SVG cartoon storytelling file (550-850 lines) for a 1080x1920 vertical YouTube Short in the `bxfmJLSHLCg` full-scene 2D animation style.

DURATION: {duration:.2f} seconds
TITLE: {plan.get('title', '')}
TIMED BEATS:
{beats_json}
{feedback_block}

STRICT VISUAL & TECHNICAL CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>.
2. Viewport 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts (`Anton` + `Poppins`):
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@600;800&display=swap" rel="stylesheet">
3. FULL-SCENE 2D CARTOON ART (CRITICAL — ZERO UI BOXES, ZERO INFOGRAPHIC CHARTS, ZERO STICK FIGURES):
   - Every `<section class="beat" data-idx="...">` MUST be a **full-bleed 1080x1920 `<svg viewBox="0 0 1080 1920">`** illustrating the actual story scene in full detail:
     * Background environment (room walls, bed, window with moonlight, hallway door, rainy street, phone screen glow, shadows).
     * Expressive 2D cartoon characters with bold `#1a1a1a` ink outlines (`stroke-width="6"`), layered hair/clothes/hands, eyes that widen/blink, and colored shadows.
     * Foreground depth elements (doorframe, bedsheets, curtains, silhouette edge) that parallax-shift with `p`.
     * At least 15+ layered SVG shapes/paths per beat + `<defs>` gradients/glows.
4. DETERMINISTIC `window.__setTime(t)` (NO CSS @keyframes, NO requestAnimationFrame, NO Math.random() inside `__setTime`):
   - Embed `const BEATS = {beats_json};`
   - Inside `window.__setTime = function(t) {{ ... }}`:
     * Find active beat `idx` and local progress `p` (0..1).
     * Update `#progress-fill` width `(t / {duration:.2f} * 100) + '%'`.
     * Drive `#camera` zoom/pan + subtle horror shake on `"impact"` beats.
     * Cross-fade/slide `.beat` sections cleanly so only active + outgoing beat are visible.
     * Animate `[data-par]` parallax layers, character breathing/turning, glowing phone/lamp opacity, and doors opening smoothly from `p`.
     * Display bold `Anton` headline + `Poppins` spoken caption in safe margins (`y: 160..1540`, keeping bottom 360px clear for YouTube Shorts UI).
5. ZERO external images (`<img>` with http URLs)."""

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
            f'<svg class="art" viewBox="0 0 1080 1920">'
            f'<defs><radialGradient id="g{idx}" cx="50%" cy="42%" r="55%">'
            f'<stop offset="0%" stop-color="#38bdf8" stop-opacity="0.32"/>'
            f'<stop offset="100%" stop-color="#0b0f17" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="1080" height="1920" fill="#0b0f17"/>'
            f'<rect width="1080" height="1920" fill="url(#g{idx})"/>'
            f'<rect x="340" y="380" width="400" height="680" rx="18" fill="#111827" stroke="#1e293b" stroke-width="10"/>'
            f'<circle class="ring" cx="540" cy="720" r="140" fill="none" stroke="#38bdf8" stroke-width="10" '
            f'stroke-dasharray="880" stroke-dashoffset="880" transform="rotate(-90 540 720)"/>'
            f'</svg>'
            f'<div class="overlay">'
            f'<h1>{headline}</h1>'
            f'<p>{spoken}</p>'
            f'</div>'
            f'</section>'
        )

    template = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@600;800&display=swap" rel="stylesheet">
<style>
  html, body { margin: 0; padding: 0; width: 1080px; height: 1920px; overflow: hidden; background: #0b0f17; color: #f8fafc; font-family: 'Poppins', system-ui, sans-serif; }
  #progress { position: absolute; top: 0; left: 0; width: 1080px; height: 10px; background: rgba(255,255,255,0.08); z-index: 20; }
  #progress-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #38bdf8, #f59e0b); }
  #camera { position: absolute; inset: 0; transform-origin: 540px 960px; }
  .beat { position: absolute; inset: 0; opacity: 0; }
  .art { position: absolute; inset: 0; width: 1080px; height: 1920px; }
  .overlay { position: absolute; left: 90px; right: 90px; bottom: 380px; text-align: center; }
  h1 { font-family: 'Anton', Impact, sans-serif; font-size: 92px; line-height: 1.02; margin: 0 0 20px; letter-spacing: 2px; text-transform: uppercase; text-shadow: 0 8px 30px rgba(0,0,0,0.85); }
  p { font-size: 38px; line-height: 1.35; font-weight: 700; color: #e2e8f0; margin: 0; text-shadow: 0 4px 18px rgba(0,0,0,0.9); }
</style>
</head>
<body>
<div id="progress"><div id="progress-fill"></div></div>
<div id="camera">__SECTIONS__</div>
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
  cam.style.transform = "scale(" + (1 + 0.05 * p).toFixed(4) + ")";
  els.forEach((el, i) => {
    if (i === idx) {
      el.style.opacity = Math.min(1, p / 0.15).toFixed(3);
      const ring = el.querySelector(".ring");
      if (ring) ring.style.strokeDashoffset = (880 * (1 - p)).toFixed(1);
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
