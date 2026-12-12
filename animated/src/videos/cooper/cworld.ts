// "The Man Who Vanished at 10,000 Feet" (D.B. Cooper, 1971): Custom 1971 3D backdrops + 360 outdoors + lip-synced bean-head cast.
import * as THREE from "three";
import { GroundedSkybox } from "three/examples/jsm/objects/GroundedSkybox.js";
import { Pen, bodyFront, bodySide, Expr, Outfit, HANDS } from "../bridge/toon";
import { Pool, Actor, Fx } from "../bridge/cast";
import { lam, boxGeo, Batch, V } from "../bridge/build";
import { LIGHTS } from "../bridge/lights";
import { TONE, CHAR } from "../bridge/shade";
import { NOINK } from "../bridge/ink";
import { drawSweat, drawSparkle } from "../lamp/ltoon";
import { Assets, surf, prop } from "../germs/gassets";
import {
  FPS, V3, shotAt, camAt, shakeAt, MOUTH, QUOTES, SHOT_BD, SKY_CFG,
  TERMINAL, CABIN, COCKPIT, WOODS, RIVER, EVIDENCE, clamp01, lerp,
} from "./cstory";
import { COOPER, ATTENDANT, PILOT, FBI, CITIZEN, BOY, shades, notePaper, bourbonGlass, briefcaseHand, cashBundle, flashlight } from "./cparts";

const L = LIGHTS.day;
const tier = (d: number): [number, number, number] => (d < 1.8 ? [900, 1500, 1.5] : d < 4.5 ? [600, 1000, 1.0] : [450, 750, 0.75]);
const q = (v: number, n = 12) => Math.round(v * n) / n;
const hh = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };

type Card = { key: string; draw: (p: Pen) => void; at: V3; scale?: number; mirror?: boolean; roll?: number };
type FxCard = { key: string; cw: number; ch: number; draw: (p: Pen) => void; at: V3; w: number; h: number; rot?: number; soft?: boolean };
type Pz = { l?: [number, number, boolean?]; r?: [number, number, boolean?] };
type PO = {
  seed: number; mode?: "stand" | "march" | "stroll" | "sit"; side?: boolean; mirror?: boolean; phase?: number;
  headTilt?: number; y?: number; blink?: boolean; look?: number; over?: (p: Pen) => void; overKey?: string;
  pose?: Pz; lean?: number; back?: boolean; scale?: number;
};

const FLASH = (p: Pen) => {
  const g = p.g;
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, "rgba(255,255,255,1)");
  gr.addColorStop(0.3, "rgba(255,230,200,0.85)");
  gr.addColorStop(1, "rgba(255,200,150,0)");
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
};

const RAIN_TEX = (p: Pen) => {
  const g = p.g;
  g.strokeStyle = "rgba(180,210,255,0.55)";
  g.lineWidth = 4;
  g.beginPath();
  g.moveTo(32, 8);
  g.lineTo(24, 120);
  g.stroke();
};

export class CWorld {
  root = new THREE.Group();
  private pool = new Pool();
  private actors: Actor[] = [];
  private fxs: Fx[] = [];
  private sun: THREE.DirectionalLight;
  private hemi: THREE.HemisphereLight;
  private skyBds: Record<string, THREE.Mesh> = {};
  private stageBds: Record<string, THREE.Mesh> = {};
  private catcher: THREE.Mesh;
  private briefcaseProp: THREE.Group;
  private cashPile: THREE.Group;
  private warnLight: THREE.Mesh;
  private v = new THREE.Vector3();

  constructor(A: Assets) {
    const R = this.root;
    this.hemi = new THREE.HemisphereLight("#d8e4ff", "#484058", 0.55);
    this.sun = new THREE.DirectionalLight("#ffe6c8", 2.0);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(1024, 1024);
    R.add(this.hemi, this.sun, this.sun.target);

    for (const [n, tx] of Object.entries(A.bd)) {
      const cfg = SKY_CFG[n];
      if (cfg) {
        const m = new GroundedSkybox(tx, cfg.h, cfg.r, 96);
        const mm = m.material as THREE.MeshBasicMaterial;
        mm.depthWrite = true;
        mm.fog = false;
        m.layers.set(NOINK);
        m.visible = false;
        m.frustumCulled = false;
        R.add(m);
        this.skyBds[n] = m;
      } else {
        // Custom 16:9 backdrop curved softly behind the 3D stage (undistorted)
        const geo = new THREE.CylinderGeometry(11.5, 11.5, 7.6, 40, 1, true, Math.PI * 0.72, Math.PI * 0.56);
        geo.scale(-1, 1, 1);
        const mat = new THREE.MeshBasicMaterial({ map: tx, side: THREE.FrontSide, depthWrite: true, fog: false });
        const m = new THREE.Mesh(geo, mat);
        m.layers.set(NOINK);
        m.visible = false;
        m.frustumCulled = false;
        R.add(m);
        this.stageBds[n] = m;
      }
    }

    this.catcher = new THREE.Mesh(
      new THREE.PlaneGeometry(46, 46),
      new THREE.ShadowMaterial({ color: "#141024", opacity: 0.36, depthWrite: false })
    );
    this.catcher.rotation.x = -Math.PI / 2;
    this.catcher.receiveShadow = true;
    this.catcher.renderOrder = 1;
    R.add(this.catcher);

    const b = new Batch();
    const box = (m: THREE.Material, x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, tile = 0) =>
      b.add(boxGeo(V(x0, y0, z0), V(x1, y1, z1), tile), m);
    const P = (n: Parameters<typeof prop>[1], x: number, y: number, z: number, o: Parameters<typeof prop>[5] = {}) => {
      const g = prop(A, n, x, y, z, o);
      R.add(g);
      return g;
    };

    const metal = surf(A, "metal_plate", 0, "#505a68", { nor: 1.2, side: THREE.FrontSide });
    const darkMetal = surf(A, "metal_plate", 0, "#242832", { nor: 1.0, side: THREE.FrontSide });
    const seatBlue = surf(A, "velour_velvet", 0, "#263c5e", { nor: 0.8, side: THREE.FrontSide });
    const carpet = surf(A, "dirty_carpet", 0, "#3a4254", { nor: 0.9, side: THREE.FrontSide });
    const wood = surf(A, "dark_paneled_wood", 0, "#7c583a", { nor: 1.0, side: THREE.FrontSide });
    const sand = surf(A, "dirt_floor", 0, "#8c7d66", { nor: 1.1, side: THREE.FrontSide });
    const cashMat = lam("co_cash", () => ({ color: "#6c9c62" }));
    const paper = lam("co_paper", () => ({ color: "#f6efe0" }));
    const redGlow = lam("co_red", () => ({ color: "#ff3030", emissive: "#ff2020", emissiveIntensity: 2.0 }));

    // 1. TERMINAL: 1971 airport counter & suitcase
    {
      const [X] = TERMINAL;
      box(wood, X - 2.3, 0, -2.55, X + 2.3, 1.02, -1.95);
      box(metal, X - 2.35, 1.02, -2.6, X + 2.35, 1.09, -1.9);
      P("vintage_suitcase", X - 1.15, 0, -1.5, { h: 0.45, ry: 0.35 });
      P("wall_clock", X, 2.35, -2.65, { h: 0.5 });
    }

    // 2. CABIN: Boeing 727 aisle, carpet, seat rows, briefcase bomb prop
    {
      const [X] = CABIN;
      box(carpet, X - 2.0, 0, -4.0, X + 2.0, 0.03, 0.4);
      for (let z = -3.4; z <= -1.2; z += 1.1) {
        box(seatBlue, X - 1.85, 0.03, z - 0.32, X - 0.72, 0.92, z + 0.14);
        box(seatBlue, X + 0.72, 0.03, z - 0.32, X + 1.85, 0.92, z + 0.14);
      }
      this.briefcaseProp = new THREE.Group();
      this.briefcaseProp.add(new THREE.Mesh(boxGeo(V(-0.28, 0, -0.18), V(0.28, 0.3, 0.18)), darkMetal));
      this.briefcaseProp.add(new THREE.Mesh(boxGeo(V(-0.2, 0.28, -0.12), V(0.2, 0.34, 0.12)), redGlow));
      this.briefcaseProp.position.set(X - 0.05, 0.62, -1.85);
      R.add(this.briefcaseProp);
    }

    // 3. COCKPIT: instrument console + red aft-stair warning light
    {
      const [X] = COCKPIT;
      box(darkMetal, X - 1.7, 0, -2.75, X + 1.7, 1.0, -1.85);
      box(metal, X - 1.5, 1.0, -2.65, X + 1.5, 1.38, -2.15);
      this.warnLight = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), redGlow);
      this.warnLight.position.set(X, 1.35, -2.1);
      R.add(this.warnLight);
      P("vintage_radio_transceiver", X - 0.85, 1.0, -2.05, { h: 0.25 });
    }

    // 4. WOODS: pine trunks & searchlight
    {
      const [X] = WOODS;
      for (let i = 0; i < 6; i++) {
        const tx = X - 2.8 + i * 1.15;
        const tz = -3.3 + (i % 2) * 0.75;
        box(wood, tx - 0.15, 0, tz - 0.15, tx + 0.15, 3.6, tz + 0.15);
      }
      P("portable_searchlight", X - 1.2, 0, -1.65, { h: 0.9, ry: 0.45 });
    }

    // 5. RIVER: Tena Bar sandbar + rotting cash bundles
    {
      const [X] = RIVER;
      box(sand, X - 3.2, -0.05, -3.6, X + 3.2, 0.02, 0.4);
      this.cashPile = new THREE.Group();
      for (let i = 0; i < 3; i++) {
        const m = new THREE.Mesh(boxGeo(V(-0.18, 0, -0.09), V(0.18, 0.09, 0.09)), cashMat);
        m.position.set((i - 1) * 0.24, 0.04 + (i % 2) * 0.05, (i % 2) * 0.1);
        m.rotation.y = (i - 1) * 0.35;
        this.cashPile.add(m);
      }
      this.cashPile.position.set(X - 0.15, 0.02, -1.85);
      R.add(this.cashPile);
    }

    // 6. EVIDENCE: 1970s FBI desk, note, cash, lamp
    {
      const [X] = EVIDENCE;
      P("metal_office_desk", X, 0, -2.35, { h: 0.78 });
      box(paper, X - 0.45, 0.78, -2.3, X - 0.05, 0.81, -2.0);
      box(cashMat, X + 0.15, 0.78, -2.25, X + 0.48, 0.88, -2.05);
      P("desk_lamp_arm_01", X + 0.65, 0.78, -2.35, { h: 0.55, ry: -0.6 });
      P("drawer_cabinet", X - 1.5, 0, -2.65, { h: 1.1 });
    }

    b.build(R);
    R.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh && !(m.material instanceof THREE.ShadowMaterial) && !(m.material as THREE.MeshBasicMaterial).transparent) {
        m.receiveShadow = true;
      }
    });
  }

  private actor(i: number) {
    while (this.actors.length <= i) this.actors.push(new Actor(this.root));
    return this.actors[i];
  }
  private fx(i: number) {
    while (this.fxs.length <= i) this.fxs.push(new Fx(this.root));
    return this.fxs[i];
  }

  update(f: number, cam: THREE.PerspectiveCamera, scene: THREE.Scene) {
    const t = f / FPS;
    const s = shotAt(f);
    const id = s.id;
    const c = camAt(f);
    const [sx, sy] = shakeAt(f);
    cam.position.set(c.pos[0] + sx, c.pos[1] + sy, c.pos[2]);
    cam.up.set(0, 1, 0);
    cam.lookAt(...c.look);
    cam.rotateZ((c.roll ?? 0) + sx * 0.35);
    cam.fov = c.fov;
    cam.near = 0.03;
    cam.far = 200;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();
    cam.layers.enable(NOINK);

    const focus = V(...c.look);
    const bdInfo = SHOT_BD[id];
    const bn = bdInfo ? bdInfo[0] : "";
    const u0 = bdInfo ? bdInfo[1] : 0;
    const c0 = camAt(s.a);
    const ang = Math.atan2(c0.look[2] - c0.pos[2], c0.look[0] - c0.pos[0]);
    for (const [n, m] of Object.entries(this.skyBds)) {
      m.visible = n === bn;
      if (!m.visible) continue;
      m.position.set(c0.pos[0], SKY_CFG[n].h, c0.pos[2]);
      m.rotation.y = 2 * Math.PI * (1 - u0) - Math.PI - ang;
    }
    for (const [n, m] of Object.entries(this.stageBds)) {
      m.visible = n === bn;
      if (!m.visible) continue;
      m.position.set(c0.look[0], 2.1, c0.look[2] + 6.5);
    }
    this.catcher.position.set(c0.pos[0], 0.003, c0.pos[2]);

    const storm = id === 18 || id === 19 || id === 20 || id === 24;
    const sunDir = V(-0.5, 0.65, 0.55).normalize();
    this.hemi.intensity = storm ? 0.38 : 0.6;
    this.hemi.color.set(storm ? "#9fb8e8" : "#fff0dd");
    this.hemi.groundColor.set("#443c5c");
    this.sun.color.set(storm ? "#b8d0ff" : "#ffe0b2");
    this.sun.intensity = storm ? 1.4 : 2.2;
    this.sun.position.copy(focus).addScaledVector(sunDir, 40);
    this.sun.target.position.copy(focus);
    const scam = this.sun.shadow.camera;
    scam.left = -8; scam.right = 8; scam.top = 8; scam.bottom = -8; scam.near = 1; scam.far = 120;
    scam.updateProjectionMatrix();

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
    scene.background = new THREE.Color("#141824");

    const right = V(0, 0, 0).setFromMatrixColumn(cam.matrixWorld, 0);
    const light2D = (mirror: boolean) => Math.round(Math.atan2(-sunDir.y, sunDir.dot(right) * (mirror ? -1 : 1)) / (Math.PI / 4)) * (Math.PI / 4);

    const mouthOpen = MOUTH[Math.min(MOUTH.length - 1, f)] === "1" && (Math.floor(f / 3) % 2 === 0);
    const talkExpr = (base: Expr): Expr => (mouthOpen ? "relief_open" : base);

    const cards: Card[] = [];
    const fxc: FxCard[] = [];
    const person = (name: string, o: Outfit, x: number, z: number, expr: Expr, opt: PO) => {
      const mirror = !!opt.mirror;
      const light = light2D(mirror);
      const bl = opt.blink ?? ((t + hh(opt.seed, 12) * 2.5) % 2.5 < 0.1);
      const ph = q(opt.phase ?? 0, 32);
      const ht = opt.headTilt ?? Math.sin(t * 1.5 + opt.seed * 1.3) * 3;
      const qp = (a?: [number, number, boolean?]) => (a ? ([q(a[0], 20), q(a[1], 20), !!a[2]] as [number, number, boolean]) : undefined);
      const pose = opt.pose ? { l: qp(opt.pose.l), r: qp(opt.pose.r) } : undefined;
      const key = `${name}|${expr}|${opt.mode ?? "stand"}|${opt.side ? 1 : 0}|${ph}|${q(ht, 1)}|${bl ? 1 : 0}|${light.toFixed(2)}|${opt.look ?? 0}|${opt.overKey ?? ""}|${pose ? JSON.stringify(pose) : ""}`;
      const draw = (p: Pen) => {
        if (opt.side) bodySide(p, o, { phase: ph, expr, mode: opt.mode === "march" ? "march" : "stand", blink: bl, light, seed: opt.seed, stride: 1.1 });
        else bodyFront(p, o, { phase: ph, expr, mode: opt.mode ?? "stand", blink: bl, light, seed: opt.seed, headTilt: q(ht, 1), look: opt.look, facing: 0, pose });
        if (!opt.side) opt.over?.(p);
      };
      const sway = Math.sin(t * 1.4 + opt.seed * 2.1) * 0.014 + (opt.lean ?? 0);
      cards.push({ key, draw, at: [x, opt.y ?? 0, z], mirror, roll: sway, scale: opt.scale });
    };

    const sweat = (p: V3) => {
      const u = (t * 1.5) % 1;
      fxc.push({ key: "sweat", cw: 128, ch: 128, draw: drawSweat, at: [p[0], p[1] - u * 0.12, p[2]], w: 0.14, h: 0.14 });
    };
    const rain = (ox: number) => {
      for (let i = 0; i < 10; i++) {
        const rx = ox - 2.5 + ((i * 1.37 + t * 0.5) % 5.0);
        const ry = 2.6 - ((t * 4.5 + i * 0.43) % 2.8);
        fxc.push({ key: "rain", cw: 64, ch: 128, draw: RAIN_TEX, at: [rx, ry, -1.6 + (i % 3) * 0.4], w: 0.08, h: 0.28, soft: true });
      }
    };

    const T0 = s.t0;
    const isQuote = QUOTES.some(([a, b2]) => t >= a && t <= b2);
    this.briefcaseProp.visible = id === 10;
    this.warnLight.visible = id === 18 || id === 19;
    if (this.warnLight.visible) this.warnLight.scale.setScalar(0.85 + 0.38 * Math.abs(Math.sin(t * 10)));
    this.cashPile.visible = id === 27;

    if (id === 4 || id === 5) {
      const X = TERMINAL[0];
      const u = clamp01((t - T0) / 3.0);
      const walk = id === 4 && u < 0.8;
      person("cooper", COOPER, id === 4 ? lerp(X - 1.5, X - 0.25, u) : X - 0.25, -2.0, "neutral", {
        seed: 1, side: walk, mode: walk ? "march" : "stand", phase: t * 3.2,
        overKey: "shades_case", over: (p) => { shades(p); briefcaseHand(p, "r"); },
      });
      person("clerk", CITIZEN(2), X + 0.72, -2.05, "smile", { seed: 6, look: -1, pose: { r: [0.35, 0.2, true] } });
    } else if (id === 6) {
      const X = CABIN[0];
      person("cooper", COOPER, X - 0.35, -2.0, "grin", {
        seed: 1, mode: "sit", overKey: "shades_drink", over: (p) => { shades(p); bourbonGlass(p, "l"); },
      });
      person("att", ATTENDANT, X + 0.55, -1.95, "smile", { seed: 2, look: -1, pose: { l: [0.4, 0.2, true], r: [0.2, 0.3, true] } });
    } else if (id === 7) {
      const X = CABIN[0];
      const u = clamp01((t - T0) / 2.2);
      person("cooper", COOPER, X - 0.35, -2.0, "neutral", {
        seed: 1, pose: { r: [lerp(0.2, 0.65, u), 0.15, true] },
        overKey: "shades_note", over: (p) => { shades(p); notePaper(p, "r"); },
      });
      person("att", ATTENDANT, X + 0.45, -1.95, "smile", { seed: 2, look: -1, pose: { l: [0.45, 0.1, true] } });
    } else if (id === 8) {
      const X = CABIN[0];
      person("cooper", COOPER, X - 0.35, -2.0, isQuote ? talkExpr("stern") : "stern", {
        seed: 1, lean: 0.04, pose: { r: [0.55, 0.2, true] },
        overKey: "shades_note", over: (p) => { shades(p); notePaper(p, "r"); },
      });
      person("att", ATTENDANT, X + 0.45, -1.95, "nervous", { seed: 2, look: -1 });
    } else if (id === 10) {
      const X = CABIN[0];
      person("cooper", COOPER, X - 0.38, -2.0, "grin", {
        seed: 1, pose: { r: [0.4, -0.25, true] }, overKey: "shades", over: shades,
      });
      person("att", ATTENDANT, X + 0.45, -1.92, "shock", {
        seed: 2, look: -1, pose: { l: [0.45, -0.55, true], r: [0.45, -0.55, true] },
      });
      sweat([X + 0.65, 1.8, -1.9]);
    } else if (id === 14) {
      const X = EVIDENCE[0];
      person("fbi1", FBI, X - 0.5, -2.05, talkExpr("nervous"), {
        seed: 4, pose: { r: [0.5, 0.2, true] }, overKey: "cash", over: (p) => cashBundle(p, "r"),
      });
      person("fbi2", FBI, X + 0.6, -2.1, "stern", { seed: 5, look: -1, pose: { l: [0.4, 0.1, true] } });
      sweat([X - 0.3, 1.82, -2.0]);
    } else if (id === 15) {
      const X = CABIN[0];
      person("cooper", COOPER, X - 0.3, -2.0, "grin", {
        seed: 1, overKey: "shades_cash", over: (p) => { shades(p); cashBundle(p, "r"); },
      });
      person("att", ATTENDANT, X + 0.65, -1.95, "nervous", {
        seed: 2, side: true, mode: "march", phase: t * 3.5,
      });
    } else if (id === 18 || id === 19) {
      const X = COCKPIT[0];
      person("pilot1", PILOT, X - 0.45, -2.0, id === 19 ? talkExpr("shock") : "shock", {
        seed: 7, pose: { r: [0.5, 0.35, true] },
      });
      person("pilot2", PILOT, X + 0.45, -2.0, "nervous", { seed: 8, look: -1 });
      sweat([X - 0.25, 1.82, -1.95]);
    } else if (id === 20) {
      const X = CABIN[0];
      person("cooper", COOPER, X - 0.08, -2.0, isQuote ? talkExpr("stern") : "stern", {
        seed: 1, lean: Math.sin(t * 8) * 0.03,
        overKey: "shades_case", over: (p) => { shades(p); briefcaseHand(p, "r"); },
      });
    } else if (id === 22) {
      const X = CABIN[0];
      const u = clamp01((t - T0) / 2.5);
      person("fbi1", FBI, lerp(X - 0.9, X - 0.3, u), -2.0, "shock", {
        seed: 4, mode: u < 0.7 ? "march" : "stand", phase: t * 3.4,
        overKey: "flash", over: (p) => flashlight(p, "r"),
      });
      person("fbi2", FBI, X + 0.55, -2.05, "shock", { seed: 5, look: -1, pose: { l: [0.4, -0.3, true] } });
    } else if (id === 24) {
      rain(WOODS[0]);
      const X = WOODS[0];
      const u = clamp01((t - T0) / 3.5);
      person("fbi1", FBI, lerp(X - 1.1, X - 0.3, u), -2.1, "nervous", {
        seed: 4, side: u < 0.75, mode: u < 0.75 ? "march" : "stand", phase: t * 3.2,
        overKey: "fl", over: (p) => flashlight(p, "r"),
      });
      person("fbi2", FBI, X + 0.65, -2.18, "stern", { seed: 5, look: -1 });
    } else if (id === 27) {
      const X = RIVER[0];
      person("boy", BOY, X - 0.35, -1.95, "shock", {
        seed: 9, scale: 0.85, pose: { r: [0.45, -0.3, true] },
        overKey: "cash", over: (p) => cashBundle(p, "r"),
      });
      fxc.push({ key: "spk", cw: 128, ch: 128, draw: drawSparkle, at: [X - 0.15, 0.35, -1.8], w: 0.45, h: 0.45, rot: t * 2 });
      fxc.push({ key: "flash", cw: 128, ch: 128, draw: FLASH, at: [X - 0.15, 0.25, -1.8], w: 0.65, h: 0.65, soft: true });
    }

    let ai = 0;
    for (const p of cards) {
      const a = this.actor(ai++);
      const d = cam.position.distanceTo(this.v.set(p.at[0], p.at[1] + 1.2, p.at[2]));
      const [w, h, k] = tier(d);
      a.r = this.pool.req(p.key, w, h, k, p.draw);
      a.mesh.visible = true;
      a.mesh.position.set(...p.at);
      a.mesh.rotation.set(0, Math.atan2(cam.position.x - p.at[0], cam.position.z - p.at[2]), p.roll ?? 0);
      const sc = p.scale ?? 1;
      a.mesh.scale.set(p.mirror ? -sc : sc, sc, sc);
      a.mesh.castShadow = true;
    }
    for (let i = ai; i < this.actors.length; i++) this.actors[i].mesh.visible = false;

    let fi = 0;
    for (const p of fxc) {
      const e2 = this.fx(fi++);
      e2.r = this.pool.req(p.key, p.cw, p.ch, 1, p.draw);
      e2.use(!!p.soft);
      e2.mesh.visible = true;
      e2.mesh.position.set(...p.at);
      e2.mesh.renderOrder = p.soft ? 5 : 0;
      e2.mesh.quaternion.copy(cam.quaternion);
      e2.mesh.rotateZ(p.rot ?? 0);
      e2.mesh.scale.set(p.w, p.h, 1);
    }
    for (let i = fi; i < this.fxs.length; i++) this.fxs[i].mesh.visible = false;

    this.pool.flush();
    for (let i = 0; i < ai; i++) this.actors[i].bind();
    for (let i = 0; i < fi; i++) this.fxs[i].bind();
    void HANDS;
    return focus;
  }
}
