import React from "react";
import { AbsoluteFill } from "remotion";
import { LogoCard } from "./Promo";
import { Outro } from "./Ad";

// Заставка Show Bar: intro (логотип с искрами на белом) или outro (ЗВОНИТЕ • ПИШИТЕ, номер, соцсети)
export type BumperProps = { mode: "intro" | "outro"; durationSec: number; phone: string; bpm: number };
export const Bumper: React.FC<BumperProps> = (p) => (
  <AbsoluteFill style={{ background: "#fff" }}>
    {p.mode === "intro" ? <LogoCard iv={{ start: 0, end: p.durationSec - 0.2 }} bpm={p.bpm} lw={0.84} /> : <Outro start={0} phone={p.phone} />}
  </AbsoluteFill>
);
