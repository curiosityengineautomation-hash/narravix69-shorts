import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import scriptJson from "./doomsday_script.json";
import { DOOMSDAY_TIMINGS } from "./dtime";

type Variant = "long" | "short1" | "short2";

interface Beat {
  id: number;
  mode: string;
  badge: string;
  headline: string;
  sub: string;
  items?: string[];
  fx?: string[];
  spoken: string;
}

const DOOM_GREEN = "#22c55e";
const DOOM_NEON = "#4ade80";
const GOLD = "#facc15";
const BG_DARK = "#05090d";

const ComicGrid: React.FC<{ frame: number }> = ({ frame }) => {
  const shift = (frame * 0.6) % 64;
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 35%, #0c2618 0%, ${BG_DARK} 72%)`,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          inset: -64,
          backgroundImage:
            "radial-gradient(rgba(34, 197, 94, 0.14) 1.5px, transparent 1.5px), linear-gradient(to right, rgba(34,197,94,0.05) 1px, transparent 1px), linear-gradient(to bottom, rgba(34,197,94,0.05) 1px, transparent 1px)",
          backgroundSize: "24px 24px, 64px 64px, 64px 64px",
          transform: `translate(${shift}px, ${shift * 0.5}px)`,
        }}
      />
    </AbsoluteFill>
  );
};

const CollisionDiagram: React.FC<{ p: number; isVert: boolean }> = ({ p, isVert }) => {
  const merge = interpolate(p, [0, 0.8], [isVert ? 210 : 280, isVert ? 75 : 95], { extrapolateRight: "clamp" });
  const pulse = 1 + 0.06 * Math.sin(p * Math.PI * 6);
  const orbs = [
    { label: "MCU\n616", col: "#ef4444", x: -merge, y: -merge * 0.35 },
    { label: "FANTASTIC\nFOUR", col: "#38bdf8", x: merge, y: -merge * 0.35 },
    { label: "X-MEN\nFOX", col: "#facc15", x: 0, y: merge * 0.72 },
  ];
  return (
    <div style={{ position: "relative", width: 700, height: 420, display: "flex", alignItems: "center", justifyContent: "center" }}>
      {orbs.map((o, idx) => (
        <div
          key={idx}
          style={{
            position: "absolute",
            width: 210,
            height: 210,
            borderRadius: "50%",
            border: `4px solid ${o.col}`,
            background: `${o.col}22`,
            boxShadow: `0 0 36px ${o.col}66`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            color: "#ffffff",
            fontWeight: 900,
            fontSize: 26,
            whiteSpace: "pre-line",
            transform: `translate(${o.x}px, ${o.y}px) scale(${pulse})`,
          }}
        >
          {o.label}
        </div>
      ))}
      <div
        style={{
          position: "absolute",
          width: 110,
          height: 110,
          borderRadius: "50%",
          background: DOOM_GREEN,
          boxShadow: `0 0 60px ${DOOM_NEON}`,
          opacity: interpolate(p, [0.3, 0.9], [0.2, 0.95], { extrapolateLeft: "clamp" }),
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "#021409",
          fontWeight: 900,
          fontSize: 22,
        }}
      >
        DOOM
      </div>
    </div>
  );
};

const LokiTree: React.FC<{ p: number }> = ({ p }) => {
  const branches = [-42, -26, -12, 0, 12, 26, 42];
  return (
    <div style={{ position: "relative", width: 680, height: 340, display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
      {branches.map((deg, idx) => (
        <div
          key={idx}
          style={{
            position: "absolute",
            bottom: 40,
            width: 8,
            height: 250 * interpolate(p, [0, 0.6], [0.3, 1], { extrapolateRight: "clamp" }),
            background: `linear-gradient(to top, ${DOOM_GREEN}, ${GOLD})`,
            boxShadow: `0 0 18px ${DOOM_NEON}`,
            transformOrigin: "bottom center",
            transform: `rotate(${deg + Math.sin(p * 6 + idx) * 2}deg)`,
            borderRadius: 6,
          }}
        />
      ))}
      <div
        style={{
          position: "relative",
          zIndex: 2,
          padding: "16px 34px",
          background: "#071a0e",
          border: `3px solid ${GOLD}`,
          borderRadius: 14,
          color: GOLD,
          fontSize: 32,
          fontWeight: 900,
          boxShadow: `0 0 32px ${DOOM_GREEN}88`,
        }}
      >
        GOD LOKI • YGGDRASIL
      </div>
    </div>
  );
};

export const DoomsdayScene: React.FC<{ variant: Variant }> = ({ variant }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isVert = height > width;
  const t = frame / fps;

  const timing = DOOMSDAY_TIMINGS[variant];
  const beats = (scriptJson[variant] as { beats: Beat[] }).beats;

  let bi = 0;
  for (let i = 0; i < timing.scenes.length; i++) {
    if (t >= timing.scenes[i]) bi = i;
  }
  bi = Math.min(bi, beats.length - 1);
  const beat = beats[bi];
  const t0 = timing.scenes[bi] ?? 0;
  const t1 = bi + 1 < timing.scenes.length ? timing.scenes[bi + 1] : timing.totalS;
  const bt = Math.max(0, t - t0);
  const p = Math.min(1, bt / Math.max(0.1, t1 - t0));

  const enter = spring({ frame: Math.round(bt * fps), fps, config: { damping: 14, stiffness: 140 } });
  const shake = bt < 0.35 && beat.fx?.includes("impact") ? Math.sin(t * 55) * (1 - bt / 0.35) * 10 : 0;
  const zoom = 1 + p * 0.04;

  return (
    <AbsoluteFill style={{ fontFamily: "Impact, Arial Black, sans-serif", color: "#f8fafc", backgroundColor: BG_DARK }}>
      <ComicGrid frame={frame} />
      <AbsoluteFill
        style={{
          transform: `translate(${shake}px, ${shake * 0.6}px) scale(${zoom})`,
          padding: isVert ? "120px 56px 260px" : "68px 110px 140px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        {/* Top Comic Header */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div
            style={{
              background: DOOM_GREEN,
              color: "#021409",
              padding: "10px 24px",
              fontSize: isVert ? 30 : 26,
              fontWeight: 900,
              letterSpacing: 2,
              border: "3px solid #ffffff",
              boxShadow: "6px 6px 0px #000000",
              transform: `translateY(${(1 - enter) * -30}px)`,
            }}
          >
            {beat.badge}
          </div>
          <div style={{ fontSize: 22, color: DOOM_NEON, letterSpacing: 2, fontWeight: 800 }}>
            DEC 18 • AVENGERS: DOOMSDAY
          </div>
        </div>

        {/* Center Comic Panel */}
        <div
          style={{
            flex: 1,
            margin: isVert ? "36px 0" : "24px 0",
            border: `5px solid ${DOOM_GREEN}`,
            background: "rgba(7, 14, 18, 0.88)",
            boxShadow: `0 0 50px rgba(34, 197, 94, 0.25), 14px 14px 0px #000000`,
            padding: isVert ? 42 : 48,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            opacity: enter,
            transform: `scale(${0.94 + 0.06 * enter})`,
          }}
        >
          <div
            style={{
              fontSize: isVert ? 74 : 84,
              lineHeight: 1.02,
              fontWeight: 900,
              color: "#ffffff",
              textShadow: `0 4px 0 #000000, 0 0 28px ${DOOM_GREEN}66`,
              marginBottom: 14,
            }}
          >
            {beat.headline}
          </div>
          <div
            style={{
              fontSize: isVert ? 32 : 34,
              color: DOOM_NEON,
              letterSpacing: 3,
              fontWeight: 800,
              marginBottom: beat.items || beat.mode === "collision" || beat.mode === "loki_tree" ? 36 : 0,
            }}
          >
            {beat.sub}
          </div>

          {beat.mode === "collision" && <CollisionDiagram p={p} isVert={isVert} />}
          {beat.mode === "loki_tree" && <LokiTree p={p} />}

          {beat.items && beat.items.length > 0 && (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: isVert ? "1fr" : beat.items.length > 4 ? "1fr 1fr 1fr" : "1fr 1fr",
                gap: 18,
                width: "100%",
                maxWidth: isVert ? 780 : 1280,
              }}
            >
              {beat.items.map((item, idx) => {
                const itemDelay = Math.max(0, bt * fps - idx * 3);
                const itemPop = spring({ frame: itemDelay, fps, config: { damping: 14, stiffness: 160 } });
                return (
                  <div
                    key={idx}
                    style={{
                      background: beat.mode === "missing" ? "rgba(239, 68, 68, 0.14)" : "rgba(34, 197, 94, 0.14)",
                      border: `3px solid ${beat.mode === "missing" ? "#ef4444" : DOOM_GREEN}`,
                      padding: "18px 22px",
                      fontSize: isVert ? 32 : 28,
                      fontWeight: 800,
                      color: "#f8fafc",
                      boxShadow: "6px 6px 0px #000000",
                      transform: `scale(${itemPop})`,
                    }}
                  >
                    {item}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Bottom Progress Bar */}
        <div style={{ width: "100%", height: 10, background: "rgba(255,255,255,0.12)", borderRadius: 6, overflow: "hidden" }}>
          <div
            style={{
              width: `${Math.min(100, (t / Math.max(1, timing.totalS)) * 100)}%`,
              height: "100%",
              background: `linear-gradient(90deg, ${DOOM_GREEN}, ${GOLD})`,
            }}
          />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
