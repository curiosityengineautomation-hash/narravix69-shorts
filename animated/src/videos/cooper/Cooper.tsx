// "The Man Who Vanished at 10,000 Feet" (D.B. Cooper, 1971): 16:9 widescreen 3D video.
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, continueRender, delayRender, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { CWorld } from "./cworld";
import { noInkFallback } from "../bridge/ink";
import { Assets, loadAssets } from "../germs/gassets";
import { TOTAL, FPS, SCENES, POPUPS } from "./cstory";

export const COOPER_FRAMES = TOTAL;
const ROOMS = [
  "alte_veste_station",
  "cinema_lobby",
  "blinds",
  "qwantani_moonrise",
  "snowy_forest_path_01",
  "winter_river",
  "lythwood_room",
] as const;

const useAssets = () => {
  const [a, setA] = useState<Assets | null>(null);
  const [handle] = useState(() => delayRender("cooper assets", { timeoutInMilliseconds: 180000 }));
  useEffect(() => {
    loadAssets(ROOMS).then((x) => {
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
  const beatFlash = [SCENES[1], SCENES[9], SCENES[18], SCENES[21], SCENES[26]];
  const flash = Math.max(0, ...beatFlash.map((k) => 1 - Math.abs(t - k) * 9)) * 0.45;
  const pop = POPUPS.find((p) => t >= p.t0 && t <= p.t1);
  return (
    <AbsoluteFill style={{ background: "#141824" }}>
      {A && (
        <ThreeCanvas
          width={1920}
          height={1080}
          shadows
          camera={{ fov: 46, near: 0.03, far: 200 }}
          gl={{ preserveDrawingBuffer: true, antialias: true, stencil: false, powerPreference: "high-performance" }}
        >
          <Inner A={A} />
        </ThreeCanvas>
      )}
      {pop && (
        <div
          style={{
            position: "absolute",
            top: 64,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: "Impact, Arial Black, sans-serif",
            fontSize: 66,
            letterSpacing: 3,
            color: "#ffd84d",
            textShadow: "0 5px 0 #111, 4px 0 0 #111, -4px 0 0 #111, 0 -4px 0 #111",
          }}
        >
          {pop.text}
        </div>
      )}
      {flash > 0 && <AbsoluteFill style={{ background: "#ffffff", opacity: flash }} />}
    </AbsoluteFill>
  );
};
