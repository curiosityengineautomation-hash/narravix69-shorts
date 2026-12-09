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
            "end": round(max(en, st + 0.35), 3),
            "sentence": b["sentence"],
            "visual": b["visual"],
            "fx": b.get("fx", ["whoosh"]),
        })
    return timed


def _strip_fences(txt):
    m = re.search(r"```(?:javascript|js)?\s*(.*?)```", txt, re.S)
    return (m.group(1) if m else txt).strip()


def generate_scene_code(plan, timed_beats, duration, style, error_feedback=None):
    director_guide = _fetch_text(DIRECTOR_URL, max_chars=5500)
    print(f"[2D] Lemo-Opuscar DIRECTOR.md loaded: {bool(director_guide)}", flush=True)
    beats_json = json.dumps(timed_beats, indent=2)
    err_block = f"\nPREVIOUS ATTEMPT FAILED WITH JS ERROR:\n{error_feedback}\nFix it completely.\n" if error_feedback else ""
    dir_block = f"\nLEMO-OPUSCAR DIRECTING RULES:\n{director_guide}\n" if director_guide else ""

    prompt = f"""Write ONLY the JavaScript function `drawScene(ctx, t, W, H, h)` for a 1080x1920 vertical HTML5 Canvas animation.
Duration: {duration:.2f} seconds. Style: {style} -> {STYLES.get(style, STYLES['claude_explainer'])}.
Title: {plan['title']}
{dir_block}{err_block}
EXACT TIMED BEATS (sync every visual change to these exact `start` and `end` seconds):
{beats_json}

Available helpers on `h`:
- `h.clamp(v, a, b)`, `h.lerp(a, b, p)`, `h.easeOut(p)`, `h.easeInOut(p)`, `h.spring(p)` (bouncy 0->1)
- `h.beatInfo(t)` -> returns `{{ idx, start, end, p }}` where `p` is 0..1 progress inside the current beat
- `h.hero(ctx, x, y, scale, pose, t)` -> the recurring Curiosity Engine main character (use for the protagonist in scenarios/stories; poses: `'idle' | 'walk' | 'point' | 'panic' | 'celebrate' | 'sit' | 'fall'`)
- `h.stick(ctx, x, y, scale, pose, color, accent, t)` -> other characters/NPCs with the same poses
- `h.card(ctx, x, y, w, h, fill, stroke, radius, glow)` -> rounded card with optional glow
- `h.meter(ctx, x, y, w, h, pct, label, fillColor)` -> animated progress/survival bar (pct 0..1)
- `h.timer(ctx, x, y, r, secsLeft, maxSecs, color)` -> circular countdown ring + big number
- `h.grid2x2(ctx, y, w, h, items, activeIdx, zoomProgress)` -> draws 4 labeled/colored world boxes `{{title, color, drawIcon(cx, cy, size)}}` and smoothly zooms `activeIdx` if >= 0
- `h.text(ctx, str, x, y, size, color, align, weight, maxW)` -> crisp text
- `h.particles(ctx, t, count, color, speed)` -> ambient floating particles

STRICT LAYOUT & SYNC RULES (CRITICAL):
1. Start `drawScene` by painting the full background (`ctx.fillRect(0, 0, W, H)`), then call `const b = h.beatInfo(t);` and use `switch (b.idx)` so ONLY ONE beat's scene renders at a time (NEVER overlap elements from different beats).
2. Keep ALL visuals inside `y: 180` to `y: 1360` and `x: 60` to `x: 1020`. Leave `y < 150` (watermark) and `y > 1400` (captions) completely empty.
3. NEVER stack two text labels or a timer on top of a card/character—leave at least 60px vertical spacing between elements.
4. TIMERS: If a beat mentions a countdown (like 5 seconds), drive `h.timer` using `5 * (1 - b.p)` so the countdown finishes at 0 right when that beat ends.
5. NEVER use external images or `fetch()`. Pure Canvas 2D drawing only. Output ONLY `function drawScene(ctx, t, W, H, h) {{ ... }}`.
"""
    raw = call_gemini(prompt, json_mode=False, temperature=0.35)
    return _strip_fences(raw)


def build_html(plan, timed_beats, words, duration, draw_scene_js):
    beats_min = json.dumps([{"idx": b["idx"], "start": b["start"], "end": b["end"]} for b in timed_beats])
    words_min = json.dumps(words)
    title_lines = json.dumps(plan.get("title_lines", [plan["title"][:16].upper()]))

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: #000; overflow: hidden; }}
  canvas {{ display: block; width: 1080px; height: 1920px; }}
</style>
</head>
<body>
<canvas id="c" width="1080" height="1920"></canvas>
<script>
const W = 1080, H = 1920, DURATION = {duration:.3f};
const BEATS = {beats_min};
const WORDS = {words_min};
const TITLE_LINES = {title_lines};
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');

const h = {{
  clamp: (v, a, b) => Math.max(a, Math.min(b, v)),
  lerp: (a, b, p) => a + (b - a) * p,
  easeOut: (p) => 1 - Math.pow(1 - Math.max(0, Math.min(1, p)), 3),
  easeInOut: (p) => {{ p = Math.max(0, Math.min(1, p)); return p < 0.5 ? 4*p*p*p : 1 - Math.pow(-2*p+2, 3)/2; }},
  spring: (p) => {{ p = Math.max(0, Math.min(1, p)); const c4 = (2*Math.PI)/3; return p === 0 ? 0 : p === 1 ? 1 : Math.pow(2, -10*p) * Math.sin((p*10 - 0.75)*c4) + 1; }},
  beatInfo: (t) => {{
    for (let i = 0; i < BEATS.length; i++) {{
      const b = BEATS[i];
      if (t >= b.start && t < b.end) return {{ idx: b.idx, start: b.start, end: b.end, p: (t - b.start) / Math.max(0.01, b.end - b.start) }};
    }}
    const last = BEATS[BEATS.length - 1] || {{ idx: 0, start: 0, end: DURATION }};
    return {{ idx: last.idx, start: last.start, end: last.end, p: 1 }};
  }},
  text: (ctx, str, x, y, size = 44, color = '#fff', align = 'center', weight = 'bold', maxW = 960) => {{
    ctx.save();
    ctx.font = `${{weight}} ${{size}}px system-ui, -apple-system, sans-serif`;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.fillText(String(str), x, y, maxW);
    ctx.restore();
  }},
  card: (ctx, x, y, w, hgt, fill = '#161b22', stroke = '#30363d', r = 24, glow = null) => {{
    ctx.save();
    if (glow) {{ ctx.shadowColor = glow; ctx.shadowBlur = 28; }}
    ctx.beginPath();
    ctx.roundRect(x, y, w, hgt, r);
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) {{ ctx.lineWidth = 4; ctx.strokeStyle = stroke; ctx.stroke(); }}
    ctx.restore();
  }},
  meter: (ctx, x, y, w, hgt, pct, label = '', fill = '#22c55e') => {{
    pct = Math.max(0, Math.min(1, pct));
    ctx.save();
    h.card(ctx, x, y, w, hgt, 'rgba(255,255,255,0.1)', 'rgba(255,255,255,0.25)', hgt/2);
    if (pct > 0.01) {{
      ctx.beginPath();
      ctx.roundRect(x + 4, y + 4, Math.max(hgt - 8, (w - 8) * pct), hgt - 8, (hgt - 8)/2);
      ctx.fillStyle = fill;
      ctx.fill();
    }}
    if (label) h.text(ctx, label, x + w/2, y - 28, 30, '#e5e7eb');
    ctx.restore();
  }},
  timer: (ctx, x, y, r, secsLeft, maxSecs = 5, color = '#f59e0b') => {{
    const frac = Math.max(0, Math.min(1, secsLeft / maxSecs));
    ctx.save();
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI*2);
    ctx.fillStyle = 'rgba(0,0,0,0.65)'; ctx.fill();
    ctx.lineWidth = 14; ctx.strokeStyle = 'rgba(255,255,255,0.15)'; ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, r, -Math.PI/2, -Math.PI/2 + Math.PI*2*frac);
    ctx.strokeStyle = color; ctx.lineCap = 'round'; ctx.stroke();
    h.text(ctx, Math.ceil(Math.max(0, secsLeft)), x, y + 2, r * 0.9, '#fff', 'center', '900');
    ctx.restore();
  }},
  hero: (ctx, x, y, scale = 1, pose = 'idle', t = 0) => {{
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    const bob = pose === 'walk' ? Math.abs(Math.sin(t * 10)) * 12 : Math.sin(t * 3) * 4;
    const armSwing = pose === 'walk' ? Math.sin(t * 10) * 35 : 0;
    if (pose === 'fall') ctx.rotate(0.55);
    ctx.beginPath();
    ctx.moveTo(-12, -105 - bob);
    ctx.quadraticCurveTo(-55 - Math.sin(t * 6) * 14, -65 - bob, -70 - Math.sin(t * 6) * 18, -25 - bob);
    ctx.lineTo(-20, -65 - bob);
    ctx.closePath();
    ctx.fillStyle = '#fbbf24';
    ctx.fill();
    ctx.strokeStyle = '#e2e8f0';
    ctx.lineWidth = 12;
    ctx.lineCap = 'round';
    ctx.beginPath();
    if (pose === 'sit') {{
      ctx.moveTo(-12, -20 - bob); ctx.lineTo(-42, 20); ctx.lineTo(-42, 55);
      ctx.moveTo(12, -20 - bob); ctx.lineTo(42, 20); ctx.lineTo(42, 55);
    }} else {{
      ctx.moveTo(-10, -20 - bob); ctx.lineTo(-32 + armSwing * 0.6, 55);
      ctx.moveTo(10, -20 - bob); ctx.lineTo(32 - armSwing * 0.6, 55);
    }}
    ctx.stroke();
    ctx.beginPath();
    ctx.roundRect(-24, -108 - bob, 48, 92, 16);
    ctx.fillStyle = '#1e293b';
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#fbbf24';
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, -68 - bob, 8, 0, Math.PI * 2);
    ctx.fillStyle = pose === 'panic' ? '#ef4444' : '#38bdf8';
    ctx.fill();
    ctx.strokeStyle = '#e2e8f0';
    ctx.lineWidth = 11;
    ctx.beginPath();
    if (pose === 'panic' || pose === 'celebrate') {{
      const wave = Math.sin(t * 16) * 18;
      ctx.moveTo(-22, -92 - bob); ctx.lineTo(-62, -142 - bob + wave);
      ctx.moveTo(22, -92 - bob); ctx.lineTo(62, -142 - bob - wave);
    }} else if (pose === 'point') {{
      ctx.moveTo(-22, -92 - bob); ctx.lineTo(-48, -44 - bob);
      ctx.moveTo(22, -92 - bob); ctx.lineTo(82, -96 - bob);
    }} else {{
      ctx.moveTo(-22, -92 - bob); ctx.lineTo(-46 - armSwing * 0.5, -36 - bob);
      ctx.moveTo(22, -92 - bob); ctx.lineTo(46 + armSwing * 0.5, -36 - bob);
    }}
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, -148 - bob, 36, 0, Math.PI * 2);
    ctx.fillStyle = '#0f172a';
    ctx.fill();
    ctx.lineWidth = 5;
    ctx.strokeStyle = '#fbbf24';
    ctx.stroke();
    ctx.beginPath();
    ctx.roundRect(-24, -162 - bob, 48, 22, 10);
    ctx.fillStyle = pose === 'panic' ? '#ef4444' : '#38bdf8';
    ctx.fill();
    ctx.restore();
  }},
  stick: (ctx, x, y, scale = 1, pose = 'idle', color = '#ffffff', accent = '#fbbf24', t = 0) => {{
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.strokeStyle = color;
    ctx.lineWidth = 10;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    const bob = pose === 'walk' ? Math.abs(Math.sin(t * 10)) * 12 : Math.sin(t * 3) * 4;
    const armSwing = pose === 'walk' ? Math.sin(t * 10) * 35 : 0;
    ctx.beginPath(); ctx.arc(0, -140 - bob, 32, 0, Math.PI*2);
    ctx.fillStyle = accent; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -108 - bob); ctx.lineTo(0, -20 - bob); ctx.stroke();
    ctx.beginPath();
    if (pose === 'panic' || pose === 'celebrate') {{
      const wave = Math.sin(t * 16) * 18;
      ctx.moveTo(0, -90 - bob); ctx.lineTo(-55, -145 - bob + wave);
      ctx.moveTo(0, -90 - bob); ctx.lineTo(55, -145 - bob - wave);
    }} else if (pose === 'point') {{
      ctx.moveTo(0, -90 - bob); ctx.lineTo(-45, -45 - bob);
      ctx.moveTo(0, -90 - bob); ctx.lineTo(75, -95 - bob);
    }} else {{
      ctx.moveTo(0, -90 - bob); ctx.lineTo(-42 - armSwing*0.5, -35 - bob);
      ctx.moveTo(0, -90 - bob); ctx.lineTo(42 + armSwing*0.5, -35 - bob);
    }}
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, -20 - bob); ctx.lineTo(-32 + armSwing*0.6, 55);
    ctx.moveTo(0, -20 - bob); ctx.lineTo(32 - armSwing*0.6, 55);
    ctx.stroke();
    ctx.restore();
  }},
  grid2x2: (ctx, y, w, hgt, items, activeIdx = -1, zoom = 0) => {{
    const gap = 24, bw = (w - gap) / 2, bh = (hgt - gap) / 2, x0 = (W - w) / 2;
    for (let i = 0; i < 4; i++) {{
      const it = items[i] || {{ title: 'WORLD ' + (i+1), color: '#3b82f6' }};
      const col = i % 2, row = Math.floor(i / 2);
      const bx = x0 + col * (bw + gap), by = y + row * (bh + gap);
      const isAct = i === activeIdx;
      const alpha = activeIdx >= 0 && !isAct ? 1 - zoom * 0.85 : 1;
      ctx.save();
      ctx.globalAlpha = Math.max(0.05, alpha);
      h.card(ctx, bx, by, bw, bh, '#111827', it.color, 26, isAct ? it.color : null);
      if (it.drawIcon) it.drawIcon(bx + bw/2, by + bh*0.44, Math.min(bw, bh)*0.32);
      h.text(ctx, it.title || '', bx + bw/2, by + bh - 46, 34, '#fff', 'center', '800', bw - 30);
      ctx.restore();
    }}
  }},
  particles: (ctx, t, count = 18, color = 'rgba(255,255,255,0.18)', speed = 40) => {{
    ctx.save();
    ctx.fillStyle = color;
    for (let i = 0; i < count; i++) {{
      const px = ((i * 197 + t * speed * (0.4 + (i % 3)*0.3)) % (W + 40)) - 20;
      const py = ((i * 313 + Math.sin(t + i) * 30) % (H + 40)) - 20;
      ctx.beginPath(); ctx.arc(px, py, 3 + (i % 4) * 2, 0, Math.PI*2); ctx.fill();
    }}
    ctx.restore();
  }}
}};

{draw_scene_js}

function drawWatermark() {{
  ctx.save();
  ctx.font = '900 30px system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillStyle = 'rgba(255,255,255,0.75)';
  ctx.fillText('CURIOSITY ', W/2 - 58, 72);
  ctx.fillStyle = '#fbbf24';
  ctx.fillText('ENGINE', W/2 + 64, 72);
  ctx.restore();
}}

function drawCaptions(t) {{
  for (let i = 0; i < WORDS.length; i++) {{
    const w = WORDS[i];
    const nxt = i + 1 < WORDS.length ? WORDS[i + 1].start : w.end + 0.35;
    if (t >= w.start && t < Math.max(nxt, w.start + 0.12)) {{
      const age = t - w.start;
      const pop = 1 + Math.max(0, 0.22 * (1 - age / 0.09));
      const txt = String(w.word).toUpperCase().replace(/[,.;:]/g, '');
      ctx.save();
      ctx.translate(W / 2, 1560);
      ctx.scale(pop, pop);
      ctx.font = '900 96px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineWidth = 18;
      ctx.strokeStyle = '#000000';
      ctx.strokeText(txt, 0, 0, 980);
      ctx.fillStyle = '#ffe600';
      ctx.fillText(txt, 0, 0, 980);
      ctx.restore();
      break;
    }}
  }}
}}

function drawEndCard(t) {{
  const rem = DURATION - t;
  if (rem > 1.8) return;
  const p = h.easeOut(Math.min(1, (1.8 - rem) / 0.35));
  ctx.save();
  ctx.fillStyle = `rgba(0,0,0,${{0.78 * p}})`;
  ctx.fillRect(0, 0, W, H);
  ctx.globalAlpha = p;
  h.text(ctx, 'CURIOSITY ENGINE', W/2, H/2 - 50, 74, '#fbbf24', 'center', '900');
  h.text(ctx, '@Curiosity-Engine-x7i', W/2, H/2 + 40, 42, '#ffffff', 'center', '700');
  ctx.restore();
}}

window.renderFrame = function(t) {{
  ctx.fillStyle = '#0d1117';
  ctx.fillRect(0, 0, W, H);
  drawScene(ctx, t, W, H, h);
  drawWatermark();
  drawCaptions(t);
  drawEndCard(t);
}};
</script>
</body>
</html>"""
