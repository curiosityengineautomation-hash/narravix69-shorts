import React from "react";
import { AbsoluteFill } from "remotion";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (v: number) => {
  const k = clamp01(v);
  return k * k * (3 - 2 * k);
};

interface BoardProps {
  beatIdx: number;
  p: number; // 0..1 progress inside beat
  t: number; // global seconds
  isVert: boolean;
  title: string;
}

const Tag: React.FC<{ text: string; color?: string }> = ({ text, color = "#22c55e" }) => (
  <div
    style={{
      display: "inline-block",
      padding: "8px 18px",
      background: color,
      color: "#041108",
      fontWeight: 900,
      fontSize: 22,
      letterSpacing: 2,
      borderRadius: 6,
      textTransform: "uppercase",
      boxShadow: `0 0 24px ${color}66`,
    }}
  >
    {text}
  </div>
);

const CardBox: React.FC<{
  title: string;
  sub?: string;
  accent?: string;
  delayP: number;
  p: number;
  badge?: string;
  strike?: boolean;
}> = ({ title, sub, accent = "#22c55e", delayP, p, badge, strike = false }) => {
  const k = ease((p - delayP) * 3.5);
  return (
    <div
      style={{
        opacity: k,
        transform: `translateY(${(1 - k) * 28}px) scale(${0.92 + k * 0.08})`,
        background: "linear-gradient(145deg, rgba(16,32,26,0.95), rgba(7,13,18,0.98))",
        border: `2px solid ${strike ? "#ef4444" : accent}`,
        borderRadius: 14,
        padding: "18px 22px",
        position: "relative",
        boxShadow: `0 12px 30px rgba(0,0,0,0.55), inset 0 0 20px ${accent}18`,
      }}
    >
      {badge && (
        <div
          style={{
            position: "absolute",
            top: -12,
            right: 14,
            background: strike ? "#ef4444" : accent,
            color: "#04080a",
            fontSize: 13,
            fontWeight: 900,
            padding: "3px 10px",
            borderRadius: 4,
            letterSpacing: 1,
          }}
        >
          {badge}
        </div>
      )}
      <div
        style={{
          fontSize: 28,
          fontWeight: 900,
          color: strike ? "#94a3b8" : "#f8fafc",
          textDecoration: strike ? "line-through" : "none",
        }}
      >
        {title}
      </div>
      {sub && (
        <div style={{ fontSize: 18, color: strike ? "#64748b" : "#94a3b8", marginTop: 6 }}>{sub}</div>
      )}
    </div>
  );
};

export const DoomsdayBoard: React.FC<BoardProps> = ({ beatIdx, p, t, isVert, title }) => {
  const pulse = 0.85 + Math.sin(t * 4) * 0.15;

  return (
    <AbsoluteFill
      style={{
        background:
          "radial-gradient(circle at 50% 35%, #0c2218 0%, #05090d 62%, #020406 100%)",
        fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
        color: "#f8fafc",
        overflow: "hidden",
      }}
    >
      {/* Subtle animated tactical grid */}
      <svg
        width="100%"
        height="100%"
        style={{ position: "absolute", inset: 0, opacity: 0.16, pointerEvents: "none" }}
      >
        <defs>
          <pattern id="dgrid" width="64" height="64" patternUnits="userSpaceOnUse">
            <path d="M 64 0 L 0 0 0 64" fill="none" stroke="#22c55e" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#dgrid)" />
      </svg>

      {/* Main Content Stage */}
      <div
        style={{
          position: "absolute",
          inset: isVert ? "150px 56px 260px" : "110px 90px 130px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          gap: 28,
        }}
      >
        {/* Header */}
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <Tag text={title} />
          <div style={{ fontSize: 20, fontWeight: 700, color: "#4ade80", letterSpacing: 2 }}>
            PHASE 6 • NO SPOILERS
          </div>
        </div>

        {/* Beat 1: Why Everyone Fell Behind */}
        {beatIdx === 1 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 26 }}>
            <div style={{ fontSize: 54, fontWeight: 900, lineHeight: 1.05 }}>
              2019 → 2026: TOO MUCH HOMEWORK
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 18 }}>
              {[
                { n: "15+", l: "MCU MOVIES", c: "#94a3b8" },
                { n: "12+", l: "DISNEY+ SHOWS", c: "#94a3b8" },
                { n: "50+ HRS", l: "WATCH TIME", c: "#ef4444" },
                { n: "1 CRISIS", l: "RESETS IT ALL", c: "#22c55e" },
              ].map((it, i) => (
                <CardBox key={i} title={it.n} sub={it.l} accent={it.c} delayP={i * 0.16} p={p} />
              ))}
            </div>
            <div
              style={{
                height: 18,
                background: "#0f172a",
                borderRadius: 99,
                overflow: "hidden",
                border: "1px solid #22c55e55",
              }}
            >
              <div
                style={{
                  width: `${ease(p) * 100}%`,
                  height: "100%",
                  background: "linear-gradient(90deg, #ef4444, #facc15, #22c55e)",
                }}
              />
            </div>
          </div>
        )}

        {/* Beat 3: Incursions Explained (Animated SVG Physics Diagram) */}
        {beatIdx === 3 && (
          <div style={{ display: "grid", gridTemplateColumns: "1.15fr 1fr", gap: 36, alignItems: "center" }}>
            <svg viewBox="0 0 600 380" style={{ width: "100%", height: 420 }}>
              <circle
                cx={190 + ease(p) * 65}
                cy={190}
                r={125}
                fill="rgba(239,68,68,0.16)"
                stroke="#ef4444"
                strokeWidth="5"
              />
              <circle
                cx={410 - ease(p) * 65}
                cy={190}
                r={125}
                fill="rgba(56,189,248,0.16)"
                stroke="#38bdf8"
                strokeWidth="5"
              />
              <circle
                cx={300}
                cy={190}
                r={28 + pulse * 18}
                fill="rgba(34,197,94,0.35)"
                stroke="#22c55e"
                strokeWidth="4"
              />
              <text x="150" y="196" fill="#fca5a5" fontSize="22" fontWeight="900" textAnchor="middle">
                EARTH-A
              </text>
              <text x="450" y="196" fill="#bae6fd" fontSize="22" fontWeight="900" textAnchor="middle">
                EARTH-B
              </text>
              <text x="300" y="196" fill="#ffffff" fontSize="18" fontWeight="900" textAnchor="middle">
                CRASH
              </text>
            </svg>
            <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
              <div style={{ fontSize: 48, fontWeight: 900, color: "#4ade80" }}>
                WHAT IS AN INCURSION?
              </div>
              <CardBox
                title="1. ORBITS OVERLAP"
                sub="Two universes drift too close and collide."
                delayP={0.05}
                p={p}
              />
              <CardBox
                title="2. BOTH REALITIES SHATTER"
                sub="Unless one Earth is destroyed to save the other."
                accent="#ef4444"
                delayP={0.35}
                p={p}
              />
            </div>
          </div>
        )}

        {/* Beat 5: Not Tony Stark vs Victor von Doom */}
        {beatIdx === 5 && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28 }}>
            <CardBox
              title="TONY STARK (IRON MAN)"
              sub="Arc Reactor • Billionaire • Sacrificed in Endgame (2019)"
              accent="#ef4444"
              badge="NOT THIS"
              strike
              delayP={0.05}
              p={p}
            />
            <CardBox
              title="VICTOR VON DOOM"
              sub="Ruler of Latveria • Science + Dark Sorcery • Shares RDJ's Face"
              accent="#22c55e"
              badge="MAIN VILLAIN"
              delayP={0.25}
              p={p}
            />
          </div>
        )}

        {/* Beat 6: Russo Brothers & Writers */}
        {beatIdx === 6 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div style={{ fontSize: 52, fontWeight: 900 }}>
              THE TEAM BEHIND INFINITY WAR & ENDGAME
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 18 }}>
              <CardBox title="WINTER SOLDIER" sub="2014 • Russo Bros" delayP={0.05} p={p} />
              <CardBox title="CIVIL WAR" sub="2016 • Russo Bros" delayP={0.2} p={p} />
              <CardBox title="INFINITY WAR" sub="2018 • McFeely" delayP={0.35} p={p} />
              <CardBox title="ENDGAME" sub="2019 • 2.8B Hit" accent="#facc15" delayP={0.5} p={p} />
            </div>
            <CardBox
              title="WRITTEN BY STEPHEN McFEELY & MICHAEL WALDRON"
              sub="Endgame's screenwriter + Loki Season 1 creator"
              accent="#38bdf8"
              delayP={0.65}
              p={p}
            />
          </div>
        )}

        {/* Beat 7: Phase 4 Recap */}
        {beatIdx === 7 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div style={{ fontSize: 50, fontWeight: 900 }}>PHASE 4: THE CRACKS APPEAR</div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 20 }}>
              <CardBox
                title="NO WAY HOME"
                sub="Strange's spell tears open the multiverse"
                accent="#ef4444"
                delayP={0.1}
                p={p}
              />
              <CardBox
                title="MULTIVERSE OF MADNESS"
                sub="Introduces incursions & dreamwalking"
                accent="#a855f7"
                delayP={0.3}
                p={p}
              />
              <CardBox
                title="PERMANENT DAMAGE"
                sub="Every crossover weakens reality's walls"
                accent="#22c55e"
                delayP={0.5}
                p={p}
              />
            </div>
          </div>
        )}

        {/* Beat 8: Pivot from Kang to Doom */}
        {beatIdx === 8 && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 120px 1fr", gap: 18, alignItems: "center" }}>
            <CardBox
              title="AVENGERS: THE KANG DYNASTY"
              sub="Scrapped after Quantumania & Majors exit"
              accent="#ef4444"
              badge="CANCELLED"
              strike
              delayP={0.05}
              p={p}
            />
            <div style={{ textAlign: "center", fontSize: 54, fontWeight: 900, color: "#22c55e" }}>→</div>
            <CardBox
              title="AVENGERS: DOOMSDAY"
              sub="Full pivot to Doctor Doom as Multiverse Big Bad"
              accent="#22c55e"
              badge="NEW SAGA"
              delayP={0.35}
              p={p}
            />
          </div>
        )}

        {/* Beat 10: 616 Core Roster */}
        {beatIdx === 10 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ fontSize: 48, fontWeight: 900 }}>EARTH-616: SAM WILSON'S AVENGERS</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 18 }}>
              {[
                ["SAM WILSON", "Captain America", "#3b82f6"],
                ["THOR", "God of Thunder", "#38bdf8"],
                ["ANT-MAN", "Scott Lang", "#ef4444"],
                ["SHANG-CHI", "Master of Ten Rings", "#f59e0b"],
                ["SHURI", "Black Panther", "#a855f7"],
                ["M'BAKU", "Wakanda", "#22c55e"],
              ].map(([name, role, col], i) => (
                <CardBox key={i} title={name} sub={role} accent={col} delayP={i * 0.1} p={p} />
              ))}
            </div>
          </div>
        )}

        {/* Beat 11: New Avengers (Thunderbolts*) */}
        {beatIdx === 11 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ fontSize: 48, fontWeight: 900, color: "#facc15" }}>
              RIVAL TEAM: THE NEW AVENGERS (THUNDERBOLTS*)
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 14 }}>
              {["BUCKY BARNES", "YELENA BELOVA", "RED GUARDIAN", "GHOST", "SENTRY"].map((n, i) => (
                <CardBox key={i} title={n} sub="Watchtower Squad" accent="#facc15" delayP={i * 0.12} p={p} />
              ))}
            </div>
            <CardBox
              title="TWO RIVAL AVENGERS TEAMS AT ONCE"
              sub="Forced to unite when Doom threatens all of Earth-616"
              accent="#22c55e"
              delayP={0.62}
              p={p}
            />
          </div>
        )}

        {/* Beat 13: Why Steve's Return Matters */}
        {beatIdx === 13 && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28, alignItems: "center" }}>
            <svg viewBox="0 0 520 320" style={{ width: "100%", height: 340 }}>
              <line x1="40" y1="180" x2="480" y2="180" stroke="#64748b" strokeWidth="6" />
              <path
                d="M 160 180 Q 260 60 460 75"
                fill="none"
                stroke="#f59e0b"
                strokeWidth="7"
                strokeDasharray="420"
                strokeDashoffset={420 * (1 - ease(p))}
              />
              <circle cx="160" cy="180" r="14" fill="#22c55e" />
              <circle cx="440" cy="76" r="14" fill="#f59e0b" />
              <text x="160" y="220" fill="#94a3b8" fontSize="18" textAnchor="middle">
                ENDGAME (2019)
              </text>
              <text x="360" y="52" fill="#fbbf24" fontSize="20" fontWeight="900" textAnchor="middle">
                STEVE & PEGGY BRANCH
              </text>
            </svg>
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div style={{ fontSize: 46, fontWeight: 900, color: "#fbbf24" }}>
                THE TIMELINE ANOMALY
              </div>
              <CardBox
                title="CHRIS EVANS + HAYLEY ATWELL"
                sub="Steve's quiet branch with Peggy ties Endgame directly into Doomsday's multiverse crisis."
                accent="#f59e0b"
                delayP={0.2}
                p={p}
              />
            </div>
          </div>
        )}

        {/* Beat 15: Reed Richards vs Doom */}
        {beatIdx === 15 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ fontSize: 48, fontWeight: 900, color: "#38bdf8" }}>
              UNIVERSE 2: FANTASTIC FOUR & DOOM'S TRUE RIVAL
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
              <CardBox title="REED RICHARDS" sub="Pedro Pascal" accent="#38bdf8" badge="RIVAL #1" delayP={0.05} p={p} />
              <CardBox title="SUE STORM" sub="Vanessa Kirby" accent="#38bdf8" delayP={0.18} p={p} />
              <CardBox title="JOHNNY STORM" sub="Joseph Quinn" accent="#f97316" delayP={0.31} p={p} />
              <CardBox title="THE THING" sub="Ebon Moss-Bachrach" accent="#f59e0b" delayP={0.44} p={p} />
            </div>
          </div>
        )}

        {/* Beat 17: Classic X-Men Roster */}
        {beatIdx === 17 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ fontSize: 48, fontWeight: 900, color: "#facc15" }}>
              UNIVERSE 3: CLASSIC FOX X-MEN CROSS OVER
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
              {[
                ["PROFESSOR X", "Patrick Stewart"],
                ["MAGNETO", "Ian McKellen"],
                ["CYCLOPS", "James Marsden"],
                ["BEAST", "Kelsey Grammer"],
                ["NIGHTCRAWLER", "Alan Cumming"],
                ["MYSTIQUE", "Rebecca Romijn"],
                ["GAMBIT", "Channing Tatum"],
                ["3 ERAS", "One Screen"],
              ].map(([n, s], i) => (
                <CardBox key={i} title={n} sub={s} accent="#facc15" delayP={i * 0.08} p={p} />
              ))}
            </div>
          </div>
        )}

        {/* Beat 19: If Doom Reaches Loki */}
        {beatIdx === 19 && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
            <CardBox
              title="LOKI (GOD OF STORIES)"
              sub="Physically holding every multiverse branch alive at the End of Time."
              accent="#22c55e"
              badge="THE PRIZE"
              delayP={0.1}
              p={p}
            />
            <CardBox
              title="DOOM'S ENDGAME"
              sub="Whoever controls Loki's throne controls the power to rewrite all of reality."
              accent="#ef4444"
              badge="TARGET"
              delayP={0.38}
              p={p}
            />
          </div>
        )}

        {/* Beat 20: Skip 13, Watch These 2 */}
        {beatIdx === 20 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ fontSize: 48, fontWeight: 900 }}>
              JOE RUSSO'S REAL WATCHLIST (SKIP THE 15-SHOW LIST)
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22 }}>
              <CardBox
                title="1. AVENGERS: ENDGAME"
                sub="Essential • Sets up RDJ & Steve's emotional stakes"
                accent="#22c55e"
                badge="MUST WATCH"
                delayP={0.1}
                p={p}
              />
              <CardBox
                title="2. LOKI (SEASONS 1 & 2)"
                sub="Essential • Explains the multiverse & Loki's throne"
                accent="#22c55e"
                badge="MUST WATCH"
                delayP={0.28}
                p={p}
              />
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22 }}>
              <CardBox
                title="BONUS: THUNDERBOLTS* & F4"
                sub="Optional extra context for the new teams"
                accent="#38bdf8"
                delayP={0.48}
                p={p}
              />
              <CardBox
                title="13 OTHER PHASE 4-5 TITLES"
                sub="Not required before Friday"
                accent="#ef4444"
                strike
                badge="SKIP"
                delayP={0.62}
                p={p}
              />
            </div>
          </div>
        )}

        {/* Beat 21: Who Is Missing / Ruled Out */}
        {beatIdx === 21 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div style={{ fontSize: 48, fontWeight: 900, color: "#ef4444" }}>
              RULED OUT OR MISSING FROM MAIN ROSTER
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 18 }}>
              <CardBox
                title="MILES MORALES"
                sub="Ruled out by Kevin Feige"
                accent="#ef4444"
                badge="RULED OUT"
                strike
                delayP={0.08}
                p={p}
              />
              <CardBox title="HAWKEYE" sub="Not in main roster" accent="#64748b" delayP={0.22} p={p} />
              <CardBox title="WAR MACHINE" sub="Not in main roster" accent="#64748b" delayP={0.36} p={p} />
              <CardBox title="NICK FURY" sub="Not in main roster" accent="#64748b" delayP={0.5} p={p} />
            </div>
          </div>
        )}

        {/* Beat 23: Theater Guide & Credits Outro */}
        {beatIdx === 23 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
            <div style={{ fontSize: 54, fontWeight: 900, color: "#4ade80" }}>
              STAY THROUGH THE CREDITS
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 18 }}>
              <CardBox title="DEC 16" sub="UK & France" accent="#22c55e" delayP={0.08} p={p} />
              <CardBox title="DEC 17" sub="Australia, NZ & India" accent="#22c55e" delayP={0.22} p={p} />
              <CardBox title="DEC 18" sub="United States" accent="#22c55e" delayP={0.36} p={p} />
            </div>
            <CardBox
              title="DROP YOUR THEORY & SUBSCRIBE"
              sub="Full spoiler breakdown coming right after opening night!"
              accent="#facc15"
              badge="PART 1 OF 2"
              delayP={0.55}
              p={p}
            />
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
