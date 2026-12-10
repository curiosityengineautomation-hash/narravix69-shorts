"""Picks a topic and writes the script + scene plan with the free Gemini API (and GitHub Models backup)."""
import json
import os
import random
import re
import time

import requests

from . import config

STAGES = ["bedroom", "livingroom", "school_hall", "gym", "garage", "kitchen", "shop", "cafeteria", "diner",
          "party_room", "city_day", "city_night", "suburb_night", "suburb_day", "schoolyard", "festival",
          "highway", "red_room", "void",
          "space", "moon_breaks", "earth_ring", "black_hole", "sun_dark", "asteroid", "meteor_city", "tsunami_city",
          "flood_city", "ash_city", "frozen_city", "ring_sky", "blackout_city", "volcano", "deep_ocean", "whale",
          "earth_core", "ocean_impact", "wasteland", "cyber_city", "alien_planet", "lava_cave", "haunted_forest", "portal_room", "sky_island"]
WORLD_HELP = """Science stages (use these for the big moments, the hero watches or survives them):
space (Earth + Moon seen from an orbital deck), moon_breaks (the Moon cracking into chunks), earth_ring (Earth with a
rock/debris ring), black_hole (glowing swirling disk pulling things in), sun_dark (Sun gone black, frozen dark Earth),
asteroid (fiery rock flying at Earth), meteor_city (orange sky, meteors raining on the city), tsunami_city (giant wave
rolling down the street), flood_city (city streets under water), ash_city (gray ash falling, volcano on the horizon),
frozen_city (dark frozen city, snow), ring_sky (huge planetary ring arching over the city), blackout_city (whole city
dark, no power), volcano (erupting supervolcano close up), deep_ocean (sinking into the dark deep sea with glowing
creatures), whale (deep sea with a giant blue whale), earth_core (cut-away of Earth's layers, falling through the core),
ocean_impact (asteroid impact ring spreading across the ocean), wasteland (dead trees, wilted flowers, piles of trash)."""

TOPICS = [
    ("In this town, everyone gets a superpower at thirteen",
     "On your thirteenth birthday, a glowing number appears above your head—and everyone laughs when they see yours is zero.",
     "schoolyard: the school bully unlocks blazing red fire aura and mocks you; alley: your tiny glitching spark suddenly turns into glowing cyan beams; climax: a meteor warning hits the town and only your hidden power can stop it.",
     "bedroom, schoolyard, school_hall, city_day, meteor_city"),
    ("In this town, never answer the third knock after midnight",
     "Every door in this neighborhood locks at nine PM, and the rulebook on your table has three warnings.",
     "RULE 1: keep your hallway light off; RULE 2: never look out the window when footsteps stop; RULE 3: if someone knocks three times using your voice, hide—because the town siren just went silent.",
     "suburb_night, bedroom, livingroom, blackout_city, red_room"),
    ("Pick one of four worlds before the timer hits zero",
     "Four glowing portals open in your bedroom, and you only get ten seconds to see what is inside each one.",
     "WORLD 1: a bright festival where everyone is rich but nobody can leave; WORLD 2: a frozen city under a giant ringed sky; WORLD 3: deep ocean ruins with glowing whales; WORLD 4: a dark red room where someone is already waiting for you—comment which one you pick.",
     "bedroom, festival, frozen_city, ring_sky, deep_ocean, whale, red_room"),
    ("Pick one of four buttons on your desk",
     "Four colored buttons appear on your kitchen table, and pressing one deletes the other three forever.",
     "BUTTON 1: free cash rains from the sky, but every alarm in the city goes off; BUTTON 2: everyone forgets your mistakes; BUTTON 3: gravity turns off for ten minutes; BUTTON 4: a hidden door opens in the void—which button are you pressing?",
     "kitchen, city_day, suburb_day, space, void"),
    ("In a town where everyone has a visible luck number",
     "You wake up with a zero floating above your head, and everyone on the street crosses to the other side.",
     "morning walk: people with ninety-nine get free coffee and VIP doors; school hall: security blocks you; twist: a meteor warning hits and suddenly zeros are the only ones who survive.",
     "bedroom, suburb_day, diner, school_hall, meteor_city"),
    ("In a world where lying makes your clothes turn bright red",
     "One small white lie at breakfast, and your shirt starts glowing like a traffic light.",
     "school hall: everyone sees who is faking; diner: a friend lies to protect you; night: the whole city is glowing red until someone tells one brutal truth.",
     "kitchen, school_hall, diner, city_night, party_room"),
    ("You have 60 seconds before gravity flips",
     "Everything not tied down is about to fall straight into the sky.",
     "0 sec: chairs float in the bedroom; 20 sec: cars lift off the highway; 45 sec: you grab a doorframe as the clouds rush below you.",
     "bedroom, livingroom, highway, city_day, space"),
    ("Pick one door: 10 million dollars or 10 extra years",
     "Two doors appear in your living room, and you have ten seconds before both vanish forever.",
     "DOOR 1: instant cash rain and a new car, but time speeds up; DOOR 2: a quiet extra decade; twist: a third black door just cracked open behind you.",
     "livingroom, city_day, garage, red_room, void"),
    ("Pick one superpower—each has a hidden catch",
     "You get to pick one power for the next twenty-four hours, but nobody told you the side effect.",
     "POWER 1: read minds in the cafeteria, but you cannot turn it off; POWER 2: pause time, but you still age; POWER 3: teleport anywhere, except you land fifty feet in the air.",
     "school_hall, cafeteria, city_day, space"),
    ("A coin-sized black hole appears on your desk",
     "It's tiny, it weighs as much as Earth, and it's hungry.",
     "desk, room, house pulled in and spaghettified; Earth crushed inward around a marble; twist: the Moon now orbits a black hole the size of a coin.",
     "bedroom, black_hole, space"),
]

OUTFITS = ["hero", "friend", "girl", "villain", "parent", "mom", "teacher", "grandma", "athlete", "worker", "cop", "kid", "astronaut", "ninja", "king", "cyborg"]
ACTIONS = ["idle", "talk", "walk", "run", "point", "cheer", "shock", "scared", "think", "sad", "phone",
           "jump", "punch", "dance", "fall", "lie", "float", "wave", "sit"]
MOODS = ["happy", "excited", "laugh", "neutral", "sad", "crying", "worried", "scared", "terrified", "shocked",
         "angry", "shouting", "smug", "determined", "powerful", "tired", "blank", "panic"]
SHOTS = ["event", "wide", "medium", "low", "ots", "drone", "track", "dutch", "reveal"]
FX = ["rain", "snow", "fire", "smoke", "confetti", "fireworks", "sparkles", "money", "shake"]
PROPS = ["car", "dog", "cash", "box", "jar", "trophy", "tv", "portal", "chest", "crown", "robot"]
LOOKS = ["normal", "gray", "night", "red", "warm", "cold", "dream"]

SYSTEM = f"""You write AND direct gripping, high-retention 45-90 second vertical 3D animated shorts
for the channel Curiosity Engine, in a blocky game-style world. Rotate styles between:
- "superpower_town" ("In this town, when you turn 13..." / underdog power reveal)
- "mystery_rules" ("In this town, never..." / 3 survival rules)
- "pick_one" ("Pick 1 of 4 worlds / doors / buttons / powers")
- "world_twist" ("In a world where..." bizarre rule story)
- "what_if" (mind-bending science & space scenarios)

Return ONLY JSON matching this shape:
{{"format": "superpower_town"|"mystery_rules"|"pick_one"|"world_twist"|"what_if",
  "topic": "short topic label",
  "title": "under 60 characters, curiosity-driven, no hashtags",
  "title_lines": ["2 short lines for the on-screen hook title, max 18 characters each, UPPERCASE"],
  "description": "1-2 sentence post caption that teases the story and asks viewers which option they'd pick",
  "script": "110-160 words, ONE paragraph, present tense, second person (You...)",
  "hashtags": ["6 to 10 hashtags without #, mix of broad (shorts, curiosity, whatif, storytime) and topic tags"],
  "keywords": ["4-8 single words from the script to highlight in the captions"],
  "stamps": ["one short label per sentence with DIGITS, max 14 characters, e.g. LEVEL 0, RULE 1, DOOR 2, 9:05 PM, or empty string"],
  "scenes": [{{"sentence": 0, "stage": one of {STAGES},
              "shots": [2 camera shots from {SHOTS}],
              "characters": [{{"role": "hero"|"other"|"crowd", "outfit": one of {OUTFITS},
                               "mood": one of {MOODS}, "action": one of {ACTIONS}}}],
              "fx": [0-2 effects from {FX}],
              "look": one of {LOOKS},
              "props": [0-2 props from {PROPS}],
              "custom_3d": [
                optional 0-3 custom 3D objects built on the fly to match this exact sentence:
                {{"type": "aura", "target": "hero"|"other", "color": "#rrggbb", "radius": 1.6}}
                | {{"type": "doors_row", "colors": ["#ff3a4a", "#38bdf8", "#ffd24a", "#4ade80"], "open_idx": 0..3 or -1}}
                | {{"type": "sign", "pos": [0, 4.8, -2.5], "text": "SHORT TEXT", "color": "#rrggbb"}}
                | {{"type": "beams", "color": "#rrggbb", "count": 4..8}}
                | {{"type": "box", "pos": [x, y, z], "size": [w, h, d], "color": "#rrggbb", "emit": 0..2.5, "spin": 0..90, "bob": true|false}}
              ]}}]}}

{WORLD_HELP}

Story & Directing rules:
- Quality gate: instant 3-second hook, escalating tension, 11-14 punchy sentences (110-160 words), end on a cliffhanger.
- Write numbers as words in the script; only stamps and custom_3d signs use digits.
- Exactly one scene object per sentence of the script, in order ("sentence" = 0-based index).
- Use "custom_3d" whenever the story needs specific objects not in PROPS: superpower auras ("aura" on hero/other), 4 glowing doors ("doors_row"), rule/level signs ("sign"), energy beams ("beams"), or custom props ("box").
- Keep camera shots pulled back (`wide`, `medium`, `track`, `drone`, `reveal`) so both characters and environment stay visible."""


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


def _call_gemini(prompt):
    chain = _build_model_chain()
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    last = "No AI models available"
    for provider, model in chain:
        for attempt in range(2):
            try:
                if provider == "gemini":
                    if not config.GEMINI_API_KEY:
                        last = "GEMINI_API_KEY is missing"
                        break
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                    body = {
                        "systemInstruction": {"parts": [{"text": SYSTEM}]},
                        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
                    }
                    r = requests.post(url, params={"key": config.GEMINI_API_KEY}, json=body, timeout=120)
                    if r.status_code == 200:
                        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                        print(f"[3D-Script] AI ok via gemini:{model}", flush=True)
                        return _parse_json_safe(text)
                    last = f"{model}: HTTP {r.status_code} {r.text[:200]}"
                    retryable = r.status_code in (429, 500, 502, 503, 504)
                else:
                    if not gh_token:
                        last = "GITHUB_TOKEN is missing"
                        break
                    url = "https://models.github.ai/inference/chat/completions"
                    headers = {"Authorization": f"Bearer {gh_token}", "Content-Type": "application/json"}
                    body = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": SYSTEM},
                            {"role": "user", "content": prompt},
                        ],
                        "response_format": {"type": "json_object"},
                        "temperature": 1.0,
                    }
                    r = requests.post(url, headers=headers, json=body, timeout=120)
                    if r.status_code == 200:
                        if not r.text or not r.text.strip():
                            last = f"GitHub Models ({model}): HTTP 200 empty body"
                            retryable = True
                        else:
                            text = r.json()["choices"][0]["message"]["content"]
                            print(f"[3D-Script] AI ok via github:{model}", flush=True)
                            return _parse_json_safe(text)
                    else:
                        last = f"GitHub Models ({model}): HTTP {r.status_code} {r.text[:200] or '<empty body>'}"
                    retryable = r.status_code in (429, 500, 502, 503, 504)
            except requests.RequestException as e:
                last = f"{provider}:{model}: {type(e).__name__}"
                retryable = True
            except json.JSONDecodeError as e:
                last = f"{provider}:{model}: invalid JSON ({e})"
                retryable = False
            print(f"[3D-Script] {last}", flush=True)
            if not retryable or attempt == 1:
                break
            wait_sec = 65 if "429" in last else 15
            print(f"[3D-Script] Waiting {wait_sec}s before retrying {model}...", flush=True)
            time.sleep(wait_sec)
    raise RuntimeError(last)


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p.strip()]


_NUMS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                       "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_NUMS.update({w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())})
_SCALE = {"hundred": 100, "thousand": 1000, "million": 1000000, "billion": 1000000000}
_SHORT = {1000: "K", 1000000: "M", 1000000000: "B"}


def digits(text):
    out, num, cur, big = [], None, 0, 0
    def flush():
        nonlocal num, cur, big
        if num is not None:
            v = big + cur
            for k in (1000000000, 1000000, 1000):
                if v >= k and v % k == 0:
                    out.append(f"{v // k}{_SHORT[k]}"); break
            else:
                out.append(str(v))
        num, cur, big = None, 0, 0
    for w in re.findall(r"[A-Za-z]+|[^A-Za-z\s]+", str(text)):
        lw = w.lower()
        if lw in _NUMS:
            num = True; cur += _NUMS[lw]
        elif lw in _SCALE and num is not None:
            if lw == "hundred":
                cur = (cur or 1) * 100
            else:
                big += (cur or 1) * _SCALE[lw]; cur = 0
        elif lw == "and" and num is not None:
            continue
        else:
            flush()
            out.append("%" if lw in ("percent", "pct") else w)
    flush()
    txt = " ".join(out).replace(" %", "%").replace("$ ", "$")
    return re.sub(r"\s+", " ", txt).strip()


def _pick(v, allowed, default):
    return v if v in allowed else default


def _clean_hex(c, default="#00f5ff"):
    s = str(c or "").strip()
    return s if re.match(r"^#[0-9a-fA-F]{6}$", s) else default


def _clamp(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except Exception:  # noqa: BLE001
        return default


def _clean_custom_3d(items):
    cleaned = []
    for it in (items or [])[:4]:
        if not isinstance(it, dict):
            continue
        tp = it.get("type")
        if tp == "aura":
            cleaned.append({
                "type": "aura",
                "target": "other" if it.get("target") == "other" else "hero",
                "color": _clean_hex(it.get("color"), "#00f5ff"),
                "radius": _clamp(it.get("radius", 1.6), 0.9, 3.2, 1.6),
            })
        elif tp == "doors_row":
            cols = [_clean_hex(c, "#38bdf8") for c in (it.get("colors") or ["#ff3a4a", "#38bdf8", "#ffd24a", "#4ade80"])[:4]]
            cleaned.append({
                "type": "doors_row",
                "colors": cols,
                "open_idx": int(_clamp(it.get("open_idx", -1), -1, len(cols) - 1, -1)),
            })
        elif tp == "sign":
            pos = it.get("pos") if isinstance(it.get("pos"), list) and len(it["pos"]) >= 3 else [0, 4.8, -2.5]
            cleaned.append({
                "type": "sign",
                "pos": [_clamp(pos[0], -8, 8, 0), _clamp(pos[1], 1.5, 8, 4.8), _clamp(pos[2], -8, 4, -2.5)],
                "text": str(it.get("text", "RULE"))[:18],
                "color": _clean_hex(it.get("color"), "#ffd24a"),
            })
        elif tp == "beams":
            cleaned.append({
                "type": "beams",
                "color": _clean_hex(it.get("color"), "#a855f7"),
                "count": int(_clamp(it.get("count", 5), 2, 8, 5)),
            })
        elif tp == "box":
            pos = it.get("pos") if isinstance(it.get("pos"), list) and len(it["pos"]) >= 3 else [0, 1.5, -2.5]
            size = it.get("size") if isinstance(it.get("size"), list) and len(it["size"]) >= 3 else [1.5, 1.5, 1.5]
            cleaned.append({
                "type": "box",
                "pos": [_clamp(pos[0], -10, 10, 0), _clamp(pos[1], 0.2, 10, 1.5), _clamp(pos[2], -10, 6, -2.5)],
                "size": [_clamp(size[0], 0.2, 10, 1.5), _clamp(size[1], 0.2, 10, 1.5), _clamp(size[2], 0.2, 10, 1.5)],
                "color": _clean_hex(it.get("color"), "#38bdf8"),
                "emit": _clamp(it.get("emit", 0.0), 0.0, 2.8, 0.0),
                "spin": _clamp(it.get("spin", 0.0), -180.0, 180.0, 0.0),
                "bob": bool(it.get("bob", False)),
            })
    return cleaned


def _clean(plan):
    n = len(split_sentences(plan["script"]))
    scenes = {s.get("sentence", i): s for i, s in enumerate(plan.get("scenes", []))}
    fixed, last = [], None
    for i in range(n):
        if scenes.get(i):
            s = dict(scenes[i])
        else:
            s = dict(last or {})
            s["shots"] = ["wide", "track"] if i % 2 else ["medium", "reveal"]
            s["characters"] = [dict(c, action="idle" if c.get("action") in ("lie", "fall") else c.get("action"))
                               for c in (s.get("characters") or [])]
        s["sentence"] = i
        s["stage"] = _pick(s.get("stage"), STAGES, (last or {}).get("stage", "city_day"))
        s["shots"] = [x for x in (s.get("shots") or []) if x in SHOTS][:2] or ["wide", "track"]
        chars = []
        for c in (s.get("characters") or [{"role": "hero"}])[:4]:
            chars.append({"role": _pick(c.get("role"), ["hero", "other", "crowd"], "other"),
                          "outfit": _pick(c.get("outfit"), OUTFITS, "friend"),
                          "mood": _pick(c.get("mood"), MOODS, "neutral"),
                          "action": _pick(c.get("action"), ACTIONS, "idle")})
        if not any(c["role"] == "hero" for c in chars):
            chars.insert(0, {"role": "hero", "outfit": "hero", "mood": "neutral", "action": "talk"})
        for c in chars:
            if c["role"] == "hero":
                c["outfit"] = "hero"
        s["characters"] = chars
        s["fx"] = [x for x in (s.get("fx") or []) if x in FX][:2]
        s["props"] = [x for x in (s.get("props") or []) if x in PROPS][:2]
        s["look"] = _pick(s.get("look"), LOOKS, "normal")
        s["custom_3d"] = _clean_custom_3d(s.get("custom_3d"))
        fixed.append(s)
        last = s
    plan["scenes"] = fixed
    plan["hashtags"] = [h.lstrip("#").replace(" ", "") for h in plan.get("hashtags", []) if h][:10]
    plan["title"] = plan.get("title", "")[:90]
    tl = [str(x).upper()[:22] for x in (plan.get("title_lines") or []) if x][:2]
    plan["title_lines"] = tl or [plan["title"].upper()[:22]]
    plan["keywords"] = [str(k) for k in plan.get("keywords", [])][:8]
    plan["stamps"] = [digits(v).upper()[:16] for v in (plan.get("stamps") or [])][:n]
    plan.pop("hud", None); plan.pop("hud_values", None)
    plan["description"] = str(plan.get("description", ""))[:300]
    return plan


def next_topic(used_topics):
    used = {str(u).strip().lower() for u in used_topics}
    unused = [t for t in TOPICS if t[0].lower() not in used]
    return random.choice(unused) if unused else None


def write_plan(used_topics, fmt=None, series_chain=None):
    custom = config.env("CUSTOM_TOPIC")
    t = None if (custom or series_chain) else next_topic(used_topics)
    if series_chain:
        next_part = max(p.get("part", 1) for p in series_chain) + 1
        recap = "\n\n".join(
            f"PART {p.get('part', 1)} ({p.get('title', '')}):\n{p.get('script', '')}"
            for p in series_chain
        )
        prompt = (
            f"Continue this 3D story series as PART {next_part}:\n{recap}\n\n"
            + (f"Creator direction for Part {next_part}: {custom}\n" if custom else "")
            + f"Keep the exact same characters, world, and rules. Pick up immediately from where Part {next_part - 1} left off, "
            f"escalate with STAGES, PROPS, FX, and custom_3d objects, and include '(Part {next_part})' in the title."
        )
    elif custom:
        prompt = (
            f"Topic / idea from creator: {custom}\n"
            "Turn this into a gripping, visual 3D short using STAGES, PROPS, FX, and custom_3d objects. "
            "Give it a shocking 1-sentence hook, escalating beats, and a cliffhanger or viewer question at the end. "
            "Write the video now."
        )
    elif t:
        name, hook, beats, stages = t
        prompt = (f"Topic: {name}\nHook to open with (first sentence): {hook}\nBeats, in order: {beats}\n"
                  f"Suggested stages: {stages}\nWrite the video now.")
    else:
        recent = "\n".join(f"- {x}" for x in used_topics[-200:])
        style = random.choice([
            'an "In this town, when you turn 13 you get a superpower..." underdog/bully story using custom_3d auras & signs',
            'a "Pick 1 of 4 worlds / doors / buttons / powers" video using custom_3d doors_row',
            'an "In this town, never..." 3-rule horror/survival story using custom_3d signs',
            'an interactive "Survive 60 seconds / Impossible choice" challenge',
            'a mind-bending science or space "What if..." scenario',
        ])
        prompt = (f"Pick a fresh {style} (a shocking hook, escalating visual beats, and a cliffhanger or viewer question at the end). "
                  f"Do NOT repeat any of these:\n{recent}\nWrite the video now.")
    err = None
    for _ in range(3):
        try:
            plan = _call_gemini(prompt)
            words = len(plan.get("script", "").split())
            if not 100 <= words <= 260:
                err = f"script length {words} words"
                continue
            nsent = len(split_sentences(plan["script"]))
            stages = [x.get("stage") for x in (plan.get("scenes") or [])]
            if len(set(stages)) < min(6, nsent // 2):
                err = f"only {len(set(stages))} different stages"
                continue
            if len(plan.get("scenes") or []) < nsent - 1:
                err = f"{len(plan.get('scenes') or [])} scenes for {nsent} sentences"
                continue
            if fmt:
                plan["format"] = fmt
            if t:
                plan["topic"] = t[0]
            return _clean(plan)
        except Exception as e:  # noqa: BLE001
            err = repr(e)
            time.sleep(5)
    raise RuntimeError(f"Could not get a valid script from Gemini: {err}")


def sample_plan():
    import pathlib
    p = json.loads((pathlib.Path(__file__).parent / "sample_plan.json").read_text())
    return _clean(p)
