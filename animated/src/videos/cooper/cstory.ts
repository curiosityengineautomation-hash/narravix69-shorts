// "The Man Who Vanished at 10,000 Feet" (D.B. Cooper, 1971): 31-beat hybrid documentary (Board + Maps + Forensics + Storyboard + 3D).
import { SCENES, TOTAL_S, MOUTH, QUOTES, POPUPS } from "./ctime";
import { smooth, ease, lerp, lerp3, clamp01 } from "../pigeon/pstory";
export { SCENES, TOTAL_S, MOUTH, QUOTES, POPUPS, smooth, ease, lerp, lerp3, clamp01 };

export const FPS = 24;
export const TOTAL = Math.ceil(TOTAL_S * FPS);
export type V3 = [number, number, number];
export type BeatMode = "panel" | "board" | "map" | "forensic" | "3d";

export const SHOTS = SCENES.map((s, i) => ({
  id: i + 1,
  t0: s,
  t1: i + 1 < SCENES.length ? SCENES[i + 1] : TOTAL_S,
  a: Math.round(s * FPS),
  b: i + 1 < SCENES.length ? Math.round(SCENES[i + 1] * FPS) : TOTAL,
}));
export const shotAt = (f: number) => SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];
const end = (i: number) => (i + 1 < SCENES.length ? SCENES[i + 1] : TOTAL_S);

export const BEAT_MODE: Record<number, BeatMode> = {
  1: "panel",
  2: "board",
  3: "board",
  4: "3d",
  5: "3d",
  6: "3d",
  7: "3d",
  8: "3d",
  9: "forensic",
  10: "3d",
  11: "forensic",
  12: "map",
  13: "board",
  14: "3d",
  15: "3d",
  16: "map",
  17: "panel",
  18: "3d",
  19: "3d",
  20: "3d",
  21: "panel",
  22: "3d",
  23: "board",
  24: "3d",
  25: "forensic",
  26: "forensic",
  27: "3d",
  28: "forensic",
  29: "map",
  30: "board",
  31: "board",
};

export const TERMINAL: V3 = [0, 0, 0];
export const CABIN: V3 = [60, 0, 0];
export const COCKPIT: V3 = [120, 0, 0];
export const SKY: V3 = [180, 0, 0];
export const WOODS: V3 = [240, 0, 0];
export const RIVER: V3 = [300, 0, 0];
export const EVIDENCE: V3 = [360, 0, 0];

// Custom 16:9 stage backdrops + real 360 Poly Haven outdoors (no train stations or cinema lobbies!)
export const SHOT_BD: Record<number, [string, number]> = {
  4: ["cooper_airport_1971", 0],
  5: ["cooper_airport_1971", 0],
  6: ["cooper_cabin_1971", 0],
  7: ["cooper_cabin_1971", 0],
  8: ["cooper_cabin_1971", 0],
  10: ["cooper_cabin_1971", 0],
  14: ["cooper_fbi_1971", 0],
  15: ["cooper_cabin_1971", 0],
  18: ["cooper_cockpit_1971", 0],
  19: ["cooper_cockpit_1971", 0],
  20: ["cooper_cabin_1971", 0],
  22: ["cooper_cabin_1971", 0],
  24: ["snowy_forest_path_01", 0.5],
  27: ["winter_river", 0.5],
};

export const SKY_CFG: Record<string, { h: number; r: number }> = {
  snowy_forest_path_01: { h: 1.75, r: 28 },
  winter_river: { h: 1.75, r: 30 },
};

export type Cam = { pos: V3; look: V3; fov: number; roll?: number };
type Key = { t: number; dur?: number; cut?: boolean; c: (t: number) => Cam };
const K = (t: number, c: Cam | ((t: number) => Cam), dur = 0.8, cut = false): Key => ({
  t,
  dur,
  cut,
  c: typeof c === "function" ? c : () => c,
});
const S = SCENES;
const O = (o: V3, p: V3): V3 => [o[0] + p[0], o[1] + p[1], o[2] + p[2]];
const cam = (o: V3, pos: V3, look: V3, fov = 44, roll = 0): Cam => ({ pos: O(o, pos), look: O(o, look), fov, roll });
const glide = (i: number, a: Cam, b: Cam): Key[] => [
  K(S[i], a),
  K(S[i] + 0.02, b, Math.max(0.5, end(i) - S[i] - 0.02)),
];
const hold = (i: number): Key[] => glide(i, cam(TERMINAL, [0, 1.35, 1.5], [0, 1.35, -2.0]), cam(TERMINAL, [0, 1.35, 1.5], [0, 1.35, -2.0]));

// Every 3D camera aims directly at the speaking character or active prop
const CAMS: Key[][] = [
  hold(0),  // 1: panel
  hold(1),  // 2: board
  hold(2),  // 3: board
  // 4: Cooper walking up to Portland ticket counter (aim at Cooper -> counter)
  glide(3, cam(TERMINAL, [-1.8, 1.32, 1.3], [-0.8, 1.35, -2.0], 46), cam(TERMINAL, [0.3, 1.34, 0.7], [-0.1, 1.38, -2.0], 40)),
  // 5: Tight on Cooper at counter (suit, tie, sunglasses, briefcase)
  glide(4, cam(TERMINAL, [-0.55, 1.4, 0.2], [-0.25, 1.42, -2.0], 36, 0.01), cam(TERMINAL, [-0.1, 1.38, -0.35], [-0.25, 1.42, -2.0], 30)),
  // 6: Cabin 18F, Cooper seated with bourbon & cigarette
  glide(5, cam(CABIN, [0.85, 1.34, 0.45], [-0.35, 1.36, -2.0], 42), cam(CABIN, [-0.15, 1.38, -0.2], [-0.35, 1.38, -2.0], 34)),
  // 7: Cooper slipping folded note to attendant Florence Schaffner
  glide(6, cam(CABIN, [0.95, 1.36, 0.25], [0.1, 1.38, -1.95], 40), cam(CABIN, [0.1, 1.4, -0.3], [0.42, 1.42, -1.95], 34)),
  // 8: Tight on Cooper leaning in ("Miss, you'd better look at that note...")
  glide(7, cam(CABIN, [0.25, 1.44, -0.35], [-0.32, 1.46, -2.0], 30, 0.02), cam(CABIN, [0.05, 1.45, -0.55], [-0.35, 1.48, -2.0], 27)),
  hold(8),  // 9: forensic (note)
  // 10: Cooper cracks open briefcase; attendant shocked
  glide(9, cam(CABIN, [0.65, 1.32, 0.05], [0.05, 1.18, -1.9], 38), cam(CABIN, [0.15, 1.35, -0.35], [0.2, 1.32, -1.92], 32)),
  hold(10), // 11: forensic (demands)
  hold(11), // 12: map (Puget Sound)
  hold(12), // 13: board (4 parachutes)
  // 14: FBI War Room agents over map & chutes
  glide(13, cam(EVIDENCE, [1.2, 1.38, 0.8], [-0.1, 1.35, -2.05], 44), cam(EVIDENCE, [-0.25, 1.4, 0.1], [-0.35, 1.4, -2.05], 36)),
  // 15: Seattle swap in cabin doorway
  glide(14, cam(CABIN, [-1.0, 1.36, 0.8], [0.0, 1.35, -2.0], 44), cam(CABIN, [0.4, 1.38, 0.15], [0.1, 1.36, -2.0], 38)),
  hold(15), // 16: map (Victor-23)
  hold(16), // 17: panel (curtain)
  // 18: Cockpit red warning light flashing
  glide(17, cam(COCKPIT, [-0.9, 1.36, 0.7], [0.0, 1.3, -2.05], 44, 0.02), cam(COCKPIT, [0.25, 1.35, 0.0], [0.0, 1.32, -2.1], 34)),
  // 19: Captain grabbing intercom
  glide(18, cam(COCKPIT, [0.75, 1.4, 0.3], [-0.35, 1.42, -2.0], 38), cam(COCKPIT, [-0.1, 1.42, -0.25], [-0.42, 1.44, -2.0], 32)),
  // 20: Tight on Cooper yelling "No!"
  glide(19, cam(CABIN, [0.35, 1.42, -0.25], [-0.05, 1.45, -2.0], 30), cam(CABIN, [0.1, 1.44, -0.5], [-0.08, 1.46, -2.0], 26)),
  hold(20), // 21: panel (jump)
  // 22: FBI storming empty cabin in Reno with flashlights
  glide(21, cam(CABIN, [-1.3, 1.35, 0.9], [0.0, 1.32, -2.0], 44), cam(CABIN, [0.45, 1.35, 0.1], [0.05, 1.32, -2.0], 36)),
  hold(22), // 23: board (3 clues)
  // 24: Washington woods manhunt with searchlights
  glide(23, cam(WOODS, [-1.9, 1.4, 1.4], [0.0, 1.32, -2.15], 46), cam(WOODS, [1.1, 1.38, 0.7], [0.0, 1.32, -2.15], 40)),
  hold(24), // 25: forensic (microfilm)
  hold(25), // 26: forensic (tie titanium)
  // 27: 1980 Tena Bar boy digging cash
  glide(26, cam(RIVER, [1.0, 1.24, 0.45], [-0.15, 0.95, -1.95], 40), cam(RIVER, [0.1, 1.05, -0.2], [-0.15, 0.82, -1.95], 32)),
  hold(27), // 28: forensic (diatom algae)
  hold(28), // 29: map (Tena Bar off-track)
  hold(29), // 30: board (mystery pull-back)
  hold(30), // 31: board (final sketch hold + fade)
];

const lerpCam = (a: Cam, b: Cam, k: number): Cam => ({
  pos: lerp3(a.pos, b.pos, k),
  look: lerp3(a.look, b.look, k),
  fov: lerp(a.fov, b.fov, k),
  roll: lerp(a.roll ?? 0, b.roll ?? 0, k),
});

export function camAt(f: number): Cam {
  const s = shotAt(f);
  const t = f / FPS;
  const keys = CAMS[s.id - 1] ?? CAMS[0];
  let out = keys[0].c(t);
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (t < k.t) break;
    const prev = out;
    const next = k.c(t);
    out = k.cut || !k.dur ? next : lerpCam(prev, next, smooth(clamp01((t - k.t) / k.dur)));
  }
  return out;
}

const IMPACTS = [SCENES[0], SCENES[7], SCENES[8], SCENES[13], SCENES[17], SCENES[19], SCENES[20], SCENES[21], SCENES[25], SCENES[27], SCENES[30]];

export function shakeAt(f: number): [number, number] {
  const t = f / FPS;
  for (const it of IMPACTS) {
    const dt = t - it;
    if (dt >= 0 && dt < 0.35) {
      const m = (1 - dt / 0.35) * 0.045;
      return [Math.sin(f * 2.9) * m, Math.cos(f * 3.7) * m * 0.7];
    }
  }
  return [0, 0];
}
