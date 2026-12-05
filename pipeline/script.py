"""Picks a topic and writes the script + scene plan with the free Gemini API."""
import json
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
    ("Pick one of four worlds before the timer hits zero",
     "Four glowing portals open in your bedroom, and you only get ten seconds to see what is inside each one.",
     "WORLD 1: a bright festival where everyone is rich but nobody can leave; WORLD 2: a frozen city under a giant ringed sky; WORLD 3: deep ocean ruins with glowing whales; WORLD 4: a dark red room where someone is already waiting for you—comment which one you pick.",
     "bedroom, festival, frozen_city, ring_sky, deep_ocean, whale, red_room"),
    ("Pick one of four buttons on your desk",
     "Four colored buttons appear on your kitchen table, and pressing one deletes the other three forever.",
     "BUTTON 1: free cash rains from the sky, but every alarm in the city goes off; BUTTON 2: everyone forgets your mistakes; BUTTON 3: gravity turns off for ten minutes; BUTTON 4: a hidden door opens in the void—which button are you pressing?",
     "kitchen, city_day, suburb_day, space, void"),
    ("POV: You broke the one rule in this town",
     "Every house in this neighborhood locks its doors at nine PM, and tonight you stayed outside.",
     "9:01 PM: streetlights flicker; 9:05 PM: a neighbor whispers from a window; 9:10 PM: the sky goes dead dark and footsteps echo down the empty highway.",
     "suburb_night, blackout_city, highway, red_room"),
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
    ("In a city where sleep is illegal",
     "The siren rings at midnight, and closing your eyes for three seconds sets off an alarm.",
     "city night: bright cafes packed with exhausted people; shop: energy drinks cost a fortune; twist: one person finally falls asleep and discovers why the rule exists.",
     "city_night, diner, shop, blackout_city"),
    ("Pick one superpower—each has a hidden catch",
     "You get to pick one power for the next twenty-four hours, but nobody told you the side effect.",
     "POWER 1: read minds in the cafeteria, but you cannot turn it off; POWER 2: pause time, but you still age; POWER 3: teleport anywhere, except you land fifty feet in the air.",
     "school_hall, cafeteria, city_day, space"),
    ("What if every insect disappears overnight",
     "You would be happy for exactly one week.",
     "week 1: no mosquitoes, then birds starve; months: fruit, coffee and chocolate vanish; years: dead things stop rotting and the world piles up with waste.",
     "suburb_day, shop, wasteland"),
    ("A coin-sized black hole appears on your desk",
     "It's tiny, it weighs as much as Earth, and it's hungry.",
     "desk, room, house pulled in and spaghettified; Earth crushed inward around a marble; twist: the Moon now orbits a black hole the size of a coin.",
     "bedroom, black_hole, space"),
    ("The internet disappears forever",
     "Day one is annoying. Day thirty is chaos.",
     "day 1: no phones, banks freeze, GPS fails; week 1: supply chains collapse, stores empty; months: paper maps, landlines and letters come back.",
     "city_night, blackout_city, shop, city_day"),
]
OUTFITS = ["hero", "friend", "girl", "villain", "parent", "mom", "teacher", "grandma", "athlete", "worker", "cop", "kid", "astronaut", "ninja", "king", "cyborg"]
ACTIONS = ["idle", "talk", "walk", "run", "point", "cheer", "shock", "scared", "think", "sad", "phone",
           "jump", "punch", "dance", "fall", "lie", "float", "wave", "sit"]
MOODS = ["happy", "excited", "laugh", "neutral", "sad", "crying", "worried", "scared", "terrified", "shocked",
         "angry", "shouting", "smug", "determined", "powerful", "tired", "blank", "panic"]
SHOTS = ["event", "wide", "medium", "close", "low", "ots", "pov", "drone", "track", "dutch", "reveal", "ecu"]
FX = ["rain", "snow", "fire", "smoke", "confetti", "fireworks", "sparkles", "money", "shake"]
PROPS = ["car", "dog", "cash", "box", "jar", "trophy", "tv", "portal", "chest", "crown", "robot"]
LOOKS = ["normal", "gray", "night", "red", "warm", "cold", "dream"]

SYSTEM = f"""You write AND direct gripping, high-retention 45-90 second vertical 3D animated shorts
for the channel Curiosity Engine, in a blocky game-style world. Rotate styles between:
- "pick_one" ("Pick 1 of 4 worlds / doors / buttons / powers" — show each option one by one with a good, weird, scary, or twist outcome)
- "world_twist" ("In a world/town where..." bizarre rule story)
- "mystery_rules" ("POV: You broke the one rule..." creepy/suspense story)
- "challenge" ("Survive 60 seconds..." / impossible dilemma)
- "what_if" (mind-bending science & space scenarios)

Return ONLY JSON matching this shape:
{{"format": "pick_one"|"world_twist"|"mystery_rules"|"challenge"|"what_if",
  "topic": "short topic label",
  "title": "under 60 characters, curiosity-driven, no hashtags",
  "title_lines": ["2 short lines for the on-screen hook title, max 18 characters each, UPPERCASE"],
  "description": "1-2 sentence post caption that teases the story and asks viewers which option they'd pick",
  "script": "110-160 words, ONE paragraph, present tense, second person (You...)",
  "hashtags": ["6 to 10 hashtags without #, mix of broad (shorts, curiosity, whatif, storytime) and topic tags"],
  "keywords": ["4-8 single words from the script to highlight in the captions"],
  "stamps": ["one short label per sentence with DIGITS, max 14 characters, e.g. WORLD 1, DOOR 2, 9:05 PM, DAY 3, -4000 M, or an empty string when unchanged"],
  "scenes": [{{"sentence": 0, "stage": one of {STAGES},
              "shots": [2 camera shots from {SHOTS}],
              "characters": [{{"role": "hero"|"other"|"crowd", "outfit": one of {OUTFITS},
                               "mood": one of {MOODS}, "action": one of {ACTIONS}}}],
              "fx": [0-2 effects from {FX}],
              "look": one of {LOOKS} (colour grade; "normal" unless the story calls for it),
              "props": [0-2 props from {PROPS}]}}]}}

{WORLD_HELP}

Story rules:
- Quality gate: before writing, reject any idea that is generic, slow or obvious. Pick the most gripping,
  most visual version. Every video needs an instant hook, escalating tension, and a memorable ending.
- The FIRST sentence (first 3 seconds) drops the viewer straight into danger, a shocking fact, an impossible
  choice or an absurd visual. Bad: "Today we look at what happens when...". Good: "Your pilot just collapsed,
  the plane is diving, and you are the only one awake." No intro, no filler, no "in this video".
- Present tense, second person, short rhythmic sentences (5-12 words). Every sentence must escalate: a new
  danger, a hard number, a ticking deadline, a reversal. Concrete, vivid, physical details.
- Follow the topic brief you are given: use its hook (you may sharpen it) and its beats, in order, as a ticking
  timeline (seconds -> minutes -> days -> years, or a depth / distance counting down). Keep the science accurate
  and explain cause and effect clearly so every sentence makes sense to a 13-year-old. One clear idea per sentence.
- END ON A CLIFFHANGER: the LAST sentence leaves the viewer desperate to know what happens next. Build to the
  biggest moment, then cut right before the answer: a new threat appears, a shocking reveal, or a question left
  hanging ("But that's not even the worst part.", "And then the ground starts shaking."). Do NOT resolve it and
  do NOT say "follow" or "part 2" in the script; the end screen says that.
- Write numbers as words in the script (the voice reads them). Only stamps use digits. No real people, no brand names, no trademarked game names, no copyrighted characters.
- Fast 3-beat pacing: keep the script to 11-14 punchy sentences (110-160 words total). Try to hit the first twist or danger by sentence 3, raise the stakes by sentence 7, and hit the climax in the final 2 sentences—zero slow middle padding.
- Use "stamps" as visual chapter markers (e.g. WORLD 1, DOOR 2, RULE 3, 9:05 PM, 10 SEC) whenever a new option, rule, or time jump starts so viewers feel constant progression.
- Make the ending snap: either cut on a sudden twist or flip the opening hook so viewers want to rewatch or comment their pick.

Directing rules (you are the camera operator too):
- Exactly one scene object per sentence of the script, in order, "sentence" = 0-based index. Count your sentences: the number of scenes MUST equal the number of sentences.
- SHOW what the sentence says: pick the science stage that matches it (the Moon breaking -> moon_breaks, waves ->
  tsunami_city, deep sea -> deep_ocean...). Use the stages suggested in the topic brief. Use city_day / city_night
  only for normal everyday moments before or after the disaster.
- The hero ("you") is a confident stylish guy who witnesses and survives it all; he reacts to what happens.
- EVERY sentence gets its own NEW, exciting visual that shows exactly what that sentence describes. Change the
  stage on (almost) every sentence: never the same stage more than twice in a row, and use at least 6 different
  stages in the video. Never repeat a stage + shot combination. No filler shots of the hero just standing around.
- Open on a "close" or "low" shot of the hero; use "event" to show the spectacle itself (the planet, the wave,
  the volcano, the creatures) in at least half of the sentences, "reveal" when the scale of something is shown,
  "drone" for big events, "dutch" for chaos, "ots"/"pov" only when another character is present, "wide" to set a place,
  "ecu" (extreme close-up on the face) for big emotions and reactions.
- Vary shots: never use the same shot twice in a row.
- The hero (outfit "hero") appears in every scene. Up to 3 more characters; use "crowd" for groups.
- Mood and action must match what the sentence says. Use "shake" for impacts and "fx" sparingly.
- Use "look" to show the story visually: "gray" when colour is gone or for a sad memory, "night" for night-time,
  "red" for danger or rage, "warm" for happy moments, "cold" for winter or loneliness, "dream" for dreams.
- Try to keep the hero physically active: try to not use "idle" two scenes in a row, and only use "lie" if it matches the scene and ensure the character is in the right place. Match dynamic actions ("run", "jump", "scared", "shock", "point", "phone", "float", "talk") to the exact verb in the sentence.
- Show the new world first: whenever the stage changes to a big new world (like portal_room, cyber_city, alien_planet, lava_cave, sky_island, space, or black_hole), open it with "reveal", "drone", or "event" before cutting to "ecu" or "close" on the hero's reaction.
- Use matching props and outfits: include "props" ("portal", "chest", "crown", "robot", "car", "cash", "tv") and "other" character outfits ("astronaut", "ninja", "king", "cyborg", "cop", "villain") whenever the story mentions them so scenes feel alive instead of empty.
"""


def _call_gemini(prompt):
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0}}
    models = [m for m in dict.fromkeys([config.GEMINI_MODEL, "gemini-flash-latest", "gemini-flash-lite-latest"]) if m]
    last = None
    for attempt in range(4):
        for model in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                r = requests.post(url, params={"key": config.GEMINI_API_KEY}, json=body, timeout=120)
            except requests.RequestException as e:
                last = f"{model}: {type(e).__name__}"
                continue
            if r.status_code == 200:
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text)
            last = f"{model}: HTTP {r.status_code} {r.text[:200]}"
            if r.status_code in (401, 403):
                raise RuntimeError(last)
        time.sleep(20 * (attempt + 1))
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
    """'ninety percent' -> '90%', 'one million' -> '1M', 'day one' -> 'DAY 1' (counter values must be short digits)."""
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


def _clean(plan):
    n = len(split_sentences(plan["script"]))
    scenes = {s.get("sentence", i): s for i, s in enumerate(plan.get("scenes", []))}
    fixed, last = [], None
    for i in range(n):
        if scenes.get(i):
            s = dict(scenes[i])
        else:  # missing scene: reuse the last place but with a fresh camera and a standing hero
            s = dict(last or {})
            s["shots"] = ["event", "close"] if i % 2 else ["close", "event"]
            s["characters"] = [dict(c, action="idle" if c.get("action") in ("lie", "fall") else c.get("action"))
                               for c in (s.get("characters") or [])]
        s["sentence"] = i
        s["stage"] = _pick(s.get("stage"), STAGES, (last or {}).get("stage", "city_day"))
        s["shots"] = [x for x in (s.get("shots") or []) if x in SHOTS][:2] or ["medium"]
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


def write_plan(used_topics, fmt=None):
    custom = config.env("CUSTOM_TOPIC")
    t = None if custom else next_topic(used_topics)
    if custom:
        prompt = (
            f"Topic / idea from creator: {custom}\n"
            "Turn this into a gripping, visual 3D short using the available STAGES, PROPS, and FX. "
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
            'a "Pick 1 of 4 worlds / doors / buttons / powers" video that visits each option one by one (one good, one weird, one scary, one twist)',
            'an "In a world/town where..." bizarre rule story',
            'a "POV: You broke the one rule" creepy/suspense story',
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
