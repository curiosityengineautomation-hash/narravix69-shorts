// Hybrid documentary visuals for CooperLong: FBI Red-String Board, Animated Maps, Forensics & Storyboard Panels.
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { BeatMode, clamp01, ease, lerp } from "./cstory";

const CORK_BG: React.CSSProperties = {
  background: "radial-gradient(circle at 50% 42%, #4a3525 0%, #2a1d14 58%, #120c08 100%)",
  fontFamily: "'Courier New', Courier, monospace",
  color: "#f4efe6",
};

const Card: React.FC<{
  x: number;
  y: number;
  w: number;
  rot?: number;
  title: string;
  sub?: string;
  img?: string;
  active?: boolean;
  children?: React.ReactNode;
}> = ({ x, y, w, rot = 0, title, sub, img, active = true, children }) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      width: w,
      transform: `rotate(${rot}deg) scale(${active ? 1.03 : 0.96})`,
      background: "#f2ead8",
      color: "#1a1714",
      padding: "16px 16px 20px",
      borderRadius: 4,
      boxShadow: active
        ? "0 22px 45px rgba(0,0,0,0.75), 0 0 0 3px #c82333"
        : "0 12px 28px rgba(0,0,0,0.55)",
      opacity: active ? 1 : 0.62,
    }}
  >
    <div
      style={{
        position: "absolute",
        top: -10,
        left: "50%",
        width: 18,
        height: 18,
        marginLeft: -9,
        borderRadius: "50%",
        background: "radial-gradient(circle at 35% 35%, #ff5c5c, #8f0d18)",
        boxShadow: "0 3px 6px rgba(0,0,0,0.6)",
      }}
    />
    {img && (
      <Img
        src={staticFile(img)}
        style={{ width: "100%", height: 220, objectFit: "cover", border: "1px solid #c5bba6", marginBottom: 10 }}
      />
    )}
    {children}
    <div style={{ fontWeight: 900, fontSize: 22, letterSpacing: 1 }}>{title}</div>
    {sub && <div style={{ fontSize: 15, color: "#4a4339", marginTop: 4 }}>{sub}</div>}
  </div>
);

const RedString: React.FC<{ x1: number; y1: number; x2: number; y2: number; p: number }> = ({ x1, y1, x2, y2, p }) => {
  const len = Math.hypot(x2 - x1, y2 - y1);
  const k = ease(clamp01(p));
  return (
    <line
      x1={x1}
      y1={y1}
      x2={x2}
      y2={y2}
      stroke="#d62828"
      strokeWidth={4.5}
      strokeDasharray={len}
      strokeDashoffset={len * (1 - k)}
      strokeLinecap="round"
    />
  );
};

export const CooperBoard: React.FC<{ id: number; p: number; t: number }> = ({ id, p, t }) => {
  const mode: BeatMode =
    id === 1 || id === 17 || id === 21
      ? "panel"
      : id === 12 || id === 16 || id === 29
        ? "map"
        : id === 9 || id === 11 || id === 25 || id === 26 || id === 28
          ? "forensic"
          : "board";

  if (mode === "panel") {
    const img = id === 17 ? "cooper/panel_curtain.jpg" : "cooper/panel_jump.jpg";
    const sc = lerp(1.02, 1.13, ease(p));
    const tx = id === 17 ? lerp(-14, 10, p) : lerp(12, -16, p);
    const lightning = (id === 1 || id === 21) && Math.sin(t * 17.3) > 0.92 ? 0.35 : 0;
    return (
      <AbsoluteFill style={{ background: "#05070d", overflow: "hidden" }}>
        <Img
          src={staticFile(img)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${sc}) translate(${tx}px, 0px)`,
          }}
        />
        {lightning > 0 && <AbsoluteFill style={{ background: "#dbeafe", opacity: lightning }} />}
        <AbsoluteFill
          style={{
            background: "radial-gradient(circle at 50% 50%, transparent 48%, rgba(0,0,0,0.68) 100%)",
          }}
        />
      </AbsoluteFill>
    );
  }

  if (mode === "map") {
    const routeLen = 680;
    const planeU = ease(clamp01(p));
    const px = id === 12 ? 910 + Math.cos(p * Math.PI * 3.5) * 65 : id === 16 ? lerp(920, 1010, planeU) : lerp(920, 1040, planeU);
    const py = id === 12 ? 320 + Math.sin(p * Math.PI * 3.5) * 45 : id === 16 ? lerp(320, 740, planeU) : lerp(320, 620, planeU);
    return (
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 45%, #0e1b29 0%, #070d14 100%)", fontFamily: "'Courier New', monospace" }}>
        <svg viewBox="0 0 1920 1080" style={{ width: "100%", height: "100%" }}>
          <defs>
            <pattern id="grid" width="80" height="80" patternUnits="userSpaceOnUse">
              <path d="M 80 0 L 0 0 0 80" fill="none" stroke="rgba(56,189,248,0.1)" strokeWidth="1" />
            </pattern>
          </defs>
          <rect width="1920" height="1080" fill="url(#grid)" />
          {/* Stylized Pacific Northwest coastline */}
          <path
            d="M 650 120 L 760 220 L 820 340 L 790 500 L 760 680 L 740 880 L 1280 880 L 1280 120 Z"
            fill="#112233"
            stroke="#2b4c6b"
            strokeWidth="3"
          />
          {/* Columbia River */}
          <path d="M 755 615 Q 910 605 1080 635 Q 1190 650 1260 610" fill="none" stroke="#38bdf8" strokeWidth="4" opacity="0.6" />
          {/* Victor-23 Airway */}
          <path
            d="M 890 610 L 920 320 L 1010 740"
            fill="none"
            stroke="#fbbf24"
            strokeWidth="5"
            strokeDasharray="14 10"
            strokeDashoffset={routeLen * (1 - planeU)}
          />
          {id === 12 && (
            <ellipse cx="910" cy="320" rx="75" ry="52" fill="none" stroke="#ef4444" strokeWidth="4" strokeDasharray="10 8" />
          )}
          {id === 29 && (
            <>
              <circle cx="965" cy="598" r="24" fill="rgba(239,68,68,0.25)" stroke="#ef4444" strokeWidth="4" />
              <line x1="965" y1="598" x2="1120" y2="520" stroke="#ef4444" strokeWidth="3" />
              <text x="1135" y="525" fill="#fca5a5" fontSize="26" fontWeight="bold">TENA BAR (MILES OFF-TRACK)</text>
            </>
          )}
          {/* City pins */}
          <circle cx="890" cy="610" r="9" fill="#38bdf8" />
          <text x="720" y="618" fill="#e2e8f0" fontSize="24" fontWeight="bold">PORTLAND</text>
          <circle cx="920" cy="320" r="10" fill="#fbbf24" />
          <text x="942" y="316" fill="#fef08a" fontSize="26" fontWeight="bold">SEATTLE</text>
          {/* Plane marker */}
          <circle cx={px} cy={py} r="13" fill="#ef4444" />
          <circle cx={px} cy={py} r={18 + (t * 24) % 24} fill="none" stroke="#ef4444" strokeWidth="2.5" opacity="0.6" />
        </svg>
        <div
          style={{
            position: "absolute",
            left: 90,
            top: 90,
            background: "rgba(7,13,20,0.88)",
            border: "2px solid #38bdf8",
            padding: "20px 28px",
            borderRadius: 6,
          }}
        >
          <div style={{ color: "#38bdf8", fontSize: 20, fontWeight: 700, letterSpacing: 2 }}>FLIGHT 305 RADAR LOG</div>
          <div style={{ fontSize: 34, fontWeight: 900, marginTop: 6, color: "#f8fafc" }}>
            {id === 12 ? "HOLDING: PUGET SOUND" : id === 16 ? "ALT: 10,000 FT • 200 MPH" : "FLIGHT PATH vs TENA BAR"}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  if (mode === "forensic") {
    return (
      <AbsoluteFill style={{ ...CORK_BG, alignItems: "center", justifyContent: "center" }}>
        {id === 9 && (
          <div
            style={{
              width: 1120,
              background: "#f7eed7",
              color: "#1c1917",
              padding: "56px 68px",
              borderRadius: 4,
              boxShadow: "0 30px 70px rgba(0,0,0,0.8)",
              transform: `scale(${lerp(0.95, 1.03, ease(p))}) rotate(-1deg)`,
              borderTop: "6px solid #b91c1c",
            }}
          >
            <div style={{ fontSize: 20, color: "#991b1b", fontWeight: 900, letterSpacing: 3, marginBottom: 24 }}>
              EXHIBIT A — FELT-TIP NOTE (FLIGHT 305)
            </div>
            <div style={{ fontSize: 42, fontWeight: 900, lineHeight: 1.45, letterSpacing: 1 }}>
              I HAVE A BOMB IN MY BRIEFCASE.
              <br />
              I WILL USE IT IF NECESSARY.
              <br />
              I WANT YOU TO SIT NEXT TO ME.
              <br />
              <span style={{ color: "#b91c1c" }}>YOU ARE BEING HIJACKED.</span>
            </div>
          </div>
        )}
        {id === 11 && (
          <div style={{ width: 1040, background: "#161b22", border: "3px solid #eab308", padding: "48px 56px", borderRadius: 8 }}>
            <div style={{ fontSize: 22, color: "#eab308", letterSpacing: 3, fontWeight: 800, marginBottom: 24 }}>COOPER'S 4 DEMANDS</div>
            {[
              "$200,000 IN NEGOTIABLE $20 BILLS",
              "4 PARACHUTES (2 MAIN + 2 RESERVE)",
              "FUEL TRUCK WAITING IN SEATTLE",
              "ZERO POLICE NEAR THE AIRCRAFT",
            ].map((item, idx) => (
              <div
                key={item}
                style={{
                  fontSize: 34,
                  fontWeight: 800,
                  padding: "16px 0",
                  borderBottom: "1px solid #30363d",
                  opacity: p > idx * 0.2 ? 1 : 0.2,
                  color: "#f8fafc",
                }}
              >
                ✓ {item}
              </div>
            ))}
          </div>
        )}
        {id === 25 && (
          <div style={{ width: 1180, background: "#0b111a", border: "2px solid #22c55e", padding: "48px 56px", borderRadius: 8 }}>
            <div style={{ fontSize: 22, color: "#22c55e", letterSpacing: 3, fontWeight: 800 }}>FBI MICROFILM SERIAL SCANNER</div>
            <div style={{ fontSize: 56, fontWeight: 900, color: "#ef4444", margin: "22px 0" }}>
              10,000 BILLS TRACKED → 0 MATCHES
            </div>
            <div style={{ fontSize: 28, color: "#94a3b8", letterSpacing: 2 }}>
              L18472910A • L63910482B • L92014472C • L33194028A
            </div>
          </div>
        )}
        {id === 26 && (
          <div style={{ width: 1160, background: "#0f172a", border: "3px solid #38bdf8", padding: "48px 56px", borderRadius: 8 }}>
            <div style={{ fontSize: 22, color: "#38bdf8", letterSpacing: 3, fontWeight: 800 }}>ELECTRON MICROSCOPE — JCPENNEY CLIP-ON TIE</div>
            <div style={{ fontSize: 48, fontWeight: 900, color: "#f8fafc", margin: "20px 0" }}>
              PURE TITANIUM + RARE-EARTH ALLOYS
            </div>
            <div style={{ fontSize: 28, color: "#cbd5e1" }}>
              Microscopic metal particles linked to 1970s Boeing supersonic jet manufacturing.
            </div>
          </div>
        )}
        {id === 28 && (
          <div style={{ width: 1160, background: "#141e18", border: "3px solid #4ade80", padding: "48px 56px", borderRadius: 8 }}>
            <div style={{ fontSize: 22, color: "#4ade80", letterSpacing: 3, fontWeight: 800 }}>TENA BAR FORENSIC LAB (1980)</div>
            <div style={{ fontSize: 48, fontWeight: 900, color: "#f8fafc", margin: "20px 0" }}>
              SPRING DIATOM ALGAE ON BILLS
            </div>
            <div style={{ fontSize: 28, color: "#bbf7d0" }}>
              Hijacking happened in November — yet the algae only blooms in spring.
            </div>
          </div>
        )}
      </AbsoluteFill>
    );
  }

  // Default: Red-String FBI Evidence Board (Beats 2, 3, 13, 23, 30, 31)
  const zoom = id === 3 ? lerp(1.0, 1.18, ease(p)) : id === 30 ? lerp(1.12, 0.98, ease(p)) : 1.0;
  return (
    <AbsoluteFill style={{ ...CORK_BG, overflow: "hidden" }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${zoom})`, transformOrigin: "50% 48%" }}>
        <svg viewBox="0 0 1920 1080" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
          <RedString x1={380} y1={320} x2={930} y2={480} p={id >= 2 ? (id === 2 ? p * 2 : 1) : 0} />
          <RedString x1={930} y1={480} x2={1450} y2={280} p={id >= 3 ? (id === 3 ? p * 2 : 1) : 0} />
          <RedString x1={930} y1={480} x2={480} y2={760} p={id >= 13 ? (id === 13 ? p * 2 : 1) : 0} />
          <RedString x1={930} y1={480} x2={1420} y2={740} p={id >= 23 ? (id === 23 ? p * 2 : 1) : 0} />
          <RedString x1={480} y1={760} x2={1420} y2={740} p={id >= 30 ? p * 1.5 : 0} />
        </svg>

        <Card x={180} y={140} w={370} rot={-3} title="PORTLAND → SEATTLE" sub="Nov 24, 1971 • Seat 18F • $20 Cash" active={id === 3 || id >= 30} />
        <Card x={760} y={160} w={400} rot={1.5} title="UNSUB: 'DAN COOPER'" sub="Case File #164A-32 • Unsolved" img="cooper/sketch_1971.jpg" active={id === 2 || id >= 30} />
        <Card x={1290} y={150} w={380} rot={3} title="3 IMPOSSIBLE CLUES" sub="Tie Titanium • Zero Bills • Tena Bar" active={id === 3 || id === 23 || id >= 30} />
        <Card x={290} y={620} w={390} rot={-2} title="4 PARACHUTES BLUFF" sub="Forced FBI to supply working chutes" active={id === 13 || id >= 30} />
        <Card x={1240} y={610} w={400} rot={2} title="$6,000 IN THE SAND" sub="1980 Tena Bar • Spring Diatom Algae" active={id === 23 || id >= 30} />
      </div>
      <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 45%, transparent 45%, rgba(0,0,0,0.68) 100%)" }} />
    </AbsoluteFill>
  );
};
