import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { continueRender, delayRender, staticFile } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { Pen, bodyFront, Expr, Outfit, HANDS } from "../bridge/toon";
import { Pool, Actor } from "../bridge/cast";
import { NOINK, noInkFallback } from "../bridge/ink";
import { Assets, surf, prop } from "../germs/gassets";
import { LIGHTS } from "../bridge/lights";
import { TONE, CHAR } from "../bridge/shade";

const BACKDROPS = [
  "castle_zavelstein_cellar",
  "bank_vault",
  "tv_studio",
  "qwantani_moonrise",
  "mirrored_hall",
  "roofless_ruins",
] as const;

const DOOM_TEX = ["metal_plate", "dark_paneled_wood", "marble_tiles", "dirty_carpet"] as const;

const DOOM_MODELS = [
  "metal_office_desk",
  "desk_lamp_arm_01",
  "Television_01",
  "chemistry_set",
  "industrial_microscope",
  "wheelchair_01",
  "Chandelier_01",
  "portable_searchlight",
] as const;

let doomAssetsPromise: Promise<Assets> | null = null;
const loadDoomAssets = () => {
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
    Promise.all(BACKDROPS.map(bdl)),
  ]).then(([t, m, bd]) => ({
    bd: Object.fromEntries(bd.filter((e) => e[1])) as Assets["bd"],
    tex: Object.fromEntries(t.filter((e) => e[1])) as Assets["tex"],
    models: Object.fromEntries(m.filter((e) => e[1])) as Assets["models"],
  }));
  return doomAssetsPromise;
};

const useDoomAssets = () => {
  const [a, setA] = useState<Assets | null>(null);
  const [handle] = useState(() => delayRender("doomsday cooper assets", { timeoutInMilliseconds: 180000 }));
  useEffect(() => {
    loadDoomAssets().then((x) => {
      setA(x);
      continueRender(handle);
    });
  }, [handle]);
  return a;
};

// Cooper-style Character Outfits for Marvel Cast
const DOOM_OUTFIT: Outfit = {
  jacket: "#15803d",
  pants: "#1e293b",
  boots: "#0f172a",
  hat: "none",
  skin: "#cbd5e1",
  buttons: "#4ade80",
  belt: "#064e3b",
  build: "adult",
};

const SAM_OUTFIT: Outfit = {
  jacket: "#1d4ed8",
  pants: "#1e293b",
  boots: "#dc2626",
  hat: "none",
  hair: "#18181b",
  skin: "#7c4a2d",
  buttons: "#f8fafc",
  belt: "#dc2626",
  build: "adult",
};

const STEVE_OUTFIT: Outfit = {
  jacket: "#1e3a8a",
  pants: "#1e293b",
  boots: "#7f1d1d",
  hat: "none",
  hair: "#d4a359",
  skin: "#f0c8a0",
  buttons: "#e2e8f0",
  belt: "#7f1d1d",
  build: "adult",
};

const REED_OUTFIT: Outfit = {
  jacket: "#0284c7",
  pants: "#0369a1",
  boots: "#0f172a",
  hat: "none",
  hair: "#3f2e21",
  skin: "#ecc09b",
  buttons: "#bae6fd",
  belt: "#f8fafc",
  build: "adult",
};

const XAVIER_OUTFIT: Outfit = {
  jacket: "#334155",
  pants: "#1e293b",
  boots: "#0f172a",
  hat: "none",
  skin: "#f3ccb0",
  buttons: "#facc15",
  build: "adult",
};

const LOKI_OUTFIT: Outfit = {
  jacket: "#166534",
  pants: "#052e16",
  boots: "#0f172a",
  hat: "none",
  hair: "#111827",
  skin: "#f5d0b5",
  buttons: "#facc15",
  belt: "#eab308",
  build: "adult",
};

// Custom overlays drawn onto Cooper's Pen canvas (Doom hood/mask, Loki horns, Cap shield)
const drawDoomMask = (p: Pen) => {
  const g = p.g;
  // Green hood arc over head
  g.fillStyle = "#15803d";
  g.strokeStyle = "#1c1c22";
  g.lineWidth = 8;
  g.beginPath();
  g.arc(300, 215, 130, Math.PI * 0.92, Math.PI * 2.08);
  g.closePath();
  g.fill();
  g.stroke();
  // Glowing green eyes
  g.fillStyle = "#4ade80";
  g.fillRect(245, 222, 34, 14);
  g.fillRect(321, 222, 34, 14);
};

const drawLokiHorns = (p: Pen) => {
  const g = p.g;
  g.fillStyle = "#facc15";
  g.strokeStyle = "#1c1c22";
  g.lineWidth = 7;
  // Left horn
  g.beginPath();
  g.moveTo(225, 165);
  g.quadraticCurveTo(175, 50, 235, 15);
  g.quadraticCurveTo(215, 75, 250, 155);
  g.closePath();
  g.fill();
  g.stroke();
  // Right horn
  g.beginPath();
  g.moveTo(375, 165);
  g.quadraticCurveTo(425, 50, 365, 15);
  g.quadraticCurveTo(385, 75, 350, 155);
  g.closePath();
  g.fill();
  g.stroke();
};

const drawShield = (p: Pen) => {
  const g = p.g;
  const cx = HANDS.r[0] + 15;
  const cy = HANDS.r[1] - 20;
  g.lineWidth = 6;
  g.strokeStyle = "#1c1c22";
  for (const [r, col] of [
    [95, "#dc2626"],
    [68, "#f8fafc"],
    [42, "#1d4ed8"],
  ] as const) {
    g.fillStyle = col;
    g.beginPath();
    g.arc(cx, cy, r, 0, Math.PI * 2);
    g.fill();
    g.stroke();
  }
};

class DWorld {
  root = new THREE.Group();
  private pool = new Pool();
  private actors: Actor[] = [];
  private stageBds: Record<string, THREE.Mesh> = {};
  private floor: THREE.Mesh;
  private backWall: THREE.Mesh;
  private desk: THREE.Group | null = null;
  private lamp: THREE.Group | null = null;
  private tv: THREE.Group | null = null;
  private chem: THREE.Group | null = null;
  private micro: THREE.Group | null = null;
  private chair: THREE.Group | null = null;
  private searchlight: THREE.Group | null = null;
  private sun: THREE.DirectionalLight;
  private hemi: THREE.HemisphereLight;
  private accent: THREE.PointLight;
  private planets: THREE.Group;

  constructor(A: Assets) {
    const R = this.root;
    this.hemi = new THREE.HemisphereLight("#d8f3e5", "#1c2430", 0.9);
    this.sun = new THREE.DirectionalLight("#fff1dc", 2.2);
    this.sun.position.set(4, 7, 5);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(1024, 1024);
    this.accent = new THREE.PointLight("#22c55e", 3.5, 18);
    this.accent.position.set(-2.5, 2.5, 1.5);
    R.add(this.hemi, this.sun, this.sun.target, this.accent);

    // Curved Polyhaven Backdrops (Cooper style)
    for (const [n, tx] of Object.entries(A.bd)) {
      const geo = new THREE.CylinderGeometry(12, 12, 8.2, 40, 1, true, Math.PI * 0.72, Math.PI * 0.56);
      geo.scale(-1, 1, 1);
      const mat = new THREE.MeshBasicMaterial({ map: tx, side: THREE.FrontSide, depthWrite: true, fog: false });
      const m = new THREE.Mesh(geo, mat);
      m.position.set(0, 2.1, 0);
      m.layers.set(NOINK);
      m.visible = false;
      m.frustumCulled = false;
      R.add(m);
      this.stageBds[n] = m;
    }

    // Textured floor + back stage platform
    this.floor = new THREE.Mesh(
      new THREE.PlaneGeometry(24, 24),
      surf(A, "metal_plate", 2.0, "#cbd5e1")
    );
    this.floor.rotation.x = -Math.PI / 2;
    this.floor.receiveShadow = true;
    R.add(this.floor);

    this.backWall = new THREE.Mesh(
      new THREE.BoxGeometry(8, 0.35, 4),
      surf(A, "marble_tiles", 1.5, "#64748b")
    );
    this.backWall.position.set(0, 0.17, -1.8);
    this.backWall.receiveShadow = true;
    R.add(this.backWall);

    // Real Polyhaven 3D Props
    const addProp = (name: string, pos: [number, number, number], rotY = 0, sc = 1) => {
      const m = prop(A, name as any, pos[0], pos[1], pos[2], { scale: sc, yaw: rotY });
      R.add(m);
      return m;
    };
    this.desk = addProp("metal_office_desk", [1.5, 0, -1.2], -0.35, 1.0);
    this.lamp = addProp("desk_lamp_arm_01", [1.3, 0.78, -1.1], -0.4, 1.0);
    this.tv = addProp("Television_01", [-1.7, 0.78, -1.2], 0.35, 1.1);
    this.chem = addProp("chemistry_set", [1.4, 0.78, -1.1], 0.2, 1.2);
    this.micro = addProp("industrial_microscope", [-1.5, 0.78, -1.1], 0.3, 1.1);
    this.chair = addProp("wheelchair_01", [-1.2, 0, -0.8], 0.4, 1.0);
    this.searchlight = addProp("portable_searchlight", [-2.4, 0, -1.6], 0.5, 1.2);

    // 3 Universes cluster for Beat 2
    this.planets = new THREE.Group();
    const mkPlanet = (col: string, pos: [number, number, number], r: number) => {
      const g = new THREE.Group();
      const s = new THREE.Mesh(
        new THREE.SphereGeometry(r, 24, 24),
        new THREE.MeshStandardMaterial({ color: col, roughness: 0.35, metalness: 0.2 })
      );
      g.add(s);
      g.position.set(...pos);
      return g;
    };
    this.planets.add(
      mkPlanet("#ef4444", [-2.2, 2.2, -2.5], 0.65),
      mkPlanet("#38bdf8", [2.2, 2.3, -2.5], 0.62),
      mkPlanet("#facc15", [0, 2.8, -3.5], 0.6)
    );
    R.add(this.planets);
  }

  private actor(i: number) {
    while (this.actors.length <= i) this.actors.push(new Actor(this.root));
    return this.actors[i];
  }

  update(beatIdx: number, p: number, t: number, cam: THREE.PerspectiveCamera) {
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
    // Select backdrop per scene
    const bdMap: Record<number, string> = {
      0: "qwantani_moonrise",
      2: "roofless_ruins",
      4: "castle_zavelstein_cellar",
      9: "tv_studio",
      12: "mirrored_hall",
      14: "bank_vault",
      16: "bank_vault",
      18: "qwantani_moonrise",
      22: "castle_zavelstein_cellar",
    };
    const wantBd = bdMap[beatIdx] ?? "castle_zavelstein_cellar";
    for (const [k, m] of Object.entries(this.stageBds)) m.visible = k === wantBd;

    // Toggle props per scene so each room feels distinct
    if (this.desk) this.desk.visible = [9, 14].includes(beatIdx);
    if (this.lamp) this.lamp.visible = [9, 14].includes(beatIdx);
    if (this.tv) this.tv.visible = [0, 9, 22].includes(beatIdx);
    if (this.chem) this.chem.visible = beatIdx === 14;
    if (this.micro) this.micro.visible = beatIdx === 14;
    if (this.chair) this.chair.visible = beatIdx === 16;
    if (this.searchlight) this.searchlight.visible = [4, 16, 22].includes(beatIdx);
    this.planets.visible = beatIdx === 2;
    this.planets.rotation.y = t * 0.25;

    // Camera choreography
    const k = p * p * (3 - 2 * p);
    const camPos: [number, number, number] = [
      Math.sin(k * 1.1) * 1.4 - 0.6 + k * 1.2,
      1.45 + Math.sin(t * 0.7) * 0.04,
      4.4 - k * 0.9,
    ];
    cam.position.set(...camPos);
    cam.lookAt(0, 1.1, -0.8);

    // Accent light color
    this.accent.color.set(
      beatIdx === 12 ? "#f59e0b" : beatIdx === 14 ? "#38bdf8" : beatIdx === 16 ? "#facc15" : "#22c55e"
    );

    // Talking Cooper-style bean-head cast
    const mouthOpen = Math.sin(t * 16) > 0.15;
    const talkExpr = (base: Expr): Expr => (mouthOpen ? "laugh" : base);

    type CharSpec = {
      key: string;
      outfit: Outfit;
      x: number;
      z: number;
      expr: Expr;
      look?: number;
      over?: (pen: Pen) => void;
    };
    const chars: CharSpec[] = [];

    if (beatIdx === 0 || beatIdx === 4 || beatIdx === 22) {
      chars.push({
        key: `doom_${mouthOpen ? 1 : 0}`,
        outfit: DOOM_OUTFIT,
        x: 0,
        z: -0.9,
        expr: talkExpr("stern"),
        over: drawDoomMask,
      });
    } else if (beatIdx === 2) {
      chars.push(
        { key: `sam_${mouthOpen ? 1 : 0}`, outfit: SAM_OUTFIT, x: -1.1, z: -0.9, expr: "shock", look: 1, over: drawShield },
        { key: "doom_2", outfit: DOOM_OUTFIT, x: 0.9, z: -0.9, expr: "stern", look: -1, over: drawDoomMask }
      );
    } else if (beatIdx === 9) {
      chars.push(
        { key: `sam_main_${mouthOpen ? 1 : 0}`, outfit: SAM_OUTFIT, x: -0.35, z: -0.9, expr: talkExpr("stern"), over: drawShield },
        { key: "steve_bg", outfit: STEVE_OUTFIT, x: 0.95, z: -1.3, expr: "neutral", look: -1 }
      );
    } else if (beatIdx === 12) {
      chars.push({
        key: `steve_main_${mouthOpen ? 1 : 0}`,
        outfit: STEVE_OUTFIT,
        x: 0,
        z: -0.9,
        expr: talkExpr("relief"),
        over: drawShield,
      });
    } else if (beatIdx === 14) {
      chars.push({
        key: `reed_${mouthOpen ? 1 : 0}`,
        outfit: REED_OUTFIT,
        x: -0.25,
        z: -0.9,
        expr: talkExpr("stern"),
      });
    } else if (beatIdx === 16) {
      chars.push({
        key: `xavier_${mouthOpen ? 1 : 0}`,
        outfit: XAVIER_OUTFIT,
        x: 0.1,
        z: -0.9,
        expr: talkExpr("stern"),
      });
    } else if (beatIdx === 18) {
      chars.push({
        key: `loki_${mouthOpen ? 1 : 0}`,
        outfit: LOKI_OUTFIT,
        x: 0,
        z: -0.9,
        expr: talkExpr("mystery" as any),
        over: drawLokiHorns,
      });
    }

    let ai = 0;
    for (const c of chars) {
      const a = this.actor(ai++);
      a.r = this.pool.req(c.key, 900, 1500, 1.5, (pen) => {
        bodyFront(pen, c.outfit, {
          seed: ai + 1,
          expr: c.expr,
          look: c.look ?? 0,
          blink: 0,
          pose: { l: [0.25, 0.2], r: [0.3, -0.2] },
        });
        if (c.over) c.over(pen);
      });
      a.mesh.visible = true;
      a.mesh.position.set(c.x, 0.35, c.z);
      a.mesh.rotation.set(0, Math.atan2(cam.position.x - c.x, cam.position.z - c.z), 0);
      a.mesh.scale.set(1, 1, 1);
      a.mesh.castShadow = true;
    }
    for (let i = ai; i < this.actors.length; i++) this.actors[i].mesh.visible = false;

    this.pool.flush();
    for (let i = 0; i < ai; i++) this.actors[i].bind();
    void HANDS;
  }
}

const Inner: React.FC<{ A: Assets; beatIdx: number; p: number; t: number }> = ({ A, beatIdx, p, t }) => {
  const { camera, gl } = useThree();
  const world = useMemo(() => new DWorld(A), [A]);
  useEffect(() => {
    gl.toneMapping = THREE.NeutralToneMapping;
    gl.toneMappingExposure = 1.05;
    gl.outputColorSpace = THREE.SRGBColorSpace;
  }, [gl]);
  world.update(beatIdx, p, t, camera as THREE.PerspectiveCamera);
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
      <Inner A={A} beatIdx={beatIdx} p={p} t={t} />
    </ThreeCanvas>
  );
};
