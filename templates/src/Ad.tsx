import React from "react";
import { AbsoluteFill, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { Captions } from "./Captions";
import { Logo, LogoCard, Wipe } from "./Promo";
import type { Preset, Word } from "./types";

// Рекламный рилс: говорящая голова на тёмном фоне + всплывающие окна по тексту + номер + соцсети + субтитры.
// Раскладка (1080x1920, безопасная зона Instagram: y 230..1440, правые 230 px свободны):
//   верх (y 250..700) — окна, номер, иконки; середина — спикер; y≈1300 — субтитры.
const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });
const ORANGE = "#FF7A00", DARK = "#2B2B2B";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const CX = 465;   // центр колонки подсказок: правый край окна 760 px = 845 < 850

export type Card = {
  start: number; end: number; kind: "image" | "video" | "text";
  src?: string; ss?: number; rate?: number; pos?: string;     // файл в public/ad/, начало в источнике (с), скорость, object-position
  text?: string; emoji?: string; label?: string;
  w?: number; h?: number; dx?: number; y?: number; rot?: number;
};
export type AdProps = {
  video: string; durationSec: number; intro: number; outro: number;
  words: Word[]; cards: Card[];
  phone: { start: number; end: number; text: string; shrinkAt: number };
  social: { start: number; end: number };
  preset: Preset["captions"];
};

const Shine: React.FC<{ p: number }> = ({ p }) => (
  <div style={{ position: "absolute", inset: 0, overflow: "hidden", pointerEvents: "none" }}>
    <div style={{ position: "absolute", top: -50, bottom: -50, width: 140, left: `${interpolate(p, [0, 1], [-30, 130])}%`, background: "linear-gradient(100deg, rgba(255,255,255,0), rgba(255,255,255,.5), rgba(255,255,255,0))", transform: "skewX(-18deg)" }} />
  </div>
);

const CardView: React.FC<{ c: Card }> = ({ c }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps; const dur = c.end - c.start;
  const w = c.w ?? 700, h = c.h ?? 400;
  const s = spring({ frame, fps, config: { damping: 11, stiffness: 150 } });
  const out = interpolate(t, [dur - 0.22, dur], [1, 0], clamp);
  const shine = interpolate(t, [0.25, 0.9], [0, 1], clamp);
  const rot = (c.rot ?? 0) * (0.4 + 0.6 * s);
  const label = c.label && (
    <div style={{ position: "absolute", left: 22, bottom: -20, background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 40, letterSpacing: 1.5, padding: "10px 28px", borderRadius: 40, boxShadow: "0 8px 20px rgba(0,0,0,.5)", whiteSpace: "nowrap", transform: `scale(${interpolate(spring({ frame: frame - 8, fps, config: { damping: 10, stiffness: 200 } }), [0, 1], [0.4, 1])})`, transformOrigin: "0 100%" }}>{c.label}</div>
  );
  return (
    <div style={{ position: "absolute", left: CX - w / 2 + (c.dx ?? 0), top: c.y ?? 236, width: w, height: h, opacity: Math.min(1, s * 1.6) * out, transform: `translateY(${(1 - s) * -220}px) rotate(${rot}deg) scale(${(0.7 + 0.3 * s) * (0.96 + 0.04 * out)})`, transformOrigin: "50% 0%" }}>
      <div style={{ position: "relative", width: "100%", height: "100%", borderRadius: 40, overflow: "hidden", border: "8px solid #fff", boxShadow: "0 18px 44px rgba(0,0,0,.6)", background: DARK }}>
        {c.kind === "image" && <Img src={staticFile(`ad/${c.src}`)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: c.pos ?? "50% 50%", transform: `scale(${1 + 0.06 * (t / dur)})` }} />}
        {c.kind === "video" && <OffthreadVideo src={staticFile(`ad/${c.src}`)} muted startFrom={Math.round((c.ss ?? 0) * fps)} playbackRate={c.rate ?? 1} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: c.pos ?? "50% 50%" }} />}
        {c.kind === "text" && (
          <div style={{ width: "100%", height: "100%", background: `linear-gradient(135deg, ${ORANGE}, #FF4D00)`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 8 }}>
            {c.emoji && <div style={{ fontSize: 120, lineHeight: 1, transform: `scale(${1 + 0.08 * Math.sin(t * 7)}) rotate(${Math.sin(t * 5) * 6}deg)` }}>{c.emoji}</div>}
            {(c.text ?? "").split("\n").map((l, i, arr) => <div key={i} style={{ fontFamily, fontWeight: 800, fontSize: Math.min(82, (w - 80) / (Math.max(...arr.map((x) => x.length)) * 0.82)), lineHeight: 1.05, color: "#fff", letterSpacing: 2, textShadow: "0 6px 14px rgba(0,0,0,.25)" }}>{l}</div>)}
          </div>
        )}
        <Shine p={shine} />
      </div>
      {label}
    </div>
  );
};

const PhoneIcon: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><path d="M26 14 L40 12 L48 32 L38 40 C44 52 52 60 64 66 L72 56 L90 64 L88 78 C86 88 78 92 70 90 C40 84 16 60 10 30 C8 22 14 14 26 14 Z" fill="#fff" /></svg>
);
const PhoneCard: React.FC<{ p: AdProps["phone"] }> = ({ p }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  if (t < p.start || t > p.end + 0.3) return null;
  const f0 = Math.round(p.start * fps);
  const s = spring({ frame: frame - f0, fps, config: { damping: 9, stiffness: 160 } });
  const shrink = spring({ frame: frame - Math.round(p.shrinkAt * fps), fps, config: { damping: 14, stiffness: 120 } });
  const out = interpolate(t, [p.end, p.end + 0.3], [1, 0], clamp);
  const ring = (t * 1.6) % 1;
  const shake = Math.sin(t * 38) * 7 * Math.max(0, 1 - (t - p.start) / 1.2);
  const k = 1 - 0.3 * shrink;
  return (
    <div style={{ position: "absolute", left: CX - 380, top: interpolate(shrink, [0, 1], [300, 252]), width: 760, display: "flex", justifyContent: "center", opacity: Math.min(1, s * 1.6) * out, transform: `scale(${(0.5 + 0.5 * s) * k})`, transformOrigin: "50% 0" }}>
      <div style={{ position: "relative", display: "flex", alignItems: "center", gap: 26, background: ORANGE, borderRadius: 90, padding: "24px 52px 24px 34px", boxShadow: "0 16px 40px rgba(255,122,0,.5)", border: "6px solid #fff" }}>
        <div style={{ position: "relative", width: 104, height: 104, borderRadius: 52, background: DARK, display: "flex", alignItems: "center", justifyContent: "center" }}>
          {[0, 0.5].map((o, i) => { const r = (ring + o) % 1; return <div key={i} style={{ position: "absolute", inset: -r * 46, borderRadius: "50%", border: "5px solid rgba(255,255,255,.8)", opacity: 1 - r }} />; })}
          <div style={{ transform: `rotate(${shake}deg)` }}><PhoneIcon size={62} /></div>
        </div>
        <div style={{ fontFamily, fontWeight: 800, fontSize: 70, color: "#fff", letterSpacing: 1, whiteSpace: "nowrap" }}>{p.text}</div>
      </div>
    </div>
  );
};

export const TgIcon: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><circle cx="50" cy="50" r="50" fill="#2AABEE" /><path d="M20 49 L77 27 C80 26 83 28 82 32 L73 72 C72 76 69 77 66 75 L51 64 L43 72 C42 73 40 73 40 71 L40 59 L70 34 L33 55 L22 52 C19 51 19 50 20 49 Z" fill="#fff" /></svg>
);
export const WaIcon: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><circle cx="50" cy="50" r="50" fill="#25D366" /><path d="M50 20 A30 30 0 1 1 36 76 L21 81 L26 66 A30 30 0 0 1 50 20 Z" fill="none" stroke="#fff" strokeWidth="6" strokeLinejoin="round" /><path d="M39 36 C36 40 43 56 56 63 C60 65 64 62 65 58 L61 54 L56 56 C52 54 46 48 44 44 L46 39 L43 35 Z" fill="#fff" /></svg>
);
export const MaxIcon: React.FC<{ size: number }> = ({ size }) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><defs><linearGradient id="mx" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#2AA5FF" /><stop offset="1" stopColor="#8A4DFF" /></linearGradient></defs><rect width="100" height="100" rx="28" fill="url(#mx)" /><path d="M50 22 C34 22 22 34 22 49 C22 57 26 64 32 69 L30 80 L42 75 C44 75.5 47 76 50 76 C66 76 78 64 78 49 C78 34 66 22 50 22 Z" fill="#fff" /><path d="M36 58 L36 40 L43 40 L50 51 L57 40 L64 40 L64 58 L58 58 L58 49 L50 60 L42 49 L42 58 Z" fill="#6A4DFF" /></svg>
);
const Social: React.FC<{ size?: number; start: number; end: number; y?: number; label?: boolean; dark?: boolean }> = ({ size = 165, start, end, y = 395, label = true, dark = false }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  if (t < start || t > end + 0.3) return null;
  const f0 = Math.round(start * fps), out = interpolate(t, [end, end + 0.3], [1, 0], clamp);
  const items = [{ I: TgIcon, n: "Telegram" }, { I: MaxIcon, n: "MAX" }, { I: WaIcon, n: "WhatsApp" }];
  return (
    <div style={{ position: "absolute", left: CX - 380, top: y, width: 760, opacity: out }}>
      {label && <div style={{ textAlign: "center", fontFamily, fontWeight: 800, fontSize: 54, color: "#fff", letterSpacing: 4, textShadow: "0 6px 16px rgba(0,0,0,.6)", marginBottom: 6, opacity: Math.min(1, (frame - f0) / 6) }}>ПИШИТЕ</div>}
      <div style={{ display: "flex", justifyContent: "space-around" }}>
        {items.map(({ I, n }, i) => {
          const s = spring({ frame: frame - f0 - 4 - i * 7, fps, config: { damping: 7, stiffness: 190 } });
          const b = spring({ frame: frame - f0 - 22 - i * 7, fps, config: { damping: 8, stiffness: 240 } });
          const bob = Math.sin((t - start) * 5 + i) * 6;
          return (
            <div key={n} style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", transform: `translateY(${(1 - s) * -160 + bob}px) scale(${0.3 + 0.7 * s}) rotate(${(1 - s) * -25}deg)`, opacity: Math.min(1, s * 2) }}>
              <div style={{ filter: "drop-shadow(0 12px 22px rgba(0,0,0,.55))" }}><I size={size} /></div>
              <div style={{ position: "absolute", top: -14, right: -10, minWidth: 54, height: 54, borderRadius: 27, background: "#FF2D2D", color: "#fff", fontFamily, fontWeight: 800, fontSize: 34, display: "flex", alignItems: "center", justifyContent: "center", border: "4px solid #fff", transform: `scale(${b})` }}>1</div>
              <div style={{ marginTop: 10, fontFamily, fontWeight: 800, fontSize: 34, color: dark ? DARK : "#fff", textShadow: dark ? "none" : "0 4px 10px rgba(0,0,0,.7)" }}>{n}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const Snow: React.FC = () => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  const flakes = React.useMemo(() => Array.from({ length: 70 }, (_, i) => { const r = (k: number) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); }; return { x: r(1), sp: 90 + r(2) * 140, sz: 5 + r(3) * 11, ph: r(4) * 6.28, y0: r(5) }; }), []);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {flakes.map((f, i) => {
        const y = ((f.y0 * height + t * f.sp) % (height + 40)) - 20, x = f.x * width + Math.sin(t * 0.9 + f.ph) * 40;
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: f.sz, height: f.sz, borderRadius: "50%", background: "#fff", opacity: 0.35 + 0.35 * (f.sz / 16), filter: f.sz > 11 ? "blur(1.5px)" : undefined }} />;
      })}
    </AbsoluteFill>
  );
};

export const Outro: React.FC<{ start: number; phone: string }> = ({ start, phone }) => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  if (t < start - 0.01) return null;
  const f0 = Math.round(start * fps);
  const e1 = spring({ frame: frame - f0, fps, config: { damping: 11, stiffness: 120 } });
  const e2 = spring({ frame: frame - f0 - 10, fps, config: { damping: 12, stiffness: 140 } });
  const e3 = spring({ frame: frame - f0 - 20, fps, config: { damping: 9, stiffness: 160 } });
  return (
    <AbsoluteFill style={{ background: "#fff" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.27, transform: `translateY(-50%) scale(${0.6 + 0.4 * e1})`, opacity: Math.min(1, e1 * 1.5), display: "flex", justifyContent: "center" }}><Logo width={width * 0.92} /></div>
      <div style={{ position: "absolute", left: width * 0.14, top: height * 0.27 + width * 0.23, height: 12, width: width * 0.72 * Math.min(1, e2), background: ORANGE, borderRadius: 6 }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.42, textAlign: "center", fontFamily, fontWeight: 800, fontSize: 70, color: DARK, letterSpacing: 3, opacity: Math.min(1, e2), transform: `translateY(${(1 - e2) * 40}px)` }}>ЗВОНИТЕ • ПИШИТЕ</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.5, display: "flex", justifyContent: "center", transform: `scale(${0.5 + 0.5 * e3})`, opacity: Math.min(1, e3 * 1.5) }}>
        <div style={{ background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 72, padding: "26px 54px", borderRadius: 80, boxShadow: "0 14px 34px rgba(255,122,0,.45)" }}>{phone}</div>
      </div>
      <Social size={170} start={start + 0.45} end={start + 99} y={height * 0.62} label={false} dark />
    </AbsoluteFill>
  );
};

export const Ad: React.FC<AdProps> = (p) => {
  const { fps } = useVideoConfig();
  const I = Math.round(p.intro * fps), D = Math.round(p.durationSec * fps);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Sequence from={I} durationInFrames={D}>
        <AbsoluteFill>
          <OffthreadVideo src={staticFile(p.video)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.35) 100%)" }} />
          <Snow />
          {p.cards.map((c, i) => (
            <Sequence key={i} from={Math.round(c.start * fps)} durationInFrames={Math.round((c.end - c.start) * fps) + 8}><CardView c={c} /></Sequence>
          ))}
          <PhoneCard p={p.phone} />
          <Social start={p.social.start} end={p.social.end} />
          <Captions words={p.words} preset={p.preset} />
        </AbsoluteFill>
      </Sequence>
      <Sequence from={0} durationInFrames={I + 12}><LogoCard iv={{ start: 0, end: p.intro }} bpm={100} lw={0.84} /></Sequence>
      <Wipe at={p.intro} />
      <Sequence from={I + D}><Outro start={0} phone={p.phone.text} /></Sequence>
    </AbsoluteFill>
  );
};
