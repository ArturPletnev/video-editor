export type Word = { text: string; start: number; end: number };
export type Keyframe = { t: number; x: number; y: number }; // x,y — доли кадра 0..1
export type Annotation = {
  kind: "badge" | "arrow";       // badge — плашка над объектом, arrow — плашка со стрелкой на объект
  text: string;
  start: number; end: number;    // секунды
  target: Keyframe[];            // где объект в кадре (интерполируется)
  offset?: { dx: number; dy: number }; // где плашка относительно объекта (доли кадра)
};
export type Preset = {
  format: { width: number; height: number; fps: number };
  captions: { font: string; size: number; color: string; highlight: string; stroke: string; uppercase: boolean; y: number; maxWords: number };
  annotations: { fill: string; text: string; size: number };
};
export type Seg = { start: number; end: number; zoom: [number, number]; transition?: string | null; sfx?: string | null };
export type Overlays = { intro?: { text: string; start: number; end: number }; plate?: { text: string; start: number; dur: number } };
export type ReelProps = { video: string; durationSec: number; words: Word[]; annotations: Annotation[]; segments: Seg[]; overlays: Overlays; preset: Preset };
