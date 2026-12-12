// "The Man Who Vanished at 10,000 Feet" (D.B. Cooper, 1971): Hybrid Documentary + Rick's Clips 3D.
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { CWorld } from "./cworld";
import { CooperBoard } from "./CooperBoard";
import { noInkFallback } from "../bridge/ink";
import { Assets } from "../germs/gassets";
import { TOTAL, TOTAL_S, FPS, SCENES, POPUPS, BEAT_MODE, shotAt } from "./cstory";

export const COOPER_FRAMES = TOTAL;
const BACKDROPS = [
  "cooper_airport_1971",
  "cooper_cabin_1971",
  "cooper_cockpit_1971",
  "cooper_fbi_1971",
  "snowy_forest_path_01",
  "winter_river",
] as const;

const COOPER_TEX = [
  "metal_plate",
  "velour_velvet",
  "dirty_carpet",
  "dark_paneled_wood",
  "dirt_floor",
] as const;

const COOPER_MODELS = [
  "vintage_suitcase",
  "wall_clock",
  "vintage_radio_transceiver",
  "portable_searchlight",
  "metal_office_desk",
  "desk_lamp_arm_01",
  "drawer_cabinet",
] as const;

const shrinkBackdrop = (x: THREE.Texture) => {
  const img = x.image as HTMLImageElement | undefined;
  if (!img || !img.width || !img.height || img.width <= 4096) {
    x.anisotropy = 1;
    x.generateMipmaps = false;
    x.minFilter = THREE.LinearFilter;
    return x;
  }
  const cv = document.createElement("canvas");
  cv.width = 4096;
  cv.height = Math.round((img.height / img.width) * 4096);
  const ctx = cv.getContext("2d");
  if (!ctx) return x;
  ctx.drawImage(img, 0, 0, cv.width, cv.height);
  x.dispose();
  const ct = new THREE.CanvasTexture(cv);
  ct.colorSpace = THREE.SRGBColorSpace;
  ct.anisotropy = 1;
  ct.generateMipmaps = false;
  ct.minFilter = THREE.LinearFilter;
  ct.needsUpdate = true;
  return ct;
};

let cooperAssetsPromise: Promise<Assets> | null = null;
const loadCooperAssets = () => {
  if (cooperAssetsPromise) return cooperAssetsPromise;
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
        return [n, shrinkBackdrop(x)] as const;
      })
      .catch(() => [n, null] as const);

  cooperAssetsPromise = Promise.all([
    Promise.all(COOPER_TEX.map(tex)),
    Promise.all(COOPER_MODELS.map(mod)),
    Promise.all(BACKDROPS.map(bdl)),
  ]).then(([t, m, bd]) => ({
    bd: Object.fromEntries(bd.filter((e) => e[1])) as Assets["bd"],
    tex: Object.fromEntries(t.filter((e) => e[1])) as Assets["tex"],
    models: Object.fromEntries(m.filter((e) => e[1])) as Assets["models"],
  }));
  return cooperAssetsPromise;
};

const useAssets = () => {
  const [a, setA] = useState<Assets | null>(null);
  const [handle] = useState(() => delayRender("cooper assets", { timeoutInMilliseconds: 180000 }));
  useEffect(() => {
    loadCooperAssets().then((x) => {
      setA(x);
      continueRender(handle);
    });
  }, [handle]);
  return a;
};

const Inner: React.FC<{ A: Assets }> = ({ A }) => {
  const f = useCurrentFrame();
  const { camera, scene, gl } = useThree();
  const world = useMemo(() => new CWorld(A), [A]);
  useEffect(() => {
    gl.toneMapping = THREE.NeutralToneMapping;
    gl.toneMappingExposure = 1.0;
    gl.outputColorSpace = THREE.SRGBColorSpace;
  }, [gl]);
  world.update(f, camera as THREE.PerspectiveCamera, scene);
  noInkFallback(world.root);
  return <primitive object={world.root} dispose={null} />;
};

export const CooperLong: React.FC = () => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const A = useAssets();
  const s = shotAt(f);
  const mode = BEAT_MODE[s.id] ?? "board";
  const p = Math.min(1, Math.max(0, (t - s.t0) / Math.max(0.1, s.t1 - s.t0)));
  const beatFlash = [SCENES[0], SCENES[8], SCENES[17], SCENES[20], SCENES[25], SCENES[27]];
  const flash = Math.max(0, ...beatFlash.map((k) => 1 - Math.abs(t - k) * 9)) * 0.4;
  const pop = POPUPS.find((q) => t >= q.t0 && t <= q.t1);
  const outroFade = Math.max(0, Math.min(1, (t - (TOTAL_S - 2.0)) / 1.8));
  return (
    <AbsoluteFill style={{ background: "#0b0e16" }}>
      {mode === "3d" && A ? (
        <ThreeCanvas
          width={1920}
          height={1080}
          shadows
          camera={{ fov: 44, near: 0.03, far: 200 }}
          gl={{ preserveDrawingBuffer: true, antialias: true, stencil: false, powerPreference: "high-performance" }}
        >
          <Inner A={A} />
        </ThreeCanvas>
      ) : (
        <CooperBoard id={s.id} p={p} t={t} />
      )}
      {pop && (
        <div
          style={{
            position: "absolute",
            top: 56,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: "Impact, Arial Black, sans-serif",
            fontSize: 64,
            letterSpacing: 3,
            color: "#ffd84d",
            textShadow: "0 5px 0 #111, 4px 0 0 #111, -4px 0 0 #111, 0 -4px 0 #111",
          }}
        >
          {pop.text}
        </div>
      )}
      {flash > 0 && <AbsoluteFill style={{ background: "#ffffff", opacity: flash }} />}
      {outroFade > 0 && <AbsoluteFill style={{ background: "#000000", opacity: outroFade }} />}
    </AbsoluteFill>
  );
};
