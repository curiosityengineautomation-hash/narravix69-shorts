import React from "react";
import { AbsoluteFill } from "remotion";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (v: number) => {
  const k = clamp01(v);
  return k * k * (3 - 2 * k);
};
const mix = (a: number, b: number, k: number) => a + (b - a) * k;

const AC = { g: "#22c55e", r: "#ef4444", b: "#38bdf8", y: "#facc15", p: "#a855f7", o: "#f59e0b", s: "#94a3b8" };

interface BoardProps {
  beatIdx: number;
  p: number;
  t: number;
  isVert: boolean;
  title: string;
}

const Tag: React.FC<{ text: string; color?: string }> = ({ text, color = AC.g }) => (
  <div
    style={{
      display: "inline-block",
      padding: "10px 22px",
      background: color,
      color: "#041108",
      fontWeight: 900,
      fontSize: 24,
      letterSpacing: 2,
      borderRadius: 6,
      textTransform: "uppercase",
      boxShadow: `0 0 28px ${color}66`,
    }}
  >
    {text}
  </div>
);

const Grid: React.FC<{ cols: number; gap?: number; children: React.ReactNode }> = ({ cols, gap = 18, children }) => (
  <div style={{ display: "grid", gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))`, gap }}>{children}</div>
);

const Stamp: React.FC<{ text: string; color: string; show: number; rot?: number; size?: number }> = ({ text, color, show, rot = -12, size = 44 }) => {
  const k = ease(show);
  return (
    <div
      style={{
        position: "absolute",
        left: "50%",
        top: "50%",
        transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${mix(2.2, 1, k)})`,
        opacity: k,
        border: `5px solid ${color}`,
        color,
        padding: "4px 16px",
        fontWeight: 900,
        fontSize: size,
        letterSpacing: 4,
        borderRadius: 8,
        background: "rgba(3,6,8,0.55)",
        pointerEvents: "none",
        whiteSpace: "nowrap",
      }}
    >
      {text}
    </div>
  );
};

const Card: React.FC<{
  title: string;
  sub?: string;
  accent?: string;
  delayP: number;
  p: number;
  t: number;
  badge?: string;
  strike?: boolean;
  stamp?: string;
  big?: boolean;
}> = ({ title, sub, accent = AC.g, delayP, p, t, badge, strike = false, stamp, big }) => {
  const k = ease((p - delayP) * 5);
  const on = p >= delayP;
  const glow = 0.5 + 0.5 * Math.sin(t * 3 + delayP * 9);
  return (
    <div
      style={{
        opacity: 0.9 + 0.1 * k,
        transform: `translateY(${(1 - k) * 12}px) scale(${1 + Math.sin(k * Math.PI) * 0.035})`,
        background: "linear-gradient(145deg, rgba(16,38,28,0.98), rgba(7,14,19,0.99))",
        border: `2.5px solid ${strike ? AC.r : on ? accent : "#334155"}`,
        borderRadius: 14,
        padding: big ? "30px 30px" : "22px 24px",
        position: "relative",
        overflow: "hidden",
        boxShadow: `0 16px 38px rgba(0,0,0,0.65), 0 0 ${14 + glow * 16}px ${accent}33`,
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 0,
          bottom: 0,
          width: 90,
          left: `${((t * 40 + delayP * 300) % 160) - 30}%`,
          background: `linear-gradient(90deg, transparent, ${accent}1f, transparent)`,
          transform: "skewX(-18deg)",
        }}
      />
      {badge && (
        <div
          style={{
            position: "absolute",
            top: 0,
            right: 14,
            background: strike ? AC.r : accent,
            color: "#04080a",
            fontSize: 14,
            fontWeight: 900,
            padding: "4px 12px",
            borderRadius: "0 0 6px 6px",
            letterSpacing: 1,
          }}
        >
          {badge}
        </div>
      )}
      <div
        style={{
          fontSize: big ? 38 : 30,
          fontWeight: 900,
          color: strike ? "#94a3b8" : "#f8fafc",
          textDecoration: strike ? "line-through" : "none",
          position: "relative",
        }}
      >
        {title}
      </div>
      {sub && (
        <div style={{ fontSize: big ? 24 : 19, color: strike ? "#64748b" : "#cbd5e1", marginTop: 8, lineHeight: 1.3, position: "relative" }}>
          {sub}
        </div>
      )}
      {stamp && <Stamp text={stamp} color={AC.r} show={(p - delayP - 0.1) * 5} size={32} />}
    </div>
  );
};

const Head: React.FC<{ text: string; color?: string; size?: number }> = ({ text, color = "#f8fafc", size = 52 }) => (
  <div style={{ fontSize: size, fontWeight: 900, lineHeight: 1.05, color, textShadow: "0 4px 20px rgba(0,0,0,0.7)" }}>{text}</div>
);

const Ticker: React.FC<{ text: string; t: number; color?: string }> = ({ text, t, color = AC.g }) => (
  <div
    style={{
      overflow: "hidden",
      whiteSpace: "nowrap",
      borderTop: `2px solid ${color}55`,
      borderBottom: `2px solid ${color}55`,
      padding: "8px 0",
      color,
      fontWeight: 900,
      letterSpacing: 4,
      fontSize: 20,
    }}
  >
    <div style={{ display: "inline-block", transform: `translateX(${-((t * 110) % 900)}px)` }}>{(text + "  •  ").repeat(8)}</div>
  </div>
);

const Meter: React.FC<{ label: string; v: number; color: string }> = ({ label, v, color }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
    <div style={{ width: 120, fontSize: 17, fontWeight: 800, color: "#cbd5e1", letterSpacing: 1 }}>{label}</div>
    <div style={{ flex: 1, height: 16, background: "#0f172a", borderRadius: 99, overflow: "hidden", border: `1px solid ${color}66` }}>
      <div style={{ width: `${clamp01(v) * 100}%`, height: "100%", background: color, boxShadow: `0 0 14px ${color}` }} />
    </div>
  </div>
);

const cracks = (n: number, cx: number, cy: number, len: number, k: number) => {
  const out: string[] = [];
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + 0.3;
    let x = cx;
    let y = cy;
    let d = `M ${x} ${y}`;
    for (let s = 1; s <= 5; s++) {
      const jit = Math.sin(i * 12.9 + s * 4.1) * 0.5;
      x += Math.cos(a + jit) * ((len * k) / 5);
      y += Math.sin(a + jit) * ((len * k) / 5);
      d += ` L ${x.toFixed(1)} ${y.toFixed(1)}`;
    }
    out.push(d);
  }
  return out;
};

export const DoomsdayBoard: React.FC<BoardProps> = ({ beatIdx, p, t, isVert, title }) => {
  const pulse = 0.85 + Math.sin(t * 4) * 0.15;
  const C = (h: number, v: number) => (isVert ? v : h);
  const pk = ease(p);

  const skipTitles = [
    "BLACK WIDOW", "SHANG-CHI", "ETERNALS", "NO WAY HOME", "MULTIVERSE OF MADNESS", "LOVE & THUNDER",
    "WAKANDA FOREVER", "QUANTUMANIA", "GUARDIANS VOL. 3", "THE MARVELS", "HAWKEYE", "MOON KNIGHT", "WANDAVISION",
  ];

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at 50% 35%, #112c20 0%, #070d12 62%, #030608 100%)",
        fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
        color: "#f8fafc",
        overflow: "hidden",
      }}
    >
      <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, opacity: 0.18, pointerEvents: "none" }}>
        <defs>
          <pattern id="dgrid" width="64" height="64" patternUnits="userSpaceOnUse" patternTransform={`translate(${(t * 6) % 64} ${(t * 3) % 64})`}>
            <path d="M 64 0 L 0 0 0 64" fill="none" stroke="#22c55e" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#dgrid)" />
      </svg>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: `${((t * 14) % 120) - 10}%`,
          height: 120,
          background: "linear-gradient(180deg, transparent, rgba(34,197,94,0.07), transparent)",
          pointerEvents: "none",
        }}
      />

      <div
        style={{
          position: "absolute",
          inset: isVert ? "150px 56px 260px" : "105px 84px 100px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          gap: 26,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Tag text={title} />
          <div style={{ fontSize: 18, fontWeight: 900, color: "#4ade80", letterSpacing: 2.5, border: "1.5px solid #22c55e66", padding: "6px 14px", borderRadius: 6, background: "rgba(4,14,10,0.7)" }}>TVA DOSSIER // FILE 616-DOOM</div>
        </div>

        {beatIdx === 1 && (
          <>
            <Head text="2019 → 2026: TOO MUCH HOMEWORK" />
            <Grid cols={C(4, 2)} gap={20}>
              {[
                { n: `${Math.round(mix(9, 15, pk))}+ MOVIES`, l: "Across Phase 4 & Phase 5", c: AC.s },
                { n: `${Math.round(mix(7, 12, pk))}+ SHOWS`, l: "Disney+ spin-offs & specials", c: AC.s },
                { n: `${Math.round(mix(30, 50, pk))}+ HOURS`, l: "Total backlog to catch up", c: AC.r },
                { n: "1 CRISIS", l: "Resets the board for Doomsday", c: AC.g },
              ].map((it, i) => (
                <Card key={i} title={it.n} sub={it.l} accent={it.c} delayP={i * 0.18} p={p} t={t} />
              ))}
            </Grid>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              {Array.from({ length: 27 }).map((_, i) => {
                const movie = i < 15;
                const crush = ease((p - 0.45 - i * 0.012) * 3);
                return (
                  <div
                    key={i}
                    style={{
                      width: C(66, 62),
                      height: 40,
                      borderRadius: 6,
                      background: movie ? "#1e293b" : "#312e81",
                      border: `2px solid ${movie ? AC.s : AC.p}`,
                      color: movie ? "#cbd5e1" : "#ddd6fe",
                      fontWeight: 900,
                      fontSize: 16,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      transform: `scale(${1 - 0.28 * crush}) translateY(${Math.sin(t * 3 + i) * 3}px)`,
                      opacity: 1 - 0.35 * crush,
                    }}
                  >
                    {movie ? `M${i + 1}` : `S${i - 14}`}
                  </div>
                );
              })}
            </div>
            <Meter label="BACKLOG" v={mix(0.35, 1, pk)} color={AC.r} />
            <Meter label="NEEDED" v={mix(0.9, 0.12, pk)} color={AC.g} />
          </>
        )}

        {beatIdx === 3 && (
          <div style={{ display: "grid", gridTemplateColumns: C("1.1fr 1fr", "1fr"), gap: 30, alignItems: "center" }}>
            <svg viewBox="0 0 600 380" style={{ width: "100%", height: C(430, 520) }}>
              <circle cx="300" cy="190" r="170" fill="none" stroke="#22c55e55" strokeWidth="2" strokeDasharray="8 10" strokeDashoffset={-t * 40} />
              {[0, 1, 2].map((i) => {
                const r = 40 + ((t * 70 + i * 60) % 180);
                return <circle key={i} cx="300" cy="190" r={r} fill="none" stroke="#22c55e" strokeWidth="3" opacity={1 - r / 230} />;
              })}
              <circle cx={190 + pk * 70} cy={190} r={118} fill="rgba(239,68,68,0.22)" stroke={AC.r} strokeWidth="6" />
              <circle cx={410 - pk * 70} cy={190} r={118} fill="rgba(56,189,248,0.22)" stroke={AC.b} strokeWidth="6" />
              <circle cx={300} cy={Math.max(60, 40 + (1 - pk) * 20)} r={52} fill="rgba(250,204,21,0.2)" stroke={AC.y} strokeWidth="5" opacity={0.6 + pk * 0.4} />
              <ellipse cx={170 + pk * 70} cy={170} rx="30" ry="18" fill="#7f1d1d" />
              <ellipse cx={430 - pk * 70} cy={210} rx="34" ry="20" fill="#0c4a6e" />
              <circle cx="300" cy="190" r={26 + pulse * 18} fill="rgba(34,197,94,0.5)" stroke={AC.g} strokeWidth="5" />
              <text x="130" y="320" fill="#fca5a5" fontSize="22" fontWeight="900" textAnchor="middle">EARTH-A</text>
              <text x="470" y="320" fill="#bae6fd" fontSize="22" fontWeight="900" textAnchor="middle">EARTH-B</text>
              <text x="300" y="45" fill="#fde68a" fontSize="20" fontWeight="900" textAnchor="middle">3RD UNIVERSE INBOUND</text>
              <text x="300" y="196" fill="#fff" fontSize="18" fontWeight="900" textAnchor="middle">CRASH</text>
              <text x="300" y="360" fill="#4ade80" fontSize="26" fontWeight="900" textAnchor="middle">
                {`00:0${Math.max(1, 9 - Math.floor(pk * 8))} TO COLLAPSE`}
              </text>
            </svg>
            <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
              <Head text="WHAT IS AN INCURSION?" color="#4ade80" size={46} />
              <Card title="1. ORBITS OVERLAP" sub="Two universes drift too close and collide." delayP={0} p={p} t={t} />
              <Card title="2. BOTH REALITIES SHATTER" sub="Unless one Earth is destroyed to save the other." accent={AC.r} delayP={0.3} p={p} t={t} />
              <Card title="3. NOW THREE ARE LOCKED IN" sub="616 • Fantastic Four • Fox X-Men" accent={AC.y} delayP={0.55} p={p} t={t} />
            </div>
          </div>
        )}

        {beatIdx === 5 && (
          <>
            <Head text="DOSSIER: TWO FACES, ONE ACTOR" />
            <svg viewBox="0 0 800 135" style={{ width: "100%", height: 130 }}>
              <circle cx="200" cy="68" r="46" fill="#1e293b" stroke={AC.r} strokeWidth="4" />
              <circle cx="200" cy="68" r={22 + pulse * 4} fill="none" stroke="#93c5fd" strokeWidth="5" strokeDasharray="10 6" strokeDashoffset={t * 30} />
              <circle cx="200" cy="68" r="10" fill="#e0f2fe" />
              <line x1="150" y1="22" x2="250" y2="114" stroke={AC.r} strokeWidth="6" />
              <text x="400" y="76" fill="#94a3b8" fontSize="28" fontWeight="900" textAnchor="middle">≠</text>
              <polygon points="600,18 644,96 556,96" fill="none" stroke={AC.g} strokeWidth="4" transform={`rotate(${(t * 25) % 360} 600 68)`} />
              <circle cx="600" cy="68" r="46" fill="rgba(20,83,45,0.45)" stroke={AC.g} strokeWidth="4" />
              <rect x="576" y="54" width="18" height="8" rx="3" fill="#4ade80" />
              <rect x="606" y="54" width="18" height="8" rx="3" fill="#4ade80" />
              <rect x="584" y="76" width="32" height="12" rx="3" fill="#94a3b8" />
            </svg>
            <Grid cols={C(2, 1)} gap={26}>
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <Card title="TONY STARK (IRON MAN)" sub="Arc Reactor • Billionaire • Sacrificed in Endgame (2019)" accent={AC.r} badge="NOT THIS" strike stamp="NOT HIM" delayP={0} p={p} t={t} big />
                <Meter label="TECH" v={0.95} color={AC.r} />
                <Meter label="MAGIC" v={0.05} color={AC.r} />
                <Meter label="RULER" v={0.15} color={AC.r} />
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <Card title="VICTOR VON DOOM" sub="Ruler of Latveria • Science + Dark Sorcery • Shares RDJ's Face" accent={AC.g} badge="MAIN VILLAIN" delayP={0.25} p={p} t={t} big />
                <Meter label="TECH" v={mix(0.7, 0.98, pk)} color={AC.g} />
                <Meter label="MAGIC" v={mix(0.6, 0.92, pk)} color={AC.g} />
                <Meter label="RULER" v={mix(0.8, 1, pk)} color={AC.g} />
              </div>
            </Grid>
          </>
        )}

        {beatIdx === 6 && (
          <>
            <Head text="THE TEAM BEHIND INFINITY WAR & ENDGAME" size={48} />
            <div style={{ position: "relative", height: 36 }}>
              <div style={{ position: "absolute", left: 0, right: 0, top: 16, height: 6, background: "#1e293b", borderRadius: 4 }} />
              <div style={{ position: "absolute", left: 0, top: 16, height: 6, width: `${mix(25, 100, pk)}%`, background: "linear-gradient(90deg,#22c55e,#facc15)", borderRadius: 4 }} />
              {[0, 1, 2, 3].map((i) => (
                <div key={i} style={{ position: "absolute", left: `${6 + i * 29}%`, top: 6, width: 26, height: 26, borderRadius: 99, background: i === 3 ? AC.y : AC.g, boxShadow: `0 0 ${12 + pulse * 10}px ${i === 3 ? AC.y : AC.g}` }} />
              ))}
            </div>
            <Grid cols={C(4, 2)}>
              <Card title="WINTER SOLDIER" sub="2014 • Russo Bros" delayP={0} p={p} t={t} />
              <Card title="CIVIL WAR" sub="2016 • Russo Bros" delayP={0.2} p={p} t={t} />
              <Card title="INFINITY WAR" sub="2018 • Russo Bros" delayP={0.35} p={p} t={t} />
              <Card title="ENDGAME" sub={`2019 • $${(mix(2.1, 2.8, pk)).toFixed(1)}B Hit`} accent={AC.y} delayP={0.5} p={p} t={t} />
            </Grid>
            <Card title="WRITTEN BY STEPHEN McFEELY & MICHAEL WALDRON" sub="Endgame's screenwriter + Loki Season 1 creator" accent={AC.b} delayP={0.65} p={p} t={t} big />
          </>
        )}

        {beatIdx === 7 && (
          <>
            <Head text="PHASE 4: THE CRACKS APPEAR" />
            <svg viewBox="0 0 800 220" style={{ width: "100%", height: 200 }}>
              <rect x="0" y="0" width="800" height="220" rx="16" fill="#071017" stroke="#22c55e55" strokeWidth="2" />
              {cracks(9, 400, 110, 380, mix(0.35, 1, pk)).map((d, i) => (
                <path key={i} d={d} fill="none" stroke={i % 2 ? AC.p : AC.g} strokeWidth="4" strokeLinecap="round" opacity={0.85} />
              ))}
              <circle cx="400" cy="110" r={14 + pulse * 8} fill="#22c55e" opacity="0.7" />
              <text x="400" y="205" fill="#4ade80" fontSize="20" fontWeight="900" textAnchor="middle">REALITY INTEGRITY {Math.round(mix(72, 18, pk))}%</text>
            </svg>
            <Grid cols={C(3, 1)} gap={22}>
              <Card title="NO WAY HOME" sub="Doctor Strange's spell tears open the multiverse" accent={AC.r} badge="STEP 1" delayP={0} p={p} t={t} />
              <Card title="MULTIVERSE OF MADNESS" sub="Introduces incursions & dreamwalking" accent={AC.p} badge="STEP 2" delayP={0.3} p={p} t={t} />
              <Card title="PERMANENT DAMAGE" sub="Every crossover weakens reality's walls" accent={AC.g} badge="RESULT" delayP={0.55} p={p} t={t} />
            </Grid>
          </>
        )}

        {beatIdx === 8 && (
          <>
            <Head text="THE BIG PIVOT" color="#4ade80" />
            <div style={{ display: "grid", gridTemplateColumns: C("1fr 110px 1fr", "1fr"), gap: 18, alignItems: "center" }}>
              <div style={{ position: "relative" }}>
                <Card title="AVENGERS: THE KANG DYNASTY" sub="Scrapped after Quantumania & Majors exit" accent={AC.r} badge="CANCELLED" strike delayP={0} p={p} t={t} big />
                <Stamp text="CANCELLED" color={AC.r} show={(p - 0.1) * 4} />
              </div>
              <div style={{ textAlign: "center", fontSize: 72, fontWeight: 900, color: AC.g, transform: `translateX(${Math.sin(t * 5) * 8}px) ${isVert ? "rotate(90deg)" : ""}` }}>→</div>
              <Card title="AVENGERS: DOOMSDAY" sub="Full pivot to Doctor Doom as Multiverse Big Bad" accent={AC.g} badge="NEW SAGA" delayP={0.35} p={p} t={t} big />
            </div>
            <Meter label="KANG" v={mix(0.9, 0.05, pk)} color={AC.r} />
            <Meter label="DOOM" v={mix(0.1, 1, pk)} color={AC.g} />
          </>
        )}

        {beatIdx === 10 && (
          <>
            <Head text="EARTH-616: SAM WILSON'S AVENGERS" size={48} />
            <div style={{ position: "relative" }}>
              <svg viewBox="0 0 800 120" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: 0.35 }} preserveAspectRatio="none">
                <path d="M 0 60 Q 200 0 400 60 T 800 60" fill="none" stroke="#22c55e" strokeWidth="3" strokeDasharray="10 10" strokeDashoffset={-t * 60} />
              </svg>
              <Grid cols={C(3, 2)} gap={20}>
                {[
                  ["SAM WILSON", "Captain America", "#3b82f6"], ["THOR", "God of Thunder", "#38bdf8"], ["ANT-MAN", "Scott Lang", "#ef4444"],
                  ["SHANG-CHI", "Master of Ten Rings", "#f59e0b"], ["SHURI", "Black Panther", "#a855f7"], ["M'BAKU", "Wakanda", "#22c55e"],
                ].map(([name, role, col], i) => (
                  <Card key={i} title={name} sub={role} accent={col} delayP={i * 0.12} p={p} t={t} badge={i === 0 ? "LEADER" : undefined} />
                ))}
              </Grid>
            </div>
            <Ticker text="EARTH-616 • ASSEMBLE • NO TONY • NO NAT • NEW COMPOUND" t={t} />
          </>
        )}

        {beatIdx === 11 && (
          <>
            <Head text="RIVAL TEAM: THE NEW AVENGERS (THUNDERBOLTS*)" color={AC.y} size={46} />
            <Grid cols={C(5, 2)} gap={16}>
              {["BUCKY BARNES", "YELENA BELOVA", "RED GUARDIAN", "GHOST", "SENTRY"].map((n, i) => (
                <Card key={i} title={n} sub="Avengers Tower squad" accent={AC.y} delayP={i * 0.14} p={p} t={t} />
              ))}
            </Grid>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 60px 1fr", alignItems: "center", gap: 14 }}>
              <Meter label="SAM'S" v={mix(0.5, 0.8, pk)} color={AC.b} />
              <div style={{ textAlign: "center", fontWeight: 900, color: AC.r, fontSize: 28 }}>VS</div>
              <Meter label="BUCKY'S" v={mix(0.5, 0.8, 1 - pk * 0.3)} color={AC.y} />
            </div>
            <Card title="TWO RIVAL AVENGERS TEAMS AT ONCE" sub="Forced to unite when Doom threatens all of Earth-616" accent={AC.g} delayP={0.65} p={p} t={t} big />
          </>
        )}

        {beatIdx === 13 && (
          <div style={{ display: "grid", gridTemplateColumns: C("1.2fr 1fr", "1fr"), gap: 28, alignItems: "center" }}>
            <svg viewBox="0 0 640 360" style={{ width: "100%", height: C(380, 440) }}>
              <line x1="30" y1="150" x2="330" y2="150" stroke="#64748b" strokeWidth="7" />
              <path d="M 330 150 L 610 150" stroke="#22c55e" strokeWidth="7" fill="none" />
              <path d="M 330 150 Q 400 150 430 250 T 610 270" stroke={AC.o} strokeWidth="7" fill="none" strokeDasharray="14 10" strokeDashoffset={-t * 70} />
              <path d="M 610 150 L 610 270" stroke={AC.r} strokeWidth="4" strokeDasharray="6 8" />
              {[[70, "2012"], [190, "2018"], [330, "2019"]].map(([x, l]) => (
                <g key={String(l)}>
                  <circle cx={x as number} cy="150" r="13" fill="#22c55e" />
                  <text x={x as number} y="120" fill="#94a3b8" fontSize="20" textAnchor="middle" fontWeight="900">{l}</text>
                </g>
              ))}
              <text x="330" y="190" fill="#e2e8f0" fontSize="18" textAnchor="middle" fontWeight="900">ENDGAME</text>
              <circle cx="430" cy="250" r={13 + pulse * 3} fill={AC.o} />
              <text x="470" y="318" fill="#fbbf24" fontSize="20" textAnchor="middle" fontWeight="900">STEVE & PEGGY BRANCH</text>
              <circle cx="610" cy="150" r="18" fill={AC.g} />
              <circle cx="610" cy="270" r="18" fill={AC.o} />
              <text x="560" y="100" fill="#4ade80" fontSize="20" textAnchor="middle" fontWeight="900">DOOMSDAY</text>
              <circle cx={30 + pk * 580} cy={150} r="8" fill="#fff" />
            </svg>
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <Head text="THE TIMELINE ANOMALY" color="#fbbf24" size={44} />
              <Card title="CHRIS EVANS + HAYLEY ATWELL" sub="Steve's quiet branch with Peggy ties Endgame directly into Doomsday's multiverse crisis." accent={AC.o} delayP={0} p={p} t={t} big />
              <Card title="DID HIS BRANCH CRACK REALITY?" sub="Theory: the anomaly Doom is hunting." accent={AC.y} delayP={0.4} p={p} t={t} />
            </div>
          </div>
        )}

        {beatIdx === 15 && (
          <>
            <Head text="UNIVERSE 2: FANTASTIC FOUR & DOOM'S TRUE RIVAL" color={AC.b} size={44} />
            <svg viewBox="0 0 800 220" style={{ width: "100%", height: 200 }}>
              {[[120, 40], [120, 180], [260, 110]].map(([x, y], i) => (
                <line key={i} x1="170" y1="110" x2={x} y2={y} stroke={AC.b} strokeWidth="3" opacity="0.6" />
              ))}
              <line x1="190" y1="110" x2="610" y2="110" stroke={AC.r} strokeWidth="6" strokeDasharray="12 10" strokeDashoffset={-t * 80} />
              <text x="400" y="92" fill="#fca5a5" fontSize="22" textAnchor="middle" fontWeight="900">EGO • GENIUS • BETRAYAL</text>
              <circle cx="170" cy="110" r="44" fill="#0c4a6e" stroke={AC.b} strokeWidth="5" />
              <text x="170" y="118" fill="#fff" fontSize="20" textAnchor="middle" fontWeight="900">REED</text>
              {[["SUE", 120, 40], ["JOHNNY", 120, 180], ["THING", 260, 110]].map(([l, x, y]) => (
                <g key={String(l)}>
                  <circle cx={x as number} cy={y as number} r="26" fill="#082f49" stroke={AC.b} strokeWidth="3" />
                  <text x={x as number} y={(y as number) + 5} fill="#bae6fd" fontSize="12" textAnchor="middle" fontWeight="900">{l}</text>
                </g>
              ))}
              <circle cx="640" cy="110" r={50 + pulse * 5} fill="#14532d" stroke={AC.g} strokeWidth="5" />
              <text x="640" y="118" fill="#bbf7d0" fontSize="22" textAnchor="middle" fontWeight="900">DOOM</text>
            </svg>
            <Grid cols={C(4, 2)}>
              <Card title="REED RICHARDS" sub="Pedro Pascal" accent={AC.b} badge="RIVAL #1" delayP={0} p={p} t={t} />
              <Card title="SUE STORM" sub="Vanessa Kirby" accent={AC.b} delayP={0.2} p={p} t={t} />
              <Card title="JOHNNY STORM" sub="Joseph Quinn" accent="#f97316" delayP={0.4} p={p} t={t} />
              <Card title="THE THING" sub="Ebon Moss-Bachrach" accent={AC.o} delayP={0.6} p={p} t={t} />
            </Grid>
          </>
        )}

        {beatIdx === 17 && (
          <>
            <Head text="HOW EARTH-10005 CONNECTS" color={AC.y} size={44} />
            <svg viewBox="0 0 800 120" style={{ width: "100%", height: 115 }}>
              <line x1="110" y1="60" x2="690" y2="60" stroke={AC.y} strokeWidth="4" strokeDasharray="12 8" strokeDashoffset={-t * 70} />
              {[
                ["THE MARVELS", 130, AC.p],
                ["DEADPOOL & WOLVERINE", 390, AC.r],
                ["DOOMSDAY", 670, AC.g],
              ].map(([lbl, cx, col]) => (
                <g key={String(lbl)}>
                  <circle cx={cx as number} cy="60" r={30 + pulse * 4} fill="#071017" stroke={col as string} strokeWidth="5" />
                  <text x={cx as number} y="112" fill={col as string} fontSize="15" fontWeight="900" textAnchor="middle">{lbl}</text>
                </g>
              ))}
            </svg>
            <Grid cols={C(4, 2)}>
              {[
                ["PROFESSOR X", "Patrick Stewart"], ["MAGNETO", "Ian McKellen"], ["CYCLOPS", "James Marsden"], ["BEAST", "Kelsey Grammer"],
                ["NIGHTCRAWLER", "Alan Cumming"], ["MYSTIQUE", "Rebecca Romijn"], ["GAMBIT", "Channing Tatum"], ["3 ERAS", "One Screen"],
              ].map(([n, s], i) => (
                <Card key={i} title={n} sub={s} accent={i === 7 ? AC.g : AC.y} delayP={i * 0.1} p={p} t={t} badge={i === 0 ? "LEADER" : undefined} />
              ))}
            </Grid>
            <Ticker text="X-MEN • 2000 • 2003 • 2014 • DEADPOOL & WOLVERINE • DOOMSDAY" t={t} color={AC.y} />
          </>
        )}

        {beatIdx === 19 && (
          <>
            <Head text="IF DOOM REACHES LOKI" color="#4ade80" />
            <svg viewBox="0 0 800 300" style={{ width: "100%", height: C(280, 320) }}>
              {Array.from({ length: 9 }).map((_, i) => {
                const a = -Math.PI + (i / 8) * Math.PI;
                const x2 = 300 + Math.cos(a) * 210;
                const y2 = 200 + Math.sin(a) * 170 * (0.8 + 0.2 * Math.sin(t * 2 + i));
                return (
                  <g key={i}>
                    <line x1="300" y1="210" x2={x2} y2={y2} stroke={i % 2 ? AC.y : AC.g} strokeWidth="6" strokeLinecap="round" opacity={0.65 + 0.35 * Math.sin(t * 3 + i)} />
                    <circle cx={x2} cy={y2} r="9" fill={i % 2 ? AC.y : AC.g} />
                  </g>
                );
              })}
              <circle cx="300" cy="215" r="34" fill="#14532d" stroke={AC.y} strokeWidth="5" />
              <text x="300" y="222" fill="#fef9c3" fontSize="18" textAnchor="middle" fontWeight="900">LOKI</text>
              <path d={`M ${760 - pk * 190} 80 L 400 190`} stroke={AC.r} strokeWidth="6" strokeDasharray="12 8" strokeDashoffset={-t * 70} fill="none" />
              <circle cx={760 - pk * 190} cy="80" r="34" fill="#052e16" stroke={AC.r} strokeWidth="5" />
              <text x={760 - pk * 190} y="86" fill="#fca5a5" fontSize="18" textAnchor="middle" fontWeight="900">DOOM</text>
            </svg>
            <Grid cols={C(2, 1)} gap={24}>
              <Card title="LOKI (GOD OF STORIES)" sub="Physically holding every multiverse branch alive at the End of Time." accent={AC.g} badge="THE PRIZE" delayP={0} p={p} t={t} />
              <Card title="DOOM'S ENDGAME" sub="Whoever controls Loki's throne controls the power to rewrite all of reality." accent={AC.r} badge="TARGET" delayP={0.35} p={p} t={t} />
            </Grid>
          </>
        )}

        {beatIdx === 20 && (
          <>
            <Head text="JOE RUSSO'S REAL WATCHLIST (SKIP THE 15-TITLE GUIDE)" size={42} />
            <Grid cols={C(5, 3)} gap={10}>
              {skipTitles.map((n, i) => {
                const s = ease((p - 0.1 - i * 0.04) * 5);
                return (
                  <div key={i} style={{ position: "relative", padding: "10px 8px", background: "#0b1318", border: `2px solid ${s > 0.5 ? "#7f1d1d" : "#334155"}`, borderRadius: 8, fontWeight: 800, fontSize: 16, color: "#94a3b8", textAlign: "center", textDecoration: s > 0.5 ? "line-through" : "none" }}>
                    {n}
                    <div style={{ position: "absolute", top: -9, right: -4, background: AC.r, color: "#fff", fontSize: 11, fontWeight: 900, padding: "2px 6px", borderRadius: 4, transform: `scale(${0.7 + 0.3 * s})`, opacity: 0.7 + 0.3 * s }}>SKIP</div>
                  </div>
                );
              })}
            </Grid>
            <Grid cols={C(2, 1)} gap={20}>
              <Card title="1. AVENGERS: ENDGAME" sub="Essential • Sets up RDJ & Steve's emotional stakes" accent={AC.g} badge="MUST WATCH" delayP={0.45} p={p} t={t} big />
              <Card title="2. LOKI (SEASONS 1 & 2)" sub="Essential • Explains the multiverse & Loki's throne" accent={AC.g} badge="MUST WATCH" delayP={0.55} p={p} t={t} big />
            </Grid>
            <Card title="BONUS: THUNDERBOLTS* & FANTASTIC FOUR" sub="Optional extra context for the new teams" accent={AC.b} delayP={0.7} p={p} t={t} />
          </>
        )}

        {beatIdx === 21 && (
          <>
            <Head text="151 MINUTES • RUMOR CHECK" color={AC.g} size={46} />
            <Meter label="ENDGAME 181M" v={1} color={AC.s} />
            <Meter label="DOOMSDAY 151M" v={mix(0.2, 0.83, pk)} color={AC.g} />
            <Grid cols={C(4, 2)}>
              <Card title="MILES MORALES" sub="Ruled out by Kevin Feige" accent={AC.r} badge="RULED OUT" strike stamp="NO" delayP={0} p={p} t={t} />
              <Card title="HAWKEYE" sub="Not in main roster" accent={AC.s} badge="MISSING" delayP={0.2} p={p} t={t} />
              <Card title="WAR MACHINE" sub="Not in main roster" accent={AC.s} badge="MISSING" delayP={0.4} p={p} t={t} />
              <Card title="SCARLET WITCH" sub="VisionQuest post-credits wild card" accent={AC.r} badge="WILD CARD" delayP={0.6} p={p} t={t} />
            </Grid>
            <Meter label="CONFIRMED" v={mix(0.35, 0.65, pk)} color={AC.g} />
            <Meter label="SAVED" v={mix(0.2, 0.55, pk)} color={AC.y} />
          </>
        )}

        {beatIdx === 23 && (
          <>
            <Head text="STAY THROUGH THE CREDITS" color="#4ade80" size={56} />
            <Grid cols={C(3, 1)} gap={18}>
              <Card title="DEC 16" sub="UK & France" accent={AC.g} badge="OPENS" delayP={0} p={p} t={t} big />
              <Card title="DEC 17" sub="Australia, NZ & India" accent={AC.g} badge="OPENS" delayP={0.25} p={p} t={t} big />
              <Card title="DEC 18" sub="United States" accent={AC.g} badge="OPENS" delayP={0.5} p={p} t={t} big />
            </Grid>
            <Card title="AVENGERS: SECRET WARS — DEC 17, 2027" sub="Doomsday is Part 1 of 2. Expect the cliffhanger." accent={AC.y} badge="NEXT" delayP={0.6} p={p} t={t} />
            <Card title="DROP YOUR THEORY & SUBSCRIBE" sub="Full spoiler breakdown right after opening night!" accent={AC.p} badge="PART 1 OF 2" delayP={0.75} p={p} t={t} />
            <Ticker text="STAY THROUGH THE CREDITS • STAY THROUGH THE CREDITS" t={t} color={AC.y} />
          </>
        )}

        {![1, 3, 5, 6, 7, 8, 10, 11, 13, 15, 17, 19, 20, 21, 23].includes(beatIdx) && (
          <>
            <Head text={title} />
            <Card title="AVENGERS: DOOMSDAY" sub="Everything you need to know — zero spoilers." delayP={0} p={p} t={t} big />
            <Ticker text="DOOMSDAY • THREE UNIVERSES • ONE VILLAIN" t={t} />
          </>
        )}
      </div>
    </AbsoluteFill>
  );
};
