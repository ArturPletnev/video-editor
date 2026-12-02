import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import type { Annotation, Keyframe, Preset } from "./types";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });

const at = (kf: Keyframe[], t: number) => {
  const ts = kf.map((k) => k.t);
  return {
    x: interpolate(t, ts, kf.map((k) => k.x), { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    y: interpolate(t, ts, kf.map((k) => k.y), { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
  };
};

const One: React.FC<{ a: Annotation; style: Preset["annotations"] }> = ({ a, style }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  if (t < a.start || t > a.end + 0.25) return null;

  const enter = spring({ frame: frame - Math.round(a.start * fps), fps, config: { damping: 11, stiffness: 190 } });
  const exit = interpolate(t, [a.end, a.end + 0.25], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const vis = enter * exit;
  const target = at(a.target, t);
  const off = a.offset ?? { dx: 0, dy: -0.1 };
  const tx = target.x * width, ty = target.y * height;
  // лёгкое «дыхание» плашки, чтобы выглядела живой
  const bob = Math.sin(t * 5) * 6;
  const half = (a.text.length * style.size * 0.7) / 2 + style.size * 0.5 + 24;
  const px = Math.min(Math.max(tx + off.dx * width, half), width - half);
  const py = ty + off.dy * height + bob;
  const rot = a.kind === "badge" ? -3 : (off.dx >= 0 ? 3 : -3);

  // стрелка: от низа плашки к цели с изгибом
  const sx = px, sy = py + style.size * 0.75;
  const ex = tx + (sx - tx) * 0.12, ey = ty + (sy - ty) * 0.12;       // остановиться чуть не доходя до объекта
  const cx = sx + (ex - sx) * 0.15 - Math.sign(off.dx || 1) * 60, cy = sy + (ey - sy) * 0.55;
  const ang = Math.atan2(ey - cy, ex - cx);
  const head = 34;
  const len = 1200;
  const draw = interpolate(enter, [0.3, 1], [len, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div style={{ position: "absolute", inset: 0, opacity: Math.min(1, vis * 1.4) }}>
      {a.kind === "arrow" && (
        <svg width={width} height={height} style={{ position: "absolute", inset: 0, overflow: "visible", filter: "drop-shadow(0 6px 10px rgba(0,0,0,.45))" }}>
          <path d={`M ${sx} ${sy} Q ${cx} ${cy} ${ex} ${ey}`} fill="none" stroke="#000" strokeWidth={20} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={draw} />
          <path d={`M ${sx} ${sy} Q ${cx} ${cy} ${ex} ${ey}`} fill="none" stroke={style.fill} strokeWidth={11} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={draw} />
          <g opacity={enter > 0.85 ? 1 : 0}>
            <path d={`M ${ex} ${ey} L ${ex - head * Math.cos(ang - 0.5)} ${ey - head * Math.sin(ang - 0.5)} M ${ex} ${ey} L ${ex - head * Math.cos(ang + 0.5)} ${ey - head * Math.sin(ang + 0.5)}`} stroke="#000" strokeWidth={20} strokeLinecap="round" fill="none" />
            <path d={`M ${ex} ${ey} L ${ex - head * Math.cos(ang - 0.5)} ${ey - head * Math.sin(ang - 0.5)} M ${ex} ${ey} L ${ex - head * Math.cos(ang + 0.5)} ${ey - head * Math.sin(ang + 0.5)}`} stroke={style.fill} strokeWidth={11} strokeLinecap="round" fill="none" />
          </g>
        </svg>
      )}
      <div style={{
        position: "absolute", left: px, top: py, transform: `translate(-50%, -50%) rotate(${rot}deg) scale(${0.4 + 0.6 * enter})`,
        background: style.fill, color: style.text, fontFamily, fontWeight: 800, fontSize: style.size,
        padding: `${style.size * 0.22}px ${style.size * 0.5}px`, borderRadius: style.size * 0.55, whiteSpace: "nowrap",
        boxShadow: "0 10px 28px rgba(0,0,0,.4), 0 0 0 5px rgba(0,0,0,.9)", letterSpacing: 1,
      }}>
        {a.text}
        {a.kind === "badge" && (
          <div style={{ position: "absolute", left: "50%", bottom: -22, width: 0, height: 0, transform: "translateX(-50%)", borderLeft: "20px solid transparent", borderRight: "20px solid transparent", borderTop: `26px solid ${style.fill}` }} />
        )}
      </div>
    </div>
  );
};

export const AnnotationLayer: React.FC<{ items: Annotation[]; style: Preset["annotations"] }> = ({ items, style }) => (
  <>{items.map((a, i) => <One key={i} a={a} style={style} />)}</>
);
