/**
 * CrackOverlay.tsx — procedural "vein" cracks that draw outward from an impact point (template T13).
 * 8–14 branches, each a seeded jagged polyline, stroke #2B1B2B 2–4 px, dash-offset 1→0 over 0.9 s (outExpo).
 * Debris chips spawn 0.2 s after the impact and fall ballistically.
 */
import { PALETTE } from './tokens';
import { prog } from './easing';

function rng(seed: number) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

export interface CrackSpec { x: number; y: number; at: number; branches?: number; seed?: number }

export function CrackOverlay({ cracks, t, w, h }: { cracks: CrackSpec[]; t: number; w: number; h: number }) {
  return (
    <svg width={w} height={h} style={{ position: 'absolute', inset: 0 }}>
      {cracks.map((c, ci) => {
        if (t < c.at) return null;
        const r = rng(c.seed ?? 7 + ci * 13);
        const n = c.branches ?? 11;
        const grow = prog(t - c.at, 0, 0.9, 'outExpo');
        const ox = c.x * w, oy = c.y * h;
        const lines = Array.from({ length: n }).map((_, i) => {
          const ang = (i / n) * Math.PI * 2 + (r() - 0.5) * 0.5;
          const len = (0.18 + r() * 0.32) * Math.min(w, h) * 1.6;
          let x = ox, y = oy, a = ang;
          const pts = [`M ${x.toFixed(1)} ${y.toFixed(1)}`];
          const segs = 6 + Math.floor(r() * 4);
          for (let s = 0; s < segs; s++) {
            a += (r() - 0.5) * 0.9;
            x += Math.cos(a) * (len / segs);
            y += Math.sin(a) * (len / segs);
            pts.push(`L ${x.toFixed(1)} ${y.toFixed(1)}`);
          }
          return { d: pts.join(' '), sw: 2 + r() * 2.2 };
        });
        const chips = Array.from({ length: 16 }).map(() => ({ vx: (r() - 0.5) * 520, vy: -r() * 300, s: 8 + r() * 16, rot: r() * 360 }));
        const ct = Math.max(0, t - c.at - 0.2);
        return (
          <g key={ci}>
            {lines.map((l, i) => (
              <path key={i} d={l.d} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - grow} stroke={PALETTE.outline} strokeWidth={l.sw} fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={0.92} />
            ))}
            {t - c.at > 0.2 &&
              chips.map((p, i) => (
                <rect key={i} x={ox + p.vx * ct} y={oy + p.vy * ct + 900 * ct * ct} width={p.s} height={p.s * 0.7} fill={PALETTE.wallWarm} stroke={PALETTE.outline} strokeWidth={1.5}
                  transform={`rotate(${p.rot + ct * 200} ${ox + p.vx * ct} ${oy + p.vy * ct + 900 * ct * ct})`} opacity={Math.max(0, 1 - ct / 1.6)} />
              ))}
          </g>
        );
      })}
    </svg>
  );
}
