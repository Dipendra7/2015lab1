// Explainer look matched to the Google Flow host clips: warm blurred studio plate,
// frosted-glass floating panels, dark neon HUD charts, split screen with teal corner
// brackets and a round host bubble, slowed Flow footage as B-roll, soft dissolves.
// Reads the same props.json as OpenMontage's Explainer (cuts / overlays / captions / audio).
import React from "react";
import {
  AbsoluteFill, Audio, Composition, Img, Loop, OffthreadVideo, Sequence, interpolate, registerRoot,
  spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { loadSpaceGrotesk } from "./lib/localFonts";

const { fontFamily } = loadSpaceGrotesk(["400", "500", "700"]);
const FPS = 30;
const XF = 12; // dissolve frames between scenes
const TEAL = "#2DD4BF";
const STUDIO = "opus56/flow/studio.png";
const HOST = "opus56/flow/rules.mp4";

type Cut = Record<string, any> & { in_seconds: number; out_seconds: number };
type Word = { word: string; startMs: number; endMs: number; pageBreakAfter?: boolean };
type Props = { cuts: Cut[]; overlays: Cut[]; captions: Word[]; audio: { narration?: { src: string } } };

const src = (p: string) => (p.startsWith("http") ? p : staticFile(p));
const useSpring = (delay = 0, damping = 16) => {
  const f = useCurrentFrame();
  return spring({ frame: f - delay, fps: FPS, config: { damping, mass: 0.7 } });
};

// ---------- building blocks ----------
const StudioPlate: React.FC<{ dim?: number }> = ({ dim = 0.5 }) => {
  const f = useCurrentFrame();
  const { durationInFrames: d } = useVideoConfig();
  const z = interpolate(f, [0, d], [1.08, 1.16]);
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#120c08" }}>
      <Img src={src(STUDIO)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${z})`,
        filter: `blur(14px) brightness(${dim}) saturate(1.1)` }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, rgba(255,170,90,0.10), rgba(0,0,0,0.55) 75%)" }} />
    </AbsoluteFill>
  );
};

const Glass: React.FC<{ delay?: number; style?: React.CSSProperties; dark?: boolean; children: React.ReactNode }> = (
  { delay = 0, style, dark, children }) => {
  const s = useSpring(delay);
  return (
    <div style={{
      background: dark ? "rgba(12,18,32,0.72)" : "rgba(255,255,255,0.80)",
      border: dark ? "1px solid rgba(120,200,255,0.25)" : "1px solid rgba(255,255,255,0.9)",
      boxShadow: "0 30px 80px rgba(0,0,0,0.45)", backdropFilter: "blur(18px)", borderRadius: 26,
      color: dark ? "#E6F1FF" : "#0F172A", padding: "38px 48px",
      opacity: s, transform: `translateY(${(1 - s) * 40}px) scale(${0.94 + 0.06 * s})`,
      filter: `blur(${(1 - s) * 8}px)`, ...style,
    }}>{children}</div>
  );
};

const Brackets: React.FC<{ color?: string }> = ({ color = TEAL }) => {
  const b = (pos: React.CSSProperties) => <div style={{ position: "absolute", width: 44, height: 44, ...pos }} />;
  const line = `4px solid ${color}`;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {b({ top: 40, left: 40, borderTop: line, borderLeft: line })}
      {b({ top: 40, right: 40, borderTop: line, borderRight: line })}
      {b({ bottom: 40, left: 40, borderBottom: line, borderLeft: line })}
      {b({ bottom: 40, right: 40, borderBottom: line, borderRight: line })}
    </AbsoluteFill>
  );
};

const HostBubble: React.FC<{ size?: number; style?: React.CSSProperties }> = ({ size = 260, style }) => {
  const s = useSpring(10, 12);
  return (
    <div style={{ position: "absolute", width: size, height: size, borderRadius: "50%", overflow: "hidden",
      border: "6px solid white", boxShadow: "0 20px 50px rgba(0,0,0,0.4)", transform: `scale(${s})`, ...style }}>
      <Loop durationInFrames={4 * FPS}>
        <OffthreadVideo src={src(HOST)} muted style={{ width: "180%", marginLeft: "-40%", marginTop: "-8%" }} />
      </Loop>
    </div>
  );
};

const CountUp: React.FC<{ text: string; delay?: number }> = ({ text, delay = 6 }) => {
  const f = useCurrentFrame();
  const m = text.match(/-?\d+(\.\d+)?/);
  if (!m) return <>{text}</>;
  const p = interpolate(f - delay, [0, 30], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp",
    easing: (t) => 1 - Math.pow(1 - t, 3) });
  const dec = m[1] ? m[1].length - 1 : 0;
  return <>{text.slice(0, m.index)}{(parseFloat(m[0]) * p).toFixed(dec)}{text.slice((m.index || 0) + m[0].length)}</>;
};

const H = (size: number, extra: React.CSSProperties = {}) => ({ fontFamily, fontWeight: 700, fontSize: size,
  letterSpacing: -1, lineHeight: 1.1, ...extra });

// ---------- scenes ----------
const Hero: React.FC<{ c: Cut }> = ({ c }) => (
  <AbsoluteFill>
    {c.backgroundVideo ? <Broll c={{ ...c, source: c.backgroundVideo }} dim /> : <StudioPlate />}
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      <Glass style={{ textAlign: "center", maxWidth: 1400 }}>
        <div style={H(96)}>{c.text}</div>
        {c.subtitle && <div style={{ ...H(40, { fontWeight: 500 }), color: "#475569", marginTop: 18 }}>{c.subtitle}</div>}
        <div style={{ height: 6, width: 160, background: c.accentColor || TEAL, borderRadius: 3, margin: "26px auto 0" }} />
      </Glass>
    </AbsoluteFill>
  </AbsoluteFill>
);

const Stat: React.FC<{ c: Cut }> = ({ c }) => (
  <AbsoluteFill>
    <StudioPlate />
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      <Glass style={{ textAlign: "center", minWidth: 900 }}>
        <div style={H(150, { color: "#0EA5E9" })}><CountUp text={String(c.stat)} /></div>
        <div style={{ ...H(42, { fontWeight: 500 }), color: "#334155", marginTop: 10 }}>{c.subtitle}</div>
      </Glass>
    </AbsoluteFill>
  </AbsoluteFill>
);

// numbered floating panels, like the host's "1. Stricter Guardrails" callouts
const Panels: React.FC<{ c: Cut }> = ({ c }) => {
  const items: string[] = String(c.text).split("•").map((s) => s.trim()).filter(Boolean);
  const list = items.length > 1;
  return (
    <AbsoluteFill>
      <StudioPlate />
      <HostBubble size={300} style={{ left: 120, top: 390 }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "flex-end", paddingRight: 150 }}>
        {c.title && <Glass style={{ padding: "16px 30px", marginBottom: 18, width: 1000 }}>
          <div style={H(34, { color: "#0F766E" })}>{c.title}</div></Glass>}
        {list ? items.map((t, i) => (
          <Glass key={i} delay={8 + i * 9} style={{ padding: "22px 34px", marginBottom: 16, width: 1000 }}>
            <div style={H(40, { fontWeight: 500 })}><span style={{ color: TEAL, marginRight: 18 }}>{i + 1}.</span>{t}</div>
          </Glass>
        )) : (
          <Glass delay={8} style={{ width: 1000 }}>
            <div style={H(48, { fontWeight: 500, lineHeight: 1.3 })}>{c.callout_type === "quote" ? `“${c.text}”` : c.text}</div>
          </Glass>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// dark holographic dashboard with glowing bars
const HudChart: React.FC<{ c: Cut }> = ({ c }) => {
  const f = useCurrentFrame();
  const data: { label: string; value: number }[] = c.chartData || [];
  const max = Math.max(...data.map((d) => d.value)) * 1.15;
  const colors: string[] = c.chartColors || [];
  const scan = (f * 6) % 1080;
  return (
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 30%, #0c1d3a, #050912 70%)" }}>
      <AbsoluteFill style={{ backgroundImage: "linear-gradient(rgba(56,189,248,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(56,189,248,0.07) 1px, transparent 1px)",
        backgroundSize: "60px 60px" }} />
      <div style={{ position: "absolute", top: scan, left: 0, right: 0, height: 2, background: "rgba(56,189,248,0.25)" }} />
      <AbsoluteFill style={{ padding: "80px 150px 200px" }}>
        <Glass dark style={{ height: "100%", display: "flex", flexDirection: "column" }}>
          <div style={H(46, { color: "#E6F1FF" })}>{c.title}</div>
          <div style={{ flex: 1, display: "flex", alignItems: "flex-end", gap: 70, padding: "30px 60px 0" }}>
            {data.map((d, i) => {
              const g = spring({ frame: f - 10 - i * 6, fps: FPS, config: { damping: 18 } });
              const col = colors[i] && colors[i] !== "#64748B" ? colors[i] : "#5B6B8C";
              return (
                <div key={i} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", height: "100%", justifyContent: "flex-end" }}>
                  <div style={H(48, { color: "#fff", opacity: g, marginBottom: 12 })}>{(d.value * g).toFixed(d.value % 1 ? 1 : 0)}</div>
                  <div style={{ width: "100%", height: `${(d.value / max) * 78 * g}%`, borderRadius: "14px 14px 4px 4px",
                    background: `linear-gradient(180deg, ${col}, ${col}55)`, boxShadow: `0 0 40px ${col}88` }} />
                  <div style={{ ...H(34, { fontWeight: 500 }), color: "#9FB3D1", marginTop: 16 }}>{d.label}</div>
                </div>
              );
            })}
          </div>
        </Glass>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// light split screen with teal brackets and the round host bubble, like the "BUILD A / BUILD B" clip
const Versus: React.FC<{ c: Cut }> = ({ c }) => (
  <AbsoluteFill style={{ background: "linear-gradient(180deg,#F1F5F4,#E2E8E6)" }}>
    <Brackets />
    {c.title && <div style={{ ...H(44), position: "absolute", top: 70, width: "100%", textAlign: "center", color: "#0F172A" }}>{c.title}</div>}
    <AbsoluteFill style={{ flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 60, paddingBottom: 160 }}>
      {[[c.leftLabel, c.leftValue], [c.rightLabel, c.rightValue]].map(([l, v], i) => (
        <Glass key={i} delay={6 + i * 8} style={{ width: 720, textAlign: "center", borderTop: `8px solid ${i ? "#38BDF8" : "#F472B6"}` }}>
          <div style={H(40, { color: "#475569", fontWeight: 500 })}>{l}</div>
          <div style={H(70, { marginTop: 18 })}>{v}</div>
        </Glass>
      ))}
    </AbsoluteFill>
    <div style={{ position: "absolute", left: 958, top: 150, bottom: 400, width: 4, background: TEAL, opacity: 0.6 }} />
    <HostBubble size={220} style={{ left: 850, bottom: 180 }} />
  </AbsoluteFill>
);

const Code: React.FC<{ c: Cut }> = ({ c }) => {
  const f = useCurrentFrame();
  const steps: { kind: string; text: string; color?: string }[] = c.steps || [];
  return (
    <AbsoluteFill>
      <StudioPlate dim={0.35} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <Glass dark style={{ width: 1400, fontFamily: "monospace" }}>
          <div style={{ display: "flex", gap: 10, marginBottom: 26 }}>
            {["#F87171", "#FACC15", "#34D399"].map((x) => <div key={x} style={{ width: 16, height: 16, borderRadius: 8, background: x }} />)}
            <div style={{ ...H(26, { fontWeight: 500 }), color: "#9FB3D1", marginLeft: 16 }}>{c.terminalTitle}</div>
          </div>
          {steps.filter((s) => s.kind !== "pause").map((s, i) => {
            const shown = Math.max(0, Math.floor((f - 10 - i * 25) * 1.6));
            const t = s.text.slice(0, shown);
            if (!t) return null;
            return s.kind === "pill" ? (
              <div key={i} style={{ display: "inline-block", marginTop: 20, padding: "12px 24px", borderRadius: 40,
                background: `${s.color || TEAL}33`, color: s.color || TEAL, fontSize: 30 }}>{t}</div>
            ) : (
              <div key={i} style={{ fontSize: 40, color: s.kind === "cmd" ? "#E6F1FF" : "#93C5FD", margin: "10px 0" }}>
                {s.kind === "cmd" && <span style={{ color: TEAL }}>› </span>}{t}
              </div>
            );
          })}
        </Glass>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Gauge: React.FC<{ c: Cut }> = ({ c }) => {
  const g = useSpring(8, 20);
  const p = (c.progress ?? 100) / 100;
  const col = c.progressColor || TEAL;
  const R = 220, L = Math.PI * R;
  return (
    <AbsoluteFill>
      <StudioPlate />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <Glass style={{ textAlign: "center", padding: "50px 80px" }}>
          <svg width={520} height={290} viewBox="0 0 520 290">
            <path d={`M 40 260 A ${R} ${R} 0 0 1 480 260`} stroke="#E2E8F0" strokeWidth={34} fill="none" strokeLinecap="round" />
            <path d={`M 40 260 A ${R} ${R} 0 0 1 480 260`} stroke={col} strokeWidth={34} fill="none" strokeLinecap="round"
              strokeDasharray={L} strokeDashoffset={L * (1 - p * g)} />
          </svg>
          <div style={H(46, { marginTop: 10 })}>{c.progressLabel}</div>
        </Glass>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Still: React.FC<{ c: Cut }> = ({ c }) => {
  const f = useCurrentFrame();
  const { durationInFrames: d } = useVideoConfig();
  const out = c.animation === "zoom-out";
  const z = interpolate(f, [0, d], out ? [1.14, 1.04] : [1.04, 1.14]);
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <Img src={src(c.source)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${z}) translateX(${interpolate(f, [0, d], [-1, 1])}%)` }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse, transparent 55%, rgba(0,0,0,0.45))" }} />
    </AbsoluteFill>
  );
};

// slowed, gently pushed-in Flow footage (or any clip) used as moving B-roll
const Broll: React.FC<{ c: Cut; dim?: boolean }> = ({ c, dim }) => {
  const f = useCurrentFrame();
  const { durationInFrames: d } = useVideoConfig();
  const rate = c.rate ?? 1;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <Loop durationInFrames={Math.max(1, Math.floor(((c.clipSeconds ?? 4) - (c.startFrom ?? 0)) / rate * FPS) - 1)}>
        <OffthreadVideo src={src(c.source)} muted playbackRate={rate} startFrom={Math.round((c.startFrom ?? 0) * FPS)}
          style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${interpolate(f, [0, d], [1.03, 1.12])})`,
            filter: dim ? "brightness(0.45) blur(3px)" : "none" }} />
      </Loop>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse, transparent 60%, rgba(0,0,0,0.4))" }} />
    </AbsoluteFill>
  );
};

const FlowClip: React.FC<{ c: Cut }> = ({ c }) => (
  <AbsoluteFill style={{ background: "#000" }}>
    <OffthreadVideo src={src(c.source)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
  </AbsoluteFill>
);

const Scene: React.FC<{ c: Cut }> = ({ c }) => {
  switch (c.type) {
    case "hero_title": return <Hero c={c} />;
    case "stat_card": return <Stat c={c} />;
    case "text_card": case "callout": return <Panels c={c} />;
    case "bar_chart": return <HudChart c={c} />;
    case "comparison": return <Versus c={c} />;
    case "terminal_scene": return <Code c={c} />;
    case "progress_bar": return <Gauge c={c} />;
  }
  if (String(c.source).endsWith(".png")) return <Still c={c} />;
  return c.broll ? <Broll c={c} /> : <FlowClip c={c} />;
};

// each scene fades, de-blurs and settles in over the one before it
const Dissolve: React.FC<{ children: React.ReactNode; hard?: boolean }> = ({ children, hard }) => {
  const f = useCurrentFrame();
  const p = hard ? 1 : interpolate(f, [0, XF], [0, 1], { extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: p, transform: `scale(${1.03 - 0.03 * p})`, filter: `blur(${(1 - p) * 10}px)` }}>{children}</AbsoluteFill>;
};

const Chapter: React.FC<{ text: string }> = ({ text }) => {
  const f = useCurrentFrame();
  const { durationInFrames: d } = useVideoConfig();
  const s = useSpring(0, 14);
  const out = interpolate(f, [d - 12, d], [1, 0], { extrapolateLeft: "clamp" });
  return (
    <div style={{ position: "absolute", top: 60, left: 70, opacity: s * out, transform: `translateX(${(1 - s) * -60}px)`,
      background: "rgba(255,255,255,0.85)", borderRadius: 18, padding: "14px 28px", boxShadow: "0 12px 30px rgba(0,0,0,0.3)",
      display: "flex", alignItems: "center", gap: 14 }}>
      <div style={{ width: 12, height: 12, borderRadius: 6, background: TEAL }} />
      <div style={H(32, { color: "#0F172A" })}>{text}</div>
    </div>
  );
};

const Captions: React.FC<{ words: Word[] }> = ({ words }) => {
  const f = useCurrentFrame();
  const ms = (f / FPS) * 1000;
  const pages: Word[][] = [];
  let cur: Word[] = [];
  words.forEach((w) => {
    cur.push(w);
    if (cur.length >= 6 || w.pageBreakAfter) { pages.push(cur); cur = []; }
  });
  if (cur.length) pages.push(cur);
  const page = pages.find((p) => ms >= p[0].startMs && ms <= p[p.length - 1].endMs + 150);
  if (!page) return null;
  return (
    <div style={{ position: "absolute", bottom: 70, width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{ background: "rgba(10,14,24,0.72)", backdropFilter: "blur(12px)", borderRadius: 18, padding: "14px 30px",
        ...H(44, { fontWeight: 500, letterSpacing: 0 }), color: "rgba(255,255,255,0.75)" }}>
        {page.map((w, i) => (
          <span key={i} style={{ color: ms >= w.startMs && ms < w.endMs ? TEAL : ms >= w.endMs ? "#fff" : undefined }}>{w.word} </span>
        ))}
      </div>
    </div>
  );
};

export const FlowStyle: React.FC<Props> = ({ cuts, overlays, captions, audio }) => {
  const sorted = [...cuts].sort((a, b) => a.in_seconds - b.in_seconds);
  return (
    <AbsoluteFill style={{ background: "#000", fontFamily }}>
      {sorted.map((c, i) => {
        const from = Math.round(c.in_seconds * FPS);
        const until = Math.round(c.out_seconds * FPS) + (i < sorted.length - 1 ? XF : 0);
        const flow = !c.type && !c.broll && !String(c.source).endsWith(".png");
        return (
          <Sequence key={c.id || i} from={from} durationInFrames={Math.max(1, until - from)}>
            <Dissolve hard={i === 0}><Scene c={c} /></Dissolve>
            {!flow && <Captions words={captions.filter((w) => w.startMs >= c.in_seconds * 1000 - 50 && w.startMs < c.out_seconds * 1000)
              .map((w) => ({ ...w, startMs: w.startMs - c.in_seconds * 1000, endMs: w.endMs - c.in_seconds * 1000 }))} />}
          </Sequence>
        );
      })}
      {overlays.filter((o) => o.type === "section_title").map((o, i) => (
        <Sequence key={`o${i}`} from={Math.round(o.in_seconds * FPS)} durationInFrames={Math.round((o.out_seconds - o.in_seconds) * FPS)}>
          <Chapter text={o.text} />
        </Sequence>
      ))}
      {audio.narration && <Audio src={src(audio.narration.src)} />}
    </AbsoluteFill>
  );
};

const Root: React.FC = () => (
  <Composition id="FlowStyle" component={FlowStyle as any} fps={FPS} width={1920} height={1080} durationInFrames={FPS * 60}
    defaultProps={{ cuts: [], overlays: [], captions: [], audio: {} }}
    calculateMetadata={async ({ props }: any) => ({
      durationInFrames: Math.ceil((Math.max(0, ...props.cuts.map((c: Cut) => c.out_seconds)) + 1) * FPS) })} />
);
registerRoot(Root);
