import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile } from "remotion";
import { Captions } from "./Captions";
import { AnnotationLayer } from "./AnnotationLayer";
import type { ReelProps } from "./types";

export const Reel: React.FC<ReelProps> = ({ video, words, annotations, preset }) => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    <OffthreadVideo src={staticFile(video)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
    <AnnotationLayer items={annotations} style={preset.annotations} />
    <Captions words={words} preset={preset.captions} />
  </AbsoluteFill>
);
