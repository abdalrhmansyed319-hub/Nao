/**
 * Captions.tsx — heavy white caption with thick black outline.
 *  - 9:16 reference : 1–3 words per chunk, centred at 70 % height, pop-in per chunk.
 *  - 16:9 episodes  : phrase captions (≤ 8 words, ≤ 2 lines) at 88 % height, optional speaker tag.
 *
 * ARABIC SAFETY: never letter-space, never split a word into per-letter spans,
 * never use text-transform. The outline is built from text-shadows (round joins,
 * no inner overlap artefacts on connected letters), NOT -webkit-text-stroke.
 */
import { CAPTION, FONTS, PALETTE, type Orientation } from './tokens';
import { EASE, prog } from './easing';
import type { Cue, Timeline } from './timeline';

export function outline(px: number, color = PALETTE.captionStroke): string {
  const parts: string[] = [];
  const steps = 20;
  for (const r of [px, px * 0.6]) {
    for (let i = 0; i < steps; i++) {
      const a = (i / steps) * Math.PI * 2;
      parts.push(`${(Math.cos(a) * r).toFixed(2)}px ${(Math.sin(a) * r).toFixed(2)}px 0 ${color}`);
    }
  }
  parts.push(`0 ${px * 0.5}px ${px * 1.2}px rgba(0,0,0,0.45)`); // soft drop for legibility on bright UI
  return parts.join(',');
}

interface Chunk { text: string; start: number; end: number; speaker?: string }

const BREAK = /[.,!?;:،؛؟…]$/;

/** Split a cue into display chunks (uses word timings if present, else even split). */
export function chunkCue(cue: Cue, maxWords: number): Chunk[] {
  const words = cue.words ?? (() => {
    const ws = cue.text.trim().split(/\s+/);
    const d = (cue.end - cue.start) / ws.length;
    return ws.map((w, i) => ({ w, s: cue.start + i * d, e: cue.start + (i + 1) * d }));
  })();
  const out: Chunk[] = [];
  let cur: typeof words = [];
  const flush = () => {
    if (!cur.length) return;
    out.push({ text: cur.map((x) => x.w).join(' '), start: cur[0].s, end: cur[cur.length - 1].e, speaker: cue.speaker });
    cur = [];
  };
  for (const w of words) {
    cur.push(w);
    if (cur.length >= maxWords || BREAK.test(w.w)) flush();
  }
  flush();
  // let each chunk hold until the next one starts (no flicker gaps)
  for (let i = 0; i < out.length - 1; i++) out[i].end = Math.max(out[i].end, Math.min(out[i + 1].start, out[i].end + 0.25));
  return out;
}

export function Captions({ tl, t, w, h }: { tl: Timeline; t: number; w: number; h: number }) {
  const o: Orientation = tl.meta.orientation;
  const spec = CAPTION[o];
  const ar = tl.meta.lang === 'ar';
  const maxWords = tl.meta.captionMode === 'word' ? Math.min(spec.maxWords, 3) : spec.maxWords;

  let active: Chunk | undefined;
  for (const cue of tl.cues) {
    if (t < cue.start - 0.05 || t > cue.end + 0.3) continue;
    active = chunkCue(cue, maxWords).find((c) => t >= c.start && t < c.end);
    if (active) break;
  }
  if (!active) return null;

  const fontPx = spec.fontPct * h * (o === '16:9' ? 1.0 : 1.0);
  const age = t - active.start;
  const pop = prog(age, 0, 0.14, EASE.outBack); // 0.14 s, 12 % overshoot
  const scale = 0.82 + 0.18 * pop;
  const opacity = Math.min(1, age / 0.06);
  const color = active.speaker ? tl.meta.speakerColors?.[active.speaker] : undefined;

  return (
    <div
      style={{
        position: 'absolute', left: 0, width: w, top: spec.centerY * h, transform: 'translateY(-50%)',
        display: 'flex', flexDirection: 'column', alignItems: 'center', pointerEvents: 'none',
      }}
    >
      {active.speaker && o === '16:9' && (
        <div
          style={{
            fontFamily: ar ? FONTS.arabic : FONTS.latin, fontWeight: 800, fontSize: fontPx * 0.55,
            color: color ?? '#FFD84D', marginBottom: fontPx * 0.15, textShadow: outline(fontPx * 0.06),
            opacity, direction: ar ? 'rtl' : 'ltr',
          }}
        >
          {active.speaker}
        </div>
      )}
      <div
        dir={ar ? 'rtl' : 'ltr'}
        lang={ar ? 'ar' : 'en'}
        style={{
          maxWidth: spec.maxWidthPct * w, textAlign: 'center',
          fontFamily: ar ? FONTS.arabic : FONTS.latin,
          fontWeight: ar ? 900 : 800,
          fontSize: fontPx,
          lineHeight: ar ? 1.45 : 1.18, // Arabic needs more leading for dots/marks
          letterSpacing: ar ? 0 : '0.005em', // MUST stay 0 for Arabic (breaks joining)
          color: PALETTE.captionFill,
          textShadow: outline(fontPx * 0.095),
          transform: `scale(${scale})`, opacity, whiteSpace: 'pre-wrap', textWrap: 'balance' as never,
        }}
      >
        {active.text}
      </div>
    </div>
  );
}
