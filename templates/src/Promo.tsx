import React from "react";
import { AbsoluteFill, Img, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });
const ORANGE = "#FF7A00", DARK = "#2B2B2B", PAPER = "#FFFFFF";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

type Iv = { start: number; end: number };
export type PromoProps = {
  video: string; durationSec: number; bpm: number;
  segments: { start: number; end: number; zoom: [number, number]; transition?: string | null; solid: boolean }[];
  logo: Iv; end: Iv & { url: string; line: string };
  kinetic: (Iv & { text: string })[]; tv: Iv & { text: string };
};

// Логотип: центральная полоса исходного квадрата, multiply на светлом фоне
export const Logo: React.FC<{ width: number }> = ({ width }) => {
  const h = width * 0.42;
  return (
    <div style={{ width, height: h, overflow: "hidden", mixBlendMode: "multiply" }}>
      <Img src={staticFile("logo.jpg")} style={{ width, height: width, marginTop: -width * 0.29, display: "block", filter: "brightness(1.1) contrast(1.35)" }} />
    </div>
  );
};

export const Sparkle: React.FC<{ x: number; y: number; delay: number; size: number }> = ({ x, y, delay, size }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig();
  const s = spring({ frame: frame - delay, fps, config: { damping: 8, stiffness: 200 } });
  const tw = 0.85 + 0.15 * Math.sin((frame - delay) / 3);
  if (frame < delay) return null;
  return <div style={{ position: "absolute", left: x, top: y, width: size, height: size, transform: `translate(-50%,-50%) scale(${s * tw}) rotate(45deg)`, background: ORANGE, borderRadius: size * 0.25, opacity: 0.9 }} />;
};

export const LogoCard: React.FC<{ iv: Iv; bpm: number; lw?: number }> = ({ iv, bpm, lw = 0.96 }) => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  if (t < iv.start - 0.01 || t > iv.end + 0.2) return null;
  const f0 = Math.round(iv.start * fps);
  const enter = spring({ frame: frame - f0 - 2, fps, config: { damping: 10, stiffness: 120 } });
  const beatPh = ((t - iv.start) * bpm / 60) % 1; const pulse = 1 + 0.035 * Math.exp(-beatPh * 7);
  const line = interpolate(t, [iv.start + 0.45, iv.start + 1.1], [0, 1], clamp);
  const out = interpolate(t, [iv.end - 0.25, iv.end], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ background: PAPER, opacity: t > iv.end ? 0 : 1 }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.5, transform: `translateY(-50%) scale(${(0.5 + 0.5 * enter) * pulse * (1 + (1 - out) * 0.15)}) rotate(${(1 - enter) * -8}deg)`, opacity: Math.min(1, enter * 1.5) * out, display: "flex", justifyContent: "center" }}>
        <Logo width={width * lw} />
      </div>
      <div style={{ position: "absolute", left: width * 0.14, top: height * 0.5 + width * 0.24, height: 12, width: width * 0.72 * line, background: ORANGE, borderRadius: 6, opacity: out }} />
      {[[0.16, 0.36, 8, 60], [0.86, 0.4, 14, 44], [0.3, 0.64, 20, 36], [0.78, 0.62, 12, 54], [0.5, 0.33, 24, 30], [0.12, 0.54, 28, 26], [0.9, 0.52, 18, 30]].map(([x, y, d, s], i) => (
        <Sparkle key={i} x={width * (x as number)} y={height * (y as number)} delay={f0 + (d as number)} size={s as number} />
      ))}
    </AbsoluteFill>
  );
};

// оранжевая «шторка» на переходе в дроп
export const Wipe: React.FC<{ at: number }> = ({ at }) => {
  const frame = useCurrentFrame(); const { fps, height } = useVideoConfig(); const t = frame / fps;
  if (t < at - 0.3 || t > at + 0.2) return null;
  const up = interpolate(t, [at - 0.3, at - 0.03], [100, 0], clamp);
  const gone = interpolate(t, [at - 0.03, at + 0.15], [0, -100], clamp);
  return <AbsoluteFill style={{ background: ORANGE, transform: `translateY(${t < at - 0.03 ? up : gone}%)` }} />;
};

const Kinetic: React.FC<{ item: Iv & { text: string } }> = ({ item }) => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  if (t < item.start || t > item.end + 0.2) return null;
  const f0 = Math.round(item.start * fps) + 1;
  const s = spring({ frame: frame - f0, fps, config: { damping: 7, stiffness: 260 }, durationInFrames: 14 });
  const out = interpolate(t, [item.end - 0.15, item.end + 0.15], [1, 0], clamp);
  const shake = frame - f0 < 6 && frame >= f0 ? Math.sin(frame * 9) * (6 - (frame - f0)) * 2 : 0;
  const lines = item.text.split(" "); const maxLen = Math.max(...lines.map((l) => l.length));
  const size = Math.min(190, 940 / (maxLen * 0.78));
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.70, display: "flex", flexDirection: "column", alignItems: "center", opacity: out, transform: `translate(${shake}px, ${-shake}px) scale(${0.3 + 0.7 * s * 1.0 + (1 - s) * 0.6}) rotate(${-4 + (1 - s) * -6}deg)` }}>
      {lines.map((l, i) => (
        <div key={i} style={{ background: i % 2 === 0 ? ORANGE : "#fff", color: i % 2 === 0 ? "#fff" : DARK, fontFamily, fontWeight: 800, fontSize: size, lineHeight: 1.05, padding: `${size * 0.06}px ${size * 0.22}px`, margin: "-2px 0", borderRadius: size * 0.14, whiteSpace: "nowrap", letterSpacing: 2, boxShadow: "0 12px 30px rgba(0,0,0,.45)", transform: `rotate(${i % 2 ? 2 : -1}deg)` }}>{l}</div>
      ))}
    </div>
  );
};

const TvLabel: React.FC<{ item: Iv & { text: string } }> = ({ item }) => {
  const frame = useCurrentFrame(); const { fps, height } = useVideoConfig(); const t = frame / fps;
  if (t < item.start || t > item.end + 0.3) return null;
  const f0 = Math.round(item.start * fps) + 4;
  const s = spring({ frame: frame - f0, fps, config: { damping: 13, stiffness: 150 } });
  const out = interpolate(t, [item.end - 0.1, item.end + 0.25], [1, 0], clamp);
  return (
    <div style={{ position: "absolute", left: 0, top: height * 0.115, transform: `translateX(${(1 - s) * -700}px)`, opacity: out, background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 50, padding: "18px 44px 18px 40px", borderRadius: "0 40px 40px 0", boxShadow: "0 10px 26px rgba(0,0,0,.45)", letterSpacing: 1.5 }}>{item.text}</div>
  );
};

const EndCard: React.FC<{ item: Promo["end"]; bpm: number }> = ({ item, bpm }) => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  if (t < item.start - 0.01) return null;
  const f0 = Math.round(item.start * fps);
  const e1 = spring({ frame: frame - f0, fps, config: { damping: 10, stiffness: 120 } });
  const e2 = spring({ frame: frame - f0 - 14, fps, config: { damping: 12, stiffness: 140 } });
  const e3 = spring({ frame: frame - f0 - 26, fps, config: { damping: 9, stiffness: 160 } });
  const beatPh = ((t - item.start) * bpm / 60) % 1; const pulse = 1 + 0.03 * Math.exp(-beatPh * 7);
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.34, transform: `translateY(-50%) scale(${(0.6 + 0.4 * e1)})`, opacity: Math.min(1, e1 * 1.5), display: "flex", justifyContent: "center" }}><Logo width={width * 0.96} /></div>
      <div style={{ position: "absolute", left: width * 0.14, top: height * 0.34 + width * 0.24, height: 12, width: width * 0.72 * Math.min(1, e2), background: ORANGE, borderRadius: 6 }} />
      <div style={{ position: "absolute", left: 60, right: 60, top: height * 0.5, textAlign: "center", fontFamily, fontWeight: 800, fontSize: 66, lineHeight: 1.15, color: DARK, opacity: Math.min(1, e2), transform: `translateY(${(1 - e2) * 40}px)` }}>{item.line}</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.67, display: "flex", justifyContent: "center", transform: `scale(${(0.5 + 0.5 * e3) * pulse})`, opacity: Math.min(1, e3 * 1.5) }}>
        <div style={{ background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 78, padding: "26px 60px", borderRadius: 70, boxShadow: "0 14px 34px rgba(255,122,0,.45)" }}>{item.url}</div>
      </div>
      {[[0.14, 0.18, 6, 50], [0.86, 0.22, 12, 36], [0.2, 0.82, 18, 30], [0.84, 0.8, 10, 44], [0.5, 0.12, 22, 26]].map(([x, y, d, s], i) => (
        <Sparkle key={i} x={width * (x as number)} y={height * (y as number)} delay={f0 + (d as number)} size={s as number} />
      ))}
    </AbsoluteFill>
  );
};
type Promo = PromoProps;

export const Promo: React.FC<PromoProps> = (p) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const seg = p.segments.find((s) => t >= s.start && t < s.end) ?? p.segments[p.segments.length - 1];
  const sf = Math.round(seg.start * fps), len = Math.max(1, Math.round((seg.end - seg.start) * fps));
  const base = interpolate(frame - sf, [0, len], seg.zoom, clamp);
  const punch = !seg.solid && seg.zoom[1] > 1.01 ? interpolate(spring({ frame: frame - sf, fps, config: { damping: 9, stiffness: 260 }, durationInFrames: 10 }), [0, 1], [0.05, 0]) : 0;
  const flash = seg.transition === "flash" ? interpolate(frame - sf, [0, 5], [0.55, 0], clamp) : 0;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ transform: `scale(${base + punch})`, transformOrigin: "50% 45%" }}>
        <OffthreadVideo src={staticFile(p.video)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.38) 100%)", opacity: seg.solid ? 0 : 1 }} />
      {flash > 0 && <AbsoluteFill style={{ background: "#fff", opacity: flash }} />}
      {p.kinetic.map((k, i) => <Kinetic key={i} item={k} />)}
      <TvLabel item={p.tv} />
      <LogoCard iv={p.logo} bpm={p.bpm} />
      <Wipe at={p.logo.end} />
      <EndCard item={p.end} bpm={p.bpm} />
    </AbsoluteFill>
  );
};
