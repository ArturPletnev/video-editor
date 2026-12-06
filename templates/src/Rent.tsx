import React from "react";
import { AbsoluteFill, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";

// Рилс «говорящая голова + подсказки + монтаж по долям». Подсказки лежат в безопасной зоне Instagram:
// ниже y=230, правые 230 px свободны (чипы прижаты влево и не шире 760 px).
const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });
const ORANGE = "#FF7A00", DARK = "#2B2B2B";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
type Iv = { start: number; end: number; text: string };
export type RentProps = {
  video: string; durationSec: number; bpm: number;
  segments: { start: number; end: number; zoom: [number, number]; transition?: string | null }[];
  time: Iv; place: Iv; rent: Iv;
};

const useChip = (iv: Iv) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const f0 = Math.round(iv.start * fps);
  const s = spring({ frame: frame - f0, fps, config: { damping: 11, stiffness: 170 } });
  const out = interpolate(t, [iv.end - 0.18, iv.end], [1, 0], clamp);
  return { t, f0, frame, fps, s, out, on: t >= iv.start && t <= iv.end + 0.02 };
};
const slot = (c: ReturnType<typeof useChip>): React.CSSProperties => ({
  position: "absolute", left: 70, top: 290, opacity: Math.min(1, c.s * 1.6) * c.out,
  transform: `translateY(${(1 - c.s) * -60}px) scale(${0.85 + 0.15 * c.s})`, transformOrigin: "0 0",
});

const Clock: React.FC<{ p: number; size: number }> = ({ p, size }) => {
  const hour = interpolate(p, [0, 1], [0, 210]) + 360, min = interpolate(p, [0, 1], [0, 720]);
  return (
    <svg width={size} height={size} viewBox="0 0 100 100">
      <circle cx="50" cy="50" r="46" fill="#fff" stroke={ORANGE} strokeWidth="7" />
      {[...Array(12)].map((_, i) => <line key={i} x1="50" y1="9" x2="50" y2={i % 3 ? 13 : 17} stroke={DARK} strokeWidth="3" transform={`rotate(${i * 30} 50 50)`} />)}
      <line x1="50" y1="50" x2="50" y2="26" stroke={DARK} strokeWidth="6" strokeLinecap="round" transform={`rotate(${min} 50 50)`} />
      <line x1="50" y1="50" x2="50" y2="32" stroke={ORANGE} strokeWidth="8" strokeLinecap="round" transform={`rotate(${hour} 50 50)`} />
      <circle cx="50" cy="50" r="5" fill={DARK} />
    </svg>
  );
};
const TimeChip: React.FC<{ iv: Iv }> = ({ iv }) => {
  const c = useChip(iv); if (!c.on) return null;
  const spin = spring({ frame: c.frame - c.f0 - 4, fps: c.fps, config: { damping: 18, stiffness: 60 }, durationInFrames: 40 });
  return (
    <div style={{ ...slot(c), display: "flex", alignItems: "center", gap: 26, background: "rgba(24,24,24,.78)", border: `4px solid ${ORANGE}`, borderRadius: 70, padding: "16px 48px 16px 20px", boxShadow: "0 12px 30px rgba(0,0,0,.45)" }}>
      <Clock p={spin} size={120} />
      <div style={{ fontFamily, fontWeight: 800, fontSize: 112, color: "#fff", letterSpacing: 2 }}>{iv.text}</div>
    </div>
  );
};

const Pin: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size * 1.25} viewBox="0 0 80 100">
    <path d="M40 96 C40 96 8 58 8 36 A32 32 0 0 1 72 36 C72 58 40 96 40 96 Z" fill={ORANGE} />
    <circle cx="40" cy="36" r="13" fill="#fff" />
  </svg>
);
const PlaceChip: React.FC<{ iv: Iv }> = ({ iv }) => {
  const c = useChip(iv); if (!c.on) return null;
  const drop = spring({ frame: c.frame - c.f0 - 2, fps: c.fps, config: { damping: 6, stiffness: 190 } });
  return (
    <div style={{ ...slot(c), display: "flex", alignItems: "center", gap: 22, background: "#fff", borderRadius: 70, padding: "14px 48px 14px 34px", boxShadow: "0 12px 30px rgba(0,0,0,.45)" }}>
      <div style={{ transform: `translateY(${(1 - drop) * -120}px)` }}><Pin size={84} /></div>
      <div style={{ fontFamily, fontWeight: 800, fontSize: 70, color: DARK, whiteSpace: "nowrap" }}>{iv.text}</div>
    </div>
  );
};

const RentChip: React.FC<{ iv: Iv }> = ({ iv }) => {
  const c = useChip(iv); if (!c.on) return null;
  const shake = c.frame - c.f0 < 8 ? Math.sin(c.frame * 9) * (8 - (c.frame - c.f0)) * 1.5 : 0;
  const pulse = 1 + 0.03 * Math.sin((c.t - iv.start) * 9);
  return (
    <div style={{ ...slot(c), background: ORANGE, borderRadius: 40, padding: "18px 56px", boxShadow: "0 14px 34px rgba(255,122,0,.5)", transform: `translateX(${shake}px) scale(${(0.85 + 0.15 * c.s) * pulse}) rotate(-2deg)` }}>
      <div style={{ fontFamily, fontWeight: 800, fontSize: 128, color: "#fff", letterSpacing: 3, lineHeight: 1.05 }}>{iv.text}</div>
    </div>
  );
};

export const Rent: React.FC<RentProps> = (p) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const seg = p.segments.find((s) => t >= s.start && t < s.end) ?? p.segments[p.segments.length - 1];
  const sf = Math.round(seg.start * fps), len = Math.max(1, Math.round((seg.end - seg.start) * fps));
  const base = interpolate(frame - sf, [0, len], seg.zoom, clamp);
  const punch = seg.zoom[1] > 1.01 ? interpolate(spring({ frame: frame - sf, fps, config: { damping: 9, stiffness: 260 }, durationInFrames: 10 }), [0, 1], [0.05, 0]) : 0;
  const flash = seg.transition === "flash" ? interpolate(frame - sf, [0, 5], [0.55, 0], clamp) : 0;
  const fadeOut = interpolate(t, [p.durationSec - 0.5, p.durationSec], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ transform: `scale(${base + punch})`, transformOrigin: "50% 45%" }}>
        <OffthreadVideo src={staticFile(p.video)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.38) 100%)" }} />
      {flash > 0 && <AbsoluteFill style={{ background: "#fff", opacity: flash }} />}
      <TimeChip iv={p.time} />
      <PlaceChip iv={p.place} />
      <RentChip iv={p.rent} />
      <AbsoluteFill style={{ background: "#000", opacity: fadeOut }} />
    </AbsoluteFill>
  );
};
