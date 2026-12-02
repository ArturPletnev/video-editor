import React from "react";
import { AbsoluteFill, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import { Captions } from "./Captions";
import { AnnotationLayer } from "./AnnotationLayer";
import type { ReelProps } from "./types";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export const Reel: React.FC<ReelProps> = ({ video, durationSec, words, annotations, segments, overlays, preset }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  const seg = segments.find((s) => t >= s.start && t < s.end) ?? segments[segments.length - 1];

  // зум-удар: на старте сегмента лёгкий «подпрыгивающий» наезд, дальше медленный push-in
  let zoom = 1;
  if (seg) {
    const sf = Math.round(seg.start * fps), len = Math.max(1, Math.round((seg.end - seg.start) * fps));
    const base = interpolate(frame - sf, [0, len], seg.zoom, clamp);
    const punch = seg.zoom[0] > 1.01 ? interpolate(spring({ frame: frame - sf, fps, config: { damping: 9, stiffness: 260 }, durationInFrames: 10 }), [0, 1], [0.05, 0]) : 0;
    zoom = base + punch;
  }
  // вспышка на склейке
  const flash = seg?.transition === "flash" ? interpolate(frame - Math.round(seg.start * fps), [0, 6], [0.6, 0], clamp) : 0;

  const intro = overlays.intro, plate = overlays.plate;
  const chip = (text: string, y: number, appear: number, disappear: number, bg: string, fg: string) => {
    const inn = spring({ frame: frame - Math.round(appear * fps), fps, config: { damping: 12, stiffness: 160 } });
    const out = interpolate(t, [disappear, disappear + 0.25], [1, 0], clamp);
    if (t < appear || t > disappear + 0.25) return null;
    return (
      <div style={{ position: "absolute", top: height * y, left: 0, right: 0, display: "flex", justifyContent: "center", opacity: out, transform: `translateY(${(1 - inn) * -60}px) scale(${0.7 + 0.3 * inn})` }}>
        <div style={{ background: bg, color: fg, fontFamily, fontWeight: 800, fontSize: 52, letterSpacing: 2, padding: "20px 44px", borderRadius: 60, boxShadow: "0 10px 30px rgba(0,0,0,.45)", whiteSpace: "nowrap" }}>{text}</div>
      </div>
    );
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <AbsoluteFill style={{ transform: `scale(${zoom})`, transformOrigin: "50% 42%" }}>
        <OffthreadVideo src={staticFile(video)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} />
        <AnnotationLayer items={annotations} style={preset.annotations} />
      </AbsoluteFill>
      {flash > 0 && <AbsoluteFill style={{ backgroundColor: "#fff", opacity: flash }} />}
      <Captions words={words} preset={preset.captions} />
      {intro && chip(intro.text, 0.095, intro.start, intro.end, "rgba(20,20,20,.82)", "#FFD400")}
      {plate && chip(plate.text, 0.095, plate.start, durationSec + 1, "#FFD400", "#111")}
      {/* полоска прогресса */}
      <div style={{ position: "absolute", top: 28, left: 40, right: 40, height: 8, borderRadius: 4, background: "rgba(255,255,255,.28)" }}>
        <div style={{ width: `${(t / durationSec) * 100}%`, height: "100%", borderRadius: 4, background: preset.captions.highlight }} />
      </div>
    </AbsoluteFill>
  );
};
