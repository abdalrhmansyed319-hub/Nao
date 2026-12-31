/**
 * tokens.ts — single source of truth for every numeric value of the style.
 * Values marked (OBS) were read from the reference video; (ADAPT) are the
 * 16:9 / episode adaptations requested by the user; (DEFAULT) are
 * recommended defaults where the reference could not be measured.
 */

export const PALETTE = {
  // --- 3D room, normal ("amber") grade (OBS, eyeballed from frames) ---
  wallWarm: '#C98B55',
  wallShadow: '#8E5530',
  ceiling: '#B8794A',
  woodDesk: '#8A4B24',
  woodFloor: '#7A4422',
  rugRed: '#B23A2A',
  rugCream: '#E8C9A0',
  // --- character ---
  head: '#F7EFE4',
  headCrisis: '#F0A59B', // head under the crimson grade (OBS)
  outline: '#2B1B2B', // aubergine-black ring around head/limbs (OBS)
  hair: '#4A2B1A',
  hairLight: '#6A4128',
  sweater: '#4F7A2E',
  sweaterDark: '#2F4A1C',
  collar: '#F2A06A',
  handBlack: '#0E0A0F',
  handGlint: '#FFB347',
  // --- props ---
  mugRed: '#B3171E',
  glass: '#DCEBF2',
  board: '#2F8F4E',
  // --- crisis grade ---
  crimsonWall: '#A63F22',
  crimsonDeep: '#7A2A18',
  crimsonWash: '#FF5A3A',
  // --- screen UI (original "AI chat" skin, cream + coral) (OBS) ---
  uiBg: '#FBF9F0',
  uiCard: '#FFFFFF',
  uiText: '#A89E94',
  uiTextStrong: '#6B625A',
  uiCoral: '#F0987A',
  uiCoralSoft: '#F8C9B8',
  uiError: '#E4684A',
  uiBezel: '#241E22',
  // --- captions (OBS) ---
  captionFill: '#FFFFFF',
  captionStroke: '#000000',
  // --- title card (OBS) ---
  titleBg: '#0B0508',
  titleGlow: '#5A0C12',
  titleText: '#F5EDE4',
  titleAccent: '#C0392B',
} as const;

export type Orientation = '16:9' | '9:16';

export const CANVAS = {
  '16:9': { w: 1920, h: 1080 }, // (ADAPT) requested
  '9:16': { w: 1080, h: 1920 }, // (OBS) reference orientation
} as const;

export const FPS = 30; // (OBS) reference is 30 fps CFR

export const FONTS = {
  latin: "'Montserrat', 'Poppins', 'Inter', system-ui, sans-serif",
  arabic: "'Cairo', 'Tajawal', 'Almarai', 'Noto Sans Arabic', system-ui, sans-serif",
  uiLatin: "'Nunito Sans', 'Inter', system-ui, sans-serif",
  uiArabic: "'Tajawal', 'Cairo', 'Noto Sans Arabic', system-ui, sans-serif",
  mono: "'JetBrains Mono', 'Fira Code', ui-monospace, monospace",
} as const;

/** Caption geometry. 9:16 values are OBS; 16:9 are ADAPT. */
export const CAPTION = {
  '9:16': {
    centerY: 0.7, // 70 % from top (OBS, constant across all 114 s)
    fontPct: 0.033, // font-size as fraction of frame height (OBS ≈3.3 %) → 64 px @1920
    maxWords: 3, // OBS: 1–3 words per chunk
    maxWidthPct: 0.86,
    strokeEm: 0.16, // stroke width as em fraction (≈ 5 px @576 w → 0.15 em)
  },
  '16:9': {
    centerY: 0.88, // lower third
    fontPct: 0.052, // 56 px @1080
    maxWords: 8, // sentence/phrase captions for slower dialogue pacing
    maxWidthPct: 0.78,
    strokeEm: 0.14,
  },
} as const;

/** Safe margins as fraction of the short side. */
export const SAFE = { '9:16': 0.06, '16:9': 0.05 } as const;

export const GRADE = {
  amber: 0, // normal time
  crimson: 1, // time dilation / danger
} as const;

/** Pacing presets. `short` = reference video, `episode` = requested slower style. */
export const PACING = {
  short: { avgShot: 2.0, minShot: 0.8, maxShot: 4.0, wordsPerSec: 2.8, captionMin: 0.35, gapBetweenLines: 0.1 },
  episode: { avgShot: 5.5, minShot: 2.0, maxShot: 12.0, wordsPerSec: 2.2, captionMin: 1.2, gapBetweenLines: 0.6 },
} as const;
