import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import scriptData from "./doomsday_script.json";
import { DOOMSDAY_TIMINGS } from "./dtime";
import { DoomsdayWorld } from "./DoomsdayWorld";
import { DoomsdayBoard } from "./DoomsdayBoard";

export const DOOMSDAY_FPS = 24;
export const DOOMSDAY_LONG_FRAMES = Math.round(DOOMSDAY_TIMINGS.long.totalS * DOOMSDAY_FPS);
export const DOOMSDAY_SHORT1_FRAMES = Math.round(DOOMSDAY_TIMINGS.short1.totalS * DOOMSDAY_FPS);
export const DOOMSDAY_SHORT2_FRAMES = Math.round(DOOMSDAY_TIMINGS.short2.totalS * DOOMSDAY_FPS);

type Variant = "long" | "short1" | "short2";

const SHORT_BEAT_MAP: Record<"short1" | "short2", number[]> = {
  short1: [4, 2, 16, 23],
  short2: [20, 12, 18, 23],
};

const DoomsdayComp: React.FC<{ variant: Variant }> = ({ variant }) => {
  const frame = useCurrentFrame();
  const t = frame / DOOMSDAY_FPS;
  const timing = DOOMSDAY_TIMINGS[variant];
  const isVert = variant !== "long";
  const width = isVert ? 1080 : 1920;
  const height = isVert ? 1920 : 1080;

  let idx = 0;
  for (let i = 0; i < timing.scenes.length; i++) {
    if (t >= timing.scenes[i]) idx = i;
  }
  const tStart = timing.scenes[idx] ?? 0;
  const tEnd = timing.scenes[idx + 1] ?? timing.totalS;
  const p = Math.max(0, Math.min(1, (t - tStart) / Math.max(0.5, tEnd - tStart)));
  const globalPct = Math.max(0, Math.min(100, (t / timing.totalS) * 100));

  const beats = scriptData[variant].beats as { mode?: string; title?: string; spoken: string }[];
  const beat = beats[idx] ?? beats[0];
  const mappedIdx = variant === "long" ? idx : (SHORT_BEAT_MAP[variant][idx] ?? 0);
  const is3d = variant === "long" ? beat.mode === "3d" : variant === "short2" ? (idx === 1 || idx === 2) : idx !== 3;
  const beatTitle = beat.title ?? scriptData[variant].title.toUpperCase();

  return (
    <AbsoluteFill style={{ backgroundColor: "#030608", overflow: "hidden" }}>
      {is3d ? (
        <DoomsdayWorld beatIdx={mappedIdx} p={p} t={t} width={width} height={height} />
      ) : (
        <DoomsdayBoard beatIdx={mappedIdx} p={p} t={t} isVert={isVert} title={beatTitle} />
      )}

      {/* Shared HUD Chrome across 3D + 2D scenes */}
      <div
        style={{
          position: "absolute",
          top: isVert ? 68 : 34,
          left: isVert ? 48 : 56,
          right: isVert ? 48 : 56,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          pointerEvents: "none",
        }}
      >
        <div
          style={{
            background: "rgba(4, 12, 9, 0.78)",
            border: "1.5px solid #22c55e",
            color: "#4ade80",
            padding: "8px 16px",
            borderRadius: 6,
            fontFamily: "system-ui, sans-serif",
            fontWeight: 900,
            fontSize: isVert ? 22 : 18,
            letterSpacing: 2,
          }}
        >
          {is3d ? `3D SCENE • ${beatTitle}` : `EXPLAINER • ${idx + 1}/${beats.length}`}
        </div>
        <div
          style={{
            color: "#94a3b8",
            fontFamily: "system-ui, sans-serif",
            fontWeight: 700,
            fontSize: isVert ? 20 : 17,
            letterSpacing: 1.5,
          }}
        >
          AVENGERS: DOOMSDAY
        </div>
      </div>

      {/* Bottom 3D Scene Headline Banner (so 3D scenes never feel empty) */}
      {is3d && (
        <div
          style={{
            position: "absolute",
            left: isVert ? 48 : 80,
            right: isVert ? 48 : 80,
            bottom: isVert ? 260 : 78,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              display: "inline-block",
              background: "rgba(4, 10, 8, 0.82)",
              borderLeft: "6px solid #22c55e",
              padding: "14px 24px",
              borderRadius: "0 10px 10px 0",
              fontFamily: "system-ui, sans-serif",
              fontWeight: 900,
              fontSize: isVert ? 46 : 44,
              color: "#ffffff",
              textShadow: "0 4px 18px rgba(0,0,0,0.9)",
              letterSpacing: 1,
            }}
          >
            {beatTitle}
          </div>
        </div>
      )}

      {/* Bottom Timeline Progress Bar */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 8,
          background: "rgba(255,255,255,0.1)",
        }}
      >
        <div
          style={{
            width: `${globalPct}%`,
            height: "100%",
            background: "linear-gradient(90deg, #22c55e, #4ade80, #facc15)",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

export const DoomsdayLong: React.FC = () => <DoomsdayComp variant="long" />;
export const DoomsdayShort1: React.FC = () => <DoomsdayComp variant="short1" />;
export const DoomsdayShort2: React.FC = () => <DoomsdayComp variant="short2" />;
