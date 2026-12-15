import React, { useMemo } from "react";
import * as THREE from "three";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";

interface WorldProps {
  beatIdx: number;
  p: number; // 0..1 progress inside current beat
  t: number; // global seconds
  width: number;
  height: number;
}

const CameraRig: React.FC<{ beatIdx: number; p: number; t: number }> = ({ beatIdx, p, t }) => {
  const { camera } = useThree();
  const k = p * p * (3 - 2 * p);

  // Distinct camera choreography per 3D beat
  let pos: [number, number, number] = [0, 1.8, 8.5];
  let look: [number, number, number] = [0, 1.0, 0];

  switch (beatIdx) {
    case 0: // 7 Years After Endgame — sweeping dolly toward Doom monolith
      pos = [Math.sin(k * 1.4) * 3.2, 2.2 - k * 0.5, 11.5 - k * 4.5];
      look = [0, 1.2, 0];
      break;
    case 2: // 3 Universes Collide — wide orbital sweep
      pos = [Math.sin(t * 0.35) * 6.5, 3.6 - k * 1.0, Math.cos(t * 0.35) * 8.5 + 2.0];
      look = [0, 0.5, 0];
      break;
    case 4: // RDJ is Doctor Doom — low-angle dramatic push-in to throne
      pos = [-1.8 + k * 2.2, 1.1 + k * 0.6, 8.2 - k * 3.4];
      look = [0, 1.9, -0.5];
      break;
    case 9: // Sam Wilson's Avengers — tactical command deck pan
      pos = [-3.5 + k * 5.0, 2.4, 7.8 - k * 1.8];
      look = [0, 1.3, 0];
      break;
    case 12: // Steve & Peggy Return — warm slow orbit around shield pedestal
      pos = [Math.sin(k * 1.2 - 0.5) * 5.5, 1.9, Math.cos(k * 1.2 - 0.5) * 6.2];
      look = [0, 1.3, 0];
      break;
    case 14: // Fantastic Four Retro-Future World — upward architectural crane
      pos = [4.0 - k * 6.0, 1.5 + k * 2.5, 9.0 - k * 2.2];
      look = [0, 1.8, 0];
      break;
    case 16: // Fox X-Men Cerebro Dome — rotating inside radar rings
      pos = [Math.cos(t * 0.4) * 5.5, 2.5 - k * 0.7, Math.sin(t * 0.4) * 5.5 + 2.5];
      look = [0, 1.1, 0];
      break;
    case 18: // Loki's Yggdrasil Throne — rising cosmic tilt up the World Tree
      pos = [Math.sin(k * 1.1) * 4.2, 0.8 + k * 3.4, 10.2 - k * 2.5];
      look = [0, 2.6, 0];
      break;
    case 22: // Road to Secret Wars — twin monolith bridge fly-through
      pos = [Math.sin(k * 0.8) * 2.0, 2.0, 10.5 - k * 5.2];
      look = [0, 1.4, -2.0];
      break;
    default:
      pos = [0, 2.0, 8.5];
      look = [0, 1.2, 0];
  }

  camera.position.set(pos[0], pos[1], pos[2]);
  camera.lookAt(look[0], look[1], look[2]);
  return null;
};

const StarField: React.FC<{ color?: string; count?: number; t: number }> = ({
  color = "#22c55e",
  count = 140,
  t,
}) => {
  const stars = useMemo(() => {
    const arr: { pos: [number, number, number]; s: number }[] = [];
    for (let i = 0; i < count; i++) {
      const a = Math.sin(i * 12.9898) * 43758.5453;
      const b = Math.sin(i * 78.233) * 19341.123;
      const c = Math.sin(i * 39.425) * 81923.71;
      const fx = a - Math.floor(a);
      const fy = b - Math.floor(b);
      const fz = c - Math.floor(c);
      arr.push({
        pos: [(fx - 0.5) * 28, (fy - 0.3) * 16, (fz - 0.6) * 24 - 2],
        s: 0.03 + (i % 4) * 0.015,
      });
    }
    return arr;
  }, [count]);

  return (
    <group rotation={[0, t * 0.03, 0]}>
      {stars.map((st, idx) => (
        <mesh key={idx} position={st.pos}>
          <octahedronGeometry args={[st.s, 0]} />
          <meshBasicMaterial color={idx % 5 === 0 ? "#ffffff" : color} />
        </mesh>
      ))}
    </group>
  );
};

// Beat 0: Multiverse Rift + Monolith
const SceneMultiverseRift: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#22c55e" t={t} />
    {[0, 1, 2, 3, 4].map((i) => (
      <mesh
        key={i}
        position={[0, 1.2, -i * 2.2]}
        rotation={[0, 0, t * (0.25 + i * 0.08) * (i % 2 === 0 ? 1 : -1)]}
      >
        <torusGeometry args={[2.6 + i * 0.75, 0.05, 12, 48]} />
        <meshStandardMaterial
          color="#22c55e"
          emissive="#22c55e"
          emissiveIntensity={1.6 - i * 0.22}
        />
      </mesh>
    ))}
    {/* Central Obsidian Monolith */}
    <mesh position={[0, 1.2, 0]} rotation={[0, Math.sin(t * 0.4) * 0.2, 0]}>
      <boxGeometry args={[2.2, 3.8, 0.5]} />
      <meshStandardMaterial color="#091118" metalness={0.85} roughness={0.2} />
    </mesh>
    <mesh position={[0, 1.2, 0.27]}>
      <planeGeometry args={[2.0, 3.6]} />
      <meshStandardMaterial
        color="#0b1f16"
        emissive="#22c55e"
        emissiveIntensity={0.45 + p * 0.4}
      />
    </mesh>
    <mesh position={[0, -1.2, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[30, 30]} />
      <meshStandardMaterial color="#050a0d" metalness={0.6} roughness={0.35} />
    </mesh>
  </group>
);

// Beat 2: 3 Universes Colliding
const SceneThreeUniverses: React.FC<{ p: number; t: number }> = ({ p, t }) => {
  const pull = 1 - p * 0.45;
  return (
    <group>
      <StarField color="#4ade80" t={t} />
      {/* Central Doom Singularity */}
      <mesh position={[0, 0.6, 0]} scale={1 + Math.sin(t * 4) * 0.08}>
        <icosahedronGeometry args={[0.95, 2]} />
        <meshStandardMaterial color="#22c55e" emissive="#22c55e" emissiveIntensity={2.2} wireframe />
      </mesh>
      {/* MCU 616 (Crimson) */}
      <group position={[-3.4 * pull, 1.1, 1.2 * pull]} rotation={[0, t * 0.5, 0]}>
        <mesh>
          <sphereGeometry args={[1.35, 24, 24]} />
          <meshStandardMaterial color="#ef4444" emissive="#991b1b" emissiveIntensity={0.9} roughness={0.3} />
        </mesh>
        <mesh rotation={[Math.PI / 2.4, 0.2, 0]}>
          <torusGeometry args={[1.85, 0.04, 10, 48]} />
          <meshBasicMaterial color="#fca5a5" />
        </mesh>
      </group>
      {/* Fantastic Four (Retro Blue) */}
      <group position={[3.4 * pull, 1.3, 0.6 * pull]} rotation={[0, -t * 0.5, 0]}>
        <mesh>
          <sphereGeometry args={[1.25, 24, 24]} />
          <meshStandardMaterial color="#38bdf8" emissive="#0369a1" emissiveIntensity={0.9} roughness={0.3} />
        </mesh>
        <mesh rotation={[Math.PI / 2.2, -0.3, 0]}>
          <torusGeometry args={[1.75, 0.04, 10, 48]} />
          <meshBasicMaterial color="#bae6fd" />
        </mesh>
      </group>
      {/* Fox X-Men (Gold) */}
      <group position={[0, -1.2 * pull, -2.8 * pull]} rotation={[0, t * 0.4, 0]}>
        <mesh>
          <sphereGeometry args={[1.3, 24, 24]} />
          <meshStandardMaterial color="#facc15" emissive="#a16207" emissiveIntensity={0.85} roughness={0.3} />
        </mesh>
        <mesh rotation={[Math.PI / 2.1, 0.1, 0]}>
          <torusGeometry args={[1.8, 0.04, 10, 48]} />
          <meshBasicMaterial color="#fef08a" />
        </mesh>
      </group>
    </group>
  );
};

// Beat 4: Doctor Doom Throne Room
const SceneDoomThrone: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#22c55e" count={90} t={t} />
    {/* Obsidian Floor & Dais */}
    <mesh position={[0, -0.4, 0]} receiveShadow>
      <boxGeometry args={[16, 0.6, 16]} />
      <meshStandardMaterial color="#05080a" metalness={0.8} roughness={0.25} />
    </mesh>
    <mesh position={[0, 0.2, -0.6]}>
      <cylinderGeometry args={[2.8, 3.3, 0.6, 8]} />
      <meshStandardMaterial color="#0b141a" metalness={0.7} roughness={0.3} />
    </mesh>
    {/* High Throne Back */}
    <mesh position={[0, 2.2, -1.3]}>
      <boxGeometry args={[1.8, 3.6, 0.4]} />
      <meshStandardMaterial color="#111b21" metalness={0.85} roughness={0.25} />
    </mesh>
    {/* Pillars */}
    {[-3.8, 3.8].map((x, idx) => (
      <group key={idx} position={[x, 2.2, -1.5]}>
        <mesh>
          <boxGeometry args={[0.7, 5.2, 0.7]} />
          <meshStandardMaterial color="#0c151a" metalness={0.7} roughness={0.3} />
        </mesh>
        <mesh position={[0, 0, 0.37]}>
          <planeGeometry args={[0.14, 4.6]} />
          <meshBasicMaterial color="#22c55e" />
        </mesh>
      </group>
    ))}
    {/* Doctor Doom Figure (Armored Torso + Green Cloak + Silver Mask + Glowing Eyes) */}
    <group position={[0, 0.55, -0.5]}>
      {/* Cloak / Shoulders */}
      <mesh position={[0, 1.1, -0.05]}>
        <cylinderGeometry args={[0.48, 0.85, 1.85, 12]} />
        <meshStandardMaterial color="#14532d" roughness={0.7} />
      </mesh>
      {/* Armored Chestplate */}
      <mesh position={[0, 1.25, 0.16]}>
        <boxGeometry args={[0.72, 0.9, 0.34]} />
        <meshStandardMaterial color="#64748b" metalness={0.9} roughness={0.2} />
      </mesh>
      {/* Hood */}
      <mesh position={[0, 2.05, 0.02]}>
        <coneGeometry args={[0.48, 0.85, 12]} />
        <meshStandardMaterial color="#15803d" roughness={0.65} />
      </mesh>
      {/* Silver Mask */}
      <mesh position={[0, 1.98, 0.18]}>
        <sphereGeometry args={[0.26, 16, 16]} />
        <meshStandardMaterial color="#cbd5e1" metalness={0.95} roughness={0.15} />
      </mesh>
      {/* Glowing Emerald Eyes */}
      <mesh position={[-0.09, 2.01, 0.42]}>
        <boxGeometry args={[0.07, 0.03, 0.04]} />
        <meshBasicMaterial color="#4ade80" />
      </mesh>
      <mesh position={[0.09, 2.01, 0.42]}>
        <boxGeometry args={[0.07, 0.03, 0.04]} />
        <meshBasicMaterial color="#4ade80" />
      </mesh>
      {/* Floating Emerald Energy Orb in Hand */}
      <mesh position={[0.62, 1.35 + Math.sin(t * 3) * 0.08, 0.5]} scale={0.9 + p * 0.3}>
        <icosahedronGeometry args={[0.24, 1]} />
        <meshStandardMaterial color="#22c55e" emissive="#22c55e" emissiveIntensity={2.5} />
      </mesh>
    </group>
  </group>
);

// Beat 9: Sam Wilson's Avengers Command Deck
const SceneAvengersDeck: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#60a5fa" count={80} t={t} />
    <mesh position={[0, -0.5, 0]}>
      <cylinderGeometry args={[5.5, 6.2, 0.4, 24]} />
      <meshStandardMaterial color="#0f172a" metalness={0.8} roughness={0.25} />
    </mesh>
    {/* Holographic Captain America Shield */}
    <group position={[0, 1.6 + Math.sin(t * 2) * 0.08, 0]} rotation={[0.2, t * 0.6 + p, 0]}>
      <mesh>
        <torusGeometry args={[1.35, 0.12, 12, 40]} />
        <meshStandardMaterial color="#ef4444" emissive="#dc2626" emissiveIntensity={1.4} />
      </mesh>
      <mesh>
        <torusGeometry args={[0.92, 0.1, 12, 40]} />
        <meshStandardMaterial color="#f8fafc" emissive="#94a3b8" emissiveIntensity={0.8} />
      </mesh>
      <mesh>
        <cylinderGeometry args={[0.55, 0.55, 0.08, 24]} rotation={[Math.PI / 2, 0, 0]} />
        <meshStandardMaterial color="#2563eb" emissive="#1d4ed8" emissiveIntensity={1.4} />
      </mesh>
    </group>
    {/* Sam Wilson Winged Silhouette */}
    <group position={[0, 0.3, -1.6]}>
      <mesh position={[0, 0.9, 0]}>
        <boxGeometry args={[0.6, 1.3, 0.35]} />
        <meshStandardMaterial color="#1e293b" metalness={0.7} roughness={0.3} />
      </mesh>
      <mesh position={[-1.5, 1.2, -0.1]} rotation={[0, 0, 0.25]}>
        <boxGeometry args={[2.2, 0.55, 0.08]} />
        <meshStandardMaterial color="#dc2626" metalness={0.6} roughness={0.3} />
      </mesh>
      <mesh position={[1.5, 1.2, -0.1]} rotation={[0, 0, -0.25]}>
        <boxGeometry args={[2.2, 0.55, 0.08]} />
        <meshStandardMaterial color="#dc2626" metalness={0.6} roughness={0.3} />
      </mesh>
    </group>
  </group>
);

// Beat 12: Steve & Peggy Golden Memory Chamber
const SceneStevePeggy: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#fbbf24" count={100} t={t} />
    <mesh position={[0, -0.5, 0]}>
      <cylinderGeometry args={[3.5, 4.2, 0.5, 32]} />
      <meshStandardMaterial color="#1c140d" metalness={0.5} roughness={0.4} />
    </mesh>
    {/* Golden Timeline Branch Ribbon */}
    <mesh position={[0, 1.3, -1.2]} rotation={[0, t * 0.25, 0.3]}>
      <torusGeometry args={[2.8, 0.06, 12, 64]} />
      <meshStandardMaterial color="#f59e0b" emissive="#f59e0b" emissiveIntensity={1.6} />
    </mesh>
    {/* Pedestal + Classic Shield */}
    <mesh position={[0, 0.35, 0]}>
      <cylinderGeometry args={[0.7, 0.9, 1.2, 16]} />
      <meshStandardMaterial color="#292018" metalness={0.6} roughness={0.3} />
    </mesh>
    <mesh position={[0, 1.35 + Math.sin(t * 1.8) * 0.06, 0]} rotation={[0.45, t * 0.5 + p, 0]}>
      <cylinderGeometry args={[0.95, 0.95, 0.1, 32]} />
      <meshStandardMaterial color="#b91c1c" metalness={0.85} roughness={0.2} />
    </mesh>
  </group>
);

// Beat 14: Fantastic Four Retro-Future Orbital Lab
const SceneFantasticFour: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#38bdf8" count={120} t={t} />
    {/* Retro-Futuristic Baxter Towers */}
    {[-2.2, 0, 2.2].map((x, idx) => (
      <mesh key={idx} position={[x, 0.9 + (idx === 1 ? 0.6 : 0), -1.2]}>
        <cylinderGeometry args={[0.45, 0.65, idx === 1 ? 3.8 : 2.6, 16]} />
        <meshStandardMaterial color="#e0f2fe" metalness={0.65} roughness={0.2} />
      </mesh>
    ))}
    {/* Giant Blue "4" Orbital Ring */}
    <mesh position={[0, 2.0, 0.5]} rotation={[0.25, t * 0.5 + p * 1.5, 0]}>
      <torusGeometry args={[2.1, 0.11, 14, 48]} />
      <meshStandardMaterial color="#38bdf8" emissive="#0284c7" emissiveIntensity={1.8} />
    </mesh>
    <mesh position={[0, 2.0, 0.5]}>
      <octahedronGeometry args={[0.7, 0]} />
      <meshStandardMaterial color="#bae6fd" emissive="#38bdf8" emissiveIntensity={1.4} />
    </mesh>
  </group>
);

// Beat 16: X-Men Cerebro Dome
const SceneCerebro: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#facc15" count={110} t={t} />
    {/* Central Bridge */}
    <mesh position={[0, -0.2, 1.5]}>
      <boxGeometry args={[1.6, 0.2, 7.0]} />
      <meshStandardMaterial color="#1e293b" metalness={0.8} roughness={0.2} />
    </mesh>
    {/* Rotating Cerebro Gimbal Rings */}
    {[0, 1, 2].map((i) => (
      <mesh
        key={i}
        position={[0, 1.6, -1.0]}
        rotation={[t * 0.3 * (i + 1), t * 0.4 + p, i * 0.7]}
      >
        <torusGeometry args={[2.1 + i * 0.65, 0.06, 12, 48]} />
        <meshStandardMaterial
          color={i === 1 ? "#facc15" : "#60a5fa"}
          emissive={i === 1 ? "#eab308" : "#3b82f6"}
          emissiveIntensity={1.5}
        />
      </mesh>
    ))}
    <mesh position={[0, 1.6, -1.0]}>
      <sphereGeometry args={[0.55, 20, 20]} />
      <meshStandardMaterial color="#fef08a" emissive="#eab308" emissiveIntensity={1.8} />
    </mesh>
  </group>
);

// Beat 18: Loki's Yggdrasil Timeline Tree
const SceneLokiTree: React.FC<{ p: number; t: number }> = ({ p, t }) => {
  const branches = [-2.2, -1.3, -0.5, 0.5, 1.3, 2.2];
  return (
    <group>
      <StarField color="#4ade80" count={140} t={t} />
      {/* Glowing Tree Trunk */}
      <mesh position={[0, 2.2, 0]}>
        <cylinderGeometry args={[0.35, 0.7, 5.2, 16]} />
        <meshStandardMaterial color="#22c55e" emissive="#16a34a" emissiveIntensity={1.8} />
      </mesh>
      {/* Intertwined Timeline Branches */}
      {branches.map((bx, i) => (
        <mesh
          key={i}
          position={[bx * 0.7, 3.6 + (i % 2) * 0.4, (i - 2.5) * 0.3]}
          rotation={[0, t * 0.15, -bx * 0.28]}
        >
          <cylinderGeometry args={[0.07, 0.18, 3.8, 10]} />
          <meshStandardMaterial
            color={i % 2 === 0 ? "#4ade80" : "#facc15"}
            emissive={i % 2 === 0 ? "#22c55e" : "#eab308"}
            emissiveIntensity={1.7}
          />
        </mesh>
      ))}
      {/* Loki Throne + Horned Silhouette at Center */}
      <mesh position={[0, 0.45, 0.55]} scale={1 + p * 0.05}>
        <boxGeometry args={[0.55, 1.1, 0.35]} />
        <meshStandardMaterial color="#064e3b" emissive="#10b981" emissiveIntensity={0.6} />
      </mesh>
      <mesh position={[-0.22, 1.25, 0.55]} rotation={[0, 0, 0.4]}>
        <coneGeometry args={[0.06, 0.45, 8]} />
        <meshStandardMaterial color="#facc15" emissive="#eab308" emissiveIntensity={1.4} />
      </mesh>
      <mesh position={[0.22, 1.25, 0.55]} rotation={[0, 0, -0.4]}>
        <coneGeometry args={[0.06, 0.45, 8]} />
        <meshStandardMaterial color="#facc15" emissive="#eab308" emissiveIntensity={1.4} />
      </mesh>
    </group>
  );
};

// Beat 22: Road to Secret Wars Twin Monolith Bridge
const SceneSecretWarsBridge: React.FC<{ p: number; t: number }> = ({ p, t }) => (
  <group>
    <StarField color="#22c55e" count={120} t={t} />
    {/* Glowing Bridge Floor */}
    <mesh position={[0, -0.4, -1.5]}>
      <boxGeometry args={[2.6, 0.15, 14]} />
      <meshStandardMaterial color="#064e3b" emissive="#22c55e" emissiveIntensity={0.9} />
    </mesh>
    {/* Twin Countdown Monoliths (Doomsday 2026 -> Secret Wars 2027) */}
    <mesh position={[-2.4, 1.5, -1.0]}>
      <boxGeometry args={[1.2, 3.6, 0.5]} />
      <meshStandardMaterial color="#0f172a" emissive="#22c55e" emissiveIntensity={0.7} />
    </mesh>
    <mesh position={[2.4, 1.5, -4.5]}>
      <boxGeometry args={[1.4, 4.2, 0.6]} />
      <meshStandardMaterial color="#1e1b4b" emissive="#facc15" emissiveIntensity={0.8 + p * 0.4} />
    </mesh>
    <mesh position={[0, 1.6, -3.0]} rotation={[0, 0, t * 0.5]}>
      <torusGeometry args={[3.2, 0.06, 12, 48]} />
      <meshBasicMaterial color="#4ade80" />
    </mesh>
  </group>
);

export const DoomsdayWorld: React.FC<WorldProps> = ({ beatIdx, p, t, width, height }) => {
  const accent =
    beatIdx === 12 ? "#f59e0b" : beatIdx === 14 ? "#38bdf8" : beatIdx === 16 ? "#facc15" : "#22c55e";

  return (
    <ThreeCanvas
      width={width}
      height={height}
      camera={{ fov: 46, near: 0.1, far: 120, position: [0, 2, 9] }}
      style={{ background: "radial-gradient(circle at 50% 45%, #0b1c15 0%, #04070a 100%)" }}
    >
      <CameraRig beatIdx={beatIdx} p={p} t={t} />
      <ambientLight intensity={0.75} />
      <pointLight position={[4, 6, 6]} intensity={2.2} color="#ffffff" />
      <pointLight position={[-4, 3, 2]} intensity={2.6} color={accent} />

      {beatIdx === 0 && <SceneMultiverseRift p={p} t={t} />}
      {beatIdx === 2 && <SceneThreeUniverses p={p} t={t} />}
      {beatIdx === 4 && <SceneDoomThrone p={p} t={t} />}
      {beatIdx === 9 && <SceneAvengersDeck p={p} t={t} />}
      {beatIdx === 12 && <SceneStevePeggy p={p} t={t} />}
      {beatIdx === 14 && <SceneFantasticFour p={p} t={t} />}
      {beatIdx === 16 && <SceneCerebro p={p} t={t} />}
      {beatIdx === 18 && <SceneLokiTree p={p} t={t} />}
      {beatIdx === 22 && <SceneSecretWarsBridge p={p} t={t} />}
      {beatIdx !== 0 &&
        beatIdx !== 2 &&
        beatIdx !== 4 &&
        beatIdx !== 9 &&
        beatIdx !== 12 &&
        beatIdx !== 14 &&
        beatIdx !== 16 &&
        beatIdx !== 18 &&
        beatIdx !== 22 && <SceneDoomThrone p={p} t={t} />}
    </ThreeCanvas>
  );
};
