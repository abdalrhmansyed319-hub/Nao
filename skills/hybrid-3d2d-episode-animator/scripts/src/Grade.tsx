/**
 * Grade.tsx — screen-space finishing: vignette, crimson wash (danger), film grain.
 * Stack ABOVE the 3D canvas and BELOW captions.
 */
import { PALETTE } from './tokens';

const GRAIN =
  "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0.9 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>\")";

export function Grade({ crisis, t, w, h }: { crisis: number; t: number; w: number; h: number }) {
  const shift = Math.floor(t * 12) % 7; // grain re-seeds at 12 fps ("on twos")
  return (
    <div style={{ position: 'absolute', inset: 0, width: w, height: h, pointerEvents: 'none' }}>
      {/* crimson wash: soft-light, opacity 0 → 0.45 */}
      <div style={{ position: 'absolute', inset: 0, background: PALETTE.crimsonWash, mixBlendMode: 'soft-light', opacity: crisis * 0.45 }} />
      <div style={{ position: 'absolute', inset: 0, background: PALETTE.crimsonDeep, mixBlendMode: 'multiply', opacity: crisis * 0.28 }} />
      {/* vignette: transparent to 55 %, 45 % black at corners */}
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 48%, rgba(0,0,0,0) 55%, rgba(18,6,2,0.45) 100%)' }} />
      {/* grain */}
      <div
        style={{
          position: 'absolute', inset: -20, backgroundImage: GRAIN, opacity: 0.07, mixBlendMode: 'overlay',
          transform: `translate(${shift * 5}px, ${(shift * 3) % 11}px)`,
        }}
      />
    </div>
  );
}
