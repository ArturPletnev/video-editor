import React from "react";
import { Composition } from "remotion";
import { Reel } from "./Reel";
import type { ReelProps } from "./types";
import preset from "../../presets/default.json";

const defaults: ReelProps = { video: "enhanced.mp4", durationSec: 30, words: [], annotations: [], segments: [], overlays: {}, preset: preset as any };

export const Root: React.FC = () => (
  <Composition
    id="Reel" component={Reel} width={1080} height={1920} fps={30} durationInFrames={900}
    defaultProps={defaults}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30), width: props.preset.format.width, height: props.preset.format.height, fps: props.preset.format.fps })}
  />
);
