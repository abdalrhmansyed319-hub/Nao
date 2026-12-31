/**
 * timeline.ts — the contract between the "director" (the agent) and the renderer.
 * An episode = Timeline JSON. Everything the renderer draws is derived from it.
 * All times are SECONDS from the start of the episode.
 */
import type { EaseName } from './easing';
import type { Orientation } from './tokens';

export type Expression =
  | 'neutral' | 'smug' | 'sleepy' | 'shock' | 'worried' | 'angry' | 'happy' | 'talk';

export interface Vec3 extends Array<number> { 0: number; 1: number; 2: number }

export interface CamKey {
  pos: [number, number, number];
  look: [number, number, number];
  fov?: number; // degrees, default 38 (portrait 9:16 uses 46)
  roll?: number; // radians (Dutch angle). Crisis scenes use ±0.12–0.35
}

export interface CharacterState {
  id: string; // 'hero' | 'friend' …
  pos: [number, number, number];
  rotY?: number; // radians, 0 = facing +z (camera default)
  scale?: number;
  expression?: Expression;
  /** hand targets in character-local units (shoulder is at ±0.75, -1.1, 0.1) */
  handL?: [number, number, number];
  handR?: [number, number, number];
  look?: [number, number]; // [yaw, pitch] of head in radians
  speaking?: boolean; // mouth flap + subtle head bob
  pose?: 'stand' | 'sit'; // default 'stand'; 'sit' bends legs forward (+z local) for chair scenes
  style?: 'hero' | 'friend' | 'extra'; // palette set
}

export type UiElement =
  | { type: 'bubble'; text: string; side?: 'user' | 'ai'; at: number }
  | { type: 'thinking'; label: string; from: number; to: number; at: number }
  | { type: 'list'; items: { icon: 'board' | 'wire' | 'glass' | 'dot'; text: string }[]; at: number; stagger?: number }
  | { type: 'code'; lines: string[]; at: number; cps?: number }
  | { type: 'button'; text: string; at: number; pressAt?: number; tone?: 'coral' | 'ghost' }
  | { type: 'status'; text: string; error?: boolean; at: number }
  | { type: 'dial'; labelLeft: string; labelRight: string; center: string; from: number; to: number; at: number; dur?: number }
  | { type: 'checkbox'; text: string; at: number; checkAt?: number }
  | { type: 'picker'; items: { text: string; badge?: string; selected?: boolean }[]; at: number }
  | { type: 'cursor'; path: { t: number; x: number; y: number }[] }; // x,y in 0..1 of UI box

export type TransitionType = 'cut' | 'dissolve' | 'whip' | 'dive' | 'dip-black';

export interface Shot {
  id: string;
  start: number;
  end: number;
  kind: 'room' | 'screen' | 'title' | 'insert';
  template: string; // name from references/scene-templates.md
  cam?: { from: CamKey; to: CamKey; ease?: EaseName };
  characters?: CharacterState[];
  props?: { type: 'mug' | 'glass' | 'board'; pos: [number, number, number]; fall?: { from: number; to: number; dropY: number } }[];
  ui?: UiElement[];
  /** 0 = amber (normal), 1 = crimson (danger). Interpolated over the shot. */
  grade?: { from: number; to: number };
  transitionIn?: { type: TransitionType; dur: number };
  title?: { main: string; sub?: string };
  shake?: number; // handheld amplitude in world units (0 – 0.02)
  /** Crack-growth overlays (template T13). x,y = impact point in 0..1 of the frame, `at` = seconds from shot start. */
  cracks?: { x: number; y: number; at: number; branches?: number; seed?: number }[];
}

export interface Cue {
  start: number;
  end: number;
  text: string;
  speaker?: string; // shows a small coloured name tag in dialogue scenes
  words?: { w: string; s: number; e: number }[]; // optional word timings
}

export interface Timeline {
  meta: {
    title: string;
    episode?: number;
    lang: 'en' | 'ar';
    orientation: Orientation;
    fps: number;
    duration: number;
    captionMode: 'word' | 'phrase';
    speakerColors?: Record<string, string>;
  };
  shots: Shot[];
  cues: Cue[];
  audio?: {
    voice?: string;
    /** Final pre-mixed track produced by tools/mix_audio.sh — this is what the renderer plays. */
    mix?: string;
    music?: { file: string; gainDb: number };
    sfx?: { t: number; file: string; gainDb?: number }[];
    ambience?: { file: string; gainDb: number };
  };
}
