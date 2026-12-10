import base64
import json
import os
import re
import time
import requests
from pipeline import config

ROBLOX_HELPER_JS = r"""
function _makeFaceTex(skin, mood) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const x = c.getContext('2d');
  x.fillStyle = skin || '#f0c8a0';
  x.fillRect(0, 0, 256, 256);
  x.fillStyle = '#141418';
  const wide = mood === 'shocked' || mood === 'terrified' || mood === 'scared' || mood === 'panic';
  x.beginPath(); x.ellipse(84, 112, wide ? 14 : 11, wide ? 20 : 15, 0, 0, Math.PI * 2); x.fill();
  x.beginPath(); x.ellipse(172, 112, wide ? 14 : 11, wide ? 20 : 15, 0, 0, Math.PI * 2); x.fill();
  x.fillStyle = '#ffffff';
  x.beginPath(); x.arc(80, 106, 4, 0, Math.PI * 2); x.fill();
  x.beginPath(); x.arc(168, 106, 4, 0, Math.PI * 2); x.fill();
  x.strokeStyle = '#141418'; x.lineWidth = 9; x.lineCap = 'round';
  if (mood === 'angry' || mood === 'determined' || mood === 'powerful') {
    x.beginPath(); x.moveTo(62, 82); x.lineTo(104, 94); x.stroke();
    x.beginPath(); x.moveTo(194, 82); x.lineTo(152, 94); x.stroke();
  } else if (mood === 'worried' || mood === 'sad' || mood === 'scared') {
    x.beginPath(); x.moveTo(62, 94); x.lineTo(104, 82); x.stroke();
    x.beginPath(); x.moveTo(194, 94); x.lineTo(152, 82); x.stroke();
  }
  x.beginPath();
  if (wide || mood === 'shouting') {
    x.fillStyle = '#141418';
    x.ellipse(128, 178, 22, 26, 0, 0, Math.PI * 2); x.fill();
  } else if (mood === 'happy' || mood === 'excited' || mood === 'laugh' || mood === 'smug') {
    x.arc(128, 158, 34, 0.2, Math.PI - 0.2); x.stroke();
  } else if (mood === 'sad' || mood === 'crying' || mood === 'worried') {
    x.arc(128, 192, 28, Math.PI + 0.3, -0.3); x.stroke();
  } else {
    x.moveTo(102, 174); x.lineTo(154, 174); x.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

function _makePendantTex() {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 96;
  const x = c.getContext('2d');
  x.fillStyle = '#12141c'; x.fillRect(0, 0, 256, 96);
  x.strokeStyle = '#eef4ff'; x.lineWidth = 8; x.strokeRect(4, 4, 248, 88);
  x.fillStyle = '#f5faff'; x.font = 'bold 40px Anton, Impact, sans-serif';
  x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText('CURIOSITY', 128, 50);
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

function makeRobloxChar(opts) {
  const o = opts || {};
  const isHero = o.role === 'hero';
  const skin = isHero ? '#f0c8a0' : (o.skin || '#e8b890');
  const shirt = isHero ? '#141418' : (o.shirt || '#3b82f6');
  const pants = isHero ? '#0f0f12' : (o.pants || '#1e293b');
  const hair = isHero ? '#16120f' : (o.hair || '#2a1a10');
  const shoes = isHero ? '#f6f6f6' : (o.shoes || '#e2e8f0');
  const mood = o.mood || 'neutral';

  const g = new THREE.Group();
  const mat = (col, em) => new THREE.MeshStandardMaterial({ color: col, roughness: 0.45, metalness: 0.08, emissive: em || '#000000', emissiveIntensity: em ? 1.4 : 0 });

  const lLegP = new THREE.Group(); lLegP.position.set(-0.32, 1.35, 0);
  const rLegP = new THREE.Group(); rLegP.position.set(0.32, 1.35, 0);
  const legGeo = new THREE.BoxGeometry(0.54, 1.25, 0.56);
  const shoeGeo = new THREE.BoxGeometry(0.58, 0.24, 0.68);
  const lLeg = new THREE.Mesh(legGeo, mat(pants)); lLeg.position.y = -0.62; lLeg.castShadow = true;
  const rLeg = new THREE.Mesh(legGeo, mat(pants)); rLeg.position.y = -0.62; rLeg.castShadow = true;
  const lShoe = new THREE.Mesh(shoeGeo, mat(shoes)); lShoe.position.set(0, -1.23, 0.05);
  const rShoe = new THREE.Mesh(shoeGeo, mat(shoes)); rShoe.position.set(0, -1.23, 0.05);
  lLegP.add(lLeg, lShoe); rLegP.add(rLeg, rShoe);

  const torso = new THREE.Mesh(new THREE.BoxGeometry(1.24, 1.38, 0.66), mat(shirt));
  torso.position.y = 2.04; torso.castShadow = true;

  const lArmP = new THREE.Group(); lArmP.position.set(-0.92, 2.66, 0);
  const rArmP = new THREE.Group(); rArmP.position.set(0.92, 2.66, 0);
  const armGeo = new THREE.BoxGeometry(0.52, 1.08, 0.52);
  const handGeo = new THREE.BoxGeometry(0.48, 0.28, 0.48);
  const lArm = new THREE.Mesh(armGeo, mat(shirt)); lArm.position.y = -0.52; lArm.castShadow = true;
  const rArm = new THREE.Mesh(armGeo, mat(shirt)); rArm.position.y = -0.52; rArm.castShadow = true;
  const lHand = new THREE.Mesh(handGeo, mat(skin)); lHand.position.y = -1.16;
  const rHand = new THREE.Mesh(handGeo, mat(skin)); rHand.position.y = -1.16;
  lArmP.add(lArm, lHand); rArmP.add(rArm, rHand);

  const headP = new THREE.Group(); headP.position.set(0, 3.22, 0);
  const skinMat = mat(skin);
  const faceMat = new THREE.MeshStandardMaterial({ map: _makeFaceTex(skin, mood), roughness: 0.45 });
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.96, 0.96), [skinMat, skinMat, skinMat, skinMat, faceMat, skinMat]);
  head.castShadow = true;
  const hairTop = new THREE.Mesh(new THREE.BoxGeometry(1.04, 0.28, 1.04), mat(hair));
  hairTop.position.set(0, 0.44, -0.02);
  headP.add(head, hairTop);

  if (isHero) {
    const chain = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.035, 6, 18, Math.PI), mat('#eef4ff', '#eef4ff'));
    chain.position.set(0, 2.52, 0.34); chain.rotation.z = Math.PI;
    const plate = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.24, 0.06), new THREE.MeshBasicMaterial({ map: _makePendantTex() }));
    plate.position.set(0, 2.18, 0.36);
    const watchGeo = new THREE.BoxGeometry(0.56, 0.14, 0.56);
    const lw = new THREE.Mesh(watchGeo, mat('#ffffff', '#dbeafe')); lw.position.y = -0.98;
    const rw = new THREE.Mesh(watchGeo, mat('#ffffff', '#dbeafe')); rw.position.y = -0.98;
    lArmP.add(lw); rArmP.add(rw);
    g.add(chain, plate);
  }

  let aura = null;
  if (o.auraColor) {
    aura = new THREE.Group();
    for (let i = 0; i < 8; i++) {
      const cube = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.22, 0.22), mat(o.auraColor, o.auraColor));
      cube.userData.idx = i;
      aura.add(cube);
    }
    g.add(aura);
  }

  g.add(lLegP, rLegP, torso, lArmP, rArmP, headP);
  g.userData = { lLegP, rLegP, lArmP, rArmP, headP, torso, aura, auraColor: o.auraColor || null };
  return g;
}

function animateRobloxChar(ch, action, t) {
  if (!ch || !ch.userData) return;
  const { lLegP, rLegP, lArmP, rArmP, headP, torso, aura } = ch.userData;
  const breathe = Math.sin(t * 2.8) * 0.025;
  lLegP.rotation.set(0, 0, 0); rLegP.rotation.set(0, 0, 0);
  lArmP.rotation.set(0, 0, 0); rArmP.rotation.set(0, 0, 0);
  headP.rotation.set(breathe * 1.2, Math.sin(t * 1.5) * 0.14, 0);
  if (torso) torso.scale.y = 1 + breathe * 0.5;

  if (action === 'walk' || action === 'run') {
    const sp = action === 'run' ? 10 : 6;
    const amp = action === 'run' ? 0.75 : 0.45;
    const s = Math.sin(t * sp) * amp;
    lLegP.rotation.x = s; rLegP.rotation.x = -s;
    lArmP.rotation.x = -s; rArmP.rotation.x = s;
    headP.position.y = 3.22 + Math.abs(Math.sin(t * sp)) * 0.08;
  } else if (action === 'shock' || action === 'scared' || action === 'cheer') {
    const sh = Math.sin(t * 18) * 0.08;
    lArmP.rotation.x = -2.2 + sh; rArmP.rotation.x = -2.2 - sh;
    lArmP.rotation.z = 0.25 + Math.sin(t * 6) * 0.08; rArmP.rotation.z = -0.25 - Math.sin(t * 6) * 0.08;
    headP.rotation.y = Math.sin(t * 12) * 0.18;
  } else if (action === 'point') {
    rArmP.rotation.x = -1.55 + Math.sin(t * 4) * 0.08;
    lArmP.rotation.z = 0.12 + breathe;
  } else if (action === 'talk') {
    rArmP.rotation.x = -0.6 - 0.35 * Math.abs(Math.sin(t * 4));
    lArmP.rotation.x = -0.3 - 0.25 * Math.abs(Math.cos(t * 3.5));
    headP.rotation.x = Math.sin(t * 5) * 0.09;
  } else if (action === 'float') {
    lArmP.rotation.z = 0.5 + 0.15 * Math.sin(t * 3);
    rArmP.rotation.z = -0.5 - 0.15 * Math.sin(t * 3);
    lLegP.rotation.x = 0.15 * Math.sin(t * 2.5);
    rLegP.rotation.x = -0.15 * Math.sin(t * 2.5);
  } else {
    lArmP.rotation.z = 0.08 + 0.05 * Math.sin(t * 2.2);
    rArmP.rotation.z = -0.08 - 0.05 * Math.sin(t * 2.2);
  }
  if (aura) {
    aura.children.forEach((c, i) => {
      const a = t * 2.6 + i * (Math.PI * 2 / 8);
      c.position.set(Math.cos(a) * 1.45, 1.2 + (i % 4) * 0.65 + 0.25 * Math.sin(t * 4 + i), Math.sin(a) * 1.45);
      c.rotation.set(t * 2 + i, t * 1.5, 0);
    });
  }
}
"""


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


def _call_single_model(provider, model, prompt, temperature=0.4, image_paths=None):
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
        r = requests.post(url, json=body, timeout=120)
        if r.ok:
            data = r.json()
            cands = data.get("candidates") or []
            if not cands:
                return None, f"Gemini ({model}) returned no candidates: {r.text[:250]}", True, False
            cand = cands[0]
            parts_out = (cand.get("content") or {}).get("parts") or []
            txt = "".join(p.get("text", "") for p in parts_out if isinstance(p, dict))
            if not txt:
                return None, f"Gemini ({model}) returned empty text (finishReason={cand.get('finishReason')})", True, False
            truncated = cand.get("finishReason") == "MAX_TOKENS"
            return txt, None, False, truncated
        retryable = r.status_code in (429, 500, 502, 503, 504)
        return None, f"Gemini ({model}) {r.status_code}: {r.text[:250]}", retryable, False

    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not gh_token:
        return None, "GITHUB_TOKEN is missing", False, False
    if image_paths and "deepseek" in model.lower():
        return None, f"GitHub Models ({model}) does not support image inputs", False, False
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
    r = requests.post(url, headers=headers, json=body, timeout=120)
    if r.ok:
        body_txt = (r.text or "").strip()
        if not body_txt:
            return None, f"GitHub Models ({model}) {r.status_code}: empty response body", True, False
        if body_txt == "OK":
            return None, f"GitHub Models ({model}) {r.status_code}: returned plain 'OK' (unavailable)", False, False
        try:
            choice = r.json()["choices"][0]
            txt = choice["message"]["content"]
        except Exception as e:  # noqa: BLE001
            return None, f"GitHub Models ({model}) {r.status_code}: invalid JSON ({e}): {body_txt[:200]}", True, False
        truncated = choice.get("finish_reason") == "length"
        return txt, None, False, truncated
    retryable = r.status_code in (429, 500, 502, 503, 504)
    return None, f"GitHub Models ({model}) {r.status_code}: {r.text[:250] or '<empty body>'}", retryable, False


def _call_gemini(prompt, temperature=0.4, image_paths=None):
    chain = _build_model_chain()
    last_err = "No AI models available"
    for provider, model in chain:
        for attempt in range(2):
            try:
                txt, err, retryable, truncated = _call_single_model(
                    provider, model, prompt, temperature=temperature, image_paths=image_paths
                )
                if txt is not None:
                    print(f"[3D-Custom] AI ok via {provider}:{model} (truncated={truncated})", flush=True)
                    if truncated:
                        print(f"[3D-Custom] Partial output received from {model}; handing to next model to finish", flush=True)
                        last_err = f"{model} truncated mid-output"
                        prompt = (
                            "The previous AI cut off halfway through generating this response. "
                            "Complete and fix it cleanly without losing what was already written:\n\n"
                            + txt
                        )
                        break
                    return txt
                last_err = err or last_err
                print(f"[3D-Custom] {last_err}", flush=True)
                if not retryable or attempt == 1:
                    break
                wait_sec = 65 if "429" in last_err else 15
                print(f"[3D-Custom] Waiting {wait_sec}s before retrying {model}...", flush=True)
                time.sleep(wait_sec)
            except Exception as e:  # noqa: BLE001
                last_err = f"{provider}:{model} request error: {e}"
                print(f"[3D-Custom] {last_err}", flush=True)
                if attempt == 0:
                    time.sleep(15)
    raise RuntimeError(last_err)


def _clean_html(raw):
    m = re.search(r"\x60\x60\x60(?:html)?\s*((?:<!DOCTYPE|<html)[\s\S]*?</html>)\s*\x60\x60\x60", raw, re.I)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"((?:<!DOCTYPE|<html)[\s\S]*?</html>)", raw, re.I)
    if m2:
        return m2.group(1).strip()
    cleaned = re.sub(r"^\s*\x60\x60\x60(?:html)?\s*", "", raw.strip(), flags=re.I)
    cleaned = re.sub(r"\s*\x60\x60\x60\s*$", "", cleaned)
    return cleaned.strip()


def review_frames_visually(plan, frame_paths):
    existing = [str(p) for p in frame_paths if os.path.exists(p)]
    if not existing:
        return None
    prompt = f"""You are a senior 3D director visually inspecting 4 rendered frames from a 1080x1920 vertical Roblox-style 3D Short.
TITLE: {plan.get('title', '')}
TOPIC: {plan.get('topic', '')}

Check these 4 screenshots strictly against these failure modes:
1. EXTREME ZOOM / BAD FRAMING: Is the camera zoomed too close into a character's face/torso so the surrounding 3D world isn't visible? (Camera MUST stay pulled back 8-14 units showing full characters + environment.)
2. POWERPOINT / DISCONNECTED: Do the frames look like empty floating props instead of a connected, story-relevant 3D environment?
3. TEXT / HUD: Is any text overlapping or clipped?

If all 4 frames have wide/medium framing (full character + rich 3D world visible) and match the story, reply with EXACTLY:
LOOKS_GOOD

Otherwise, start with NEEDS_FIX and list 3-5 exact Three.js code fixes (e.g., pull camera distance out to +10..+14 units, add missing story props, fix character positions)."""
    try:
        res = _call_gemini(prompt, temperature=0.2, image_paths=existing).strip()
        if res.upper().startswith("LOOKS_GOOD"):
            return None
        return res[-1200:]
    except Exception as e:  # noqa: BLE001
        print(f"[3D-Custom] Visual review skipped: {e}", flush=True)
        return None


def generate_3d_html(plan, timed_beats, words, duration, err_feedback=None):
    beats_json = json.dumps(timed_beats, indent=2)
    words_json = json.dumps(words)
    title_lines = json.dumps(plan.get("title_lines") or [plan.get("title", "")[:22]])

    director_plan = ""
    if not err_feedback:
        dir_prompt = f"""You are a 3D Three.js director designing ONE CONTINUOUS, CONNECTED 3D world (NOT isolated slide cuts!) for this {duration:.1f}s Short.
Title: {plan.get('title', '')}
Script: {plan.get('script', '')}
Beats:
{beats_json}

Design a continuous 3D journey along a connected world (e.g., bedroom/house -> doorway -> street -> town square / portals / meteor sky, or a connected path from z=10 to z=-70):
1. Connected 3D sets & story-specific props (buildings, streetlamps, trees, doors, portals, meteors, signs) that stay in the world rather than popping in/out as isolated rooms.
2. How the hero (`role: 'hero'`) and other characters physically walk/run/move from zone to zone across `t = 0..{duration:.1f}s`, with smooth animations.
3. Pulled-back continuous tracking camera (`8-14` units away from hero, `fov: 55`, showing full body + world — NEVER extreme close-ups).
Keep it concrete and under 500 words."""
        try:
            director_plan = _call_gemini(dir_prompt, temperature=0.7)
        except Exception as e:  # noqa: BLE001
            print(f"[3D-Custom] Director pass skipped: {e}", flush=True)

    current_feedback = err_feedback
    last_err = None
    for attempt in range(2):
        feedback_block = (
            f"\nPREVIOUS ATTEMPT FAILED VALIDATION — FIX THIS ERROR:\n{current_feedback}\n"
            if current_feedback
            else ""
        )

        coder_prompt = f"""Write a complete, self-contained HTML5 + Three.js (r128) file (750-1200 lines) that renders ONE CONTINUOUS, CONNECTED Roblox-style 3D world for this 1080x1920 vertical YouTube Short.

DURATION: {duration:.2f} seconds
TITLE LINES: {title_lines}
TIMED BEATS:
{beats_json}
WORDS:
{words_json}

CONTINUOUS 3D WORLD PLAN:
{director_plan or "Build one continuous connected 3D world where the hero walks/runs through connected zones and story events unfold smoothly."}
{feedback_block}

STRICT TECHNICAL & FRAMING CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>.
2. Viewport 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts:
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@700;900&display=swap" rel="stylesheet">
3. Load Three.js r128 synchronously:
   <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
4. Create `renderer = new THREE.WebGLRenderer({{ antialias: true, preserveDrawingBuffer: true }})`, size 1080x1920, shadowMap enabled, ACESFilmicToneMapping, and `camera = new THREE.PerspectiveCamera(55, 1080 / 1920, 0.1, 300)`. Use warm HemisphereLight + DirectionalLight + subtle fog.
5. INCLUDE THIS EXACT LOCKED ROBLOX CHARACTER HELPER IN YOUR `<script>` (do NOT rewrite it—use `makeRobloxChar({{ role: 'hero', ... }})` for the hero and extras, and call `animateRobloxChar(ch, action, t)` inside `window.__setTime(t)`):
{ROBLOX_HELPER_JS}
6. NO POWERPOINT SLIDE CUTS:
- DO NOT toggle `group.visible = (i === idx)` to swap isolated rooms every 2 seconds!
  - Build ONE continuous connected 3D world (ground, road/path, buildings, rooms with open doorways/windows, streetlamps, trees, portals, meteors, 3D signs) so the hero and camera travel continuously through the world as the story progresses.
7. PULLED-BACK CAMERA & CONTINUOUS 30FPS `window.__setTime = function(t) {{ ... }}` (NO requestAnimationFrame, NO Math.random() inside `__setTime`):
- Embed `const BEATS = {beats_json}; const WORDS = {words_json}; const TITLE_LINES = {title_lines}; const DUR = {duration:.2f};`
  - Interpolate hero & character positions, rotations, doors, meteors, portals, and lights **smoothly across total time `t`** (not jumping abruptly between beats).
  - CAMERA RULE: ALWAYS keep `camera.position` **8 to 15 units away** from the hero (`y = 3.5..7.5`, slight orbit/tracking behind or beside the hero) looking at `(hero.position.x, hero.position.y + 1.8, hero.position.z - 2)`. NEVER zoom within 5 units of a character's face/chest!
  - Call `animateRobloxChar(...)` on every character, then `renderer.render(scene, camera)`.
  - Update HTML HUD overlay:
    - `#title` showing `TITLE_LINES` during `t < 2.2`
    - `#caption` showing the active word from `WORDS` in bold uppercase `Anton` (86px white with black outline, centered at `bottom: 420px`)
    - `#end` showing `FOLLOW FOR PART 2` during `t > DUR - 2.0`
8. ZERO external images (`<img>` or external textures)."""

        raw = _call_gemini(coder_prompt, temperature=0.35)
        html = _clean_html(raw)
        if "window.__setTime" in html and "THREE" in html:
            return html
        last_err = "Generated 3D HTML missing THREE or window.__setTime"
        print(f"[3D-Custom] Attempt {attempt + 1} failed: {last_err}", flush=True)
        current_feedback = (
            "Your previous HTML output was missing Three.js (`THREE`) or `window.__setTime = function(t)`. "
            "Output a complete <!DOCTYPE html>...</html> document with Three.js r128 and window.__setTime(t)."
        )
    raise RuntimeError(last_err)
