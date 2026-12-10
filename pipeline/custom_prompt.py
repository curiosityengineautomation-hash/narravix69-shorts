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
            "Build expressive 3D blocky/cartoon characters with articulated arms, legs, torso, head, and painted CanvasTexture faces. "
            "Build ONE continuous connected 3D world (buildings, trees, streetlamps, props, vehicles, portals) with warm HemisphereLight + DirectionalLight + fog + ACESFilmicToneMapping. "
            "Keep camera 8-14 units away showing full characters + environment, with snappy wide/medium cuts and smooth tracking every 1.5-2.5s."
        ),
    },
    "in_this_town_3d": {
        "mode": "3d",
        "label": "In This Town 3D (miniature toy town + twist)",
        "topic_hint": "'In this town, every...' quirky rule where an underdog's flaw saves everyone",
        "rules": (
            "Use Three.js r128. Build a bright miniature toy town where roads, houses, trees, and cars pop up with smooth scale/grow() animations. "
            "Use blocky characters with painted faces and optional floating number/word tags over heads. "
            "Follow an 8-beat story arc (weird town rule -> underdog mocked -> crisis hits -> underdog's weakness saves the town) with snappy camera cuts every ~1.5s."
        ),
    },
    "roblox_3d": {
        "mode": "3d",
        "label": "Classic Roblox 3D",
        "topic_hint": "curiosity mystery, strange experiment, or survival 'what if' story",
        "rules": (
            "Use Three.js r128 with blocky Roblox-style characters (box limbs, torso, head with CanvasTexture facial expressions) "
            "walking/running through a continuous connected 3D world. Keep camera 8-14 units back so full bodies and props are always clear."
        ),
    },
    "flat_2d": {
        "mode": "2d",
        "label": "Pure Flat 2D Cartoon (classic 2D)",
        "topic_hint": "relatable storytime, psychology fact, or 'what if' illustrated cartoon",
        "rules": (
            "Use pure 2D HTML5 Canvas (1080x1920) or crisp layered SVG—NO 3D rooms. "
            "Draw bold-outlined cartoon characters with expressive faces, squash-and-stretch motion, dynamic backgrounds, "
            "visual props matching every single spoken line, and smooth pan/zoom camera transitions."
        ),
    },
    "mromidev_2d": {
        "mode": "2d",
        "label": "2D-in-3D Cartoon (mromidev style)",
        "topic_hint": "surreal mystery, funny storytime, or sci-fi 'what if' scenario",
        "rules": (
            "Use Three.js r128 to build a stylized 3D stage/environment, and place bold-outlined 2D CanvasTexture cartoon characters "
            "(billboard sprites/planes with expressive faces and animated poses) inside the 3D world. "
            "Pan and orbit the 3D camera smoothly around the 2D characters as the story unfolds."
        ),
    },
    "stickman_2d": {
        "mode": "2d",
        "label": "Stickman Director (kaomei style)",
        "topic_hint": "psychology breakdown, productivity/focus metaphor, or punchy storytime",
        "rules": (
            "Use HTML5 Canvas (1080x1920) with crisp black-ink stickman figures on textured off-white paper (or dramatic white-on-black) "
            "with 1-2 bright accent colors (#ef4444, #3b82f6, #f59e0b). "
            "Turn abstract ideas into visual metaphors (e.g., anxiety = a closing cage, focus = a draining battery) with snappy hand-drawn motion."
        ),
    },
    "line_art_2d": {
        "mode": "2d",
        "label": "Ink Line-Art Animation (JDhruv14 style)",
        "topic_hint": "atmospheric short story, historical moment, or calm-to-dramatic journey",
        "rules": (
            "Use crisp SVG or HTML5 Canvas ink-on-paper line art with characters that walk, ride, or react smoothly, "
            "layered parallax scenery, and a sky/lighting shift (dawn -> day -> night) that matches the story mood."
        ),
    },
    "motion_2d": {
        "mode": "2d",
        "label": "Sleek Motion Graphics (artemnovitckii / lemo-opuscar style)",
        "topic_hint": "mind-blowing science fact, map/route mystery, or rapid visual breakdown",
        "rules": (
            "Use HTML5 Canvas or SVG motion graphics on a sleek dark/editorial backdrop with glowing accents, "
            "smooth zooming diagrams, animated routes/charts, clean icons, and kinetic typography synced to every beat."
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
        "In this town, every lie you tell makes you shrink one inch",
        "In this town, you only get 100 spoken words per day",
        "In this town, everyone's luck score floats above their head",
    ],
    "roblox_3d": [
        "What if the ocean suddenly turned completely clear",
        "Why you would never survive a day on Venus",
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
        except Exception as e:  # noqa: BLE001
            print(f"[CustomPrompt] Gemini topic pick skipped ({e}); using curated unused fallback.", flush=True)

    low_used = {u.lower() for u in used_topics}
    pool = [t for t in FALLBACK_TOPICS.get(style_key, []) if t.lower() not in low_used]
    if not pool:
        pool = FALLBACK_TOPICS.get(style_key, ["A mind-bending 60-second story with a twist"])
    return random.choice(pool)


def build_prompt():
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

    prompt = f"""Create ONE complete, self-contained HTML5 file for a 1080x1920 vertical YouTube Short (35-55 seconds, 8-12 beats) on this topic:
TOPIC: {topic}
STYLE: {guide['label']}
MODE: {mode}
{series_note}
OUTPUT CONTRACT (FOLLOW STRICTLY):
1. Output ONLY one raw HTML file starting with <!DOCTYPE html> and ending with </html> (no markdown explanation outside it).
2. Right inside <head>, include this exact JSON metadata block:
<script id="job-meta" type="application/json">
{{
  "mode": "{mode}",
  "style": "{style}",
  "title": "SHORT PUNCHY TITLE (<= 6 words)",
  "title_lines": ["LINE 1", "LINE 2"],
  "topic": "{topic.replace('"', "'")}",
  "hashtags": ["shorts", "storytime", "animation"],
  "beats": [
    {{ "spoken": "One punchy spoken sentence for beat 1.", "fx": ["impact"] }},
    {{ "spoken": "One punchy spoken sentence for beat 2.", "fx": ["whoosh"] }}
  ]
}}
</script>
Valid "fx" tags for each beat: "whoosh", "pop", "impact". End the final beat on a cliffhanger or sharp twist!

3. VISUAL & ANIMATION RULES ({guide['label']}):
{guide['rules']}

4. TECHNICAL RENDERING CONTRACT (REQUIRED FOR GITHUB CHROMIUM RENDERER):
- Viewport: 1080x1920 (overflow: hidden; margin: 0;). Load Google Fonts Anton + Poppins.
- Zero external images (<img>) or external audio/video URLs. Draw everything in code!
- Our runner will inject `window.__TIMED_BEATS__` (array of {{start, end, spoken, fx}}), `window.__WORDS__` (array of {{word, start, end}}), `window.__DUR__` (total seconds), and `window.__TITLE_LINES__`. Fall back to parsing `#job-meta` if those globals aren't injected yet.
- Define `window.__setTime = function(t) {{ ... }}` (NO requestAnimationFrame loop, NO Math.random() inside __setTime—use deterministic math on `t`).
- Render smoothly at any `t` from 0 to DUR:
  * Show `#title` overlay for `t < 2.2`
  * Show `#caption` word-by-word from `window.__WORDS__` in bold uppercase Anton (86px white with thick black outline, centered near bottom: 420px)
  * Show `#end` ("FOLLOW FOR PART 2") during `t > DUR - 2.0`
  * If using Three.js, call `renderer.render(scene, camera)` at the end of `window.__setTime(t)`.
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
                f"- **Next step:** Copy the prompt below -> paste into **Claude.ai** or **ChatGPT** -> "
                f"paste the HTML it gives back into **`inbox/job.html`** on GitHub and click **Commit**.\n\n"
                f"~~~~text\n{prompt}\n~~~~\n"
            )

    print(f"[CustomPrompt] Built prompt for style={style} ({mode}) | topic={topic}", flush=True)
    print(f"[CustomPrompt] Saved to {out_file}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(build_prompt())
