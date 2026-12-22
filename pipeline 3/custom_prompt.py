"""Step 1: Build a ready-to-copy Top-AI prompt matched to the chosen 2D/3D style and unused topic history."""
import json
import os
import random
import re
import sys
import requests

from . import config

HISTORY_PATH = config.ROOT / "story_history.json"


def _load_history():
    if HISTORY_PATH.exists():
        try:
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:  # noqa: BLE001
            pass
    return []


def _extract_yt_id(text):
    m = re.search(r"(?:shorts/|youtu\.be/|v=)([A-Za-z0-9_-]{11})", text or "")
    return m.group(1) if m else ""


def _find_series_chain(history, ref):
    q = (ref or "").strip()
    if not q:
        return None
    yt_id = _extract_yt_id(q)
    q_low = q.lower()
    match = None
    for item in reversed(history):
        if item.get("id", "").lower() == q_low:
            match = item
            break
        if yt_id and (_extract_yt_id(item.get("youtube_url", "")) == yt_id or item.get("video_id") == yt_id):
            match = item
            break
    if not match:
        raise RuntimeError(f"Could not find '{ref}' in story_history.json")
    sid = match.get("series_id") or match["id"]
    chain = [it for it in history if (it.get("series_id") or it.get("id")) == sid]
    chain.sort(key=lambda x: x.get("part", 1))
    return chain


STYLE_GUIDES = {
    "ricks_clips_3d": {
        "mode": "3d",
        "label": "Rick's Clips 3D (thuann-vn cinematic 3D)",
        "topic_hint": "fast-paced wild scenario, bizarre 'what if' survival twist, or mind-blowing character journey",
        "rules": (
            "Use Three.js r128 (https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js). "
            "Build expressive 3D cartoon characters with articulated pivot-jointed arms, legs, torso, and head, plus high-res CanvasTexture faces that switch expressions per beat (happy, shocked, panicked, smug, crying, blinking). "
            "Build ONE rich connected 3D world (detailed buildings with windows/roofs, trees, streetlamps, vehicles, props matching EVERY beat, ground shadows, sky gradient, HemisphereLight + DirectionalLight + fog + ACESFilmicToneMapping). "
            "Use dynamic camera choreography every beat: wide establishing shots, smooth tracking, tight dramatic reaction zooms, and subtle camera shake on 'impact' beats, plus 3D particle bursts (dust, sparks, water splashes). "
            "Frame characters in the middle band of the screen so #title (top) and #caption (bottom) never cover their faces."
        ),
    },
    "in_this_town_3d": {
        "mode": "3d",
        "label": "In This Town 3D (miniature toy town + twist)",
        "topic_hint": "'In this town, every...' quirky rule where an underdog's flaw saves everyone",
        "rules": (
            "Use Three.js r128. Build a vibrant, detailed miniature toy town where roads, striped crosswalks, houses with glowing windows, trees, cars, and landmarks pop up with smooth elastic scale/grow() animations. "
            "Characters must have articulated limbs (walking/running/pointing cycles), expressive CanvasTexture faces that react per beat (laughing, mocking, terrified, heroic), and floating 3D/sprite badges (numbers, !, ?, sweat drops) above heads. "
            "Add dynamic camera cuts every beat (establishing town sweep -> close-up on underdog -> crowd laughing -> crisis zoom + camera shake -> heroic climax) and particle effects (splashes, dust, confetti/sparks). "
            "Keep faces and key action in the center vertical band so #title and #caption never cover them."
        ),
    },
    "indian_roblox_3d": {
        "mode": "3d",
        "label": "Indian Comedy Roblox 3D",
        "topic_hint": "relatable Indian/Desi household or street problem that escalates into absurd chaos",
        "rules": (
            "Use Classic engine3d with stereotypical funny Indian characters (South Asian skin tones '#c98a5a', '#a8704a', '#8a5a3a'; "
            "Appa/Uncle with moustache, glasses, vest/kurta; Mom in bright saree/kurta; Desi kitchen, pressure cooker, chai mugs, or street shop props) "
            "and exaggerated comedic reactions."
        ),
    },
    "roblox_3d": {
        "mode": "3d",
        "label": "Classic Roblox 3D",
        "topic_hint": "curiosity mystery, strange experiment, or survival 'what if' story",
        "rules": (
            "Use Three.js r128 with iconic blocky Roblox-style characters (jointed shoulders/hips for real walking/running/flailing, torso, head with crisp CanvasTexture facial expressions that change per beat) "
            "moving through a detailed, continuous 3D environment with custom props for every beat, atmospheric lighting, and particle effects. "
            "Cut between wide environment shots, over-the-shoulder tracking, and tight reaction close-ups with camera shake on impacts."
        ),
    },
    "flat_2d": {
        "mode": "2d",
        "label": "Pure Flat 2D Cartoon (classic 2D)",
        "topic_hint": "relatable storytime, psychology fact, or 'what if' illustrated cartoon",
        "rules": (
            "Use pure 2D HTML5 Canvas (1080x1920) with crisp thick outlines (#111) and vibrant flat/cel-shaded colors—NO 3D boxes. "
            "Draw expressive multi-pose cartoon characters with blinking/widening eyes, moving eyebrows, reacting mouths, squash-and-stretch body bounce, and hand gestures. "
            "Every single beat must have distinct props, comic reaction icons (!, ?, sweat drops, speed lines, shockwaves), multi-layer parallax backgrounds, and smooth camera pan/zoom/shake transforms. "
            "Frame characters in the middle ~40%-70% vertical band so #title and #caption never overlap faces."
        ),
    },
    "mromidev_2d": {
        "mode": "2d",
        "label": "2D-in-3D Cartoon (mromidev style)",
        "topic_hint": "surreal mystery, funny storytime, or sci-fi 'what if' scenario",
        "rules": (
            "Use Three.js r128 to build a stylized, atmospheric 3D stage/world (textured floor, dramatic props, volumetric-style fog/lighting), and place bold-outlined 2D CanvasTexture cartoon characters "
            "(billboard sprites/planes with multiple expressive poses, blinking eyes, squash-and-stretch, and floating comic icons) inside the 3D world. "
            "Orbit, pan, and push the 3D camera dynamically around the 2D characters on every beat with particle effects and impact shake."
        ),
    },
    "stickman_2d": {
        "mode": "2d",
        "label": "Stickman Director (kaomei style)",
        "topic_hint": "psychology breakdown, productivity/focus metaphor, or punchy storytime",
        "rules": (
            "Use HTML5 Canvas (1080x1920) with expressive thick-ink stickman figures on textured off-white paper (or dramatic white-on-black) "
            "with 1-2 bold accent colors (#ef4444, #3b82f6, #f59e0b). "
            "Give stickmen expressive eyes/brows, dynamic squash-and-stretch posture, and clever visual metaphors for every beat (e.g., giant ticking clocks, closing cages, draining batteries, lightning bolts, speed lines) "
            "with snappy camera zooms, pans, and impact shakes."
        ),
    },
    "brain_game_2d": {
        "mode": "2d",
        "label": "Spot-the-Odd-One-Out Brain Game 2D (high-retention comment bait)",
        "topic_hint": "15-25 second visual observation puzzle with numbered items (e.g., grid of traffic lights where one never turns green, bouncing cats where one never jumps, or shuffling cups with a ball) that ends asking viewers to comment the number",
        "rules": (
            "Use pure 2D HTML5 Canvas (1080x1920) on a clean, high-contrast background. "
            "Draw a neat grid (3x3 or 3x4) of numbered items (#1, #2, #3...) OR 3-5 labeled shuffling cups (A, B, C, D) with bold readable numbers/letters right beside each one. "
            "Animate ALL items deterministically from t so the puzzle is genuinely solvable and fair: every item follows the pattern EXCEPT ONE secret target (e.g., all traffic lights cycle Red->Yellow->Green at staggered offsets except #7 which only cycles Red->Yellow; or all cats jump except #9 which only wiggles; or track the ball under smoothly swapping cups). "
            "Include a bright animated countdown bar at the top (15s -> 0s) during the challenge, and DO NOT spoil the answer at the end—instead flash 'COMMENT WHICH ONE!' (and replace #end text with 'COMMENT YOUR ANSWER!') so viewers rewatch and comment."
        ),
    },
    "chaotic_stickman_2d": {
        "mode": "2d",
        "label": "Chaotic POV Stickman Twist (viral second-person comedy)",
        "topic_hint": "hilarious second-person ('You...') escalating awkward situation where a terrible excuse spirals into an absurd plot twist (kept PG-13/YouTube-safe)",
        "rules": (
            "Use HTML5 Canvas (1080x1920) on clean off-white paper (#f8f6f1) with thick black-ink stickmen (#111) and punchy red/yellow comic accents (#ef4444, #facc15). "
            "Write the narration in fast-paced, deadpan second-person ('You just...', 'She asks...', 'You claim...', 'Turns out...') where a bad excuse snowballs into a wild plot-twist punchline (keep it PG-13/YouTube-safe). "
            "Every single spoken line MUST have a literal, exaggerated stickman visual gag matching it: sweating bullets, face turning ghost-white, dramatic zoom-in on wide eyes, slammed props, flying papers, whispered corner speech, and sudden impact shakes."
        ),
    },
    "line_art_2d": {
        "mode": "2d",
        "label": "Ink Line-Art Animation (JDhruv14 style)",
        "topic_hint": "atmospheric short story, historical moment, or calm-to-dramatic journey",
        "rules": (
            "Use crisp HTML5 Canvas or SVG ink-on-paper line art with expressive characters that walk, turn, and react smoothly, "
            "multi-layer parallax scenery, subtle paper grain/lighting shifts (dawn -> day -> storm -> night) matching the story mood, "
            "and cinematic camera pans/zooms on every beat."
        ),
    },
    "motion_2d": {
        "mode": "2d",
        "label": "Sleek Motion Graphics (artemnovitckii / lemo-opuscar style)",
        "topic_hint": "mind-blowing science fact, map/route mystery, or rapid visual breakdown",
        "rules": (
            "Use HTML5 Canvas motion graphics on a sleek dark/editorial backdrop (#0b0f19) with glowing neon/gold accents, "
            "smooth zooming diagrams, animated maps/charts/comparisons, crisp vector icons, particle trails, and kinetic callouts synced to every beat."
        ),
    },
}

FALLBACK_TOPICS = {
    "ricks_clips_3d": [
        "What happens if gravity turns off for 10 seconds every hour",
        "Surviving 24 hours in a city where every shadow is solid",
        "What if your dreams played on a screen above your head",
    ],
    "in_this_town_3d": [
        "In this town, you only get 100 spoken words per day",
        "In this town, everyone's luck score floats above their head",
        "In this town, every time you sneeze you teleport 10 feet",
    ],
    "indian_roblox_3d": [
        "Appa keeps asking to warm his chai a little hotter until it melts the kitchen",
        "Mom yells turn off the pressure cooker after 3 whistles and you lose count at 2",
        "Trying to break a 500-rupee note for a 10-rupee bag of chips until you buy the whole store",
        "Parents saying 'we are leaving' at a family friend's house and talking in the driveway until sunrise",
    ],
    "roblox_3d": [
        "What if the ocean suddenly turned completely clear",
        "Why you would never survive a day on Venus",
        "What if gravity suddenly turned off for 10 seconds",
        "You wake up on an abandoned cruise ship drifting in complete silence",
        "What happens if you fall straight through a hole to the other side of Earth",
        "Every elevator button takes you to a year in the past instead of a floor",
        "What if the Sun disappeared for just 24 hours",
        "You get locked inside a giant underground bunker after a countdown hits zero",
        "What if oxygen doubled across the entire planet overnight",
        "A mysterious glass door appears in the middle of the ocean floor",
        "What happens to Earth if the Moon drifted twice as close",
        "You step into a subway train that never stops at a real station",
        "What if every traffic light on Earth stopped working at once",
        "Trapped inside a glass room where the floor drops every 30 seconds",
    ],
    "flat_2d": [
        "Why your brain deletes 90% of your memories while you sleep",
        "The weird psychological trick stores use to make you spend more",
    ],
    "mromidev_2d": [
        "What if humans only needed 10 minutes of sleep a night",
        "The strangest unsolved signal ever caught from deep space",
    ],
    "stickman_2d": [
        "Why scrolling for 5 minutes steals 2 hours of your focus",
        "The 2-minute rule that tricks your brain out of procrastination",
    ],
    "brain_game_2d": [
        "11 traffic lights turn green, 1 never does—spot which number in 15 seconds",
        "12 cats are moving, only 1 never jumps—comment which number before time runs out",
        "Track the golden ball under 4 shuffling cups without blinking",
    ],
    "chaotic_stickman_2d": [
        "You accidentally send a screenshot of someone's chat right back to them",
        "You tell your teacher your dog ate your homework and she asks for a photo",
        "You blame a weird search on your little brother and your dad freezes",
        "You fake being sick to skip school and your mum calls an ambulance",
    ],
    "line_art_2d": [
        "The lighthouse keeper who vanished without leaving a footprint",
        "How one wrong turn in 1914 changed the entire century",
    ],
    "motion_2d": [
        "How deep the ocean actually goes compared to Mount Everest",
        "Why airplanes never fly in a straight line on a flat map",
    ],
}


def _collect_used_topics():
    used = []
    used_path = config.DATA / "topics_used.json"
    if used_path.exists():
        try:
            for u in json.loads(used_path.read_text(encoding="utf-8")):
                t = u.get("topic") if isinstance(u, dict) else str(u)
                if t:
                    used.append(t.strip())
        except Exception:  # noqa: BLE001
            pass
    for h in _load_history():
        if isinstance(h, dict) and h.get("topic"):
            used.append(h["topic"].strip())
    return list(dict.fromkeys(used))


def _pick_fresh_topic(style_key, custom_topic, used_topics, series_chain):
    if custom_topic:
        low_used = {u.lower() for u in used_topics}
        if custom_topic.strip().lower() in low_used:
            print(f"[CustomPrompt] Note: '{custom_topic}' already appears in history.", flush=True)
        return custom_topic.strip()

    guide = STYLE_GUIDES[style_key]
    if series_chain:
        last = series_chain[-1]
        return f"Part {len(series_chain) + 1} continuation of '{last.get('title', '')}' ({last.get('topic', '')})"

    if not config.GEMINI_API_KEY:
        print("[CustomPrompt] GEMINI_API_KEY is empty; using curated unused fallback.", flush=True)
    if config.GEMINI_API_KEY:
        prompt = (
            f"Pick ONE viral YouTube Shorts topic (under 14 words) tailored to this visual style:\n"
            f"Style: {guide['label']} — best for {guide['topic_hint']}.\n"
            f"NEVER repeat or closely copy any of these already-used topics:\n"
            f"{json.dumps(used_topics[-60:])}\n"
            f"Reply with ONLY the topic text, nothing else."
        )
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{config.GEMINI_MODEL or 'gemini-flash-latest'}:generateContent?key={config.GEMINI_API_KEY}"
            )
            r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
            if r.ok:
                cands = r.json().get("candidates") or []
                if cands:
                    txt = "".join(p.get("text", "") for p in (cands[0].get("content") or {}).get("parts", [])).strip()
                    txt = re.sub(r'^["\']|["\']$', "", txt)
                    if txt and txt.lower() not in {u.lower() for u in used_topics}:
                        return txt
                print("[CustomPrompt] Gemini returned no fresh candidate; using curated unused fallback.", flush=True)
            else:
                print(f"[CustomPrompt] Gemini HTTP {r.status_code}: {r.text[:220]}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[CustomPrompt] Gemini topic pick skipped ({e}); using curated unused fallback.", flush=True)

    low_used = {u.lower() for u in used_topics}
    pool = [t for t in FALLBACK_TOPICS.get(style_key, []) if t.lower() not in low_used]
    if not pool:
        pool = FALLBACK_TOPICS.get(style_key, ["A mind-bending 60-second story with a twist"])
    return random.choice(pool)


def build_prompt():
    fmt = (config.env("CUSTOM_FORMAT", "short") or "short").strip().lower()
    if fmt not in ("short", "long"):
        fmt = "short"
    mode = (config.env("CUSTOM_MODE", "3d") or "3d").strip().lower()
    style = (config.env("CUSTOM_STYLE", "") or "").strip()
    if style not in STYLE_GUIDES:
        style = "ricks_clips_3d" if mode == "3d" else "flat_2d"
    guide = STYLE_GUIDES[style]
    mode = guide["mode"]

    custom_topic = config.env("CUSTOM_TOPIC", "")
    continue_ref = config.env("CONTINUE_STORY", "")

    history = _load_history()
    series_chain = _find_series_chain(history, continue_ref) if continue_ref else None
    used_topics = _collect_used_topics()
    topic = _pick_fresh_topic(style, custom_topic, used_topics, series_chain)

    series_note = ""
    if series_chain:
        sid = series_chain[0].get("series_id") or series_chain[0]["id"]
        recap = " -> ".join(f"Part {p.get('part', 1)}: {p.get('title', '')}" for p in series_chain)
        series_note = f"\nSERIES CONTINUATION ({sid}): {recap}\nInclude \"series_id\": \"{sid}\" inside job-meta.\n"

    dims = "1920x1080 widescreen horizontal YouTube video (3-5 minutes, 22-30 rich chaptered beats)" if fmt == "long" else "1080x1920 vertical YouTube Short (40-55 seconds, 10-12 fast-paced beats)"
    cap_rule = "Show `#caption` word-by-word in bold uppercase Anton (56px white with thick black outline, centered near bottom: 72px)" if fmt == "long" else "Show `#caption` word-by-word from `window.__WORDS__` in bold uppercase Anton (86px white with thick black outline, centered near bottom: 380px)"
    end_rule = "Skip `#end` or show a clean 'SUBSCRIBE FOR MORE' card during `t > DUR - 2.5`" if fmt == "long" else 'Show `#end` ("FOLLOW FOR PART 2") during `t > DUR - 2.0`'
    ret_rule = (
        "- RETENTION STRUCTURE (LONG-FORM): Open with a gripping 10-second mystery/stakes hook (never 'In today\\'s video...'). Split into 3-4 chapters with brief visual chapter cards, a visual reset/camera move every beat, and an eerie or thought-provoking ending.\n"
        if fmt == "long" else ""
    )

    if style in ("roblox_3d", "indian_roblox_3d"):
        beat_target = "22-30 rich chaptered beats (3-5 minutes)" if fmt == "long" else "10-12 fast-paced beats (40-55 seconds)"
        prompt = f"""Create ONE complete, self-contained HTML file for a {dims} using our **Classic Roblox WebGL2 Engine (`engine3d.engine`)** on this topic:
TOPIC: {topic}
STYLE: {guide['label']}
MODE: {mode}
{series_note}
OUTPUT CONTRACT (FOLLOW STRICTLY):
1. Output ONLY one raw HTML file starting with <!DOCTYPE html> and ending with </html> (no markdown explanation outside it).
2. Inside <head>, include this exact JSON metadata block:
<script id="job-meta" type="application/json">
{{
  "format": "{fmt}",
  "mode": "3d",
  "style": "{style}",
  "title": "SHORT PUNCHY TITLE (<= 6 words)",
  "title_lines": ["LINE 1", "LINE 2"],
  "topic": "{topic.replace('"', "'")}",
  "hashtags": ["shorts", "storytime", "animation", "roblox"],
  "beats": [
    {{ "spoken": "Hook sentence that grabs attention in 2 seconds.", "fx": ["impact"], "voice": "narrator", "tone": "mystery" }},
    {{ "spoken": "Escalation sentence with clear visual action.", "fx": ["whoosh"], "voice": "narrator", "tone": "tense" }}
  ]
}}
</script>
Use {beat_target}. Valid "fx": "whoosh", "pop", "impact". Optional "voice": "narrator", "woman", "man", "kid", "deep" (keep "narrator" on ALL narration beats; only switch voice when a character speaks quoted dialogue). Optional "tone": "neutral", "hype", "tense", "panicked", "mystery", "calm", "sleep", "twist".
STORYTELLING RULE (HIGH-RETENTION): Make the premise high-stakes, weird, or unsettling (never boring or mild), move characters across 2-3 distinct locations/sets instead of staying in one spot, and end the final beat on a sharp twist!

3. Right after <script id="job-meta">, include the Python scene script inside:
<script id="engine3d-scene" type="text/python">
# Define build_frame(sc, bi, t, bt, p, dur, state) here!
</script>
(Leave <body> minimal like `<body></body>` — our `engine3d/renderer.html` automatically draws the CURIOSITY ENGINE title card, word-by-word captions, watermark, and end card!)

4. CLASSIC ENGINE3D PYTHON API (ALREADY IMPORTED IN NAMESPACE):
- `sc` is `engine.Scene()` (fresh per frame). Set:
  * `sc.sky = (C('#1b4f9c'), C('#bfe6ff'))` (top, bottom hex colors)
  * `sc.ambient = C((0.55, 0.55, 0.62))`
  * `sc.sun = np.array([-0.4, -1.0, -0.5])`; `sc.suncol = C((0.85, 0.80, 0.72))`
  * `sc.fog = C('#6ec6ff')`; `sc.fogd = 0.008` (0 = no fog)
  * `sc.cam = dict(pos=(x, y, z), target=(tx, ty, tz), fov=52, roll=0)`
  * `sc.lights.append(dict(pos=(x, y, z), col='#00f5d4', I=2.0, r=14.0))` (up to 10 point lights)
- `box(pos, size, color, R=None, parent=None, mat='plastic', rl=1, emit=0.0, shade=True, nocast=False)` -> add via `sc.add(...)` (or store static props in `state` once and assign `sc.static = state['static']` for super-fast rendering!).
  * `mat` options: `'plastic'`, `'wood'`, `'carpet'`, `'grass'`, `'concrete'`, `'tile'`, `'wall'`, `'locker'`, `'asphalt'`, `'checker'`, `'facade'`, `'curtain'`, `'brick'`.
  * `rl`: `0` (sharp), `1` (Roblox bevel), `2` (smooth), `3` (rounded). Always use `rl=1` or `rl=2` for props/vehicles/furniture!
  * `R`: `rot(yaw=0, pitch=0, roll=0)` (degrees). `M4(pos, R)` for parent transforms.
- `hero(sc, pos, yaw=0, pose=None, face='neutral', scale=1.0)` -> renders the Curiosity Hero (diamond CURIOSITY pendant, iced watch, studs, black hoodie, taper fade).
- `character(sc, pos, yaw=0, pose=None, skin='#8a3ff0', shirt='#2563eb', pants='#1e293b', hair='dreads', haircol='#121212', face='neutral', design='hoodie', shoes='#1b1b1f', scale=1.0)`
  * `face`: `'neutral'`, `'happy'`, `'worried'`, `'scared'`, `'terror'`, `'shout'`, `'sad'`, `'tears'`.
  * `design`: `'hoodie'`, `'tee'`, `'tee_logo'`, `'jersey'`, `'flannel'`, `'collar'`, `'tank'`, `'torn'`.
  * `pose` keys (degrees): `ll`, `rl` (left/right leg forward/back), `lk`, `rk` (knees), `la`, `ra` (arms pitch), `lar`, `rar` (arms outward roll), `le`, `re` (elbows), `hy`, `hp` (head yaw/pitch), `lean` (torso lean), `sit=True/False`, `y` (vertical offset).

4b. CHARACTER CASTING RULE (CRITICAL):
- If style is "roblox_3d": ALWAYS use `hero(sc, ...)` for the main character/narrator, and call `character(sc, ...)` WITHOUT overriding `skin=` for everyone else so all extras/crowd stay iconic purple (`#8a3ff0`)!
- If style is "indian_roblox_3d": Use `character(sc, ...)` with South Asian skin tones (`'#c98a5a'`, `'#a8704a'`, `'#8a5a3a'`), stereotypical Desi outfits (kurtas, bright sarees with `skirt=`, vests, sandals), uncle hair/glasses/moustache props for Appa/Uncle, and expressive comedic faces (`'worried'`, `'scared'`, `'shout'`, `'terror'`).

5. QUALITY BAR:
- Write 200-400+ lines of clean Python inside `<script id="engine3d-scene" type="text/python">` defining `build_frame(sc, bi, t, bt, p, dur, state)`.
- Cache static world geometry in `state['static']` on first call so `sc.static = state['static']` runs fast, while dynamic props, vehicles, particles, `character(...)` calls, `sc.sky`, `sc.fog`, and `sc.cam` animate smoothly with `bi` (beat index), `t` (global seconds), `bt` (beat seconds), and `p` (0..1 beat progress).
- NEVER use `random.random()` inside `build_frame` — use deterministic math on `t` and `p` (e.g. `math.sin`, `math.cos`, or pre-seeded lists in `state`).
- Give EVERY beat `0..N-1` its own distinct visual event, character pose/face change, custom props, and dynamic camera cut/pan/zoom/shake.
- CAMERA FRAMING: Keep `sc.cam` pulled back at medium-wide distance (typically 9-18 units away from characters with `fov=52-60`) so you can clearly see full Roblox bodies, limbs, AND the surrounding environment—avoid super-zoomed-in face close-ups.
- CAMERA & BLOCKING RULES (STRICT):
  * NEVER place any house, wall, tree, or prop between `sc.cam['pos']` and `sc.cam['target']`. If a street has two rows of houses (e.g. `z = -15` and `z = +15`), keep the street camera INSIDE the street corridor (`|z| <= 11`) or looking diagonally down the road—never behind a row of houses.
  * NEVER put constant camera shake or roll on every beat. Default `amp = 0.0` (NO `sc.cam['roll']` wobble); only trigger brief, subtle shake (`amp <= 0.25`) on actual impact beats.
  * Match EVERY spoken beat with a real 3D prop/position (e.g., if a character checks a phone, attach a phone box to the hand; if someone is behind a window, place them visibly inside the glass, never floating outside the wall).
  * Frame character beats 8-14 units away with faces turned toward the camera (never filming the backs of crowds unless explicitly narrated).
"""
    else:
                prompt = f"""Create ONE complete, self-contained HTML5 file for a {dims} on this topic:
    TOPIC: {topic}
    STYLE: {guide['label']}
    MODE: {mode}
    {series_note}
    OUTPUT CONTRACT (FOLLOW STRICTLY):
    1. Output ONLY one raw HTML file starting with <!DOCTYPE html> and ending with </html> (no markdown explanation outside it).
    2. Right inside <head>, include this exact JSON metadata block:
    <script id="job-meta" type="application/json">
    {{
      "format": "{fmt}",
      "mode": "{mode}",
      "style": "{style}",
      "title": "SHORT PUNCHY TITLE (<= 6 words)",
      "title_lines": ["LINE 1", "LINE 2"],
      "topic": "{topic.replace('"', "'")}",
      "hashtags": ["shorts", "storytime", "animation"],
      "beats": [
        {{ "spoken": "Hook sentence that grabs attention in 2 seconds.", "fx": ["impact"], "voice": "narrator", "tone": "mystery" }},
        {{ "spoken": "Escalation sentence with clear visual action.", "fx": ["whoosh"], "voice": "narrator", "tone": "tense" }}
      ]
    }}
    </script>
    Valid "fx": "whoosh", "pop", "impact". Optional "voice": "narrator", "woman", "man", "kid", "deep". Optional "tone": "neutral", "hype", "tense", "panicked", "mystery", "calm", "sleep", "twist". End the final beat on a sharp twist or cliffhanger!

    3. VISUAL & ANIMATION RULES ({guide['label']}):
    {guide['rules']}

    4. QUALITY BAR (DO NOT WRITE A MINIMAL SKETCH):
    - Write rich, detailed animation code (~350-600+ lines of clean JS). Do NOT take shortcuts with static boxes or motionless characters.
    - EVERY beat (0..N-1) must have its own distinct visual event, character pose/expression change, prop interaction, and camera movement (zoom, pan, cut, or impact shake).
    - Keep the main action and faces cleanly inside the middle vertical band so `#title` (top) and `#caption` (bottom) never block them.
    - CAMERA & BLOCKING RULES (STRICT):
      * NEVER place any house, wall, tree, or prop between `camera.position` and the action target. On streets with two rows of houses, keep the camera inside the road corridor or looking diagonally down the street—never behind the back of a row of houses.
      * NEVER spam constant camera shake or tilt on every beat. Keep the camera steady by default and only add short, subtle shake on real impact beats.
      * Match EVERY spoken beat with a real visible 3D prop/position (phone in hand, character visibly inside a window frame, etc.—never floating outside walls or replaced with random symbols).
      * Frame character beats with faces turned toward the camera (never filming the backs of crowds unless explicitly narrated).

    5. TECHNICAL RENDERING CONTRACT (REQUIRED FOR GITHUB CHROMIUM RENDERER):
    {ret_rule}- Viewport: {"1920x1080" if fmt == "long" else "1080x1920"} (overflow: hidden; margin: 0;). Load Google Fonts Anton + Poppins. If a 2D rule mentions 1080x1920, adapt the layout cleanly to {"1920x1080 widescreen" if fmt == "long" else "1080x1920"}.
    - Zero external images (<img>) or external audio/video URLs. Draw everything in code!
    - Our runner will inject `window.__TIMED_BEATS__` (array of {{start, end, spoken, fx}}), `window.__WORDS__` (array of {{word, start, end}}), `window.__DUR__` (total seconds), and `window.__TITLE_LINES__`. Fall back to parsing `#job-meta` if those globals aren't injected yet.
    - Define `window.__setTime = function(t) {{ ... }}` (NO requestAnimationFrame loop, NO Math.random() inside __setTime—use deterministic math on `t`).
    - Render smoothly at any `t` from 0 to DUR:
      * Show `#title` overlay for `t < 2.2`
      * {cap_rule}
      * {end_rule}
      * If using Three.js, load `<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>` in `<head>` and call `renderer.render(scene, camera)` at the end of `window.__setTime(t)`.
    """


    config.OUT.mkdir(exist_ok=True)
    out_file = config.OUT / "custom_prompt.txt"
    out_file.write_text(prompt, encoding="utf-8")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(
                f"## Copy-Paste Prompt Ready ({guide['label']})\n"
                f"- **Topic:** {topic}\n"
                f"- **Next step:** Copy the prompt below -> paste into **Claude.ai**, **ChatGPT**, **Google AI Studio**, or **DeepSeek** -> "
                f"paste the HTML it gives back into **`inbox/job.html`** on GitHub and click **Commit**.\n\n"
                f"~~~~text\n{prompt}\n~~~~\n"
            )

    print(f"[CustomPrompt] Built prompt for style={style} ({mode}) | topic={topic}", flush=True)
    print(f"[CustomPrompt] Saved to {out_file}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(build_prompt())
