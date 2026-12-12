import React from "react";
import { AbsoluteFill, Easing, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { LogoCard, Wipe } from "./Promo";
import { Outro } from "./Ad";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });
const ORANGE = "#FF7A00";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const OV = 8; // кадров перекрытия на переход

type Tr = "zoom" | "whipL" | "whipR" | "whipU" | "slide" | "spin" | "flash";
export type TripProps = {
  durationSec: number; bpm: number; phone: string;
  logo: { start: number; end: number };
  end: { start: number; end: number };
  shots: { clip: string; start: number; end: number; tr: Tr; big?: boolean }[];
  words: { start: number; end: number; text: string }[];
};

const ease = Easing.bezier(0.16, 1, 0.3, 1);

// Входящий план: p = 0..1 за OV кадров
const incoming = (tr: Tr, p: number, W: number, H: number): React.CSSProperties => {
  const e = ease(p), q = 1 - e;
  switch (tr) {
    case "whipL": return { transform: `translateX(${q * W}px) scale(${1 + q * 0.12})`, filter: `blur(${q * 38}px)` };
    case "whipR": return { transform: `translateX(${-q * W}px) scale(${1 + q * 0.12})`, filter: `blur(${q * 38}px)` };
    case "whipU": return { transform: `translateY(${q * H}px) scale(${1 + q * 0.1})`, filter: `blur(${q * 34}px)` };
    case "slide": return { transform: `translateX(${q * W}px)`, boxShadow: "-30px 0 60px rgba(0,0,0,.5)" };
    case "spin": return { transform: `rotate(${-q * 14}deg) scale(${1 + q * 0.55})`, opacity: Math.min(1, p * 3), filter: `blur(${q * 10}px)` };
    case "zoom": return { transform: `scale(${0.55 + e * 0.45})`, opacity: Math.min(1, p * 2.2), filter: `blur(${q * 16}px)` };
    case "flash": return { transform: `scale(${1 + q * 0.18})` };
  }
};
// Уходящий план (лежит под входящим)
const outgoing = (tr: Tr, p: number, W: number, H: number): React.CSSProperties => {
  const e = ease(p);
  switch (tr) {
    case "whipL": return { transform: `translateX(${-e * W}px)`, filter: `blur(${e * 38}px)` };
    case "whipR": return { transform: `translateX(${e * W}px)`, filter: `blur(${e * 38}px)` };
    case "whipU": return { transform: `translateY(${-e * H}px)`, filter: `blur(${e * 34}px)` };
    case "slide": return { transform: `translateX(${-e * W * 0.3}px) scale(${1 - e * 0.06})`, filter: `brightness(${1 - e * 0.5})` };
    case "spin": return { transform: `rotate(${e * 6}deg) scale(${1 - e * 0.1})`, filter: `blur(${e * 8}px)` };
    case "zoom": return { transform: `scale(${1 + e * 0.9})`, filter: `blur(${e * 20}px)` };
    case "flash": return {};
  }
};

const Shot: React.FC<{ s: TripProps["shots"][0]; idx: number; prevTr: Tr | null; last: boolean }> = ({ s, idx }) => {
  const frame = useCurrentFrame(); const { fps, width: W, height: H } = useVideoConfig();
  // кадр внутри Sequence, который стартует на OV раньше s.start
  const t0 = OV, n = Math.round((s.end - s.start) * fps);
  const p = interpolate(frame, [0, OV], [0, 1], clamp);
  const po = interpolate(frame, [t0 + n, t0 + n + OV], [0, 1], clamp);
  const inS = frame < OV ? incoming(s.tr, p, W, H) : {};
  const push = 1 + 0.08 * (frame / (n + 2 * OV)) * (s.big ? 1.6 : 1) * (idx % 2 ? 1 : 0.8);
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ ...inS, ...(frame > t0 + n ? outgoing(nextTr[idx] ?? "flash", po, W, H) : {}) }}>
        <OffthreadVideo src={staticFile(`trip/${s.clip}`)} muted style={{ width: W, height: H, objectFit: "cover", transform: `scale(${push})` }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
let nextTr: Tr[] = [];

const Tag: React.FC<{ item: { start: number; end: number; text: string } }> = ({ item }) => {
  const frame = useCurrentFrame(); const { fps, width } = useVideoConfig(); const t = frame / fps;
  if (t < item.start || t > item.end + 0.4) return null;
  const f0 = Math.round(item.start * fps);
  const s = spring({ frame: frame - f0, fps, config: { damping: 14, stiffness: 150 } });
  const out = interpolate(t, [item.end, item.end + 0.3], [1, 0], clamp);
  const size = Math.min(128, (width - 200) / (item.text.length * 0.78));
  const reveal = interpolate(s, [0, 1], [0, 100]);
  return (
    <div style={{ position: "absolute", left: 64, top: 1140, opacity: out, transform: `translateX(${(1 - s) * -80}px)` }}>
      <div style={{ clipPath: `inset(0 ${100 - reveal}% 0 0)`, background: "rgba(10,10,12,.72)", borderLeft: `14px solid ${ORANGE}`, padding: "16px 36px 20px 30px", backdropFilter: "blur(6px)" }}>
        <div style={{ fontFamily, fontWeight: 800, fontSize: size, color: "#fff", letterSpacing: 2, lineHeight: 1.05, whiteSpace: "nowrap" }}>{item.text}</div>
      </div>
    </div>
  );
};

// белая вспышка на стыках с типом flash и на сильных долях
const Flashes: React.FC<{ at: number[]; strong: number[] }> = ({ at, strong }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  let a = 0;
  for (const x of at) { const d = t - x; if (d > -0.05 && d < 0.3) a = Math.max(a, interpolate(d, [-0.05, 0, 0.3], [0, 0.85, 0], clamp)); }
  for (const x of strong) { const d = t - x; if (d > 0 && d < 0.22) a = Math.max(a, 0.35 * (1 - d / 0.22)); }
  return a > 0 ? <AbsoluteFill style={{ background: "#fff", opacity: a, mixBlendMode: "screen" }} /> : null;
};

export const Trip: React.FC<TripProps> = (p) => {
  const { fps } = useVideoConfig();
  nextTr = p.shots.map((_, i) => p.shots[i + 1]?.tr ?? "flash");
  const flashAt = p.shots.filter((s) => s.tr === "flash").map((s) => s.start);
  const strong = p.shots.filter((s) => s.big).map((s) => s.start);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {p.shots.map((s, i) => {
        const from = Math.round(s.start * fps) - OV, len = Math.round((s.end - s.start) * fps) + 2 * OV;
        return <Sequence key={i} from={from} durationInFrames={len} layout="none"><AbsoluteFill style={{ zIndex: i }}><Shot s={s} idx={i} prevTr={null} last={i === p.shots.length - 1} /></AbsoluteFill></Sequence>;
      })}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%)", zIndex: 100, pointerEvents: "none" }} />
      <div style={{ zIndex: 110, position: "absolute", inset: 0 }}>{p.words.map((w, i) => <Tag key={i} item={w} />)}</div>
      <div style={{ zIndex: 120, position: "absolute", inset: 0 }}><Flashes at={flashAt} strong={strong} /></div>
      <div style={{ zIndex: 200, position: "absolute", inset: 0 }}>
        <LogoCard iv={p.logo} bpm={p.bpm} lw={0.84} />
        <Wipe at={p.logo.end} />
        <Wipe at={p.end.start} />
        <Outro start={p.end.start} phone={p.phone} />
      </div>
    </AbsoluteFill>
  );
};
