import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { GroundedSkybox } from "three/examples/jsm/objects/GroundedSkybox.js";
import { continueRender, delayRender, staticFile } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { Pen, bodyFront, bodySide, Expr, Outfit, HANDS } from "../bridge/toon";
import { Pool, Actor, Fx } from "../bridge/cast";
import { NOINK, noInkFallback } from "../bridge/ink";
import { LIGHTS } from "../bridge/lights";
import { TONE, CHAR } from "../bridge/shade";
import { Assets, surf, prop } from "../germs/gassets";

type V3 = [number, number, number];
const INK = "#1c1c22";
const cl = (v: number) => Math.max(0, Math.min(1, v));
const ease = (v: number) => {
  const k = cl(v);
  return k * k * (3 - 2 * k);
};
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const lv = (a: V3, b: V3, k: number): V3 => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
const q = (v: number, n = 12) => Math.round(v * n) / n;
const hh = (i: number, s = 0) => {
  const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453;
  return v - Math.floor(v);
};
const tier = (d: number): [number, number, number] => (d < 1.8 ? [900, 1500, 1.5] : d < 4.5 ? [720, 1200, 1.2] : [540, 900, 0.9]);

const SKY_BACKDROPS = ["qwantani_moonrise", "roofless_ruins"] as const;
const DOOM_TEX = ["metal_plate", "dark_paneled_wood", "marble_tiles", "dirty_carpet", "white_plaster_02"] as const;
const DOOM_MODELS = [
  "metal_office_desk",
  "desk_lamp_arm_01",
  "Television_01",
  "chemistry_set",
  "industrial_microscope",
  "wheelchair_01",
  "Chandelier_01",
  "portable_searchlight",
  "sofa_02",
  "drawer_cabinet",
  "wall_clock",
] as const;

let doomAssetsPromise: Promise<Assets> | null = null;
let doomAssetsCache: Assets | null = null;

const loadDoomAssets = (): Promise<Assets> => {
  if (doomAssetsPromise) return doomAssetsPromise;
  const tl = new THREE.TextureLoader();
  const gl = new GLTFLoader();
  const tex = (n: string) =>
    Promise.all([
      tl.loadAsync(staticFile(`ph/tex/${n}/diff.jpg`)),
      tl.loadAsync(staticFile(`ph/tex/${n}/nor.jpg`)).catch(() => null),
    ])
      .then(([d, nr]) => {
        d.colorSpace = THREE.SRGBColorSpace;
        d.wrapS = d.wrapT = THREE.RepeatWrapping;
        d.anisotropy = 1;
        if (nr) nr.wrapS = nr.wrapT = THREE.RepeatWrapping;
        return [n, { diff: d, nor: nr }] as const;
      })
      .catch(() => [n, null] as const);
  const mod = (n: string) =>
    gl
      .loadAsync(staticFile(`ph/models/${n}/${n}.gltf`))
      .then((g) => [n, g.scene] as const)
      .catch(() => [n, null] as const);
  const bdl = (n: string) =>
    tl
      .loadAsync(staticFile(`ph/backdrop/${n}.jpg`))
      .then((x) => {
        x.colorSpace = THREE.SRGBColorSpace;
        x.anisotropy = 1;
        x.generateMipmaps = false;
        x.minFilter = THREE.LinearFilter;
        return [n, x] as const;
      })
      .catch(() => [n, null] as const);

  doomAssetsPromise = Promise.all([
    Promise.all(DOOM_TEX.map(tex)),
    Promise.all(DOOM_MODELS.map(mod)),
    Promise.all(SKY_BACKDROPS.map(bdl)),
  ]).then(([t, m, bd]) => {
    const A = {
      bd: Object.fromEntries(bd.filter((e) => e[1])) as Assets["bd"],
      tex: Object.fromEntries(t.filter((e) => e[1])) as Assets["tex"],
      models: Object.fromEntries(m.filter((e) => e[1])) as Assets["models"],
    } as Assets;
    doomAssetsCache = A;
    return A;
  });
  return doomAssetsPromise;
};

const useDoomAssets = () => {
  const [a, setA] = useState<Assets | null>(doomAssetsCache);
  const [handle] = useState<number | null>(() =>
    doomAssetsCache ? null : delayRender("doomsday assets", { timeoutInMilliseconds: 180000 })
  );
  useEffect(() => {
    if (doomAssetsCache) {
      setA(doomAssetsCache);
      if (handle !== null) continueRender(handle);
      return;
    }
    loadDoomAssets().then((x) => {
      setA(x);
      if (handle !== null) continueRender(handle);
    });
  }, [handle]);
  return a;
};

const outfit = (o: Partial<Outfit> & { jacket: string; pants: string; skin: string }): Outfit =>
  ({
    boots: "#16161c",
    hat: "none",
    hair: "#2a2018",
    buttons: "#d0d4dc",
    build: "adult",
    ...o,
  } as Outfit);

const OF = {
  doom: outfit({ jacket: "#14532d", pants: "#334155", boots: "#475569", skin: "#94a3b8", buttons: "#eab308", hair: "#14532d" }),
  sam: outfit({ jacket: "#1e3a8a", pants: "#1e293b", boots: "#dc2626", skin: "#7c4a2d", hair: "#18181b", hat: "hair", buttons: "#f8fafc" }),
  steve: outfit({ jacket: "#18181b", pants: "#1e3a5f", boots: "#27272a", skin: "#f0c8a0", hair: "#8b5a2b", hat: "hair", buttons: "#18181b" }),
  peggy: outfit({ jacket: "#991b1b", pants: "#1e293b", boots: "#1c1917", skin: "#f3ccb0", hair: "#4a2c1a", hat: "hair", buttons: "#f0c850" }),
  thor: outfit({ jacket: "#334155", pants: "#1e293b", boots: "#3b2a1a", skin: "#f0c8a0", hair: "#e8c15a", hat: "hair", buttons: "#cbd5e1" }),
  ant: outfit({ jacket: "#991b1b", pants: "#1f2937", boots: "#111827", skin: "#e5b78f", hair: "#3a2a1a", buttons: "#cbd5e1" }),
  shang: outfit({ jacket: "#991b1b", pants: "#111827", boots: "#0b0b0e", skin: "#e0b48a", hair: "#16110d", hat: "hair", buttons: "#facc15" }),
  shuri: outfit({ jacket: "#0f0f17", pants: "#0f0f17", boots: "#0b0b0e", skin: "#7a4a2d", hair: "#0b0b12", buttons: "#94a3b8" }),
  mbaku: outfit({ jacket: "#4a3525", pants: "#1f2937", boots: "#2a1c12", skin: "#6a3f26", hair: "#18181b", hat: "hair", buttons: "#facc15" }),
  reed: outfit({ jacket: "#0284c7", pants: "#0369a1", boots: "#0f172a", skin: "#ecc09b", hair: "#3f2e21", hat: "hair", buttons: "#bae6fd" }),
  sue: outfit({ jacket: "#0284c7", pants: "#0369a1", boots: "#0f172a", skin: "#f3ccb0", hair: "#e8c15a", hat: "hair", buttons: "#bae6fd" }),
  johnny: outfit({ jacket: "#0284c7", pants: "#0369a1", boots: "#0f172a", skin: "#f0c8a0", hair: "#8a5a24", hat: "hair", buttons: "#bae6fd" }),
  thing: outfit({ jacket: "#c2561b", pants: "#1d4ed8", boots: "#9a3f12", skin: "#c2561b", hair: "#c2561b", buttons: "#f59e0b" }),
  xavier: outfit({ jacket: "#334155", pants: "#1e293b", boots: "#0f172a", skin: "#f3ccb0", hair: "#f3ccb0", buttons: "#cbd5e1" }),
  magneto: outfit({ jacket: "#7f1d1d", pants: "#581c87", boots: "#2e1065", skin: "#eac09a", hair: "#e2e8f0", buttons: "#cbd5e1" }),
  cyclops: outfit({ jacket: "#1d4ed8", pants: "#1e3a8a", boots: "#eab308", skin: "#f0c8a0", hair: "#5a3820", hat: "hair", buttons: "#facc15" }),
  gambit: outfit({ jacket: "#6b4423", pants: "#1c1917", boots: "#0b0b0e", skin: "#e5b78f", hair: "#4a2c1a", hat: "hair", buttons: "#ec4899" }),
  night: outfit({ jacket: "#111827", pants: "#111827", boots: "#0b0b0e", skin: "#2a3f8c", hair: "#0f1a45", hat: "hair", buttons: "#facc15" }),
  beast: outfit({ jacket: "#1e3a8a", pants: "#1e3a8a", boots: "#172554", skin: "#2f56b8", hair: "#1e40af", hat: "hair", buttons: "#93c5fd" }),
  loki: outfit({ jacket: "#14532d", pants: "#052e16", boots: "#0f172a", skin: "#f5d0b5", hair: "#111827", hat: "hair", buttons: "#facc15" }),
  wanda: outfit({ jacket: "#7f1d1d", pants: "#1c1917", boots: "#111827", skin: "#f3ccb0", hair: "#8b3a2b", hat: "hair", buttons: "#ef4444" }),
};

type G2 = CanvasRenderingContext2D;
const ell = (g: G2, x: number, y: number, rx: number, ry: number, fill: string) => {
  g.fillStyle = fill;
  g.beginPath();
  g.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  g.fill();
  g.stroke();
};
const poly = (g: G2, pts: [number, number][], fill: string) => {
  g.fillStyle = fill;
  g.beginPath();
  pts.forEach((pt, i) => (i ? g.lineTo(pt[0], pt[1]) : g.moveTo(pt[0], pt[1])));
  g.closePath();
  g.fill();
  g.stroke();
};
const setInk = (g: G2, w = 6) => {
  g.strokeStyle = INK;
  g.lineWidth = w;
  g.lineJoin = "round";
};
const capeSides = (g: G2, col: string) => {
  poly(g, [[212, 424], [150, 880], [205, 900], [236, 440]], col);
  poly(g, [[388, 424], [450, 880], [395, 900], [364, 440]], col);
};
const faceMask = (g: G2, base: string, lens: string) => {
  ell(g, 300, 309, 114, 108, base);
  g.fillStyle = lens;
  g.beginPath();
  g.roundRect(236, 278, 128, 30, 10);
  g.fill();
  g.stroke();
};
const shield = (g: G2) => {
  const cx = HANDS.r[0] + 68;
  const cy = HANDS.r[1] + 55;
  setInk(g, 6);
  for (const [r, col] of [[90, "#dc2626"], [64, "#f8fafc"], [38, "#1d4ed8"]] as const) {
    ell(g, cx, cy, r, r, col);
  }
  poly(g, [[cx, cy - 26], [cx + 8, cy - 6], [cx + 28, cy - 6], [cx + 12, cy + 6], [cx + 18, cy + 26], [cx, cy + 14], [cx - 18, cy + 26], [cx - 12, cy + 6], [cx - 28, cy - 6], [cx - 8, cy - 6]], "#f8fafc");
};
const star = (g: G2, x: number, y: number, r: number, col: string) => {
  g.fillStyle = col;
  g.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5;
    const rr = i % 2 ? r * 0.45 : r;
    g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
  }
  g.closePath();
  g.fill();
};

const drawDoom = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 7);
  g.fillStyle = "#14532d";
  g.beginPath();
  g.moveTo(210, 415);
  g.lineTo(148, 885);
  g.quadraticCurveTo(300, 915, 452, 885);
  g.lineTo(390, 415);
  g.closePath();
  g.fill();
  g.stroke();
  g.fillStyle = "#94a3b8";
  g.beginPath();
  g.roundRect(218, 432, 164, 155, 28);
  g.fill();
  g.stroke();
  poly(g, [[222, 585], [205, 735], [395, 735], [378, 585]], "#15803d");
  g.fillStyle = "#78350f";
  g.fillRect(216, 568, 168, 24);
  g.strokeRect(216, 568, 168, 24);
  g.fillStyle = "#facc15";
  g.fillRect(284, 564, 32, 32);
  g.strokeRect(284, 564, 32, 32);
  for (const cx of [238, 362]) ell(g, cx, 456, 16, 16, "#eab308");
  ell(g, 300, 309, 114, 108, "#cbd5e1");
  g.strokeStyle = "#64748b";
  g.lineWidth = 4;
  g.beginPath();
  g.moveTo(220, 330);
  g.lineTo(258, 365);
  g.moveTo(380, 330);
  g.lineTo(342, 365);
  g.stroke();
  g.strokeStyle = "#15803d";
  g.lineWidth = 36;
  g.beginPath();
  g.arc(300, 305, 126, Math.PI * 0.72, Math.PI * 2.28);
  g.stroke();
  setInk(g, 7);
  g.beginPath();
  g.arc(300, 305, 144, Math.PI * 0.72, Math.PI * 2.28);
  g.stroke();
  g.fillStyle = "#0f172a";
  g.beginPath();
  g.roundRect(238, 294, 48, 26, 6);
  g.roundRect(314, 294, 48, 26, 6);
  g.fill();
  g.fillStyle = "#4ade80";
  g.fillRect(246, 301, 32, 12);
  g.fillRect(322, 301, 32, 12);
  g.fillStyle = "#94a3b8";
  setInk(g, 4);
  g.beginPath();
  g.roundRect(264, 352, 72, 34, 8);
  g.fill();
  g.stroke();
  for (let x = 278; x <= 322; x += 11) {
    g.beginPath();
    g.moveTo(x, 354);
    g.lineTo(x, 384);
    g.stroke();
  }
  g.restore();
};

const drawSam = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  // Symmetrical Falcon wings behind shoulders
  poly(g, [[224, 455], [22, 290], [40, 440], [95, 535], [224, 555]], "#94a3b8");
  poly(g, [[376, 455], [578, 290], [560, 440], [505, 535], [376, 555]], "#94a3b8");
  poly(g, [[224, 468], [55, 340], [72, 430], [224, 515]], "#dc2626");
  poly(g, [[376, 468], [545, 340], [528, 430], [376, 515]], "#dc2626");
  g.strokeStyle = "#f8fafc";
  g.lineWidth = 6;
  for (const s of [-1, 1]) {
    for (let i = 0; i < 3; i++) {
      g.beginPath();
      g.moveTo(300 + s * 86, 474 + i * 18);
      g.lineTo(300 + s * (225 + i * 14), 340 + i * 55);
      g.stroke();
    }
  }
  setInk(g, 6);
  // White chest V-stripes + silver star
  poly(g, [[236, 458], [300, 492], [364, 458], [364, 480], [300, 516], [236, 480]], "#f8fafc");
  star(g, 300, 520, 22, "#f8fafc");
  shield(g);
  g.restore();
};

const drawSteve = (p: Pen) => {
  // Avengers: Doomsday civilian look (black tee + jeans, no helmet, no shield)
  const g = p.g;
  g.save();
  setInk(g, 5);
  g.fillStyle = "#f0c8a0";
  g.beginPath();
  g.ellipse(300, 436, 30, 14, 0, 0, Math.PI);
  g.fill();
  g.stroke();
  g.restore();
};

const longHair = (g: G2, col: string) => {
  setInk(g, 5);
  g.fillStyle = col;
  // Left flowing lock from temple down past shoulder
  g.beginPath();
  g.moveTo(194, 244);
  g.quadraticCurveTo(160, 320, 174, 438);
  g.quadraticCurveTo(194, 462, 214, 444);
  g.quadraticCurveTo(198, 365, 204, 285);
  g.closePath();
  g.fill();
  g.stroke();
  // Right flowing lock from temple down past shoulder
  g.beginPath();
  g.moveTo(406, 244);
  g.quadraticCurveTo(440, 320, 426, 438);
  g.quadraticCurveTo(406, 462, 386, 444);
  g.quadraticCurveTo(402, 365, 396, 285);
  g.closePath();
  g.fill();
  g.stroke();
  // Subtle eyelashes at eye outer corners (y=306)
  g.strokeStyle = INK;
  g.lineWidth = 4;
  g.beginPath();
  g.moveTo(246, 304);
  g.lineTo(234, 296);
  g.moveTo(354, 304);
  g.lineTo(366, 296);
  g.stroke();
};

const drawPeggy = (p: Pen) => {
  const g = p.g;
  g.save();
  longHair(g, "#4a2c1a");
  g.restore();
};

const drawThor = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  capeSides(g, "#b91c1c");
  for (const cx of [250, 350]) ell(g, cx, 500, 24, 24, "#cbd5e1");
  g.fillStyle = "#94a3b8";
  g.fillRect(220, 560, 160, 18);
  g.strokeRect(220, 560, 160, 18);
  const [hx, hy] = HANDS.r;
  g.save();
  g.translate(hx, hy);
  g.rotate(0.55);
  g.fillStyle = "#6b4423";
  g.fillRect(-7, -65, 14, 100);
  g.strokeRect(-7, -65, 14, 100);
  g.fillStyle = "#94a3b8";
  g.beginPath();
  g.roundRect(-40, -104, 80, 48, 8);
  g.fill();
  g.stroke();
  g.fillStyle = "#38bdf8";
  g.fillRect(-5, -98, 10, 36);
  g.restore();
  g.restore();
};

const drawAnt = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  // Red helmet dome + silver faceplate/jaw
  ell(g, 300, 309, 114, 108, "#b91c1c");
  g.fillStyle = "#cbd5e1";
  g.beginPath();
  g.roundRect(228, 326, 144, 84, 24);
  g.fill();
  g.stroke();
  // Two distinct glowing red eye lenses at y=309
  ell(g, 260, 304, 26, 15, "#111827");
  ell(g, 340, 304, 26, 15, "#111827");
  ell(g, 260, 304, 16, 8, "#ef4444");
  ell(g, 340, 304, 16, 8, "#ef4444");
  // Mouth regulator + side tubes
  g.fillStyle = "#475569";
  g.fillRect(272, 356, 56, 26);
  g.strokeRect(272, 356, 56, 26);
  g.fillStyle = "#cbd5e1";
  g.fillRect(224, 444, 152, 16);
  ell(g, 300, 505, 20, 20, "#cbd5e1");
  g.restore();
};

const drawShang = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 4);
  for (const h of [HANDS.l, HANDS.r]) {
    for (let i = 0; i < 4; i++) {
      g.strokeStyle = "#facc15";
      g.lineWidth = 8;
      g.beginPath();
      g.ellipse(h[0], h[1] - 40 - i * 14, 26, 8, 0, 0, Math.PI * 2);
      g.stroke();
    }
  }
  g.fillStyle = "#facc15";
  g.fillRect(250, 448, 100, 12);
  g.restore();
};

const drawShuri = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  // Black Panther pointed ears
  poly(g, [[204, 248], [186, 174], [250, 212]], "#0f0f17");
  poly(g, [[396, 248], [414, 174], [350, 212]], "#0f0f17");
  ell(g, 300, 309, 114, 108, "#0f0f17");
  // Gold brow accents + sleek white panther eyes at y=306
  poly(g, [[236, 304], [282, 314], [244, 320]], "#f8fafc");
  poly(g, [[364, 304], [318, 314], [356, 320]], "#f8fafc");
  // Gold/silver Vibranium fang necklace
  g.strokeStyle = "#facc15";
  g.lineWidth = 7;
  g.beginPath();
  g.arc(300, 434, 64, 0.18 * Math.PI, 0.82 * Math.PI);
  g.stroke();
  for (const x of [266, 288, 312, 334]) {
    poly(g, [[x - 5, 488], [x + 5, 488], [x, 506]], "#e2e8f0");
  }
  g.restore();
};

const drawMbaku = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  ell(g, 228, 452, 62, 34, "#f8fafc");
  ell(g, 372, 452, 62, 34, "#f8fafc");
  g.strokeStyle = "#cbd5e1";
  g.lineWidth = 3;
  for (let i = 0; i < 6; i++) {
    g.beginPath();
    g.moveTo(190 + i * 10, 432);
    g.lineTo(184 + i * 10, 470);
    g.moveTo(350 + i * 10, 432);
    g.lineTo(344 + i * 10, 470);
    g.stroke();
  }
  g.fillStyle = "#facc15";
  g.fillRect(250, 462, 100, 10);
  g.restore();
};

const fourEmblem = (g: G2) => {
  setInk(g, 5);
  ell(g, 300, 510, 28, 28, "#f8fafc");
  g.fillStyle = "#0284c7";
  g.font = "900 38px Arial";
  g.textAlign = "center";
  g.fillText("4", 300, 524);
};
const drawReed = (p: Pen) => {
  const g = p.g;
  g.save();
  fourEmblem(g);
  g.fillStyle = "#cbd5e1";
  g.fillRect(210, 262, 18, 40);
  g.fillRect(372, 262, 18, 40);
  g.restore();
};
const drawSue = (p: Pen) => {
  const g = p.g;
  g.save();
  longHair(g, "#e8c15a");
  fourEmblem(g);
  ell(g, 300, 612, 70, 10, "#f8fafc");
  g.restore();
};
const drawJohnny = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 4);
  fourEmblem(g);
  for (const h of [HANDS.l, HANDS.r]) {
    ell(g, h[0], h[1] - 8, 18, 24, "#f97316");
    ell(g, h[0], h[1] - 6, 10, 14, "#facc15");
  }
  g.restore();
};
const drawThing = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 5);
  // Heavy rocky brow ridge above eyes + rock plate lines on torso
  g.fillStyle = "#9a3f12";
  g.beginPath();
  g.roundRect(214, 246, 172, 22, 8);
  g.fill();
  g.stroke();
  g.strokeStyle = "#7c2d0b";
  g.lineWidth = 4;
  for (let i = 0; i < 3; i++) {
    g.beginPath();
    g.moveTo(224, 466 + i * 36);
    g.lineTo(376, 466 + i * 36);
    g.stroke();
  }
  g.fillStyle = "#1d4ed8";
  g.fillRect(224, 592, 152, 56);
  g.strokeRect(224, 592, 152, 56);
  g.restore();
};

const drawMagneto = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  capeSides(g, "#7f1d1d");
  // Iconic open-front Magneto helmet: dome + V-brow + side cheek guards framing the face
  g.fillStyle = "#991b1b";
  g.beginPath();
  g.moveTo(186, 372);
  g.quadraticCurveTo(174, 210, 300, 186);
  g.quadraticCurveTo(426, 210, 414, 372);
  g.lineTo(374, 382);
  g.lineTo(366, 286);
  g.lineTo(300, 262);
  g.lineTo(234, 286);
  g.lineTo(226, 382);
  g.closePath();
  g.fill();
  g.stroke();
  // Silver metallic trim along helmet edge
  g.strokeStyle = "#cbd5e1";
  g.lineWidth = 5;
  g.beginPath();
  g.moveTo(226, 378);
  g.lineTo(234, 286);
  g.lineTo(300, 262);
  g.lineTo(366, 286);
  g.lineTo(374, 378);
  g.stroke();
  g.restore();
};

const drawCyclops = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 5);
  // Yellow X-Men chest harness
  g.strokeStyle = "#facc15";
  g.lineWidth = 14;
  g.beginPath();
  g.moveTo(228, 438);
  g.lineTo(372, 560);
  g.moveTo(372, 438);
  g.lineTo(228, 560);
  g.stroke();
  // Ruby-quartz visor centered right over eyes at y=309
  g.fillStyle = "#94a3b8";
  g.beginPath();
  g.roundRect(216, 290, 168, 36, 10);
  g.fill();
  g.stroke();
  g.fillStyle = "#ef4444";
  g.fillRect(226, 298, 148, 20);
  g.fillStyle = "#fca5a5";
  g.fillRect(234, 304, 132, 6);
  g.restore();
};

const drawGambit = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 4);
  // Black head-sock framing jaw/ears + red-iris eyes at y=309
  g.strokeStyle = "#18181b";
  g.lineWidth = 16;
  g.beginPath();
  g.arc(300, 314, 108, 0.12 * Math.PI, 0.88 * Math.PI);
  g.stroke();
  ell(g, 262, 309, 17, 11, "#0b0b0e");
  ell(g, 338, 309, 17, 11, "#0b0b0e");
  ell(g, 262, 309, 5, 5, "#ef4444");
  ell(g, 338, 309, 5, 5, "#ef4444");
  const [hx, hy] = HANDS.r;
  g.save();
  g.translate(hx, hy - 46);
  g.rotate(-0.35);
  g.shadowColor = "#ec4899";
  g.shadowBlur = 30;
  g.fillStyle = "#fdf2f8";
  g.fillRect(-26, -38, 52, 76);
  g.strokeRect(-26, -38, 52, 76);
  g.fillStyle = "#ec4899";
  g.fillRect(-12, -16, 24, 32);
  g.restore();
  g.restore();
};

const drawNight = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 5);
  g.strokeStyle = "#2a3f8c";
  g.lineWidth = 14;
  g.beginPath();
  g.moveTo(380, 690);
  g.quadraticCurveTo(520, 640, 470, 520);
  g.stroke();
  poly(g, [[470, 520], [496, 500], [486, 540]], "#2a3f8c");
  // Red V-stripe on chest
  poly(g, [[236, 434], [300, 548], [364, 434], [338, 434], [300, 506], [262, 434]], "#dc2626");
  setInk(g, 5);
  poly(g, [[192, 314], [156, 266], [216, 284]], "#2a3f8c");
  poly(g, [[408, 314], [444, 266], [384, 284]], "#2a3f8c");
  ell(g, 262, 309, 16, 11, "#facc15");
  ell(g, 338, 309, 16, 11, "#facc15");
  ell(g, 262, 309, 4, 8, "#0b0b0e");
  ell(g, 338, 309, 4, 8, "#0b0b0e");
  g.restore();
};

const drawBeast = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 5);
  poly(g, [[196, 280], [168, 224], [226, 248]], "#1e3a8a");
  poly(g, [[404, 280], [432, 224], [374, 248]], "#1e3a8a");
  g.fillStyle = "#f8fafc";
  g.fillRect(278, 354, 11, 16);
  g.fillRect(311, 354, 11, 16);
  g.fillStyle = "#1e3a8a";
  g.fillRect(232, 438, 136, 120);
  g.restore();
};

const drawWanda = (p: Pen) => {
  const g = p.g;
  g.save();
  longHair(g, "#8b3a2b");
  setInk(g, 5);
  // Scarlet Witch tiara/crown on forehead (above eyes at y=309)
  poly(g, [[222, 260], [238, 206], [268, 240], [300, 178], [332, 240], [362, 206], [378, 260], [300, 246]], "#991b1b");
  poly(g, [[250, 250], [300, 198], [350, 250], [300, 240]], "#ef4444");
  // Red chaos-magic energy orbs in both hands
  for (const h of [HANDS.l, HANDS.r]) {
    ell(g, h[0], h[1] - 6, 20, 20, "#ef4444");
    ell(g, h[0], h[1] - 6, 10, 10, "#fca5a5");
  }
  g.restore();
};

const drawLoki = (p: Pen) => {
  const g = p.g;
  g.save();
  setInk(g, 6);
  poly(g, [[215, 425], [158, 865], [442, 865], [385, 425]], "#14532d");
  g.fillStyle = "#eab308";
  g.fillRect(236, 445, 128, 22);
  g.strokeRect(236, 445, 128, 22);
  g.fillStyle = "#facc15";
  g.beginPath();
  g.moveTo(218, 232);
  g.quadraticCurveTo(165, 95, 235, 55);
  g.quadraticCurveTo(212, 130, 252, 218);
  g.closePath();
  g.fill();
  g.stroke();
  g.beginPath();
  g.moveTo(382, 232);
  g.quadraticCurveTo(435, 95, 365, 55);
  g.quadraticCurveTo(388, 130, 348, 218);
  g.closePath();
  g.fill();
  g.stroke();
  g.fillRect(232, 214, 136, 14);
  g.strokeRect(232, 214, 136, 14);
  g.restore();
};

const glowDraw = (col: string) => (p: Pen) => {
  const g = p.g;
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, "rgba(255,255,255,1)");
  gr.addColorStop(0.25, col);
  gr.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
};
const sparkDraw = (col: string) => (p: Pen) => {
  const g = p.g;
  g.save();
  g.translate(64, 64);
  g.fillStyle = col;
  g.shadowColor = col;
  g.shadowBlur = 18;
  g.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4;
    const r = i % 2 ? 12 : 56;
    g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
  }
  g.closePath();
  g.fill();
  g.restore();
};

type Shot = { a: V3; b: V3; la: V3; lb: V3; fov: number };
const S = (a: V3, b: V3, la: V3, lb: V3, fov = 46): Shot => ({ a, b, la, lb, fov });
type Scn = { room: string; sky?: string; acc: string; fx: string; shots: Shot[] };

const SCN: Record<number, Scn> = {
  0: {
    room: "portal", sky: "qwantani_moonrise", acc: "#22c55e", fx: "#4ade80",
    shots: [
      S([0, 1.5, 2.9], [0, 1.65, 2.1], [0, 1.55, -1.1], [0, 1.65, -1.1], 40),
      S([-2.4, 0.8, 2.4], [-1.2, 1.1, 1.8], [0, 1.5, -1.1], [0, 1.6, -1.1], 42),
      S([2.2, 2.4, 4.8], [0, 1.6, 4.0], [0, 1.3, -1.1], [0, 1.4, -1.1], 52),
    ],
  },
  2: {
    room: "planets", sky: "roofless_ruins", acc: "#38bdf8", fx: "#7dd3fc",
    shots: [
      S([0, 1.4, 6.2], [0, 1.7, 5.0], [0, 2.4, -2.5], [0, 2.6, -2.5], 52),
      S([-2.4, 1.1, 3.4], [-1.4, 1.3, 2.9], [-1.0, 1.2, -1.1], [-0.9, 1.3, -1.1], 44),
      S([2.6, 1.1, 3.4], [1.6, 1.3, 2.9], [0.95, 1.3, -1.1], [0.95, 1.35, -1.1], 44),
      S([0, 0.5, 4.4], [0, 0.9, 4.0], [0, 3.0, -3.0], [0, 3.6, -3.0], 58),
    ],
  },
  4: {
    room: "throne", acc: "#22c55e", fx: "#4ade80",
    shots: [
      S([0, 1.5, 5.2], [0, 1.6, 3.6], [0, 1.3, -2.6], [0, 1.4, -2.6], 46),
      S([-2.6, 0.7, 2.4], [-1.5, 0.9, 1.6], [0, 1.4, -2.6], [0, 1.5, -2.6], 42),
      S([2.8, 2.8, 4.0], [0.8, 2.0, 3.2], [0, 1.1, -2.6], [0, 1.2, -2.6], 48),
    ],
  },
  9: {
    room: "brief", acc: "#3b82f6", fx: "#93c5fd",
    shots: [
      S([0, 1.7, 5.6], [0.6, 1.5, 4.6], [0, 1.2, -1.8], [0, 1.2, -1.8], 50),
      S([-2.0, 1.1, 2.6], [-1.0, 1.2, 2.2], [-0.6, 1.2, -1.0], [-0.5, 1.2, -1.0], 44),
      S([-3.0, 1.3, 3.8], [3.0, 1.3, 3.8], [-1.5, 1.2, -2.4], [1.5, 1.2, -2.4], 48),
      S([3.4, 2.4, 4.4], [1.4, 1.6, 3.0], [0, 1.2, -2.0], [-0.5, 1.2, -1.2], 46),
    ],
  },
  12: {
    room: "gold", acc: "#f59e0b", fx: "#fcd34d",
    shots: [
      S([-1.0, 1.1, 5.0], [-0.6, 1.2, 4.2], [-1.2, 1.2, -1.1], [-0.9, 1.2, -1.1], 46),
      S([0, 1.2, 4.2], [0, 1.25, 2.6], [0, 1.3, -1.1], [0, 1.35, -1.1], 44),
      S([-3.2, 1.0, 3.0], [-2.2, 1.3, 2.4], [0, 1.3, -1.1], [0, 1.3, -1.1], 46),
      S([0, 2.8, 5.4], [0, 1.9, 4.6], [0, 1.2, -1.1], [0, 1.3, -1.1], 52),
    ],
  },
  14: {
    room: "lab", acc: "#38bdf8", fx: "#7dd3fc",
    shots: [
      S([0, 1.8, 6.0], [0.4, 1.6, 5.0], [0, 1.2, -1.5], [0, 1.2, -1.5], 52),
      S([-2.8, 1.1, 3.0], [-1.6, 1.3, 2.6], [-0.9, 1.2, -1.2], [-0.4, 1.3, -1.2], 44),
      S([3.4, 1.0, 3.2], [2.6, 1.3, 2.6], [1.6, 1.2, -1.2], [2.0, 1.3, -1.2], 44),
      S([0, 0.5, 4.6], [0, 1.2, 4.0], [0, 2.4, -3.0], [0, 1.6, -1.5], 54),
    ],
  },
  16: {
    room: "mansion", acc: "#facc15", fx: "#fde047",
    shots: [
      S([0, 1.7, 6.0], [0, 1.5, 4.8], [0, 1.2, -1.5], [0, 1.2, -1.5], 52),
      S([-1.6, 1.0, 3.0], [-0.8, 1.2, 2.4], [-0.5, 1.1, -1.2], [-0.5, 1.2, -1.2], 42),
      S([3.4, 1.4, 4.0], [1.8, 1.3, 3.4], [1.2, 1.2, -1.3], [0.4, 1.2, -1.3], 46),
      S([-3.6, 1.0, 3.6], [-1.0, 1.3, 3.6], [-2.8, 1.2, -1.6], [0.6, 1.2, -1.4], 48),
    ],
  },
  18: {
    room: "loki", sky: "qwantani_moonrise", acc: "#22c55e", fx: "#fde047",
    shots: [
      S([0, 1.3, 6.2], [0, 1.9, 5.0], [0, 2.4, -2.4], [0, 3.0, -2.4], 54),
      S([-2.2, 0.8, 3.4], [-1.0, 1.1, 2.8], [0, 1.5, -2.2], [0, 1.6, -2.2], 42),
      S([2.6, 3.4, 5.0], [0.4, 2.0, 4.0], [0, 3.0, -2.6], [0, 1.4, -2.2], 52),
    ],
  },
  22: {
    room: "standoff", sky: "roofless_ruins", acc: "#ef4444", fx: "#fb923c",
    shots: [
      S([0, 1.6, 7.0], [0.4, 1.7, 6.0], [-0.4, 1.3, -1.4], [-0.2, 1.3, -1.4], 56),
      S([1.0, 0.7, 3.4], [1.8, 1.1, 2.8], [2.0, 1.9, -1.6], [2.0, 2.0, -1.6], 44),
      S([-4.8, 1.4, 3.6], [-0.6, 1.4, 3.6], [-2.6, 1.2, -1.2], [-0.6, 1.2, -1.2], 50),
      S([0, 0.4, 4.8], [0, 1.0, 4.2], [0.8, 1.8, -1.6], [0.8, 2.1, -1.6], 56),
    ],
  },
};

type PropName = Parameters<typeof prop>[1];
type SurfMat = ReturnType<typeof surf>;
type Pz = { l?: [number, number, boolean?]; r?: [number, number, boolean?] };
type CharSpec = {
  key: string; o: Outfit; x: number; z: number; e: Expr; look?: number; over?: (p: Pen) => void;
  sc?: number; y?: number; mode?: "stand" | "sit"; side?: boolean; talk?: boolean; seed: number; pose?: Pz; phase?: number;
};
type FxSpec = { key: string; draw: (p: Pen) => void; at: V3; w: number; soft?: boolean; rot?: number };

class DWorld {
  root = new THREE.Group();
  private pool = new Pool();
  private actors: Actor[] = [];
  private fxs: Fx[] = [];
  private skyBds: Record<string, THREE.Mesh> = {};
  private catcher: THREE.Mesh;
  private rooms: Record<string, THREE.Group> = {};
  private sun: THREE.DirectionalLight;
  private hemi: THREE.HemisphereLight;
  private accent: THREE.PointLight;
  private planets: THREE.Mesh[] = [];
  private branches: THREE.Mesh[] = [];
  private portal: THREE.Mesh;
  private breach: THREE.Group;
  private gem: THREE.Mesh;
  private orb: THREE.Mesh;
  private v = new THREE.Vector3();

  constructor(A: Assets) {
    const R = this.root;
    this.hemi = new THREE.HemisphereLight("#d8f3e5", "#1c2430", 0.95);
    this.sun = new THREE.DirectionalLight("#fff1dc", 2.2);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(1024, 1024);
    this.accent = new THREE.PointLight("#22c55e", 3.2, 18);
    R.add(this.hemi, this.sun, this.sun.target, this.accent);

    for (const [n, tx] of Object.entries(A.bd)) {
      const m = new GroundedSkybox(tx, 2.2, 40, 96);
      const mm = m.material as THREE.MeshBasicMaterial;
      mm.depthWrite = true;
      mm.fog = false;
      m.layers.set(NOINK);
      m.visible = false;
      m.frustumCulled = false;
      R.add(m);
      this.skyBds[n] = m;
    }
    this.catcher = new THREE.Mesh(
      new THREE.PlaneGeometry(46, 46),
      new THREE.ShadowMaterial({ color: "#0b1118", opacity: 0.42, depthWrite: false })
    );
    this.catcher.rotation.x = -Math.PI / 2;
    this.catcher.position.y = 0.003;
    this.catcher.receiveShadow = true;
    this.catcher.renderOrder = 1;
    R.add(this.catcher);

    const P = (grp: THREE.Group, name: PropName, x: number, y: number, z: number, scale = 1, yaw = 0) => {
      const m = prop(A, name, x, y, z, { s: scale, ry: yaw });
      grp.add(m);
      return m;
    };
    const bx = (grp: THREE.Group, m: THREE.Material, w: number, h: number, d: number, x: number, y: number, z: number, ry = 0) => {
      const s = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
      s.position.set(x, y, z);
      s.rotation.y = ry;
      s.castShadow = true;
      s.receiveShadow = true;
      grp.add(s);
      return s;
    };
    const mkRoom = (name: string, ft: string, fc: string, wt: string, wc: string, cc: string, rep: [number, number, number] = [3, 2.4, 2.5]) => {
      const g = new THREE.Group();
      const fm = surf(A, ft as any, rep[0], fc) as SurfMat;
      const wm = surf(A, wt as any, rep[1], wc) as SurfMat;
      const cm = surf(A, "white_plaster_02", rep[2], cc) as SurfMat;
      const pl = (w: number, h: number, m: THREE.Material, x: number, y: number, z: number, rx: number, ry: number) => {
        const s = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
        s.position.set(x, y, z);
        s.rotation.set(rx, ry, 0);
        s.receiveShadow = true;
        g.add(s);
      };
      pl(16, 10.8, fm, 0, 0, 1.2, -Math.PI / 2, 0);
      pl(16, 6.4, wm, 0, 3.2, -4.2, 0, 0);
      pl(10.8, 6.4, wm, -8, 3.2, 1.2, 0, Math.PI / 2);
      pl(10.8, 6.4, wm, 8, 3.2, 1.2, 0, -Math.PI / 2);
      pl(16, 10.8, cm, 0, 6.4, 1.2, Math.PI / 2, 0);
      g.visible = false;
      R.add(g);
      this.rooms[name] = g;
      return g;
    };
    const metalDark = surf(A, "metal_plate", 1.5, "#2c3a34") as SurfMat;
    const gold = surf(A, "metal_plate", 1.5, "#d4a62a") as SurfMat;
    const steel = surf(A, "metal_plate", 1.5, "#8a96a6") as SurfMat;
    const glowMat = (c: string, o = 1) => new THREE.MeshBasicMaterial({ color: c, transparent: o < 1, opacity: o, depthWrite: o >= 1 });
    const screenTex = (col: string) => {
      const c = document.createElement("canvas");
      c.width = 512;
      c.height = 256;
      const g = c.getContext("2d")!;
      g.fillStyle = "#06120c";
      g.fillRect(0, 0, 512, 256);
      g.strokeStyle = col;
      g.globalAlpha = 0.45;
      g.lineWidth = 2;
      for (let x = 0; x <= 512; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 256); g.stroke(); }
      for (let y = 0; y <= 256; y += 32) { g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke(); }
      g.globalAlpha = 1;
      g.lineWidth = 5;
      for (const [cx, r] of [[150, 70], [256, 40], [362, 70]] as const) {
        g.beginPath();
        g.arc(cx, 128, r, 0, Math.PI * 2);
        g.stroke();
      }
      g.fillStyle = col;
      g.font = "900 34px Arial";
      g.textAlign = "center";
      g.fillText("INCURSION ALERT", 256, 232);
      const t = new THREE.CanvasTexture(g.canvas);
      t.colorSpace = THREE.SRGBColorSpace;
      return t;
    };

    const portalG = new THREE.Group();
    this.portal = new THREE.Mesh(new THREE.TorusGeometry(2.7, 0.14, 14, 64), glowMat("#22c55e"));
    this.portal.position.set(0, 2.5, -4.2);
    portalG.add(this.portal);
    const disc = new THREE.Mesh(new THREE.CircleGeometry(2.6, 48), glowMat("#16a34a", 0.22));
    disc.position.set(0, 2.5, -4.25);
    portalG.add(disc);
    const slab = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.7, 0.18, 28), metalDark);
    slab.position.set(0, 0.09, -1.1);
    slab.receiveShadow = true;
    portalG.add(slab);
    portalG.visible = false;
    R.add(portalG);
    this.rooms.portal = portalG;

    const planetG = new THREE.Group();
    for (const col of ["#ef4444", "#38bdf8", "#facc15"]) {
      const s = new THREE.Mesh(
        new THREE.SphereGeometry(0.95, 28, 28),
        new THREE.MeshStandardMaterial({ color: col, roughness: 0.4, metalness: 0.15, emissive: col, emissiveIntensity: 0.35 })
      );
      planetG.add(s);
      this.planets.push(s);
    }
    planetG.visible = false;
    R.add(planetG);
    this.rooms.planets = planetG;

    const lokiG = new THREE.Group();
    const dais = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.6, 0.5, 32), gold);
    dais.position.set(0, 0.25, -2.2);
    lokiG.add(dais);
    bx(lokiG, gold, 1.6, 0.18, 1.2, 0, 0.55, -2.8);
    bx(lokiG, gold, 1.8, 2.4, 0.3, 0, 1.7, -3.3);
    for (const sx of [-1, 1]) bx(lokiG, gold, 0.25, 3.2, 0.25, sx * 0.95, 2.1, -3.3);
    for (let i = 0; i < 9; i++) {
      const col = i % 2 ? "#facc15" : "#22c55e";
      const br = new THREE.Mesh(
        new THREE.CylinderGeometry(0.04, 0.12, 5.4, 10),
        new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 1.6 })
      );
      br.position.set((i - 4) * 0.62, 3.2, -3.6 - Math.abs(i - 4) * 0.12);
      br.rotation.z = -(i - 4) * 0.2;
      lokiG.add(br);
      this.branches.push(br);
    }
    lokiG.visible = false;
    R.add(lokiG);
    this.rooms.loki = lokiG;

    const standG = new THREE.Group();
    const scorch = new THREE.Mesh(new THREE.CircleGeometry(4.6, 40), new THREE.MeshBasicMaterial({ color: "#1b0f0f", transparent: true, opacity: 0.55, depthWrite: false }));
    scorch.rotation.x = -Math.PI / 2;
    scorch.position.set(0, 0.01, -1.4);
    standG.add(scorch);
    this.orb = new THREE.Mesh(new THREE.SphereGeometry(0.28, 20, 20), glowMat("#4ade80", 0.9));
    this.orb.position.set(1.0, 2.6, -1.6);
    standG.add(this.orb);
    for (let i = 0; i < 9; i++) {
      bx(standG, steel, 0.4 + hh(i) * 0.5, 0.3 + hh(i, 1) * 0.5, 0.4 + hh(i, 2) * 0.4, -4 + i * 1.0, 0.2, -3.2 - hh(i, 3), hh(i, 4) * 3);
    }
    standG.visible = false;
    R.add(standG);
    this.rooms.standoff = standG;

    const th = mkRoom("throne", "marble_tiles", "#7c8492", "white_plaster_02", "#5f6772", "#3b424c");
    bx(th, metalDark, 4.2, 0.2, 2.6, 0, 0.1, -2.6);
    bx(th, metalDark, 3.4, 0.2, 2.0, 0, 0.3, -2.6);
    bx(th, metalDark, 1.8, 0.2, 1.4, 0, 0.5, -2.6);
    bx(th, metalDark, 1.8, 2.8, 0.3, 0, 2.0, -3.3);
    for (const sx of [-0.8, 0, 0.8]) {
      const sp = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.9, 6), metalDark);
      sp.position.set(sx, 3.9, -3.3);
      th.add(sp);
    }
    this.gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.22), glowMat("#4ade80"));
    this.gem.position.set(0, 2.7, -3.12);
    th.add(this.gem);
    for (const sx of [-6.0, 6.0]) {
      bx(th, metalDark, 0.9, 4.4, 0.9, sx, 2.2, -3.6);
      const fl = new THREE.Mesh(new THREE.ConeGeometry(0.34, 0.8, 8), glowMat("#22c55e", 0.9));
      fl.position.set(sx, 4.8, -3.6);
      th.add(fl);
    }
    P(th, "Chandelier_01", 0, 5.2, -1.0, 1.4, 0);
    P(th, "portable_searchlight", -4.6, 0, -2.6, 1.1, 0.7);

    const br = mkRoom("brief", "dirty_carpet", "#3a4254", "dark_paneled_wood", "#8a95a8", "#55607a");
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(5.4, 2.7), new THREE.MeshBasicMaterial({ map: screenTex("#4ade80") }));
    scr.position.set(0, 3.3, -4.15);
    br.add(scr);
    P(br, "metal_office_desk", 0, 0, -1.7, 1.25, 0);
    P(br, "desk_lamp_arm_01", -0.9, 0.78, -1.7, 1.0, 0.4);
    P(br, "Television_01", 1.1, 0.78, -1.8, 0.9, -0.2);
    P(br, "Chandelier_01", 0, 5.3, -1.0, 1.2, 0);
    P(br, "drawer_cabinet", -5.6, 0, -3.2, 1.2, 0.3);

    const go = mkRoom("gold", "marble_tiles", "#e8d49c", "white_plaster_02", "#d9b45a", "#c9a24a");
    this.breach = new THREE.Group();
    const brRing = new THREE.Mesh(new THREE.TorusGeometry(1.9, 0.12, 12, 48), glowMat("#38bdf8"));
    const brDisc = new THREE.Mesh(new THREE.CircleGeometry(1.82, 40), glowMat("#0ea5e9", 0.28));
    brDisc.position.z = -0.04;
    this.breach.add(brRing, brDisc);
    this.breach.position.set(0, 2.0, -3.9);
    this.breach.scale.setScalar(0.001);
    go.add(this.breach);
    for (const sx of [-5.5, -2.8, 2.8, 5.5]) {
      bx(go, gold, 0.8, 6.0, 0.8, sx, 3.0, -3.8);
      bx(go, gold, 1.1, 0.3, 1.1, sx, 0.15, -3.8);
    }
    P(go, "Chandelier_01", 0, 5.2, -1.0, 1.6, 0);
    P(go, "sofa_02", -3.6, 0, -2.6, 1.2, 0.35);
    P(go, "wall_clock", 4.6, 3.2, -4.1, 1.2, 0);

    const lab = mkRoom("lab", "marble_tiles", "#e6f0f4", "white_plaster_02", "#9fd8e6", "#cfe9f0");
    const lscr = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 2.1), new THREE.MeshBasicMaterial({ map: screenTex("#38bdf8") }));
    lscr.position.set(-3.4, 3.4, -4.15);
    lab.add(lscr);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.9, 0.09, 12, 40), glowMat("#38bdf8"));
    ring.position.set(3.6, 3.6, -4.1);
    lab.add(ring);
    P(lab, "metal_office_desk", 3.4, 0, -2.8, 1.2, -0.25);
    P(lab, "chemistry_set", 3.3, 0.78, -2.8, 1.2, 0.2);
    P(lab, "industrial_microscope", -3.6, 0, -2.9, 1.1, 0.3);
    P(lab, "Television_01", -5.4, 0, -2.6, 1.0, 0.5);
    P(lab, "Chandelier_01", 0, 5.3, -1.0, 1.1, 0);

    const ma = mkRoom("mansion", "dirty_carpet", "#5a3a3a", "dark_paneled_wood", "#a88660", "#6b5a48");
    P(ma, "wheelchair_01", -0.5, 0, -1.9, 1.0, 0.1);
    P(ma, "drawer_cabinet", 5.4, 0, -3.4, 1.3, -0.3);
    P(ma, "wall_clock", -4.6, 3.4, -4.1, 1.3, 0);
    P(ma, "sofa_02", -5.4, 0, -2.6, 1.2, 0.5);
    P(ma, "Chandelier_01", 0, 5.3, -1.0, 1.3, 0);
  }

  private actor(i: number) {
    while (this.actors.length <= i) this.actors.push(new Actor(this.root));
    return this.actors[i];
  }
  private fx(i: number) {
    while (this.fxs.length <= i) this.fxs.push(new Fx(this.root));
    return this.fxs[i];
  }

  update(beatIdx: number, p: number, t: number, cam: THREE.PerspectiveCamera, scene: THREE.Scene, vert: boolean) {
    cam.layers.enable(NOINK);
    const L = LIGHTS.day;
    TONE.uLitCol.value.set(1.45, 1.35, 1.25);
    TONE.uShadeCol.value.set(0.48, 0.45, 0.62);
    TONE.uShadeLift.value.set(0.03, 0.03, 0.06);
    TONE.uLambert.value = L.lambert;
    TONE.uSideK.value = L.sideK;
    TONE.uTerm.value = L.term;
    TONE.uBounce.value.set(0, 0, 0);
    TONE.uSat.value = 1.04;
    CHAR.uCharTint.value.set(...L.charTint);
    CHAR.uCharShade.value = L.charShade;
    CHAR.uGrad.value = L.charGrad;
    CHAR.uBodyGrad.value = L.bodyGrad;
    CHAR.uSideTint.value.set(...L.sideTint);
    scene.fog = null;
    scene.background = new THREE.Color("#05080c");

    const sc: Scn = SCN[beatIdx] ?? SCN[0];

    const n = sc.shots.length;
    const si = Math.min(n - 1, Math.floor(p * n));
    const u = p * n - si;
    const sh = sc.shots[si];
    const e = ease(u);
    const look = lv(sh.la, sh.lb, e);
    const dm = vert ? 1.28 : 1;
    const raw = lv(sh.a, sh.b, e);
    const pos: V3 = [look[0] + (raw[0] - look[0]) * dm, look[1] + (raw[1] - look[1]) * dm, look[2] + (raw[2] - look[2]) * dm];
    const shake = 0.05 * Math.exp(-u * 9) * (si > 0 ? 1 : 0.5) + (beatIdx === 22 || beatIdx === 0 ? 0.008 : 0);
    cam.position.set(pos[0] + Math.sin(t * 61) * shake, pos[1] + Math.cos(t * 47) * shake, pos[2]);
    cam.up.set(0, 1, 0);
    cam.lookAt(look[0], look[1], look[2]);
    cam.rotateZ(Math.sin(t * 40) * shake * 0.3);
    cam.fov = sh.fov * (vert ? 1.18 : 1);
    cam.near = 0.05;
    cam.far = 200;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();

    for (const [k, m] of Object.entries(this.skyBds)) {
      m.visible = k === sc.sky;
      if (m.visible) m.position.set(cam.position.x, 2.2, cam.position.z);
    }
    this.catcher.visible = !!sc.sky || sc.room === "portal";
    this.catcher.position.set(cam.position.x, 0.003, cam.position.z - 6);
    for (const [k, g] of Object.entries(this.rooms)) g.visible = k === sc.room;
    this.accent.color.set(beatIdx === 12 && p > 0.58 ? "#38bdf8" : sc.acc);
    this.portal.scale.setScalar(1);
    if (beatIdx === 12) {
      this.breach.scale.setScalar(p > 0.58 ? ease((p - 0.58) * 3) : 0.001);
      this.breach.rotation.z = -t * 0.8;
    }
    this.accent.position.set(look[0] - 2.2, 2.8, 1.5);
    this.hemi.intensity = sc.sky ? 0.7 : 0.95;
    this.sun.position.set(look[0] + 4, 7, look[2] + 6);
    this.sun.target.position.set(look[0], 0, look[2]);
    const scam = this.sun.shadow.camera;
    scam.left = -8; scam.right = 8; scam.top = 8; scam.bottom = -8; scam.near = 1; scam.far = 60;
    scam.updateProjectionMatrix();

    this.portal.rotation.z = t * 0.5;
    this.gem.rotation.y = t * 1.6;
    this.gem.scale.setScalar(1 + 0.2 * Math.sin(t * 4));
    const pk = ease(cl(p / 0.72));
    const pp: V3[] = [
      [lerp(-4.0, -0.85, pk), 3.1 + Math.sin(t) * 0.1, -3.2],
      [lerp(4.0, 0.85, pk), 3.1 + Math.cos(t * 1.1) * 0.1, -3.2],
      [0, lerp(5.0, 3.15, pk), -3.8],
    ];
    this.planets.forEach((m, i) => {
      m.position.set(...pp[i]);
      m.rotation.y = t * 0.45 + i;
      m.scale.setScalar(1 + 0.28 * pk);
    });
    this.branches.forEach((b, i) => {
      b.rotation.z = -(i - 4) * 0.2 + Math.sin(t * 1.3 + i) * 0.05;
      const mat = b.material as THREE.MeshStandardMaterial;
      const healed = cl((p - i * 0.07) * 2.2);
      mat.color.setHex(healed > 0.5 ? 0x22c55e : 0xf97316);
      mat.emissive.setHex(healed > 0.5 ? 0x22c55e : 0xea580c);
      mat.emissiveIntensity = 1.1 + 0.8 * Math.sin(t * 3 + i) + healed * 0.6;
    });
    const bolt = (t * 0.65) % 1;
    this.orb.position.set(lerp(1.55, -0.6, bolt), 1.55 + Math.sin(bolt * Math.PI) * 0.35, -1.55);
    this.orb.scale.setScalar(0.8 + 0.45 * Math.sin(bolt * Math.PI));

    const open = Math.floor(t * 7) % 2 === 0;
    const ex = (base: Expr, talk?: boolean): Expr => (talk && open ? "relief_open" : base);
    const cs: CharSpec[] = [];
    const add = (c: Omit<CharSpec, "e"> & { e: Expr }) => cs.push(c);

    switch (beatIdx) {
      case 0: {
        const w = cl(p / 0.35);
        add({
          key: "doom", o: OF.doom, x: 0, z: lerp(-3.6, -1.1, ease(w)), e: ex("stern", true), over: drawDoom, sc: 1.14,
          mode: w < 1 ? "march" : "stand", phase: t * 2.4, talk: true, seed: 1,
          pose: { l: [0.35, 0.25, true], r: [0.85, -0.25 + 0.1 * Math.sin(t * 3), true] },
        });
        break;
      }
      case 2:
        add({ key: "sam", o: OF.sam, x: -1.15, z: -1.1, e: "shock", look: 1, over: drawSam, seed: 2, pose: { l: [0.6, 0.1, true], r: [0.5, 0.2, true] } });
        add({ key: "doom", o: OF.doom, x: 1.05, z: -1.1, e: ex("stern", true), look: -1, over: drawDoom, sc: 1.12, talk: true, seed: 1, pose: { l: [0.85, -0.3, true], r: [0.85, -0.3, true] } });
        break;
      case 4: {
        const w = cl(p / 0.25);
        add({ key: "doom_t", o: OF.doom, x: 0, z: -2.6, e: ex("stern", true), over: drawDoom, mode: "sit", y: 0.5, sc: 1.1, talk: true, seed: 1 });
        add({
          key: w < 1 ? "wanda_walk" : "wanda", o: OF.wanda, x: lerp(-3.4, -1.65, ease(w)), z: -2.15, e: "stern",
          look: 1, over: drawWanda, side: w < 1, phase: t * 2.6, seed: 21, pose: { l: [0.85, 0.25, true], r: [0.85, 0.25, true] },
        });
        break;
      }
      case 9: {
        const w = cl(p / 0.28);
        add({
          key: w < 1 ? "thor_walk" : "thor", o: OF.thor, x: lerp(-4.8, -2.9, ease(w)), z: -2.5, e: "stern", look: 1,
          over: drawThor, side: w < 1, phase: t * 2.8, sc: 1.08, seed: 4, pose: { l: [0.55, 0.35, false], r: [1.1, 0.28, true] },
        });
        add({ key: "ant", o: OF.ant, x: -1.7, z: -2.5, e: "nervous", look: 1, over: drawAnt, sc: 0.92, seed: 5 });
        add({ key: "mbaku", o: OF.mbaku, x: 1.25, z: -1.15, e: "stern", look: -1, over: drawMbaku, sc: 1.15, seed: 8 });
        add({
          key: "shang", o: OF.shang, x: lerp(4.0, 1.9, ease(w)), z: -2.5, e: "neutral", look: -1, over: drawShang,
          mode: w < 1 ? "march" : "stand", phase: t * 2.8, seed: 6, pose: { l: [0.95, 0.35, true], r: [0.95, 0.35, true] },
        });
        add({ key: "shuri", o: OF.shuri, x: 3.0, z: -2.5, e: "grin", look: -1, over: drawShuri, seed: 7 });
        add({ key: "sam", o: OF.sam, x: -0.5, z: -1.0, e: ex("stern", true), over: drawSam, talk: true, seed: 2, pose: { r: [0.6 + 0.2 * Math.sin(t * 3), 0.2, true] } });
        break;
      }
      case 12: {
        const w = cl(p / 0.22);
        const alert = p > 0.58;
        add({
          key: w < 1 ? "steve_walk" : "steve", o: OF.steve, x: lerp(-3.8, -0.95, ease(w)), z: -1.1, e: alert ? "shock" : ex("grin", w >= 1),
          over: drawSteve, side: w < 1, talk: w >= 1 && !alert, seed: 3, phase: t * 3.2, look: alert ? -1 : 1,
        });
        add({ key: "peggy", o: OF.peggy, x: 0.95, z: -1.1, e: alert ? "nervous" : "grin", look: -1, over: drawPeggy, seed: 9 });
        break;
      }
      case 14: {
        const w = cl(p / 0.25);
        const hover = ease(cl((p - 0.2) / 0.3)) * 0.52 + 0.07 * Math.sin(t * 4);
        add({ key: "sue", o: OF.sue, x: -2.0, z: -1.3, e: "grin", look: 1, over: drawSue, seed: 11 });
        add({
          key: w < 1 ? "reed_walk" : "reed", o: OF.reed, x: lerp(-2.8, -0.5, ease(w)), z: -1.1, e: ex("stern", w >= 1),
          over: drawReed, side: w < 1, talk: w >= 1, phase: t * 2.6, seed: 10, pose: { r: [0.5 + 0.25 * Math.sin(t * 2.6), 0.15, true] },
        });
        add({ key: "johnny", o: OF.johnny, x: 0.9, y: hover, z: -1.3, e: "grin", look: -1, over: drawJohnny, seed: 12, pose: { l: [0.95, 0.35, true], r: [0.95, 0.35, true] } });
        add({ key: "thing", o: OF.thing, x: 2.3, z: -1.3, e: "stern", look: -1, over: drawThing, sc: 1.22, seed: 13 });
        break;
      }
      case 16: {
        const w = cl(p / 0.25);
        const lev = ease(cl((p - 0.15) / 0.3)) * 0.48 + 0.06 * Math.sin(t * 3);
        add({
          key: w < 1 ? "gambit_walk" : "gambit", o: OF.gambit, x: lerp(-4.5, -3.3, ease(w)), z: -1.9, e: "grin",
          look: 1, over: drawGambit, side: w < 1, phase: t * 2.6, seed: 17,
        });
        add({ key: "cyclops", o: OF.cyclops, x: -2.0, z: -1.6, e: "stern", look: 1, over: drawCyclops, seed: 16 });
        add({ key: "xavier", o: OF.xavier, x: -0.5, y: 0.52, z: -1.82, e: ex("stern", true), mode: "sit", talk: true, seed: 14 });
        add({ key: "magneto", o: OF.magneto, x: 1.2, y: lev, z: -1.5, e: "stern", look: -1, over: drawMagneto, seed: 15 });
        add({ key: "beast", o: OF.beast, x: 2.5, z: -1.6, e: "grin", look: -1, over: drawBeast, sc: 1.1, seed: 19 });
        add({ key: "night", o: OF.night, x: 3.6, z: -1.9, e: "grin", look: -1, over: drawNight, seed: 18 });
        break;
      }
      case 18:
        add({ key: "loki", o: OF.loki, x: 0, z: -2.2, y: 0.5, e: ex("stern", true), over: drawLoki, talk: true, seed: 20, pose: { l: [0.9, 0.2, true], r: [0.9, -0.2, true] } });
        break;
      case 22: {
        add({ key: "cy", o: OF.cyclops, x: -3.0, z: -2.4, e: "stern", look: 1, over: drawCyclops, seed: 16 });
        add({ key: "mg", o: OF.magneto, x: -2.0, z: -2.4, e: "stern", look: 1, over: drawMagneto, seed: 15 });
        add({ key: "lk", o: OF.loki, x: 0.2, z: -2.5, e: "neutral", look: 1, over: drawLoki, seed: 20 });
        add({ key: "sam", o: OF.sam, x: -3.5, z: -1.0, e: "stern", look: 1, over: drawSam, seed: 2 });
        add({ key: "stv", o: OF.steve, x: -2.6, z: -1.3, e: "stern", look: 1, over: drawSteve, seed: 3 });
        add({ key: "thr", o: OF.thor, x: -1.7, z: -1.2, e: "stern", look: 1, over: drawThor, sc: 1.1, seed: 4, pose: { l: [0.65, 0.25, false], r: [1.05, -0.65, true] } });
        add({ key: "rd", o: OF.reed, x: -0.8, z: -1.0, e: "stern", look: 1, over: drawReed, seed: 10 });
        add({ key: "doom", o: OF.doom, x: 2.0, z: -1.6, e: ex("stern", true), look: -1, over: drawDoom, sc: 1.4, talk: true, seed: 1, pose: { l: [1.0, -0.15, true], r: [0.4, 0.3, false] } });
        add({ key: "wnd", o: OF.wanda, x: 3.15, z: -1.8, e: "stern", look: -1, over: drawWanda, seed: 21, pose: { l: [0.85, 0.25, true], r: [0.85, 0.25, true] } });
        break;
      }
      default:
        break;
    }

    let ai = 0;
    const lightA = -Math.PI / 4;
    for (const c of cs) {
      const a = this.actor(ai++);
      const d = cam.position.distanceTo(this.v.set(c.x, 1.2, c.z));
      const [w, h, k] = tier(d);
      const bl = (t + hh(c.seed, 12) * 2.5) % 2.5 < 0.1;
      const ph = q(c.phase ?? 0, 32);
      const ht = q(Math.sin(t * 1.5 + c.seed * 1.3) * 3, 1);
      const sw = Math.sin(t * 2 + c.seed);
      const pose = c.pose ?? { l: [0.22 + 0.06 * sw, 0.2, true], r: [0.26 - 0.06 * sw, -0.2, true] };
      const qp = (z?: [number, number, boolean?]) => (z ? ([q(z[0], 20), q(z[1], 20), true] as [number, number, boolean]) : undefined);
      const pz = { l: qp(pose.l), r: qp(pose.r) };
      const key = `${c.key}|${c.e}|${c.mode ?? "st"}|${c.side ? 1 : 0}|${ph}|${ht}|${bl ? 1 : 0}|${c.look ?? 0}|${JSON.stringify(pz)}`;
      a.r = this.pool.req(key, w, h, k, (pen: Pen) => {
        if (c.side) {
          bodySide(pen, c.o, { phase: ph, expr: c.e, mode: "march", blink: bl, light: lightA, seed: c.seed, stride: 1.1 });
        } else {
          bodyFront(pen, c.o, {
            phase: ph, expr: c.e, mode: c.mode ?? "stand", blink: bl, light: lightA, seed: c.seed,
            headTilt: ht, look: c.look ?? 0, facing: 0, pose: pz,
          });
          c.over?.(pen);
        }
      });
      const sy = c.sc ?? 1;
      a.mesh.visible = true;
      a.mesh.position.set(c.x, c.y ?? 0, c.z);
      a.mesh.rotation.set(0, Math.atan2(cam.position.x - c.x, cam.position.z - c.z), Math.sin(t * 1.4 + c.seed * 2.1) * 0.014);
      a.mesh.scale.set(sy, sy, sy);
      a.mesh.castShadow = true;
    }
    for (let i = ai; i < this.actors.length; i++) this.actors[i].mesh.visible = false;

    const fl: FxSpec[] = [];
    const sk = `s${sc.fx}`;
    const cx = look[0];
    for (let i = 0; i < 16; i++) {
      const uu = (t * (0.18 + hh(i) * 0.2) + hh(i, 3)) % 1;
      fl.push({
        key: sk, draw: sparkDraw(sc.fx),
        at: [cx + (hh(i, 1) - 0.5) * 7 + Math.sin(t * 1.3 + i) * 0.2, 0.1 + uu * 4.2, -0.5 - hh(i, 2) * 3.4],
        w: 0.13 * (1 - uu * 0.6), soft: true, rot: t * 2 + i,
      });
    }
    if (beatIdx === 22) {
      const bolt = (t * 0.65) % 1;
      fl.push({ key: "gdoom", draw: glowDraw("rgba(74,222,128,0.85)"), at: [lerp(1.55, -0.6, bolt), 1.55 + Math.sin(bolt * Math.PI) * 0.35, -1.5], w: 0.95 + 0.35 * Math.sin(bolt * Math.PI), soft: true });
      fl.push({ key: "sthor", draw: sparkDraw("#38bdf8"), at: [-1.45, 2.05, -1.15], w: 0.45 + 0.15 * Math.sin(t * 11), soft: true, rot: t * 5 });
    }
    if (beatIdx === 18) {
      for (let i = 0; i < 6; i++) {
        fl.push({ key: "gy", draw: glowDraw("rgba(250,204,21,0.9)"), at: [(i - 2.5) * 0.8, 3.4 + Math.sin(t * 2 + i) * 0.5, -3.4], w: 0.7, soft: true });
      }
    }
    if (beatIdx === 4) {
      fl.push({ key: "gg", draw: glowDraw("rgba(74,222,128,0.8)"), at: [0, 2.7, -3.0], w: 0.9 + 0.15 * Math.sin(t * 4), soft: true });
      const cb = (t * 0.8) % 1;
      fl.push({ key: "swnd", draw: sparkDraw("#ef4444"), at: [lerp(-1.4, 0, cb), lerp(1.3, 2.7, cb), -2.4], w: 0.35, soft: true, rot: t * 6 });
    }
    if (beatIdx === 14 && p > 0.2) {
      fl.push({ key: "sfir", draw: sparkDraw("#f97316"), at: [0.9, 0.35 + 0.15 * Math.sin(t * 8), -1.3], w: 0.45, soft: true, rot: t * 5 });
    }
    let fi = 0;
    for (const f of fl) {
      const e2 = this.fx(fi++);
      e2.r = this.pool.req(f.key, 128, 128, 1, f.draw);
      e2.use(!!f.soft);
      e2.mesh.visible = true;
      e2.mesh.position.set(...f.at);
      e2.mesh.renderOrder = f.soft ? 5 : 0;
      e2.mesh.quaternion.copy(cam.quaternion);
      e2.mesh.rotateZ(f.rot ?? 0);
      e2.mesh.scale.set(f.w, f.w, 1);
    }
    for (let i = fi; i < this.fxs.length; i++) this.fxs[i].mesh.visible = false;

    this.pool.flush();
    for (let i = 0; i < ai; i++) this.actors[i].bind();
    for (let i = 0; i < fi; i++) this.fxs[i].bind();
    void HANDS;
  }
}

const Inner: React.FC<{ A: Assets; beatIdx: number; p: number; t: number; vert: boolean }> = ({ A, beatIdx, p, t, vert }) => {
  const { camera, gl, scene } = useThree();
  const world = useMemo(() => new DWorld(A), [A]);
  useEffect(() => {
    gl.toneMapping = THREE.NeutralToneMapping;
    gl.toneMappingExposure = 1.05;
    gl.outputColorSpace = THREE.SRGBColorSpace;
  }, [gl]);
  world.update(beatIdx, p, t, camera as THREE.PerspectiveCamera, scene, vert);
  noInkFallback(world.root);
  return <primitive object={world.root} dispose={null} />;
};

export const DoomsdayWorld: React.FC<{
  beatIdx: number;
  p: number;
  t: number;
  width: number;
  height: number;
}> = ({ beatIdx, p, t, width, height }) => {
  const A = useDoomAssets();
  if (!A) return null;
  return (
    <ThreeCanvas
      width={width}
      height={height}
      shadows
      camera={{ fov: 44, near: 0.05, far: 150 }}
      gl={{ preserveDrawingBuffer: true, antialias: true, stencil: false, powerPreference: "high-performance" }}
    >
      <Inner A={A} beatIdx={beatIdx} p={p} t={t} vert={height > width} />
    </ThreeCanvas>
  );
};
