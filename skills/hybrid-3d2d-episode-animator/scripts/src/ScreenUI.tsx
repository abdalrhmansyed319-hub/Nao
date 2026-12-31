/**
 * ScreenUI.tsx — the "monitor dive" screen: a cream, soft-card, coral-accent AI-chat mock-up
 * that takes over the whole frame. (Original equivalent; NOT a copy of any real product UI/logo.)
 *
 * Elements are declared in the timeline (`shot.ui`) and appear in document order with a
 * 0.35 s slide-up + fade (outBackSoft). RTL is automatic: `dir="rtl"` + logical CSS props.
 * Code blocks are always LTR. Digits stay Western (0-9) unless the project asks otherwise.
 */
import { FONTS, PALETTE } from './tokens';
import { EASE, lerp, prog } from './easing';
import type { Shot, UiElement } from './timeline';

const mmss = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

function Appear({ at, t, children, style }: { at: number; t: number; children: React.ReactNode; style?: React.CSSProperties }) {
  if (t < at) return null;
  const p = prog(t, at, 0.35, EASE.outBackSoft);
  const o = prog(t, at, 0.2, 'outCubic');
  return <div style={{ transform: `translateY(${(1 - p) * 26}px) scale(${0.96 + 0.04 * p})`, opacity: o, ...style }}>{children}</div>;
}

const Burst = ({ size, spin = 0 }: { size: number; spin?: number }) => (
  <svg width={size} height={size} viewBox="-50 -50 100 100" style={{ transform: `rotate(${spin}deg)` }}>
    {Array.from({ length: 8 }).map((_, i) => (
      <rect key={i} x={-3.5} y={-46} width={7} height={30} rx={3.5} fill={PALETTE.uiCoral} transform={`rotate(${i * 45})`} />
    ))}
  </svg>
);

function Icon({ kind, s }: { kind: 'board' | 'wire' | 'glass' | 'dot'; s: number }) {
  if (kind === 'board')
    return <div style={{ width: s * 1.5, height: s, borderRadius: s * 0.1, background: PALETTE.board, boxShadow: 'inset 0 0 0 2px rgba(0,0,0,.25)' }} />;
  if (kind === 'wire')
    return (
      <svg width={s * 1.5} height={s} viewBox="0 0 60 40">
        <path d="M2 12 C 18 0, 30 24, 58 8" stroke="#E4684A" strokeWidth={4} fill="none" strokeLinecap="round" />
        <path d="M2 26 C 18 14, 30 38, 58 22" stroke="#E4684A" strokeWidth={4} fill="none" strokeLinecap="round" opacity={0.7} />
      </svg>
    );
  if (kind === 'glass')
    return <div style={{ width: s, height: s, borderRadius: `${s * 0.08}px ${s * 0.08}px ${s * 0.3}px ${s * 0.3}px`, background: 'linear-gradient(#EAF3F8,#BFD9E6)', border: '2px solid #9DBBCB' }} />;
  return <div style={{ width: s * 0.4, height: s * 0.4, borderRadius: '50%', background: PALETTE.uiCoral }} />;
}

function Dial({ el, t, u }: { el: Extract<UiElement, { type: 'dial' }>; t: number; u: number }) {
  const v = lerp(el.from, el.to, prog(t, el.at, el.dur ?? 2, 'inOut'));
  const R = 40, a0 = 135, sweep = 270;
  const pt = (deg: number, r: number) => [50 + r * Math.cos((deg * Math.PI) / 180), 50 + r * Math.sin((deg * Math.PI) / 180)];
  const arc = (from: number, to: number) => {
    const [x1, y1] = pt(from, R), [x2, y2] = pt(to, R);
    return `M ${x1} ${y1} A ${R} ${R} 0 ${to - from > 180 ? 1 : 0} 1 ${x2} ${y2}`;
  };
  const end = a0 + sweep * v;
  const [kx1, ky1] = pt(end, R - 7), [kx2, ky2] = pt(end, R + 7);
  return (
    <div style={{ width: u * 34, margin: '0 auto', position: 'relative' }}>
      <svg viewBox="0 0 100 100" width="100%">
        <path d={arc(a0, a0 + sweep)} stroke={PALETTE.uiCoralSoft} strokeOpacity={0.45} strokeWidth={9} fill="none" strokeLinecap="round" />
        {v > 0.01 && <path d={arc(a0, end)} stroke={PALETTE.uiCoral} strokeWidth={9} fill="none" strokeLinecap="round" />}
        <line x1={kx1} y1={ky1} x2={kx2} y2={ky2} stroke="#5A4F48" strokeWidth={3} strokeLinecap="round" />
        <circle cx={50} cy={50} r={25} fill="#FFFDF8" stroke="#EFE6D8" strokeWidth={1.5} />
        <text x={50} y={53} textAnchor="middle" fontSize={8} fontWeight={800} letterSpacing={2} fill="#8C8279" fontFamily={FONTS.uiLatin}>{el.center}</text>
      </svg>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: -u * 2.4, fontSize: u * 2.6, color: PALETTE.uiText }}>
        <span>{el.labelLeft}</span><span>{el.labelRight}</span>
      </div>
    </div>
  );
}

export function ScreenUI({ shot, t, w, h, ar }: { shot: Shot; t: number; w: number; h: number; ar: boolean }) {
  const u = Math.min(w, h) / 100; // 1 "UI unit" = 1 % of the short side
  const els = shot.ui ?? [];
  const cursor = els.find((e): e is Extract<UiElement, { type: 'cursor' }> => e.type === 'cursor');
  const flow = els.filter((e) => e.type !== 'cursor');
  const colW = w > h ? w * 0.52 : w * 0.88;

  // slow push-in on the whole screen (1.00 → 1.06 over the shot) = the camera "keeps diving"
  const dur = shot.end - shot.start;
  const zoom = 1 + 0.06 * prog(t, 0, dur, 'inOut');

  return (
    <div style={{ position: 'absolute', inset: 0, width: w, height: h, overflow: 'hidden', background: PALETTE.uiBg }}>
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 20%, #FFFFFF 0%, rgba(251,249,240,0) 70%)' }} />
      <div
        dir={ar ? 'rtl' : 'ltr'}
        lang={ar ? 'ar' : 'en'}
        style={{
          position: 'absolute', left: (w - colW) / 2, width: colW, top: h * 0.1, display: 'flex', flexDirection: 'column',
          gap: u * 2.6, fontFamily: ar ? FONTS.uiArabic : FONTS.uiLatin, fontSize: u * 3.4, color: PALETTE.uiText,
          transform: `scale(${zoom})`, transformOrigin: '50% 30%',
        }}
      >
        <Burst size={u * 6} spin={t * 20} />
        {flow.map((e, i) => {
          switch (e.type) {
            case 'picker':
              return (
                <Appear key={i} at={e.at} t={t} style={{ background: '#fff', borderRadius: u * 2, padding: u * 1.2, boxShadow: '0 8px 30px rgba(120,90,60,.12)', width: '70%' }}>
                  {e.items.map((it, k) => (
                    <div key={k} style={{ display: 'flex', alignItems: 'center', gap: u * 1.4, padding: `${u * 1.2}px ${u * 1.6}px`, borderRadius: u * 1.2, background: it.selected ? '#FBF0D9' : 'transparent', color: PALETTE.uiTextStrong }}>
                      <span style={{ fontSize: u * 4 }}>{it.text}</span>
                      {it.badge && <span style={{ background: PALETTE.uiCoralSoft, color: PALETTE.uiCoral, fontSize: u * 2.2, padding: `${u * 0.3}px ${u * 1.2}px`, borderRadius: u * 2, fontWeight: 700 }}>{it.badge}</span>}
                      {it.selected && <span style={{ marginInlineStart: 'auto' }}>✓</span>}
                    </div>
                  ))}
                </Appear>
              );
            case 'bubble':
              return (
                <Appear key={i} at={e.at} t={t} style={{ alignSelf: e.side === 'ai' ? 'flex-start' : 'flex-end', background: e.side === 'ai' ? 'transparent' : '#F6ECDD', color: PALETTE.uiTextStrong, padding: `${u * 1.4}px ${u * 2.4}px`, borderRadius: u * 2.4, fontSize: u * 3.6 }}>
                  {e.text}
                </Appear>
              );
            case 'thinking': {
              const secs = lerp(e.from, e.to, prog(t, e.at, 8, 'linear'));
              return (
                <Appear key={i} at={e.at} t={t} style={{ display: 'flex', alignItems: 'center', gap: u * 1.6, fontSize: u * 4.2 }}>
                  <Burst size={u * 4.4} spin={t * 120} />
                  <span>{e.label}</span>
                  <span dir="ltr" style={{ fontVariantNumeric: 'tabular-nums' }}>{mmss(secs)}</span>
                </Appear>
              );
            }
            case 'list':
              return (
                <div key={i} style={{ display: 'flex', flexDirection: 'column', gap: u * 1.6 }}>
                  <Appear at={e.at} t={t} style={{ fontSize: u * 4.4, color: PALETTE.uiTextStrong }}>{ar ? 'ستحتاج إلى:' : 'You will need:'}</Appear>
                  {e.items.map((it, k) => (
                    <Appear key={k} at={e.at + 0.2 + k * (e.stagger ?? 0.18)} t={t} style={{ display: 'flex', alignItems: 'center', gap: u * 2.4, background: '#fff', borderRadius: u * 1.8, padding: `${u * 1.6}px ${u * 2.4}px`, boxShadow: '0 6px 22px rgba(120,90,60,.10)', fontSize: u * 3.6 }}>
                      <Icon kind={it.icon} s={u * 4.2} /><span>{it.text}</span>
                    </Appear>
                  ))}
                </div>
              );
            case 'code':
              return (
                <Appear key={i} at={e.at} t={t} style={{ direction: 'ltr', textAlign: 'left', fontFamily: FONTS.mono, fontSize: u * 2.6, lineHeight: 1.55, color: '#8A8076', background: '#fff', borderRadius: u * 1.6, padding: u * 2, whiteSpace: 'pre' }}>
                  {(() => {
                    const full = e.lines.join('\n');
                    const n = Math.floor(Math.max(0, t - e.at) * (e.cps ?? 70));
                    return full.slice(0, n);
                  })()}
                </Appear>
              );
            case 'button': {
              const pressed = e.pressAt !== undefined && t >= e.pressAt;
              const press = e.pressAt !== undefined ? prog(t, e.pressAt, 0.18, 'outCubic') : 0;
              return (
                <Appear key={i} at={e.at} t={t} style={{ alignSelf: 'flex-start' }}>
                  <div style={{ background: e.tone === 'ghost' ? PALETTE.uiCoralSoft : PALETTE.uiCoral, color: '#fff', fontWeight: 800, fontSize: u * 4, padding: `${u * 1.4}px ${u * 4.4}px`, borderRadius: u * 5, boxShadow: '0 8px 20px rgba(240,152,122,.35)', transform: `scale(${pressed ? 1 - 0.06 * Math.sin(press * Math.PI) : 1})`, opacity: pressed ? 0.55 + 0.45 * (1 - press) : 1 }}>
                    {e.text}
                  </div>
                </Appear>
              );
            }
            case 'status':
              return (
                <Appear key={i} at={e.at} t={t} style={{ background: '#fff', borderRadius: u * 1.8, padding: `${u * 1.6}px ${u * 2.4}px`, fontSize: u * 4, color: e.error ? PALETTE.uiError : PALETTE.uiTextStrong }}>
                  {e.text}
                </Appear>
              );
            case 'dial':
              return <Appear key={i} at={e.at} t={t}><Dial el={e} t={t} u={u} /></Appear>;
            case 'checkbox': {
              const on = e.checkAt !== undefined && t >= e.checkAt;
              const pop = e.checkAt !== undefined ? prog(t, e.checkAt, 0.25, EASE.outBack) : 0;
              return (
                <Appear key={i} at={e.at} t={t} style={{ display: 'flex', alignItems: 'center', gap: u * 2, fontSize: u * 4, color: PALETTE.uiTextStrong }}>
                  <div style={{ width: u * 4.6, height: u * 4.6, borderRadius: u, border: on ? 'none' : `3px solid #D9CFC2`, background: on ? PALETTE.uiCoral : '#fff', color: '#fff', display: 'grid', placeItems: 'center', transform: `scale(${on ? 0.8 + 0.2 * pop : 1})` }}>{on ? '✓' : ''}</div>
                  <span>{e.text}</span>
                </Appear>
              );
            }
            default:
              return null;
          }
        })}
      </div>

      {/* composer bar + monitor bezel */}
      <div dir={ar ? 'rtl' : 'ltr'} style={{ position: 'absolute', left: (w - colW) / 2, width: colW, bottom: h * 0.18, background: '#fff', borderRadius: u * 2.4, padding: `${u * 1.8}px ${u * 2.6}px`, fontSize: u * 3.6, color: '#C9BFB4', fontFamily: ar ? FONTS.uiArabic : FONTS.uiLatin, boxShadow: '0 4px 20px rgba(120,90,60,.10)' }}>
        + &nbsp; {ar ? 'اكتب رداً…' : 'Reply…'}
      </div>
      <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: h * 0.14, background: `linear-gradient(${PALETTE.uiBezel}, #120E12)`, boxShadow: '0 -18px 40px rgba(0,0,0,.35)' }}>
        <div style={{ display: 'flex', gap: u * 1.4, padding: u * 3 }}>
          {[0, 1, 2].map((k) => <div key={k} style={{ width: u * 4, height: u * 2.2, borderRadius: u * 0.6, background: '#4A4348' }} />)}
        </div>
      </div>

      {cursor && <Cursor el={cursor} t={t} w={w} h={h} u={u} />}
    </div>
  );
}

function Cursor({ el, t, w, h, u }: { el: Extract<UiElement, { type: 'cursor' }>; t: number; w: number; h: number; u: number }) {
  const P = el.path;
  if (!P.length || t < P[0].t) return null;
  let x = P[P.length - 1].x, y = P[P.length - 1].y;
  for (let i = 1; i < P.length; i++) {
    if (t <= P[i].t) {
      const p = prog(t, P[i - 1].t, P[i].t - P[i - 1].t, 'inOut');
      x = lerp(P[i - 1].x, P[i].x, p); y = lerp(P[i - 1].y, P[i].y, p); break;
    }
  }
  return (
    <svg width={u * 4} height={u * 5.6} viewBox="0 0 20 28" style={{ position: 'absolute', left: x * w, top: y * h, filter: 'drop-shadow(0 2px 3px rgba(0,0,0,.35))' }}>
      <path d="M2 2 L2 22 L7 17 L11 26 L14 24.6 L10 16 L17 16 Z" fill="#2B2B33" stroke="#fff" strokeWidth={1.6} strokeLinejoin="round" />
    </svg>
  );
}
