import React from "react";
import { Composition } from "remotion";
import { Reel } from "./Reel";
import { Promo, PromoProps } from "./Promo";
import { Rent, RentProps } from "./Rent";
import { Ad, AdProps } from "./Ad";
import { Laptop, LaptopProps } from "./Laptop";
import { Trip, TripProps } from "./Trip";
import { Bumper, BumperProps } from "./Bumper";
import { RouteMap, RouteMapProps } from "./RouteMap";
import type { ReelProps } from "./types";
import preset from "../../presets/default.json";

const defaults: ReelProps = { video: "enhanced.mp4", durationSec: 30, words: [], annotations: [], segments: [], overlays: {}, preset: preset as any };

const promoDefaults: PromoProps = { video: "cut.mp4", durationSec: 38.1, bpm: 126, segments: [{ start: 0, end: 38.1, zoom: [1, 1], solid: false }], logo: { start: 1.9, end: 5.7 }, end: { start: 34.3, end: 38.1, url: "", line: "" }, kinetic: [], tv: { start: 0, end: 0, text: "" } };

const rentDefaults: RentProps = { video: "cut.mp4", durationSec: 37, bpm: 120, segments: [{ start: 0, end: 37, zoom: [1, 1] }], time: { start: 1.3, end: 3.9, text: "07:00" }, place: { start: 4, end: 7.2, text: "MTS Live Hall" }, rent: { start: 8.5, end: 11.9, text: "АРЕНДА" } };

const adDefaults: AdProps = { video: "ad_base.mp4", durationSec: 48, intro: 2.4, outro: 2.6, words: [], cards: [], phone: { start: 0, end: 0, text: "", shrinkAt: 0 }, social: { start: 0, end: 0 }, preset: preset.captions as any };

const tripDefaults: TripProps = { durationSec: 36, bpm: 110, phone: "+7 909 592-13-16", logo: { start: 0, end: 2.18 }, end: { start: 31.6, end: 36 }, shots: [], words: [] };

const bumperDefaults: BumperProps = { mode: "intro", durationSec: 2.4, phone: "+7 909 592-13-16", bpm: 104 };

const routeDefaults: RouteMapProps = { durationSec: 5, route: [[0, 0], [10, 10]], map13: { w: 1280, h: 2560 }, map16: { ox: 0, oy: 0, w: 2304, h: 2048 }, from: "СКЛАД", to: "ФЕРМА БЕНУА" };

const laptopDefaults: LaptopProps = { durationSec: 16, phone: "+7 909 592-13-16" };

export const Root: React.FC = () => (
  <>
  <Composition id="Bumper" component={Bumper} width={1080} height={1920} fps={30} durationInFrames={72} defaultProps={bumperDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition id="RouteMap" component={RouteMap} width={1080} height={1920} fps={30} durationInFrames={150} defaultProps={routeDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition id="Trip" component={Trip} width={1080} height={1920} fps={30} durationInFrames={1080} defaultProps={tripDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition id="Laptop" component={Laptop} width={1080} height={1920} fps={30} durationInFrames={480} defaultProps={laptopDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition id="Ad" component={Ad} width={1080} height={1920} fps={30} durationInFrames={1500} defaultProps={adDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round((props.intro + props.durationSec + props.outro) * 30) })} />
  <Composition id="Rent" component={Rent} width={1080} height={1920} fps={30} durationInFrames={1110} defaultProps={rentDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition id="Promo" component={Promo} width={1080} height={1920} fps={30} durationInFrames={1143} defaultProps={promoDefaults} calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30) })} />
  <Composition
    id="Reel" component={Reel} width={1080} height={1920} fps={30} durationInFrames={900}
    defaultProps={defaults}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.durationSec * 30), width: props.preset.format.width, height: props.preset.format.height, fps: props.preset.format.fps })}
  />
  </>
);
