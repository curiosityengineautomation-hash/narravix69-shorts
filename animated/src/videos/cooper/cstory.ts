// "The Man Who Vanished at 10,000 Feet" (D.B. Cooper, 1971): 16:9 widescreen shots, 7 locations, gliding cameras.
import { SCENES, TOTAL_S, MOUTH, QUOTES, POPUPS } from "./ctime";
import { smooth, ease, lerp, lerp3, clamp01 } from "../pigeon/pstory";
export { SCENES, TOTAL_S, MOUTH, QUOTES, POPUPS, smooth, ease, lerp, lerp3, clamp01 };

export const FPS = 24;
export const TOTAL = Math.ceil(TOTAL_S * FPS);
export type V3 = [number, number, number];
export const SHOTS = SCENES.map((s, i) => ({
  id: i + 1,
  t0: s,
  a: Math.round(s * FPS),
  b: i + 1 < SCENES.length ? Math.round(SCENES[i + 1] * FPS) : TOTAL,
}));
export const shotAt = (f: number) => SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];
const end = (i: number) => (i + 1 < SCENES.length ? SCENES[i + 1] : TOTAL_S);

export const TERMINAL: V3 = [0, 0, 0];     // Portland airport counter
export const CABIN: V3 = [60, 0, 0];       // Boeing 727 passenger cabin
export const COCKPIT: V3 = [120, 0, 0];    // Boeing 727 cockpit
export const SKY: V3 = [180, 0, 0];        // 10,000 ft night storm & rear airstair
export const WOODS: V3 = [240, 0, 0];      // Pacific Northwest forest manhunt
export const RIVER: V3 = [300, 0, 0];      // 1980 Tena Bar Columbia Riverbank
export const EVIDENCE: V3 = [360, 0, 0];   // FBI evidence room

export const SHOT_BD: Record<number, [string, number]> = {
  1: ["cinema_lobby", 0.35],
  2: ["qwantani_moonrise", 0.5],
  3: ["lythwood_room", 0.4],
  4: ["alte_veste_station", 0.4],
  5: ["alte_veste_station", 0.6],
  6: ["cinema_lobby", 0.25],
  7: ["cinema_lobby", 0.35],
  8: ["cinema_lobby", 0.5],
  9: ["cinema_lobby", 0.55],
  10: ["cinema_lobby", 0.4],
  11: ["cinema_lobby", 0.5],
  12: ["cinema_lobby", 0.35],
  13: ["lythwood_room", 0.45],
  14: ["lythwood_room", 0.5],
  15: ["lythwood_room", 0.35],
  16: ["alte_veste_station", 0.5],
  17: ["cinema_lobby", 0.35],
  18: ["cinema_lobby", 0.45],
  19: ["blinds", 0.35],
  20: ["blinds", 0.5],
  21: ["qwantani_moonrise", 0.55],
  22: ["qwantani_moonrise", 0.45],
  23: ["cinema_lobby", 0.4],
  24: ["lythwood_room", 0.45],
  25: ["snowy_forest_path_01", 0.5],
  26: ["winter_river", 0.45],
  27: ["winter_river", 0.55],
  28: ["lythwood_room", 0.4],
};

export const BD_CFG: Record<string, { h: number; r: number }> = {
  alte_veste_station: { h: 1.8, r: 22 },
  cinema_lobby: { h: 1.7, r: 16 },
  blinds: { h: 1.65, r: 12 },
  qwantani_moonrise: { h: 1.9, r: 45 },
  snowy_forest_path_01: { h: 1.75, r: 28 },
  winter_river: { h: 1.75, r: 30 },
  lythwood_room: { h: 1.7, r: 14 },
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
const cam = (o: V3, pos: V3, look: V3, fov = 46, roll = 0): Cam => ({ pos: O(o, pos), look: O(o, look), fov, roll });
const glide = (i: number, a: Cam, b: Cam): Key[] => [
  K(S[i], a),
  K(S[i] + 0.02, b, Math.max(0.6, end(i) - S[i] - 0.02)),
];
const glide2 = (i: number, a: Cam, b: Cam, tc: number, c: Cam, d: Cam): Key[] => [
  K(S[i], a),
  K(S[i] + 0.02, b, Math.max(0.4, tc - S[i] - 0.02)),
  K(tc, c, 0, true),
  K(tc + 0.02, d, Math.max(0.4, end(i) - tc - 0.02)),
];

const CAMS: Key[][] = [
  // 1-3: Hook (Cabin -> Storm Jump -> FBI Mystery)
  glide(0, cam(CABIN, [1.6, 1.35, 1.1], [0.0, 1.32, -2.0], 46, 0.01), cam(CABIN, [0.4, 1.32, 0.4], [0.0, 1.35, -2.0], 42, -0.01)),
  glide(1, cam(SKY, [2.8, 1.5, 2.2], [0.0, 1.1, -2.5], 54, 0.03), cam(SKY, [1.4, 1.0, 0.9], [0.0, 0.9, -2.6], 48, -0.02)),
  glide(2, cam(EVIDENCE, [-1.4, 1.38, 1.2], [0.0, 1.25, -2.2], 46), cam(EVIDENCE, [0.6, 1.35, 0.5], [0.0, 1.28, -2.2], 40)),
  // 4-5: Portland Airport counter
  glide(3, cam(TERMINAL, [-2.0, 1.35, 1.4], [0.0, 1.3, -2.0], 48), cam(TERMINAL, [0.3, 1.32, 0.7], [0.0, 1.35, -2.0], 42)),
  glide(4, cam(TERMINAL, [0.8, 1.35, 0.3], [0.0, 1.45, -2.0], 40, 0.02), cam(TERMINAL, [-0.2, 1.42, -0.1], [0.0, 1.48, -2.0], 36)),
  // 6-12: Boarding, note, bomb reveal, ransom demands
  glide(5, cam(CABIN, [-1.8, 1.4, 1.3], [0.0, 1.32, -2.0], 48), cam(CABIN, [0.5, 1.36, 0.6], [0.0, 1.34, -2.0], 44)),
  glide(6, cam(CABIN, [1.3, 1.35, 0.6], [-0.2, 1.38, -2.0], 44), cam(CABIN, [-0.6, 1.38, 0.2], [0.1, 1.42, -2.0], 40)),
  glide(7, cam(CABIN, [0.5, 1.38, 0.2], [0.0, 1.44, -2.0], 38), cam(CABIN, [0.15, 1.42, -0.35], [0.0, 1.46, -2.0], 34)),
  glide(8, cam(CABIN, [-0.35, 1.44, -0.35], [0.05, 1.48, -2.0], 32, 0.02), cam(CABIN, [-0.15, 1.44, -0.5], [0.05, 1.48, -2.0], 30)),
  glide(9, cam(CABIN, [0.8, 1.42, 0.0], [0.25, 1.46, -2.0], 36, -0.02), cam(CABIN, [0.4, 1.44, -0.4], [0.25, 1.46, -2.0], 32)),
  glide(10, cam(CABIN, [0.9, 1.35, 0.3], [0.0, 1.15, -1.9], 42), cam(CABIN, [0.2, 1.25, -0.2], [0.0, 1.18, -1.9], 36)),
  glide(11, cam(CABIN, [-1.2, 1.35, 0.8], [0.0, 1.35, -2.0], 46), cam(CABIN, [0.6, 1.38, 0.2], [0.0, 1.38, -2.0], 40)),
  // 13-15: FBI Scramble & 4 parachutes bluff
  glide(12, cam(EVIDENCE, [1.8, 1.4, 1.3], [0.0, 1.3, -2.1], 48), cam(EVIDENCE, [-0.6, 1.35, 0.6], [0.0, 1.3, -2.1], 42)),
  glide(13, cam(EVIDENCE, [-0.8, 1.42, 0.0], [-0.35, 1.45, -2.1], 36), cam(EVIDENCE, [-0.4, 1.44, -0.3], [-0.35, 1.45, -2.1], 33)),
  glide(14, cam(EVIDENCE, [0.9, 1.38, 0.5], [0.0, 1.35, -2.1], 44), cam(EVIDENCE, [-0.2, 1.38, 0.0], [0.0, 1.38, -2.1], 38)),
  // 16-18: Seattle swap, takeoff toward Mexico, alone in cabin
  glide(15, cam(TERMINAL, [2.0, 1.4, 1.4], [0.0, 1.3, -2.0], 48), cam(TERMINAL, [-0.8, 1.35, 0.6], [0.0, 1.32, -2.0], 42)),
  glide(16, cam(CABIN, [-1.5, 1.38, 1.0], [0.0, 1.34, -2.0], 46), cam(CABIN, [0.8, 1.36, 0.4], [0.0, 1.36, -2.0], 42)),
  glide(17, cam(CABIN, [1.1, 1.36, 0.7], [0.0, 1.38, -2.0], 44), cam(CABIN, [0.0, 1.38, 0.0], [0.0, 1.42, -2.0], 36)),
  // 19-20: Cockpit warning light & intercom
  glide(18, cam(COCKPIT, [-1.2, 1.35, 0.9], [0.0, 1.28, -2.0], 46, 0.02), cam(COCKPIT, [0.4, 1.32, 0.1], [0.0, 1.25, -2.0], 38)),
  glide(19, cam(COCKPIT, [0.9, 1.38, 0.4], [0.1, 1.4, -2.0], 40), cam(COCKPIT, [0.2, 1.42, -0.2], [0.1, 1.42, -2.0], 35)),
  // 21-22: Cooper yells "No!" & jumps at 10,000 ft
  glide(20, cam(SKY, [0.6, 1.4, 0.4], [0.0, 1.42, -2.2], 36), cam(SKY, [0.2, 1.42, 0.0], [0.0, 1.44, -2.2], 33)),
  glide2(
    21,
    cam(SKY, [2.4, 1.45, 1.8], [0.0, 1.15, -2.4], 52, 0.03),
    cam(SKY, [1.0, 1.1, 0.6], [0.0, 1.0, -2.5], 46, -0.02),
    (S[21] + end(21)) * 0.5,
    cam(SKY, [-2.2, 1.8, 1.4], [0.0, 0.6, -2.5], 56, -0.04),
    cam(SKY, [-1.4, 1.2, 2.2], [0.0, 0.3, -2.5], 60, 0.02)
  ),
  // 23-24: Reno empty cabin + tie clip & legend
  glide(22, cam(CABIN, [-1.6, 1.35, 1.2], [0.0, 1.28, -2.0], 46), cam(CABIN, [0.6, 1.32, 0.4], [0.0, 1.28, -2.0], 40)),
  glide(23, cam(EVIDENCE, [1.2, 1.35, 0.6], [0.0, 1.15, -2.0], 42), cam(EVIDENCE, [-0.2, 1.25, 0.0], [0.0, 1.18, -2.0], 36)),
  // 25: Washington woods manhunt
  glide(24, cam(WOODS, [-2.4, 1.45, 1.8], [0.0, 1.3, -2.4], 50), cam(WOODS, [1.8, 1.4, 1.2], [0.0, 1.3, -2.4], 44)),
  // 26-27: 1980 Tena Bar riverbank & rotting cash
  glide(25, cam(RIVER, [-2.0, 1.4, 1.6], [0.0, 1.1, -2.2], 48), cam(RIVER, [0.4, 1.25, 0.6], [0.0, 1.05, -2.2], 42)),
  glide(26, cam(RIVER, [1.1, 1.2, 0.4], [0.0, 0.9, -2.1], 40), cam(RIVER, [0.1, 1.05, -0.2], [0.0, 0.85, -2.1], 34)),
  // 28: Unsolved finale
  glide(27, cam(EVIDENCE, [-1.0, 1.38, 0.8], [0.0, 1.32, -2.1], 44), cam(EVIDENCE, [0.0, 1.42, 1.8], [0.0, 1.32, -2.1], 52)),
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
    out = k.cut || !k.dur ? next : lerpCam(prev, next, ease(clamp01((t - k.t) / k.dur)));
  }
  return out;
}

const IMPACTS = [SCENES[1], SCENES[8], SCENES[9], SCENES[14], SCENES[18], SCENES[20], SCENES[21], SCENES[22], SCENES[26], SCENES[27]];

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
