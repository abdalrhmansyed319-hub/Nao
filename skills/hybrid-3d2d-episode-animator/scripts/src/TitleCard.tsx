/**
 * TitleCard.tsx — series title card (reference: "FABLE 9 / EPISODE 1").
 * near-black bg, dark-red radial glow, jagged vertical crack that draws on,
 * heavy title, short red rule, small tracked sub-label.
 */
import { FONTS, PALETTE } from './tokens';
import { EASE, prog } from './easing';

export function TitleCard({ main, sub, t, w, h, ar }: { main: string; sub?: string; t: number; w: number; h: number; ar?: boolean }) {
  const fade = prog(t, 0, 0.45, 'outCubic');
  const crack = prog(t, 0.15, 0.9, 'outExpo');
  const rule = prog(t, 0.45, 0.4, EASE.outCubic);
  const size = Math.min(w, h) * (w > h ? 0.14 : 0.1);
  const path = `M ${w * 0.52} 0 L ${w * 0.49} ${h * 0.12} L ${w * 0.53} ${h * 0.25} L ${w * 0.48} ${h * 0.4} L ${w * 0.51} ${h * 0.55} L ${w * 0.47} ${h * 0.72} L ${w * 0.5} ${h * 0.86} L ${w * 0.48} ${h}`;
  return (
    <div
      style={{
        position: 'absolute', inset: 0, width: w, height: h, opacity: fade,
        background: `radial-gradient(circle at 50% 46%, ${PALETTE.titleGlow} 0%, rgba(40,6,10,0.7) 28%, ${PALETTE.titleBg} 70%)`,
      }}
    >
      <svg width={w} height={h} style={{ position: 'absolute', inset: 0 }}>
        <path d={path} stroke="#000" strokeWidth={3} fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - crack} opacity={0.9} />
      </svg>
      <div style={{ position: 'absolute', left: 0, width: w, top: h * 0.44, textAlign: 'center', transform: 'translateY(-50%)' }}>
        <div
          dir={ar ? 'rtl' : 'ltr'}
          style={{
            fontFamily: ar ? FONTS.arabic : FONTS.latin, fontWeight: 900, fontSize: size, color: PALETTE.titleText,
            letterSpacing: ar ? 0 : '0.02em', textTransform: ar ? 'none' : 'uppercase',
          }}
        >
          {main}
        </div>
        <div style={{ margin: `${size * 0.22}px auto`, height: Math.max(2, size * 0.025), width: size * 1.1 * rule, background: PALETTE.titleAccent }} />
        {sub && (
          <div
            dir={ar ? 'rtl' : 'ltr'}
            style={{
              fontFamily: ar ? FONTS.arabic : FONTS.latin, fontWeight: 700, fontSize: size * 0.2, color: '#C9B8AE',
              letterSpacing: ar ? 0 : '0.3em', textTransform: ar ? 'none' : 'uppercase', opacity: prog(t, 0.7, 0.4, 'outCubic'),
            }}
          >
            {sub}
          </div>
        )}
      </div>
    </div>
  );
}
