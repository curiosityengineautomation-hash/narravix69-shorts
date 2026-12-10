import base64
import json
import os
import random
import re
import time
import requests
from pipeline import config

MROMIDEV_STYLE_URL = "https://raw.githubusercontent.com/mromidev/claude-animated-shorts/main/STYLE_BIBLE.md"
MROMIDEV_SKILL_URL = "https://raw.githubusercontent.com/mromidev/claude-animated-shorts/main/SKILL.md"

MROMIDEV_COMPACT_GUIDE = """MROMIDEV VISUAL & ANIMATION RULES (KEEP ALL OF THESE):
1. World & Lighting: Saturated painted 3D Three.js world (NO empty black voids). Use HemisphereLight (sky/ground) + DirectionalLight with castShadow + exponential distance fog (THREE.FogExp2) + sky dome or gradient backdrop.
2. Ink Outlines & Painted Look: Add dark #1a1a1a ink outlines (EdgesGeometry + LineBasicMaterial) on buildings, props, and structures. Use MeshStandardMaterial / MeshToonMaterial with procedural CanvasTexture patterns (wood planks, bricks, windows, waves, signs, deck lines).
3. Multi-Part Architecture & Props: Never use single bare boxes. Build multi-part objects (curved/tiered hulls, railings, masts, windows with lit frames, gabled roofs, trees with trunks+canopies, streetlamps with glow cones).
4. Expressive Multi-Part Characters: Articulated bean-head/cartoon characters with separate head, hair, blinking/widening eyes, animated mouth, torso, arms, and legs. Animate walking, turning, gesturing, and trembling smoothly.
5. Camera & Continuity: Smoothly glide/dolly/orbit the camera across `t` using easing—keep both characters and environment in frame (never extreme face-only close-ups).
6. Safe Vertical Framing (1080x1920): NO top loading/progress bar. Keep headlines and captions inside `top: 160px..1540px`, leaving the bottom 360px clear for YouTube Shorts UI, and show a bold "FOLLOW FOR PART 2" end card during the final 2.0s."""

STYLES = {
    "bxfmJLSHLCg": (
        "Full-screen 2D animated cartoon storytelling on a continuous 30fps HTML5 Canvas: "
        "custom painted, layered environments tailored to the story (parallax sky/backdrop, midground architecture/props, foreground framing), "
        "expressive 2D characters with bold #1a1a1a ink outlines, blinking/widening eyes, talking/gasping mouths, "
        "continuous side-scrolling camera pan/walk across connected areas, and atmospheric lighting."
    ),
    "mromidev": (
        "2D ink-outline bean-head cartoon characters inside a colourful painted 3D Three.js world: "
        "saturated sky, painted 3D buildings/trees/props with dark outlines, gliding 3D camera, "
        "depth fog, and colored shadows."
    ),
}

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

CANVAS_2D_HELPER_JS = r"""
const INK = "#1a1a1a";
function lerp(a, b, t) { return a + (b - a) * t; }
function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
function smoothstep(t) { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }

function drawChar(ctx, opts) {
  opts = opts || {};
  const x = opts.x ?? 540, y = opts.y ?? 1260;
  const sc = opts.scale ?? 1.0;
  const facing = opts.facing ?? 1;
  const t = opts.t ?? 0;
  const mood = opts.mood || "calm";
  const armPose = opts.armPose || "idle";
  const walk = opts.walk ?? 0;
  const isShadow = !!opts.isShadow;
  const hairCol = isShadow ? "#05070c" : (opts.hairColor || "#1e293b");
  const shirtCol = isShadow ? "#05070c" : (opts.shirtColor || "#2563eb");
  const skinCol = isShadow ? "#080b12" : (opts.skinColor || "#f3c6a5");

  const breathe = Math.sin(t * 2.8) * 4;
  const legSwing = Math.sin(walk * 8) * 26;
  const tremble = mood === "terrified" ? Math.sin(t * 42) * 3.5 : 0;

  ctx.save();
  ctx.translate(x + tremble, y);
  ctx.scale(sc * facing, sc);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  ctx.fillStyle = "rgba(0,0,0,0.45)";
  ctx.beginPath(); ctx.ellipse(0, 6, 85, 20, 0, 0, Math.PI * 2); ctx.fill();

  ctx.strokeStyle = INK; ctx.lineWidth = 7; ctx.fillStyle = isShadow ? "#05070c" : "#0f172a";
  [-24, 24].forEach((lx, idx) => {
    const sw = idx === 0 ? legSwing : -legSwing;
    ctx.beginPath(); ctx.roundRect(lx - 18 + sw * 0.3, -170, 36, 170, 14); ctx.fill(); ctx.stroke();
  });

  ctx.fillStyle = shirtCol;
  ctx.beginPath();
  ctx.roundRect(-58, -365 + breathe, 116, 205, 32);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = shirtCol;
  ctx.beginPath();
  ctx.roundRect(-78, -345 + breathe, 32, 145, 16);
  ctx.fill(); ctx.stroke();

  const headY = -445 + breathe * 1.3;
  ctx.fillStyle = skinCol;
  ctx.beginPath(); ctx.ellipse(0, headY, 68, 76, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

  ctx.fillStyle = hairCol;
  ctx.beginPath();
  ctx.arc(0, headY - 16, 72, Math.PI * 1.02, Math.PI * 1.98);
  ctx.quadraticCurveTo(45, headY - 52, 0, headY - 40);
  ctx.quadraticCurveTo(-45, headY - 52, -72, headY - 16);
  ctx.fill(); ctx.stroke();

  const blink = (t % 3.6) > 3.44;
  if (isShadow) {
    ctx.fillStyle = opts.eyeGlow || "#ef4444";
    ctx.beginPath(); ctx.ellipse(-18, headY - 4, 8, 5, 0, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(24, headY - 4, 8, 5, 0, 0, Math.PI * 2); ctx.fill();
  } else if (blink) {
    ctx.strokeStyle = INK; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(-28, headY - 4); ctx.lineTo(-8, headY - 4); ctx.moveTo(14, headY - 4); ctx.lineTo(34, headY - 4); ctx.stroke();
  } else {
    const eyeR = mood === "terrified" ? 15 : 11;
    const pupR = mood === "terrified" ? 4.5 : 6.5;
    [-18, 24].forEach((ex) => {
      ctx.fillStyle = "#ffffff";
      ctx.beginPath(); ctx.ellipse(ex, headY - 4, 12, eyeR, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = INK;
      ctx.beginPath(); ctx.arc(ex + 2, headY - 4, pupR, 0, Math.PI * 2); ctx.fill();
    });
    ctx.strokeStyle = INK; ctx.lineWidth = 6;
    const tilt = mood === "terrified" || mood === "worried" ? -7 : mood === "creepy" ? 7 : 0;
    ctx.beginPath();
    ctx.moveTo(-32, headY - 24 + tilt); ctx.lineTo(-6, headY - 24 - tilt);
    ctx.moveTo(10, headY - 24 - tilt); ctx.lineTo(36, headY - 24 + tilt);
    ctx.stroke();
  }

  if (!isShadow) {
    ctx.strokeStyle = INK; ctx.lineWidth = 5;
    if (mood === "terrified") {
      ctx.fillStyle = "#450a0a";
      ctx.beginPath(); ctx.ellipse(4, headY + 34, 14, 18 + Math.sin(t * 14) * 3, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    } else if (mood === "talking") {
      ctx.fillStyle = "#450a0a";
      ctx.beginPath(); ctx.ellipse(4, headY + 34, 14, 5 + Math.abs(Math.sin(t * 16)) * 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    } else if (mood === "creepy") {
      ctx.beginPath(); ctx.arc(4, headY + 24, 22, 0.2, Math.PI - 0.2); ctx.stroke();
    } else {
      ctx.beginPath(); ctx.moveTo(-10, headY + 34); ctx.lineTo(18, headY + 32); ctx.stroke();
    }
  }

  ctx.save();
  ctx.translate(48, -335 + breathe);
  let ang = 0.08 + Math.sin(t * 2.2) * 0.05;
  if (armPose === "phone") ang = -1.05;
  else if (armPose === "reach") ang = -1.35 + Math.sin(t * 4) * 0.12;
  else if (armPose === "point") ang = -1.45;
  else if (armPose === "cover") ang = -2.1;
  ctx.rotate(ang);
  ctx.fillStyle = shirtCol; ctx.strokeStyle = INK; ctx.lineWidth = 7;
  ctx.beginPath(); ctx.roundRect(-16, 0, 32, 145, 16); ctx.fill(); ctx.stroke();
  if (armPose === "phone") {
    ctx.fillStyle = "#0f172a";
    ctx.beginPath(); ctx.roundRect(-12, 130, 26, 46, 5); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#38bdf8";
    ctx.fillRect(-7, 135, 16, 34);
  }
  ctx.restore();

  ctx.restore();
}

function drawPhonePopup(ctx, sender, msg, p) {
  const slide = smoothstep(clamp(p / 0.25, 0, 1));
  const y = lerp(740, 560, slide);
  ctx.save();
  ctx.globalAlpha = slide;
  ctx.fillStyle = "rgba(15, 23, 42, 0.94)";
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.roundRect(140, y, 800, 190, 28); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#38bdf8"; ctx.font = "800 30px Poppins, sans-serif";
  ctx.fillText(sender || "UNKNOWN", 185, y + 60);
  ctx.fillStyle = "#f8fafc"; ctx.font = "600 34px Poppins, sans-serif";
  ctx.fillText((msg || "").slice(0, 42), 185, y + 122);
  ctx.restore();
}

function drawAtmosphere(ctx, t, mode) {
  const W = 1080, H = 1920;
  if (mode === "rain") {
    ctx.strokeStyle = "rgba(186, 230, 253, 0.28)";
    ctx.lineWidth = 3;
    for (let i = 0; i < 42; i++) {
      const rx = (i * 173 + t * 180) % (W + 120) - 60;
      const ry = (i * 257 + t * 1450) % (H + 120) - 60;
      ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - 14, ry + 48); ctx.stroke();
    }
  } else {
    ctx.fillStyle = "rgba(226, 232, 240, 0.16)";
    for (let i = 0; i < 24; i++) {
      const dx = (i * 197 + Math.sin(t + i) * 40) % W;
      const dy = (i * 311 - t * 35 % H + H) % H;
      ctx.beginPath(); ctx.arc(dx, dy, 3 + (i % 3), 0, Math.PI * 2); ctx.fill();
    }
  }
  const vig = ctx.createRadialGradient(W / 2, H / 2, 420, W / 2, H / 2, 1180);
  vig.addColorStop(0, "rgba(0,0,0,0)");
  vig.addColorStop(1, "rgba(0,0,0,0.68)");
  ctx.fillStyle = vig;
  ctx.fillRect(0, 0, W, H);
}

function drawHUD(ctx, t, dur, headline, spoken) {
  if (headline) {
    ctx.save();
    ctx.textAlign = "center";
    ctx.font = "86px Anton, Impact, sans-serif";
    ctx.lineWidth = 14; ctx.strokeStyle = "rgba(0,0,0,0.85)";
    ctx.strokeText(headline.toUpperCase(), 540, 235);
    ctx.fillStyle = "#f8fafc";
    ctx.fillText(headline.toUpperCase(), 540, 235);
    ctx.restore();
  }

  if (spoken) {
    ctx.save();
    ctx.textAlign = "center";
    ctx.font = "800 36px Poppins, sans-serif";
    const words = spoken.split(" ");
    const lines = [];
    let cur = "";
    words.forEach((w) => {
      const test = cur ? cur + " " + w : w;
      if (ctx.measureText(test).width > 860) { lines.push(cur); cur = w; }
      else cur = test;
    });
    if (cur) lines.push(cur);
    const startY = 1460 - (lines.length - 1) * 46;
    lines.forEach((ln, idx) => {
      const ly = startY + idx * 48;
      ctx.lineWidth = 10; ctx.strokeStyle = "rgba(0,0,0,0.9)";
      ctx.strokeText(ln, 540, ly);
      ctx.fillStyle = "#f8fafc";
      ctx.fillText(ln, 540, ly);
    });
    ctx.restore();
  }

  if (t > Math.max(0.5, dur - 2.0)) {
    const endP = smoothstep(clamp((t - (dur - 2.0)) / 0.35, 0, 1));
    ctx.save();
    ctx.globalAlpha = endP;
    ctx.fillStyle = "rgba(5, 8, 18, 0.72)";
    ctx.fillRect(0, 0, 1080, 1920);
    ctx.textAlign = "center";
    ctx.font = "96px Anton, Impact, sans-serif";
    ctx.lineWidth = 16; ctx.strokeStyle = "#000000";
    ctx.strokeText("FOLLOW FOR PART 2", 540, 960);
    ctx.fillStyle = "#fbbf24";
    ctx.fillText("FOLLOW FOR PART 2", 540, 960);
    ctx.restore();
  }
}
"""


def _fetch_text(url, max_chars=4000):
    try:
        r = requests.get(url, timeout=15)
        if r.ok and r.text.strip():
            return r.text[:max_chars]
    except Exception:  # noqa: BLE001
        pass
    return ""


def _build_model_chain():
    chain = []
    seen = set()
    for m in (config.GEMINI_MODEL, "gemini-flash-latest", "gemini-3.8-flash"):
        if m and ("gemini", m) not in seen:
            seen.add(("gemini", m))
            chain.append(("gemini", m))
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_token:
        for m in ("openai/gpt-4.1", "deepseek/DeepSeek-V3-0324"):
            if ("github", m) not in seen:
                seen.add(("github", m))
                chain.append(("github", m))
    if ("gemini", "gemini-3.5-flash-lite") not in seen:
        chain.append(("gemini", "gemini-3.5-flash-lite"))
    return chain


def _call_single_model(provider, model, prompt, json_mode=False, temperature=0.8, image_paths=None):
    if provider == "gemini":
        if not config.GEMINI_API_KEY:
            return None, "GEMINI_API_KEY is missing", False, False
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={config.GEMINI_API_KEY}"
        )
        parts = [{"text": prompt}]
        for ip in (image_paths or []):
            if os.path.exists(ip):
                with open(ip, "rb") as imgf:
                    parts.append({
                        "inlineData": {
                            "mimeType": "image/jpeg",
                            "data": base64.b64encode(imgf.read()).decode("ascii"),
                        }
                    })
        body = {
            "contents": [{"parts": parts}],
            "generationConfig": {"temperature": temperature},
        }
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        r = requests.post(url, json=body, timeout=120)
        if r.ok:
            if not r.text or not r.text.strip():
                return None, f"Gemini ({model}) {r.status_code}: empty response body", True, False
            try:
                cand = r.json()["candidates"][0]
                txt = cand["content"]["parts"][0]["text"]
            except Exception as e:  # noqa: BLE001
                return None, f"Gemini ({model}) {r.status_code}: invalid JSON ({e}): {r.text[:200]}", True, False
            truncated = cand.get("finishReason") == "MAX_TOKENS"
            return txt, None, False, truncated
        retryable = r.status_code in (429, 500, 502, 503, 504)
        return None, f"Gemini ({model}) {r.status_code}: {r.text[:250]}", retryable, False

    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not gh_token:
        return None, "GITHUB_TOKEN is missing", False, False
    url = "https://models.github.ai/inference/chat/completions"
    headers = {
        "Authorization": f"Bearer {gh_token}",
        "Content-Type": "application/json",
    }
    if image_paths:
        content = [{"type": "text", "text": prompt}]
        for ip in image_paths:
            if os.path.exists(ip):
                with open(ip, "rb") as imgf:
                    b64 = base64.b64encode(imgf.read()).decode("ascii")
                content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
    else:
        content = prompt
    body = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "temperature": temperature,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = requests.post(url, headers=headers, json=body, timeout=120)
    if r.ok:
        if not r.text or not r.text.strip():
            return None, f"GitHub Models ({model}) {r.status_code}: empty response body", True, False
        try:
            choice = r.json()["choices"][0]
            txt = choice["message"]["content"]
        except Exception as e:  # noqa: BLE001
            return None, f"GitHub Models ({model}) {r.status_code}: invalid JSON ({e}): {r.text[:200]}", True, False
        truncated = choice.get("finish_reason") == "length"
        return txt, None, False, truncated
    retryable = r.status_code in (429, 500, 502, 503, 504)
    return None, f"GitHub Models ({model}) {r.status_code}: {r.text[:250] or '<empty body>'}", retryable, False


def call_gemini(prompt, json_mode=False, temperature=0.8, image_paths=None, compact_prompt=None):
    chain = _build_model_chain()
    last_err = "No AI models available"
    for provider, model in chain:
        active_prompt = compact_prompt if (provider == "github" and compact_prompt) else prompt
        for attempt in range(2):
            try:
                txt, err, retryable, truncated = _call_single_model(
                    provider, model, active_prompt, json_mode=json_mode, temperature=temperature, image_paths=image_paths
                )
                if txt is not None:
                    print(f"[2D] AI ok via {provider}:{model} (truncated={truncated})", flush=True)
                    if truncated:
                        print(f"[2D] Partial output received from {model}; handing to next model to finish", flush=True)
                        last_err = f"{model} truncated mid-output"
                        prompt = (
                            "The previous AI cut off halfway through generating this response. "
                            "Complete and fix it cleanly without losing what was already written:\n\n"
                            + txt
                        )
                        compact_prompt = prompt
                        break
                    return txt
                last_err = err or last_err
                print(f"[2D] {last_err}", flush=True)
                if not retryable or attempt == 1:
                    break
                wait_sec = 65 if "429" in last_err else 15
                print(f"[2D] Waiting {wait_sec}s before retrying {model}...", flush=True)
                time.sleep(wait_sec)
            except Exception as e:  # noqa: BLE001
                last_err = f"{provider}:{model} request error: {e}"
                print(f"[2D] {last_err}", flush=True)
                if attempt == 0:
                    time.sleep(15)
    raise RuntimeError(last_err)


def _parse_json_safe(raw):
    txt = (raw or "").strip()
    m = re.search(r"\x60\x60\x60(?:json)?\s*([\s\S]*?)\s*\x60\x60\x60", txt, re.I)
    if m:
        txt = m.group(1).strip()
    s, e = txt.find("{"), txt.rfind("}")
    if s != -1 and e > s:
        txt = txt[s:e + 1]
    txt = re.sub(r",(\s*[}\]])", r"\1", txt)
    return json.loads(txt)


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
- Split the narration into 12 to 15 continuous story segments ("beats", ~2-3.5 seconds each):
  - "spoken": exact sentence(s) of the script in order (joining all "spoken" reconstructs the full script). Never split a sentence in half across two beats.
  - "headline": 2 to 4 punchy uppercase words for screen display (e.g. "2:17 AM", "DON'T LOOK BACK").
  - "visual": concrete continuous action + camera movement + character expression/pose.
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

    plan = None
    last_err = None
    for attempt in range(3):
        try:
            raw = call_gemini(prompt, json_mode=True, temperature=0.85)
            plan = _parse_json_safe(raw)
            if plan.get("beats"):
                break
            last_err = "Gemini returned empty beats"
        except Exception as ex:  # noqa: BLE001
            last_err = str(ex)
            print(f"[2D] Plan JSON attempt {attempt + 1}/3 failed: {last_err}", flush=True)
            time.sleep(5)
    if not plan or not plan.get("beats"):
        raise RuntimeError(f"Could not build valid 2D plan after 3 attempts: {last_err}")
    if not plan.get("script"):
        plan["script"] = " ".join(b["spoken"] for b in plan["beats"])
    if not plan.get("hashtags"):
        plan["hashtags"] = ["shorts", "curiosity", "storytime", "mystery"]
    plan["visual_style"] = visual_style
    return plan


def group_word_timings(word_timings, beats, duration, beat_timings=None):
    n_beats = len(beats)
    if n_beats == 0:
        return []

    if beat_timings and len(beat_timings) == n_beats:
        timed = []
        for i, b in enumerate(beats):
            st = float(beat_timings[i]["start"])
            en = duration if i == n_beats - 1 else float(beat_timings[i]["end"])
            timed.append({
                "idx": i,
                "start": round(st, 3),
                "end": round(max(en, st + 0.35), 3),
                "headline": b.get("headline", ""),
                "spoken": b.get("spoken", ""),
                "visual": b.get("visual", ""),
                "fx": b.get("fx", ["whoosh"]),
            })
        return timed

    total_words = len(word_timings) if word_timings else 0
    beat_word_counts = [max(1, len(b.get("spoken", "").split())) for b in beats]
    sum_counts = sum(beat_word_counts)

    timed = []
    if total_words >= n_beats:
        cursor = 0
        for i, b in enumerate(beats):
            if i == n_beats - 1:
                end_idx = total_words - 1
                en = duration
            else:
                share = round(total_words * (beat_word_counts[i] / sum_counts))
                end_idx = min(total_words - (n_beats - i), cursor + max(1, share) - 1)
                en = float(word_timings[end_idx].get("end", 0.8))
            st = float(word_timings[cursor].get("start", 0.0))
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
    m = re.search(r"\x60\x60\x60(?:html)?\s*(<!DOCTYPE[\s\S]*?</html>)\s*\x60\x60\x60", raw, re.I)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"(<!DOCTYPE[\s\S]*?</html>)", raw, re.I)
    if m2:
        return m2.group(1).strip()
    return raw.strip()


def review_frames_visually(plan, frame_paths):
    existing = [str(p) for p in frame_paths if os.path.exists(p)]
    if not existing:
        return None
    prompt = f"""You are a senior animation director visually inspecting 4 rendered frames from a 1080x1920 YouTube Short (start, 25%, 55%, near end).
TITLE: {plan.get('title', '')}
TOPIC: {plan.get('topic', '')}
STYLE: {plan.get('visual_style', '')}

Inspect these 4 screenshots critically:
1. Are the backgrounds rich, layered, and specific to THIS story (NOT plain/empty gradients or generic bare boxes)?
2. Are the characters well-proportioned and expressive?
3. Is there ZERO top loading/progress bar, are captions legible inside safe margins, and does the final frame show "FOLLOW FOR PART 2"?

If all 3 pass, reply with EXACTLY:
LOOKS_GOOD

Otherwise, start with NEEDS_FIX and list 3-5 concrete JavaScript/Three.js/Canvas fixes."""
    try:
        res = call_gemini(prompt, json_mode=False, temperature=0.2, image_paths=existing).strip()
        if res.upper().startswith("LOOKS_GOOD"):
            return None
        return res[-1200:]
    except Exception as e:  # noqa: BLE001
        print(f"[2D] Visual review skipped: {e}", flush=True)
        return None


def _build_mromidev_coder_prompt(plan, beats_json, duration, director_plan, style_guide, feedback_block):
    return f"""Write a complete, self-contained HTML5 + Three.js (r128) file (800-1400 lines) for a 1080x1920 vertical YouTube Short following the mromidev animated shorts style below.

DURATION: {duration:.2f} seconds
TITLE: {plan.get('title', '')}
TIMED SEGMENTS:
{beats_json}

DIRECTOR SCENE PLAN:
{director_plan or "Build rich multi-part 3D environments and expressive animated characters for every beat."}

{style_guide}
{feedback_block}

STRICT TECHNICAL CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>.
2. Viewport 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts (`Anton` + `Poppins`):
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@600;800&display=swap" rel="stylesheet">
3. Load Three.js r128 synchronously via:
   <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
4. DO NOT use plain bare cubes! Build detailed multi-part 3D objects (using Cylinders, Spheres, Cones, Extrude/Lathe/Plane geometries, EdgesGeometry ink outlines, and procedural CanvasTexture details like windows, waves, wood planks, signs, faces, clothes).
5. Build articulated multi-part characters (head, hair, eyes that blink/widen, talking mouth, torso, arms, legs) that walk, gesture, turn, and react continuously.
6. CONTINUOUS 30FPS `window.__setTime(t)` (NO requestAnimationFrame, NO Math.random inside `__setTime`):
  - Smoothly interpolate camera `position` and `lookAt` across the 3D world using `t` and segment progress `p`.
  - Animate characters, waves, lights, particles, and props every frame.
  - Call `renderer.render(scene, camera)` and update `#headline` and `#caption` inside safe margins (`top: 160px..1540px`, bottom 360px clear).
  - NO top loading/progress bar!
  - During the final 2.0 seconds (`t > {duration:.2f} - 2.0`), display a bold `"FOLLOW FOR PART 2"` end card.
7. ZERO external images (`<img>` or external texture URLs)."""


def generate_scene_code(plan, timed_beats, duration, style, err_feedback=None):
    visual_style = plan.get("visual_style") or _resolve_style(style, "bxfmJLSHLCg")
    beats_json = json.dumps(timed_beats, indent=2)

    mromidev_notes = ""
    if visual_style == "mromidev":
        style_bible = _fetch_text(MROMIDEV_STYLE_URL, max_chars=16000)
        skill_doc = _fetch_text(MROMIDEV_SKILL_URL, max_chars=12000)
        mromidev_notes = f"{style_bible}\n\n{skill_doc}".strip()
        print(f"[2D] mromidev docs loaded: {len(mromidev_notes)} chars", flush=True)

    director_plan = ""
    if not err_feedback:
        dir_prompt = f"""You are an animation director planning every visual detail for a {duration:.1f}s vertical YouTube Short.
Title: {plan.get('title', '')}
Style: {visual_style} ({STYLES[visual_style]})
Beats:
{beats_json}

Plan a rich, flowing visual story (NO PowerPoint crossfades, NO generic empty rooms):
- Custom story-specific layered environments (background sky/depth, midground architecture/furniture/props, foreground framing).
- When areas are connected (e.g. room -> doorway -> hallway -> street), lay them out continuously so the character walks and the camera pans smoothly across them; only cut cleanly when jumping to a totally different location.
- Expressive characters with continuous movement, lighting shifts, and story props.
Keep it concrete and under 500 words."""
        try:
            director_plan = call_gemini(dir_prompt, json_mode=False, temperature=0.7)
        except Exception as e:  # noqa: BLE001
            print(f"[2D] Director pass skipped: {e}", flush=True)

    feedback_block = (
        f"\nPREVIOUS ATTEMPT HAD THESE ISSUES — FIX ALL OF THEM:\n{err_feedback}\n"
        if err_feedback
        else ""
    )

    if visual_style == "mromidev":
        full_guide = (
            f"FULL MROMIDEV STYLE BIBLE & SKILL:\n{mromidev_notes}"
            if mromidev_notes
            else MROMIDEV_COMPACT_GUIDE
        )
        coder_prompt = _build_mromidev_coder_prompt(
            plan, beats_json, duration, director_plan, full_guide, feedback_block
        )
        compact_coder_prompt = _build_mromidev_coder_prompt(
            plan, beats_json, duration, director_plan, MROMIDEV_COMPACT_GUIDE, feedback_block
        )
    else:
        coder_prompt = f"""Write a complete, self-contained HTML5 Canvas 2D animation file (600-1000 lines) for a 1080x1920 vertical YouTube Short in the `bxfmJLSHLCg` continuous 30fps cartoon storytelling style.

DURATION: {duration:.2f} seconds
TITLE: {plan.get('title', '')}
TIMED SEGMENTS:
{beats_json}

DIRECTOR SCENE PLAN:
{director_plan or "Build rich custom painted 2D cartoon scenes and expressive characters for every beat."}
{feedback_block}

STRICT VISUAL & TECHNICAL CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>.
2. Viewport 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts (`Anton` + `Poppins`):
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@600;800&display=swap" rel="stylesheet">
3. Use a single `<canvas id="stage" width="1080" height="1920"></canvas>` and include this 2D character & HUD toolkit inside your `<script>` (DO NOT draw any top loading/progress bar; `drawHUD` already handles headlines, captions, and the `"FOLLOW FOR PART 2"` end screen):

--- JS HELPER START ---
{CANVAS_2D_HELPER_JS}
--- JS HELPER END ---

4. PAINT CUSTOM STORY-SPECIFIC LAYERED WORLDS (NO generic empty rooms, NO PowerPoint crossfades):
   - Write custom Canvas drawing functions for THIS exact story with 3 depth layers:
     (a) distant sky/horizon/backdrop, (b) midground architecture, walls, windows, furniture, trees, or street details with bold `#1a1a1a` ink outlines and dramatic lighting, (c) foreground framing silhouettes & atmosphere.
   - Connect related areas side-by-side along a continuous `worldX` so the character walks and the camera pans smoothly across them; only do a clean cut when the story jumps to a totally separate location.
5. CONTINUOUS 30FPS `window.__setTime(t)` (NO requestAnimationFrame, NO Math.random inside `__setTime`).
   - Switch active beat strictly using `BEATS[i].start` and `BEATS[i].end` so visuals stay 100% synced with the voice.
   - Call `drawHUD(ctx, t, DUR, b.headline || "", b.spoken || "")` at the end of every frame.
6. ZERO external images (`<img>` with http URLs)."""
        compact_coder_prompt = None

    raw = call_gemini(
        coder_prompt, json_mode=False, temperature=0.35, compact_prompt=compact_coder_prompt
    )
    html = _clean_html(raw)
    if "window.__setTime" not in html:
        raise RuntimeError("Generated HTML missing window.__setTime")
    return html


def build_html(plan, timed_beats, words, duration, scene_code):
    return scene_code


def build_fallback_html(plan, timed_beats, duration, style):
    beats_json = json.dumps(timed_beats)
    dur_str = f"{duration:.2f}"
    template = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@600;800&display=swap" rel="stylesheet">
<style>
  html, body { margin: 0; padding: 0; width: 1080px; height: 1920px; overflow: hidden; background: #070b14; }
  canvas { display: block; width: 1080px; height: 1920px; }
</style>
</head>
<body>
<canvas id="stage" width="1080" height="1920"></canvas>
<script>
__HELPER__
const BEATS = __BEATS__;
const DUR = __DUR__;
const ctx = document.getElementById("stage").getContext("2d");

window.__setTime = function(t) {
  let idx = 0;
  for (let i = 0; i < BEATS.length; i++) {
    if (t >= BEATS[i].start) idx = i;
  }
  const b = BEATS[idx] || { start: 0, end: DUR, headline: "", spoken: "" };
  const tension = idx / Math.max(1, BEATS.length - 1);

  const bg = ctx.createLinearGradient(0, 0, 0, 1920);
  bg.addColorStop(0, "#0b1120");
  bg.addColorStop(1, "#05070e");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 1080, 1920);

  ctx.save();
  const panX = -t * 45;
  ctx.translate(panX % 400, 0);
  ctx.fillStyle = "#111827";
  ctx.fillRect(-400, 1260, 2000, 700);
  ctx.restore();

  drawChar(ctx, {
    x: lerp(360, 520, tension),
    y: 1320,
    scale: 1.08,
    facing: 1,
    t: t,
    mood: tension > 0.6 ? "terrified" : (tension > 0.3 ? "worried" : "talking"),
    armPose: tension < 0.4 ? "phone" : "idle",
    walk: t * 0.35
  });

  drawAtmosphere(ctx, t, "dust");
  drawHUD(ctx, t, DUR, b.headline || "", b.spoken || "");
};
</script>
</body>
</html>"""
    return (
        template.replace("__HELPER__", CANVAS_2D_HELPER_JS)
        .replace("__BEATS__", beats_json)
        .replace("__DUR__", dur_str)
    )
