import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/google-fonts/Montserrat";
import type { Preset, Word } from "./types";

const { fontFamily } = loadFont("normal", { weights: ["800"], subsets: ["cyrillic", "latin"] });

type Chunk = { words: Word[]; start: number; end: number };

const clean = (s: string, up: boolean) => {
  const t = s.replace(/[.,;:…«»"]/g, "").trim();
  return up ? t.toUpperCase() : t;
};

export const makeChunks = (words: Word[], max: number): Chunk[] => {
  const chunks: Chunk[] = [];
  let cur: Word[] = [];
  const flush = () => { if (cur.length) { chunks.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end }); cur = []; } };
  words.forEach((w, i) => {
    const prev = cur[cur.length - 1];
    if (prev && (w.start - prev.end > 0.45 || /[.!?…]$/.test(prev.text))) flush();
    cur.push(w);
    if (cur.length >= max) flush();
    void i;
  });
  flush();
  // удерживаем чанк до начала следующего (но не дольше 0.35 с), чтобы субтитры не мигали
  return chunks.map((c, i) => ({ ...c, end: Math.min(c.end + 0.35, chunks[i + 1]?.start ?? c.end + 0.35) }));
};

export const Captions: React.FC<{ words: Word[]; preset: Preset["captions"] }> = ({ words, preset }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const t = frame / fps;
  const chunks = React.useMemo(() => makeChunks(words, preset.maxWords), [words, preset.maxWords]);
  const chunk = chunks.find((c) => t >= c.start - 0.02 && t < c.end);
  if (!chunk) return null;

  const pop = spring({ frame: frame - Math.round(chunk.start * fps), fps, config: { damping: 14, stiffness: 220 }, durationInFrames: 12 });
  const scaleIn = interpolate(pop, [0, 1], [0.86, 1]);
  const stroke = Math.round(preset.size * 0.12);

  return (
    <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "center" }}>
      <div style={{
        position: "absolute", top: height * preset.y, left: 40, right: 40, transform: `translateY(-50%) scale(${scaleIn})`,
        display: "flex", flexWrap: "wrap", justifyContent: "center", gap: `0 ${preset.size * 0.4}px`,
        fontFamily, fontWeight: 800, fontSize: preset.size, lineHeight: 1.12, textAlign: "center",
      }}>
        {chunk.words.map((w, i) => {
          const active = t >= w.start && t < (chunk.words[i + 1]?.start ?? chunk.end);
          return (
            <span key={i} style={{
              color: active ? preset.highlight : preset.color,
              WebkitTextStroke: `${stroke}px ${preset.stroke}`, paintOrder: "stroke fill",
              textShadow: `0 ${preset.size * 0.07}px ${preset.size * 0.18}px rgba(0,0,0,.55)`,
              display: "inline-block", transform: active ? "scale(1.06)" : "scale(1)",
            }}>{clean(w.text, preset.uppercase)}</span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
