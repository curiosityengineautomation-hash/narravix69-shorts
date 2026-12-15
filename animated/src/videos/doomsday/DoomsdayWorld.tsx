import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { GroundedSkybox } from "three/examples/jsm/objects/GroundedSkybox.js";
import { continueRender, delayRender, staticFile } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { Pen, bodyFront, Expr, Outfit, HANDS } from "../bridge/toon";
import { Pool, Actor } from "../bridge/cast";
import { NOINK, noInkFallback } from "../bridge/ink";
import { LIGHTS } from "../bridge/lights";
import { TONE, CHAR } from "../bridge/shade";
import { Assets, surf, prop } from "../germs/gassets";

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
  "book_encyclopedia_set_01",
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
    Promise.all(SKY_BACKDROPS.map(bdl)),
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

// Cooper-style Character Outfits
const DOOM_OUTFIT: Outfit = {
  jacket: "#15803d",
  pants: "#1e293b",
  boots: "#0f172a",
  hat: "none",
  skin: "#94a3b8",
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

// Proper Doctor Doom metallic mask + emerald hood wrapping the head
const drawDoomMask = (p: Pen) => {
  const g = p.g;
  // Metallic silver faceplate covering the face
  g.fillStyle = "#cbd5e1";
  g.strokeStyle = "#1c1c22";
  g.lineWidth = 7;
  g.beginPath();
  g.ellipse(300, 265, 92, 102, 0, 0, Math.PI * 2);
  g.fill();
  g.stroke();

  // Emerald hood framing the mask
  g.strokeStyle = "#15803d";
  g.lineWidth = 34;
  g.beginPath();
  g.arc(300, 260, 114, Math.PI * 0.78, Math.PI * 2.22);
  g.stroke();

  g.strokeStyle = "#1c1c22";
  g.lineWidth = 7;
  g.beginPath();
  g.arc(300, 260, 131, Math.PI * 0.78, Math.PI * 2.22);
  g.stroke();

  // Glowing green eyes + metallic mouth grille
  g.fillStyle = "#0f172a";
  g.fillRect(246, 240, 42, 18);
  g.fillRect(312, 240, 42, 18);
  g.fillStyle = "#4ade80";
  g.fillRect(252, 244, 30, 10);
  g.fillRect(318, 244, 30, 10);

  g.strokeStyle = "#475569";
  g.lineWidth = 4;
  for (let x = 272; x <= 328; x += 14) {
    g.beginPath();
    g.moveTo(x, 305);
    g.lineTo(x, 330);
    g.stroke();
  }
};

const drawLokiHorns = (p: Pen) => {
  const g = p.g;
  g.fillStyle = "#facc15";
  g.strokeStyle = "#1c1c22";
  g.lineWidth = 7;
  g.beginPath();
  g.moveTo(228, 175);
  g.quadraticCurveTo(175, 48, 238, 16);
  g.quadraticCurveTo(218, 80, 255, 162);
  g.closePath();
  g.fill();
  g.stroke();

  g.beginPath();
  g.moveTo(372, 175);
  g.quadraticCurveTo(425, 48, 362, 16);
  g.quadraticCurveTo(382, 80, 345, 162);
  g.closePath();
  g.fill();
  g.stroke();
};

// Shield held at side/hip, never covering the character's face
const drawShield = (p: Pen) => {
  const g = p.g;
  const cx = HANDS.r[0] + 68;
  const cy = HANDS.r[1] + 45;
  g.lineWidth = 6;
  g.strokeStyle = "#1c1c22";
  for (const [r, col] of [
    [92, "#dc2626"],
    [66, "#f8fafc"],
    [40, "#1d4ed8"],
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
  private skyBds: Record<string, THREE.Mesh> = {};
  private catcher: THREE.Mesh;
  private roomGroup: THREE.Group;
  private roomFloor: THREE.Mesh;
  private roomBack: THREE.Mesh;
  private roomLeft: THREE.Mesh;
  private roomRight: THREE.Mesh;
  private roomCeil: THREE.Mesh;
  private desk: THREE.Group;
  private lamp: THREE.Group;
  private tv: THREE.Group;
  private chem: THREE.Group;
  private micro: THREE.Group;
  private chair: THREE.Group;
  private sofa: THREE.Group;
  private searchlight: THREE.Group;
  private sun: THREE.DirectionalLight;
  private hemi: THREE.HemisphereLight;
  private accent: THREE.PointLight;
  private planets: THREE.Group;
  private lokiBranches: THREE.Group;

  constructor(A: Assets) {
    const R = this.root;
    this.hemi = new THREE.HemisphereLight("#d8f3e5", "#1c2430", 0.95);
    this.sun = new THREE.DirectionalLight("#fff1dc", 2.2);
    this.sun.position.set(4, 7, 5);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(1024, 1024);
    this.accent = new THREE.PointLight("#22c55e", 3.2, 18);
    this.accent.position.set(-2.5, 2.8, 1.5);
    R.add(this.hemi, this.sun, this.sun.target, this.accent);

    // 1. Seamless GroundedSkyboxes for outdoor/cosmic scenes (no wrap-around seam!)
    for (const [n, tx] of Object.entries(A.bd)) {
      const m = new GroundedSkybox(tx, 1.6, 36, 96);
      const mm = m.material as THREE.MeshBasicMaterial;
      mm.depthWrite = true;
      mm.fog = false;
      m.layers.set(NOINK);
      m.visible = false;
      m.frustumCulled = false;
      R.add(m);
      this.skyBds[n] = m;
    }

    // Shadow catcher on outdoor ground
    this.catcher = new THREE.Mesh(
      new THREE.PlaneGeometry(40, 40),
      new THREE.ShadowMaterial({ color: "#0b1118", opacity: 0.42, depthWrite: false })
    );
    this.catcher.rotation.x = -Math.PI / 2;
    this.catcher.receiveShadow = true;
    R.add(this.catcher);

    // 2. Real Enclosed 3D Room for indoor scenes (no floating block, no photo seam!)
    this.roomGroup = new THREE.Group();
    const floorMat = surf(A, "marble_tiles", 2.2, "#cbd5e1");
    const wallMat = surf(A, "dark_paneled_wood", 2.0, "#94a3b8");
    const ceilMat = surf(A, "white_plaster_02", 2.5, "#64748b");

    this.roomFloor = new THREE.Mesh(new THREE.PlaneGeometry(14, 12), floorMat);
    this.roomFloor.rotation.x = -Math.PI / 2;
    this.roomFloor.receiveShadow = true;

    this.roomBack = new THREE.Mesh(new THREE.PlaneGeometry(14, 6), wallMat);
    this.roomBack.position.set(0, 3, -4.2);
    this.roomBack.receiveShadow = true;

    this.roomLeft = new THREE.Mesh(new THREE.PlaneGeometry(12, 6), wallMat);
    this.roomLeft.position.set(-6.5, 3, 1.5);
    this.roomLeft.rotation.y = Math.PI / 2;
    this.roomLeft.receiveShadow = true;

    this.roomRight = new THREE.Mesh(new THREE.PlaneGeometry(12, 6), wallMat);
    this.roomRight.position.set(6.5, 3, 1.5);
    this.roomRight.rotation.y = -Math.PI / 2;
    this.roomRight.receiveShadow = true;

    this.roomCeil = new THREE.Mesh(new THREE.PlaneGeometry(14, 12), ceilMat);
    this.roomCeil.position.set(0, 6, 1.5);
    this.roomCeil.rotation.x = Math.PI / 2;

    this.roomGroup.add(this.roomFloor, this.roomBack, this.roomLeft, this.roomRight, this.roomCeil);
    R.add(this.roomGroup);

    // 3. Real Polyhaven 3D Props properly grounded at y=0 (or desk top y=0.76)
    const addProp = (name: string, x: number, y: number, z: number, yaw = 0, scale = 1) => {
      const m = prop(A, name as any, x, y, z, { scale, yaw });
      R.add(m);
      return m;
    };
    this.desk = addProp("metal_office_desk", 1.55, 0, -1.6, -0.3, 1.0);
    this.lamp = addProp("desk_lamp_arm_01", 1.35, 0.76, -1.5, -0.4, 1.0);
    this.tv = addProp("Television_01", -1.9, 0.76, -2.1, 0.35, 1.05);
    this.chem = addProp("chemistry_set", 1.45, 0.76, -1.55, 0.2, 1.15);
    this.micro = addProp("industrial_microscope", -1.65, 0, -1.7, 0.3, 1.1);
    this.chair = addProp("wheelchair_01", -1.15, 0, -1.25, 0.45, 1.0);
    this.sofa = addProp("sofa_02", -2.2, 0, -2.5, 0.4, 1.0);
    this.searchlight = addProp("portable_searchlight", -2.4, 0, -2.0, 0.5, 1.15);

    // 4. 3 Universes cluster for Beat 2
    this.planets = new THREE.Group();
    const mkPlanet = (col: string, pos: [number, number, number], r: number) => {
      const s = new THREE.Mesh(
        new THREE.SphereGeometry(r, 24, 24),
        new THREE.MeshStandardMaterial({ color: col, roughness: 0.35, metalness: 0.2 })
      );
      s.position.set(...pos);
      return s;
    };
    this.planets.add(
      mkPlanet("#ef4444", [-2.3, 2.5, -3.2], 0.65),
      mkPlanet("#38bdf8", [2.3, 2.5, -3.2], 0.62),
      mkPlanet("#facc15", [0, 3.1, -4.0], 0.6)
    );
    R.add(this.planets);

    // 5. Loki Yggdrasil glowing branches for Beat 18
    this.lokiBranches = new THREE.Group();
    [-2.0, -1.1, -0.4, 0.4, 1.1, 2.0].forEach((bx, i) => {
      const br = new THREE.Mesh(
        new THREE.CylinderGeometry(0.06, 0.14, 5.0, 10),
        new THREE.MeshStandardMaterial({
          color: i % 2 === 0 ? "#22c55e" : "#facc15",
          emissive: i % 2 === 0 ? "#16a34a" : "#eab308",
          emissiveIntensity: 1.4,
        })
      );
      br.position.set(bx * 0.85, 2.6, -2.4);
      br.rotation.z = -bx * 0.22;
      this.lokiBranches.add(br);
    });
    R.add(this.lokiBranches);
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

    const isOutdoor = [0, 2, 18].includes(beatIdx);
    const wantSky = beatIdx === 2 ? "roofless_ruins" : "qwantani_moonrise";
    for (const [k, m] of Object.entries(this.skyBds)) m.visible = isOutdoor && k === wantSky;
    this.catcher.visible = isOutdoor;
    this.roomGroup.visible = !isOutdoor;

    // Props visibility per scene
    this.desk.visible = [9, 14].includes(beatIdx);
    this.lamp.visible = [9, 14].includes(beatIdx);
    this.tv.visible = [9, 22].includes(beatIdx);
    this.chem.visible = beatIdx === 14;
    this.micro.visible = beatIdx === 14;
    this.chair.visible = beatIdx === 16;
    this.sofa.visible = [12, 22].includes(beatIdx);
    this.searchlight.visible = [4, 16, 22].includes(beatIdx);
    this.planets.visible = beatIdx === 2;
    this.planets.rotation.y = t * 0.25;
    this.lokiBranches.visible = beatIdx === 18;

    const k = p * p * (3 - 2 * p);
    cam.position.set(Math.sin(k * 1.1) * 1.1 - 0.4 + k * 0.8, 1.4 + Math.sin(t * 0.7) * 0.03, 4.1 - k * 0.7);
    cam.lookAt(0, 1.05, -1.0);

    this.accent.color.set(
      beatIdx === 12 ? "#f59e0b" : beatIdx === 14 ? "#38bdf8" : beatIdx === 16 ? "#facc15" : "#22c55e"
    );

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
        z: -1.1,
        expr: talkExpr("stern"),
        over: drawDoomMask,
      });
    } else if (beatIdx === 2) {
      chars.push(
        { key: `sam_${mouthOpen ? 1 : 0}`, outfit: SAM_OUTFIT, x: -1.0, z: -1.1, expr: "shock", look: 1, over: drawShield },
        { key: "doom_2", outfit: DOOM_OUTFIT, x: 0.95, z: -1.1, expr: "stern", look: -1, over: drawDoomMask }
      );
    } else if (beatIdx === 9) {
      chars.push(
        { key: `sam_main_${mouthOpen ? 1 : 0}`, outfit: SAM_OUTFIT, x: -0.4, z: -1.1, expr: talkExpr("stern"), over: drawShield },
        { key: "steve_bg", outfit: STEVE_OUTFIT, x: 0.9, z: -1.5, expr: "neutral", look: -1 }
      );
    } else if (beatIdx === 12) {
      chars.push({
        key: `steve_main_${mouthOpen ? 1 : 0}`,
        outfit: STEVE_OUTFIT,
        x: 0,
        z: -1.1,
        expr: talkExpr("relief"),
        over: drawShield,
      });
    } else if (beatIdx === 14) {
      chars.push({
        key: `reed_${mouthOpen ? 1 : 0}`,
        outfit: REED_OUTFIT,
        x: -0.25,
        z: -1.1,
        expr: talkExpr("stern"),
      });
    } else if (beatIdx === 16) {
      chars.push({
        key: `xavier_${mouthOpen ? 1 : 0}`,
        outfit: XAVIER_OUTFIT,
        x: 0.15,
        z: -1.1,
        expr: talkExpr("stern"),
      });
    } else if (beatIdx === 18) {
      chars.push({
        key: `loki_${mouthOpen ? 1 : 0}`,
        outfit: LOKI_OUTFIT,
        x: 0,
        z: -1.1,
        expr: talkExpr("stern"),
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
      a.mesh.position.set(c.x, 0, c.z);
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
