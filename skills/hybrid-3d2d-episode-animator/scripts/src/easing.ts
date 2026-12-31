/** Deterministic, frame-based easing helpers (no wall-clock time anywhere). */

export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export type EaseFn = (t: number) => number;

/** CSS-compatible cubic-bezier(x1,y1,x2,y2) solved with Newton + bisection fallback. */
export function cubicBezier(x1: number, y1: number, x2: number, y2: number): EaseFn {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
  const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const sx = (t: number) => ((ax * t + bx) * t + cx) * t;
  const sy = (t: number) => ((ay * t + by) * t + cy) * t;
  const dx = (t: number) => (3 * ax * t + 2 * bx) * t + cx;
  return (x: number) => {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 8; i++) {
      const err = sx(t) - x;
      if (Math.abs(err) < 1e-6) return sy(t);
      const d = dx(t);
      if (Math.abs(d) < 1e-6) break;
      t -= err / d;
    }
    let lo = 0, hi = 1;
    t = x;
    while (lo < hi) {
      const v = sx(t);
      if (Math.abs(v - x) < 1e-6) break;
      if (x > v) lo = t; else hi = t;
      t = (hi - lo) / 2 + lo;
      if (hi - lo < 1e-7) break;
    }
    return sy(t);
  };
}

/** Named curves used by the style. See references/motion-spec.md for where each is used. */
export const EASE = {
  linear: (t: number) => t,
  outBack: cubicBezier(0.34, 1.56, 0.64, 1), // pop-in, ~12 % overshoot
  outBackSoft: cubicBezier(0.3, 1.25, 0.5, 1), // ~5 % overshoot, UI cards
  inOut: cubicBezier(0.45, 0, 0.55, 1), // camera moves (slow, cinematic)
  inOutStrong: cubicBezier(0.65, 0, 0.35, 1), // monitor dive
  outCubic: cubicBezier(0.33, 1, 0.68, 1), // slides / settles
  outExpo: cubicBezier(0.16, 1, 0.3, 1), // whip settle
  inCubic: cubicBezier(0.32, 0, 0.67, 0), // exits
} as const;

export type EaseName = keyof typeof EASE;

/** Normalised progress of `t` inside [start, start+dur], eased. */
export function prog(t: number, start: number, dur: number, ease: EaseFn | EaseName = 'linear'): number {
  const f = typeof ease === 'string' ? EASE[ease] : ease;
  if (dur <= 0) return t >= start ? 1 : 0;
  return f(clamp01((t - start) / dur));
}

/**
 * Analytic damped spring, 0 → 1. Same maths as Remotion's spring().
 * Defaults ≈ 12 % overshoot, settles in ~0.6 s.
 */
export function spring(t: number, o: { stiffness?: number; damping?: number; mass?: number } = {}): number {
  const k = o.stiffness ?? 170, c = o.damping ?? 15, m = o.mass ?? 1;
  if (t <= 0) return 0;
  const w0 = Math.sqrt(k / m);
  const zeta = c / (2 * Math.sqrt(k * m));
  if (zeta < 1) {
    const wd = w0 * Math.sqrt(1 - zeta * zeta);
    return 1 - Math.exp(-zeta * w0 * t) * (Math.cos(wd * t) + ((zeta * w0) / wd) * Math.sin(wd * t));
  }
  return 1 - Math.exp(-w0 * t) * (1 + w0 * t);
}

export interface Key<T = number> { t: number; v: T; ease?: EaseFn | EaseName }

/** Piece-wise keyframed scalar. */
export function keyframes(t: number, keys: Key[]): number {
  if (!keys.length) return 0;
  if (t <= keys[0].t) return keys[0].v;
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i].t) {
      const a = keys[i - 1], b = keys[i];
      return lerp(a.v, b.v, prog(t, a.t, b.t - a.t, b.ease ?? 'inOut'));
    }
  }
  return keys[keys.length - 1].v;
}

/** Cheap smooth 1-D noise for handheld / float (deterministic). */
export function noise1(x: number, seed = 0): number {
  const s = (n: number) => Math.sin(n * 12.9898 + seed * 78.233) * 43758.5453 % 1;
  const i = Math.floor(x), f = x - i;
  const u = f * f * (3 - 2 * f);
  return lerp(s(i), s(i + 1), u) * 2 - 1;
}
