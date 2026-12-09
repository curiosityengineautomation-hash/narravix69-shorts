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
  const mat = (col, em) => new THREE.MeshStandardMaterial({ color: col, roughness: 0.55, metalness: 0.1, emissive: em || '#000000', emissiveIntensity: em ? 1.4 : 0 });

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
  const faceMat = new THREE.MeshStandardMaterial({ map: _makeFaceTex(skin, mood), roughness: 0.5 });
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


def _call_single_model(provider, model, prompt, temperature=0.4):
    if provider == "gemini":
        if not config.GEMINI_API_KEY:
            return None, "GEMINI_API_KEY is missing", False, False
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={config.GEMINI_API_KEY}"
        )
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        r = requests.post(url, json=body, timeout=120)
        if r.ok:
            cand = r.json()["candidates"][0]
            txt = cand["content"]["parts"][0]["text"]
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
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }
    r = requests.post(url, headers=headers, json=body, timeout=120)
    if r.ok:
        choice = r.json()["choices"][0]
        txt = choice["message"]["content"]
        truncated = choice.get("finish_reason") == "length"
        return txt, None, False, truncated
    retryable = r.status_code in (429, 500, 502, 503, 504)
    return None, f"GitHub Models ({model}) {r.status_code}: {r.text[:250]}", retryable, False


def _call_gemini(prompt, temperature=0.4):
    chain = _build_model_chain()
    last_err = "No AI models available"
    for provider, model in chain:
        for attempt in range(2):
            try:
                txt, err, retryable, truncated = _call_single_model(
                    provider, model, prompt, temperature=temperature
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
    m = re.search(r"\x60\x60\x60(?:html)?\s*(<!DOCTYPE[\s\S]*?</html>)\s*\x60\x60\x60", raw, re.I)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"(<!DOCTYPE[\s\S]*?</html>)", raw, re.I)
    if m2:
        return m2.group(1).strip()
    return raw.strip()


def generate_3d_html(plan, timed_beats, words, duration, err_feedback=None):
    beats_json = json.dumps(timed_beats, indent=2)
    words_json = json.dumps(words)
    title_lines = json.dumps(plan.get("title_lines") or [plan.get("title", "")[:22]])

    director_plan = ""
    if not err_feedback:
        dir_prompt = f"""You are a 3D Three.js director designing custom Roblox-style 3D scenes for EVERY sentence of this Short.
Title: {plan.get('title', '')}
Script: {plan.get('script', '')}
Beats:
{beats_json}

For each beat (0 to {len(timed_beats)-1}), specify:
1. Unique 3D environment built for THAT exact sentence (sky/fog color, floor, walls/buildings/trees/portals/streetlamps/desks/meteors).
2. Roblox characters present (hero with `role: 'hero'`, plus extras/bullies), start -> end positions (`x0 -> x1`, `z0 -> z1`), and actions (walk, run, shock, point, float, cheer, talk).
3. Specific 3D props/effects (superpower auraColor, 4 colored doors, 3D signs with text, meteor rocks, cars, lasers).
4. Continuous 30fps camera movement (`startPos -> endPos` + `lookAt` orbit/dolly push-in/tracking shot — NEVER a static camera).

Keep it concrete and under 500 words."""
        try:
            director_plan = _call_gemini(dir_prompt, temperature=0.7)
        except Exception as e:  # noqa: BLE001
            print(f"[3D-Custom] Director pass skipped: {e}", flush=True)

    feedback_block = (
        f"\nPREVIOUS ATTEMPT FAILED VALIDATION — FIX THIS ERROR:\n{err_feedback}\n"
        if err_feedback
        else ""
    )

    coder_prompt = f"""Write a complete, self-contained HTML5 + Three.js (r128) file (550-850 lines) that renders custom, script-specific Roblox-style 3D scenes for this 1080x1920 vertical YouTube Short.

DURATION: {duration:.2f} seconds
TITLE LINES: {title_lines}
TIMED BEATS:
{beats_json}
WORDS:
{words_json}

3D SCENE PLAN:
{director_plan or "Build a distinct custom 3D set for each beat matching the script, with Roblox blocky characters, dynamic lighting, and gliding camera."}
{feedback_block}

STRICT TECHNICAL CONTRACT:
1. Output ONLY raw HTML starting with <!DOCTYPE html> and ending with </html>.
2. Viewport 1080x1920 (`overflow: hidden; margin: 0;`). Include Google Fonts:
   <link href="https://fonts.googleapis.com/css2?family=Anton&family=Poppins:wght@700;900&display=swap" rel="stylesheet">
3. Load Three.js r128 synchronously:
   <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
4. Create `renderer = new THREE.WebGLRenderer({{ antialias: true, preserveDrawingBuffer: true }})`, size 1080x1920, shadowMap enabled, ACESFilmicToneMapping.
5. INCLUDE THIS EXACT LOCKED ROBLOX CHARACTER HELPER IN YOUR `<script>` (do NOT rewrite it—use `makeRobloxChar({{ role: 'hero', ... }})` for the hero and extras, and call `animateRobloxChar(ch, action, t)` inside `window.__setTime(t)`):
{ROBLOX_HELPER_JS}
6. Build DISTINCT `THREE.Group` sets (`group.visible = (i === idx)`) so EVERY beat shows a **different custom 3D environment** matched to that exact sentence (bedroom, dark street with green streetlamp, schoolyard with bully aura, 4 glowing doors, meteor city, etc.) — NOT one static room!
7. CONTINUOUS 30FPS `window.__setTime = function(t) {{ ... }}` (NO requestAnimationFrame loop, NO Math.random() inside `__setTime`):
- Embed `const BEATS = {beats_json}; const WORDS = {words_json}; const TITLE_LINES = {title_lines}; const DUR = {duration:.2f};`
  - Find active beat `idx` and smooth progress `p` (0..1). Show only that beat's 3D scene group and update background sky & fog color.
  - ALWAYS interpolate `camera.position` (smooth dolly push-in, orbit, or pan using `p` and `t`) and `camera.lookAt(...)` every single frame — NEVER leave the camera frozen during a beat.
  - ALWAYS interpolate moving characters' `.position` (when walking/running/floating) and animate doors/props/lights smoothly from `p` and `t`, calling `animateRobloxChar(...)` on every character, then `renderer.render(scene, camera)`.
  - Update HTML HUD overlay:
    - `#title` showing `TITLE_LINES` during `t < 2.2`
    - `#caption` showing the active word from `WORDS` in bold uppercase `Anton` (86px white with black outline, centered at `bottom: 420px`)
    - `#end` showing `FOLLOW FOR PART 2` during `t > DUR - 2.0`
8. ZERO external images (`<img>` or external textures)."""

    raw = _call_gemini(coder_prompt, temperature=0.35)
    html = _clean_html(raw)
    if "window.__setTime" not in html or "THREE" not in html:
        raise RuntimeError("Generated 3D HTML missing THREE or window.__setTime")
    return html
