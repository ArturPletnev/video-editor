import React from "react";
import { Composition } from "remotion";
import { Reel } from "./Reel";
import { Promo, PromoProps } from "./Promo";
import type { ReelProps } from "./types";
import preset from "../../presets/default.json";

const defaults: ReelProps = { video: "enhanced.mp4", durationSec: 30, words: [], annotations: [], segments: [], overlays: {}, preset: preset as any };

const promoDefaults: PromoProps = { video: "cut.mp4", durationSec: 38.1, bpm: 126, segments: [{ start: 0, end: 38.1, zoom: [1, 1], solid: false }], logo: { start: 1.9, end: 5.7 }, end: { start: 34.3, end: 38.1, url: "", line: "" }, kinetic: [], tv: { start: 0, end: 0, text: "" } };

export const Root: React.FC = () => (
  <>
  <Composition id="Promo" component={Promo} width={1080} height={1920} fps={30} durationInFrames={1143} defaultProps={promoDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition
    id="Reel" component={Reel} width={1080} height={1920} fps={30} durationInFrames={900}
    defaultProps={defaults}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30), width: props.preset.format.width, height: props.preset.format.height, fps: props.preset.format.fps })}
  />
  </>
);
