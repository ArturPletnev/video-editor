import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { loadFont as loadSerif } from "@remotion/google-fonts/PlayfairDisplay";
import { Logo } from "./Promo";
import { MaxIcon, TgIcon, WaIcon } from "./Ad";

// Концепт-рилс: ноутбук с макетом сайта, камера облетает, из экрана «взрываются» фото коктейлей, прокрутка к услугам, финал с номером.
const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });
const serif = loadSerif("normal", { weights: ["700"], subsets: ["cyrillic", "latin"] }).fontFamily;
const ORANGE = "#FF7A00", DARK = "#2B2B2B";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const ease = (t: number, a: number, b: number, from: number, to: number) => interpolate(t, [a, b], [from, to], { ...clamp, easing: Easing.inOut(Easing.cubic) });
export const T = { explode: 2.14, scroll0: 6.4, scroll1: 9.6, push0: 9.6, push1: 12.2, end: 13.6 };
export type LaptopProps = { durationSec: number; phone: string };

const SW = 1300, SH = 812;          // экран ноутбука (px, до масштаба сцены)
const img = (n: string) => staticFile(`ad/${n}`);

const FLY: { src?: string; kind?: "lime" | "ice" | "mint"; ang: number; dist: number; z: number; w: number; h: number; rot: number; spin: number }[] = [
  { src: "milkshake.jpg", ang: -150, dist: 520, z: 220, w: 330, h: 220, rot: -10, spin: 14 },
  { src: "mojito.jpg", ang: -30, dist: 560, z: 260, w: 230, h: 330, rot: 8, spin: -12 },
  { src: "martini.jpg", ang: 160, dist: 500, z: 160, w: 300, h: 200, rot: 6, spin: 10 },
  { src: "champagne.jpg", ang: 35, dist: 540, z: 190, w: 280, h: 280, rot: -6, spin: -9 },
  { kind: "lime", ang: -95, dist: 470, z: 300, w: 120, h: 120, rot: 0, spin: 60 },
  { kind: "lime", ang: 110, dist: 430, z: 120, w: 90, h: 90, rot: 0, spin: -50 },
  { kind: "ice", ang: -60, dist: 380, z: 340, w: 80, h: 80, rot: 12, spin: 35 },
  { kind: "ice", ang: 200, dist: 450, z: 90, w: 64, h: 64, rot: -8, spin: -30 },
  { kind: "ice", ang: 10, dist: 330, z: 280, w: 70, h: 70, rot: 20, spin: 40 },
  { kind: "mint", ang: -120, dist: 360, z: 330, w: 100, h: 44, rot: 30, spin: 25 },
  { kind: "mint", ang: 75, dist: 400, z: 250, w: 90, h: 40, rot: -25, spin: -20 },
];

const Flyer: React.FC<{ f: (typeof FLY)[number]; i: number; t0: number }> = ({ f, i, t0 }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  const s = spring({ frame: frame - Math.round(t0 * fps) - (i % 4), fps, config: { damping: 9, stiffness: 70, mass: 1.1 } });
  const a = (f.ang * Math.PI) / 180, bob = Math.sin(t * 1.6 + i * 1.7), gone = interpolate(t, [6.0, 7.0], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });
  const x = Math.cos(a) * f.dist * 0.85 * (s + 0.9 * gone), y = Math.sin(a) * f.dist * 0.62 * (s + 0.9 * gone) + bob * 14, z = f.z * s + bob * 18 + 260 * gone;
  const rot = f.rot + f.spin * s + Math.sin(t + i) * 4;
  const style: React.CSSProperties = { position: "absolute", left: SW / 2 - f.w / 2, top: SH * 0.46 - f.h / 2, width: f.w, height: f.h, opacity: Math.min(1, s * 3) * (1 - gone), transform: `translate3d(${x}px, ${y}px, ${z}px) rotate(${rot}deg) scale(${0.3 + 0.7 * s})`, filter: "drop-shadow(0 26px 30px rgba(0,0,0,.55))" };
  if (f.src) return <div style={{ ...style, borderRadius: 22, overflow: "hidden", border: "6px solid #fff" }}><Img src={img(f.src)} style={{ width: "100%", height: "100%", objectFit: "cover" }} /></div>;
  if (f.kind === "ice") return <div style={{ ...style, borderRadius: 14, background: "linear-gradient(135deg, rgba(255,255,255,.75), rgba(190,225,255,.35))", border: "2px solid rgba(255,255,255,.8)" }} />;
  if (f.kind === "mint") return <div style={{ ...style, borderRadius: "50% 50% 50% 50% / 60% 60% 40% 40%", background: "linear-gradient(135deg, #5ad06a, #1f8a3c)" }} />;
  return (
    <svg style={style} viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="#8fd33a" /><circle cx="50" cy="50" r="41" fill="#d6f27a" />{[0, 45, 90, 135].map((r) => <line key={r} x1="50" y1="12" x2="50" y2="88" stroke="#f5ffd0" strokeWidth="3" transform={`rotate(${r} 50 50)`} />)}</svg>
  );
};

const SERVICES = [["БАРМЕН-ШОУ", "bartenders.jpg"], ["КОКТЕЙЛЬ-БАР", "mojito.jpg"], ["АЗОТНЫЙ ВЗРЫВ", "martini.jpg"], ["ГОРКИ ШАМПАНСКОГО", "champagne.jpg"], ["МАСТЕР-КЛАССЫ", "masterclass.jpg"], ["АРЕНДА БАРНЫХ СТОЕК", "led_hall.png"]];

const Site: React.FC<{ scroll: number; phone: string; t: number }> = ({ scroll, phone, t }) => {
  const type = Math.min(1, Math.max(0, (t - 0.4) / 1.6));
  const h1 = "Бармен-шоу и коктейль-бар на ваш праздник";
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: SW, transform: `translateY(${-scroll}px)` }}>
      <div style={{ position: "relative", height: SH, background: `radial-gradient(ellipse at 66% 45%, rgba(255,122,0,.55), rgba(255,122,0,0) 55%), linear-gradient(180deg, #1d1d1d, #2B2B2B)` }}>
        <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 28, background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 13, letterSpacing: 2, textAlign: "center", lineHeight: "28px" }}>ШОУ • КОКТЕЙЛИ • АРЕНДА БАРНЫХ СТОЕК</div>
        <div style={{ position: "absolute", left: 50, top: 50, width: 190, height: 62, background: "#fff", borderRadius: 14, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center" }}><div style={{ transform: "scale(.62)" }}><Logo width={300} /></div></div>
        {["ГЛАВНАЯ", "ШОУ", "КОКТЕЙЛЬ-БАР", "АРЕНДА", "КОНТАКТЫ"].map((m, i) => <div key={m} style={{ position: "absolute", left: 300 + i * 150, top: 70, fontFamily, fontWeight: 800, fontSize: 15, color: i === 0 ? ORANGE : "#fff", letterSpacing: 1 }}>{m}</div>)}
        <div style={{ position: "absolute", right: 50, top: 62, background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 20, padding: "10px 22px", borderRadius: 30 }}>{phone}</div>
        <div style={{ position: "absolute", left: 70, top: 215, width: 560, fontFamily: serif, fontWeight: 700, fontSize: 64, lineHeight: 1.08, color: "#fff" }}>{h1.slice(0, Math.round(h1.length * type))}<span style={{ opacity: type < 1 ? 1 : 0, color: ORANGE }}>|</span></div>
        <div style={{ position: "absolute", left: 70, top: 500, fontFamily, fontWeight: 800, fontSize: 18, color: "rgba(255,255,255,.75)", width: 480, lineHeight: 1.4 }}>Азотный взрыв, интерактив с гостями, горки шампанского и мастер-классы</div>
        <div style={{ position: "absolute", left: 70, top: 600, background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 20, padding: "18px 40px", borderRadius: 40, transform: `scale(${1 + 0.03 * Math.sin(t * 5)})`, transformOrigin: "0 50%" }}>ЗАКАЗАТЬ ПРАЗДНИК</div>
        <div style={{ position: "absolute", left: 790, top: 190, width: 400, height: 520, borderRadius: 30, overflow: "hidden", border: "6px solid #fff", transform: `translateY(${Math.sin(t * 1.4) * 8}px)` }}><Img src={img("martini.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 60%" }} /></div>
      </div>
      <div style={{ position: "relative", height: 760, background: "#f6f1ea" }}>
        <div style={{ textAlign: "center", paddingTop: 44, fontFamily: serif, fontWeight: 700, fontSize: 48, color: DARK }}>Наши услуги</div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 24, padding: "36px 60px" }}>
          {SERVICES.map(([n, f]) => (
            <div key={n} style={{ width: 370, height: 250, borderRadius: 24, overflow: "hidden", position: "relative", boxShadow: "0 12px 26px rgba(0,0,0,.25)" }}>
              <Img src={img(f)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, padding: "34px 20px 14px", background: "linear-gradient(transparent, rgba(0,0,0,.78))", color: "#fff", fontFamily, fontWeight: 800, fontSize: 24 }}>{n}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

const EndCard: React.FC<{ phone: string }> = ({ phone }) => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig();
  const e1 = spring({ frame, fps, config: { damping: 11, stiffness: 120 } }), e2 = spring({ frame: frame - 10, fps, config: { damping: 12, stiffness: 140 } }), e3 = spring({ frame: frame - 20, fps, config: { damping: 9, stiffness: 160 } });
  return (
    <AbsoluteFill style={{ background: "#fff" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.27, transform: `translateY(-50%) scale(${0.6 + 0.4 * e1})`, opacity: Math.min(1, e1 * 1.5), display: "flex", justifyContent: "center" }}><Logo width={width * 0.84} /></div>
      <div style={{ position: "absolute", left: width * 0.14, top: height * 0.27 + width * 0.2, height: 12, width: width * 0.72 * Math.min(1, e2), background: ORANGE, borderRadius: 6 }} />
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.42, textAlign: "center", fontFamily, fontWeight: 800, fontSize: 66, color: DARK, letterSpacing: 3, opacity: Math.min(1, e2), transform: `translateY(${(1 - e2) * 40}px)` }}>ЗВОНИТЕ • ПИШИТЕ</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.5, display: "flex", justifyContent: "center", transform: `scale(${0.5 + 0.5 * e3})`, opacity: Math.min(1, e3 * 1.5) }}><div style={{ background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 68, padding: "24px 50px", borderRadius: 80, boxShadow: "0 14px 34px rgba(255,122,0,.45)" }}>{phone}</div></div>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.585, textAlign: "center", fontFamily, fontWeight: 800, fontSize: 54, color: DARK, letterSpacing: 1, opacity: Math.min(1, e3 * 1.5) }}>showbarmenov.ru</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: height * 0.66, display: "flex", justifyContent: "center", gap: 70 }}>
        {[TgIcon, MaxIcon, WaIcon].map((I, i) => { const s = spring({ frame: frame - 28 - i * 6, fps, config: { damping: 7, stiffness: 190 } }); return <div key={i} style={{ transform: `scale(${0.3 + 0.7 * s})`, opacity: Math.min(1, s * 2), filter: "drop-shadow(0 10px 18px rgba(0,0,0,.35))" }}><I size={170} /></div>; })}
      </div>
    </AbsoluteFill>
  );
};

export const Laptop: React.FC<LaptopProps> = ({ phone, durationSec }) => {
  const frame = useCurrentFrame(); const { fps, width, height } = useVideoConfig(); const t = frame / fps;
  const orbit = ease(t, 0, T.scroll1, -26, 16) * (1 - ease(t, T.push0, T.push1, 0, 1)), tilt = ease(t, 0, 5, -24, -16) * (1 - ease(t, T.push0, T.push1, 0, 1)) + ease(t, T.push0, T.push1, 0, -12);
  const scale = ease(t, 0, 1.6, 0.62, 0.7) + ease(t, T.push0, T.push1, 0, 0.14), ty = ease(t, T.push0, T.push1, 0, 150);
  const scroll = ease(t, T.scroll0, T.scroll1, 0, 760);
  const flash = t < T.explode ? 0 : interpolate(t, [T.explode, T.explode + 0.25], [0.8, 0], clamp);
  const fade = interpolate(t, [T.end - 0.3, T.end], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ background: "#0d0d0f" }}>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 30% 25%, rgba(255,122,0,.35), rgba(0,0,0,0) 55%), radial-gradient(ellipse at 85% 60%, rgba(255,90,0,.18), rgba(0,0,0,0) 45%), #0d0d0f" }} />
      {[[150, 330, 90], [880, 250, 60], [760, 520, 120], [260, 760, 70], [960, 900, 80]].map(([x, y, r], i) => <div key={i} style={{ position: "absolute", left: x - r, top: y - r + Math.sin(t * 0.8 + i) * 12, width: r * 2, height: r * 2, borderRadius: "50%", background: "rgba(255,150,40,.16)", filter: "blur(14px)" }} />)}
      <AbsoluteFill style={{ top: 1160, background: "linear-gradient(180deg, #2a1a10, #120a06)" }} />
      <AbsoluteFill style={{ perspective: 2000, perspectiveOrigin: "50% 45%" }}>
        <div style={{ position: "absolute", left: width / 2, top: height * 0.55, transformStyle: "preserve-3d", transform: `translateY(${ty}px) scale(${scale}) rotateX(${tilt}deg) rotateY(${orbit}deg)` }}>
          {/* основание */}
          <div style={{ position: "absolute", left: -SW / 2 - 30, top: 0, width: SW + 60, height: 760, transformOrigin: "50% 0%", transform: "rotateX(90deg)", borderRadius: "10px 10px 46px 46px", background: "linear-gradient(180deg, #b9bcc2, #8d9097)", boxShadow: "0 40px 60px rgba(0,0,0,.6)" }}>
            <div style={{ position: "absolute", left: 70, right: 70, top: 70, height: 330, borderRadius: 18, background: "repeating-linear-gradient(90deg, #17181a 0 56px, #2a2b2e 56px 60px)", opacity: 0.92 }} />
            <div style={{ position: "absolute", left: 480, right: 480, top: 450, height: 190, borderRadius: 16, background: "rgba(255,255,255,.18)", border: "2px solid rgba(255,255,255,.3)" }} />
          </div>
          {/* крышка */}
          <div style={{ position: "absolute", left: -SW / 2 - 18, top: -SH - 36, width: SW + 36, height: SH + 36, transformOrigin: "50% 100%", transform: "rotateX(12deg)", borderRadius: 30, background: "#101012", boxShadow: "0 0 0 3px #3a3b3f" }}>
            <div style={{ position: "absolute", left: 18, top: 18, width: SW, height: SH, overflow: "hidden", borderRadius: 14, background: "#000" }}><Site scroll={scroll} phone={phone} t={t} /><div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 44, background: "#1b1b1d", display: "flex", alignItems: "center", gap: 10, padding: "0 16px" }}>{["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 12, height: 12, borderRadius: 6, background: c }} />)}<div style={{ marginLeft: 18, flex: 1, maxWidth: 520, height: 26, borderRadius: 13, background: "#2d2d30", color: "#d8d8d8", fontFamily, fontWeight: 800, fontSize: 14, lineHeight: "26px", textAlign: "center", letterSpacing: 0.5 }}>🔒 showbarmenov.ru</div></div></div>
          </div>
          {/* слой «вылетающих» элементов, поверх экрана, без обрезки */}
          <div style={{ position: "absolute", left: -SW / 2, top: -SH - 18, width: SW, height: SH, transformOrigin: "50% 100%", transform: "rotateX(12deg)", transformStyle: "preserve-3d", pointerEvents: "none" }}>
            {t >= T.explode - 0.05 && FLY.map((f, i) => <Flyer key={i} f={f} i={i} t0={T.explode} />)}
          </div>
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "#fff", opacity: flash, pointerEvents: "none" }} />
      <AbsoluteFill style={{ background: "#fff", opacity: fade }} />
      <Sequence from={Math.round(T.end * fps)}><EndCard phone={phone} /></Sequence>
      <div style={{ position: "absolute", left: 0, top: 0, width: 0, height: 0 }}>{durationSec}</div>
    </AbsoluteFill>
  );
};
