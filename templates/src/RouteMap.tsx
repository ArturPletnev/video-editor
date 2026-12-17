import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, Easing } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });

// Анимация маршрута на карте OpenStreetMap (без ИИ): машина едет от склада к месту, в конце зум на финиш.
// Мировые координаты = пиксели карты z13; слой z16 кладётся в них с масштабом 1/8.
export type RouteMapProps = {
  durationSec: number; route: number[][]; map13: { w: number; h: number }; map16: { ox: number; oy: number; w: number; h: number }; from: string; to: string;
};

const W = 1080, H = 1920, ORANGE = "#FF7A00", DARK = "#2B2B2B";
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export const RouteMap: React.FC<RouteMapProps> = ({ route, map13, map16, from, to }) => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;
  // длины сегментов
  const cum = React.useMemo(() => { const c = [0]; for (let i = 1; i < route.length; i++) c.push(c[i - 1] + Math.hypot(route[i][0] - route[i - 1][0], route[i][1] - route[i - 1][1])); return c; }, [route]);
  const total = cum[cum.length - 1];
  const prog = interpolate(t, [0.55, 3.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const dist = prog * total;
  let k = 1; while (k < cum.length - 1 && cum[k] < dist) k++;
  const seg = (dist - cum[k - 1]) / Math.max(cum[k] - cum[k - 1], 1e-6);
  const car = [lerp(route[k - 1][0], route[k][0], seg), lerp(route[k - 1][1], route[k][1], seg)];
  // курс берём по участку впереди (сглаженно)
  const a = route[Math.max(0, k - 6)], b = route[Math.min(route.length - 1, k + 6)];
  const heading = (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI + 90;

  const start = route[0], end = route[route.length - 1];
  const mid = [(start[0] + end[0]) / 2 + 20, (start[1] + end[1]) / 2];
  // камера: обзор -> финиш
  const zoomT = interpolate(t, [3.05, 4.7], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const s0 = 0.88, s1 = 4.2;
  const s = Math.exp(lerp(Math.log(s0), Math.log(s1), zoomT));
  const cx = lerp(mid[0], end[0], zoomT), cy = lerp(mid[1], end[1], zoomT) + (1 - zoomT) * 0;
  const camY = H * 0.43;                                  // фокус чуть выше центра: безопасная зона
  const toScreen = (p: number[]) => [W / 2 + (p[0] - cx) * s, camY + (p[1] - cy) * s];
  const l16 = interpolate(s, [2.0, 3.2], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const world = `translate(${W / 2}px, ${camY}px) scale(${s}) translate(${-cx}px, ${-cy}px)`;
  const mapFilter = "invert(1) hue-rotate(180deg) saturate(0.6) brightness(1.18) contrast(1.08)";

  const trail = route.slice(0, k).concat([car]);
  const poly = trail.map((p) => p.join(",")).join(" ");
  const fullPoly = route.map((p) => p.join(",")).join(" ");
  const pop = (t0: number) => interpolate(t, [t0, t0 + 0.25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.back(2)) });
  const sp = toScreen(start), ep = toScreen(end);
  const plate = (x: number, y: number, text: string, sc: number, side: "l" | "r") => (
    <div style={{ position: "absolute", left: x, top: y, transform: `translate(${side === "r" ? "28px" : "calc(-100% - 28px)"}, -50%) scale(${sc})`, transformOrigin: side === "r" ? "left center" : "right center",
      background: ORANGE, color: "#fff", fontFamily, fontWeight: 800, fontSize: 44, padding: "12px 26px", borderRadius: 18, letterSpacing: 1, whiteSpace: "nowrap", boxShadow: "0 6px 0 rgba(0,0,0,.35)" }}>{text}</div>
  );
  const pin = (x: number, y: number, sc: number, fill: string) => (
    <div style={{ position: "absolute", left: x, top: y, transform: `translate(-50%, -50%) scale(${sc})` }}>
      <div style={{ width: 40, height: 40, borderRadius: 40, background: fill, border: "8px solid #fff", boxSizing: "border-box", boxShadow: "0 4px 0 rgba(0,0,0,.4)" }} />
    </div>
  );

  return (
    <AbsoluteFill style={{ background: "#1b1b1b", overflow: "hidden" }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, transformOrigin: "0 0" }}>
        <div style={{ position: "absolute", left: 0, top: 0, transform: world, transformOrigin: "0 0", width: 0, height: 0 }}>
          <Img src={staticFile("map/map13.png")} style={{ position: "absolute", left: 0, top: 0, width: map13.w, height: map13.h, filter: mapFilter, imageRendering: "auto" }} />
          <Img src={staticFile("map/map16.png")} style={{ position: "absolute", left: map16.ox, top: map16.oy, width: map16.w / 8, height: map16.h / 8, filter: mapFilter, opacity: l16 }} />
          <svg width={map13.w} height={map13.h} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
            <polyline points={fullPoly} fill="none" stroke="#fff" strokeOpacity={0.18} strokeWidth={7 / s} strokeLinecap="round" strokeLinejoin="round" />
            <polyline points={poly} fill="none" stroke={ORANGE} strokeWidth={10 / s} strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
      </div>
      {pin(sp[0], sp[1], pop(0.15), "#fff")}
      {plate(sp[0], sp[1] - 4, from, pop(0.25), "r")}
      {/* машина: вид сверху, поворот по курсу, размер постоянный на экране */}
      {(() => { const c = toScreen(car); return (
        <div style={{ position: "absolute", left: c[0], top: c[1], transform: `translate(-50%, -50%) rotate(${heading}deg)` }}>
          <svg width="74" height="124" viewBox="0 0 74 124">
            <rect x="6" y="6" width="62" height="112" rx="22" fill="#fff" stroke={DARK} strokeWidth="6" />
            <rect x="16" y="26" width="42" height="26" rx="8" fill={DARK} />
            <rect x="16" y="78" width="42" height="22" rx="8" fill={DARK} />
            <rect x="14" y="10" width="14" height="8" rx="4" fill={ORANGE} /><rect x="46" y="10" width="14" height="8" rx="4" fill={ORANGE} />
          </svg>
        </div>); })()}
      {pin(ep[0], ep[1], pop(3.1), ORANGE)}
      {plate(ep[0], ep[1] - 4, to, pop(3.15), "l")}
      <div style={{ position: "absolute", left: 40, top: 1395, fontFamily: "Arial, sans-serif", fontSize: 20, color: "rgba(255,255,255,.7)" }}>© OpenStreetMap contributors</div>
    </AbsoluteFill>
  );
};
