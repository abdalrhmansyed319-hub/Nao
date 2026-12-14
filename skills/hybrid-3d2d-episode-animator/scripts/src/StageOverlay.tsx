/**
 * StageOverlay.tsx — all DOM layers above the 3D canvas, composed in the right order:
 *   [3D canvas] → screen UI (dissolve/dive) → title card → grade → dip-to-black → captions
 * Fixed logical size (w × h = 1920×1080 or 1080×1920); the host scales it to fit.
 */
import { Captions } from './Captions';
import { CrackOverlay } from './CrackOverlay';
import { Grade } from './Grade';
import { ScreenUI } from './ScreenUI';
import { TitleCard } from './TitleCard';
import { gradeAt, shotAt } from './Stage3D';
import { prog } from './easing';
import type { Shot, Timeline } from './timeline';

const SOFT = new Set(['dissolve', 'dive', 'whip']);

export function StageOverlay({ tl, t, w, h }: { tl: Timeline; t: number; w: number; h: number }) {
  const ar = tl.meta.lang === 'ar';
  const cur = shotAt(tl, t);
  const idx = tl.shots.indexOf(cur);
  const prev: Shot | undefined = tl.shots[idx - 1];
  const local = t - cur.start;
  const tr = cur.transitionIn;
  const trP = tr ? prog(local, 0, tr.dur, 'inOutStrong') : 1;

  const layers: { key: string; node: React.ReactNode; opacity: number }[] = [];

  if (cur.kind === 'screen') {
    layers.push({ key: 'ui-cur', opacity: tr && SOFT.has(tr.type) ? trP : 1, node: <ScreenUI shot={cur} t={local} w={w} h={h} ar={ar} /> });
  } else if (prev?.kind === 'screen' && tr && (tr.type === 'dive' || tr.type === 'dissolve') && local < tr.dur) {
    layers.push({ key: 'ui-prev', opacity: 1 - trP, node: <ScreenUI shot={prev} t={prev.end - prev.start} w={w} h={h} ar={ar} /> });
  }

  if (cur.kind === 'title' && cur.title) {
    layers.push({ key: 'title', opacity: 1, node: <TitleCard main={cur.title.main} sub={cur.title.sub} t={local} w={w} h={h} ar={ar} /> });
  }

  if (cur.cracks?.length) {
    layers.push({ key: 'cracks', opacity: 1, node: <CrackOverlay cracks={cur.cracks} t={local} w={w} h={h} /> });
  }

  const crisis = gradeAt(cur, t);
  const black = tr?.type === 'dip-black' ? 1 - prog(local, 0, tr.dur, 'outCubic') : 0;

  return (
    <div style={{ position: 'absolute', inset: 0, width: w, height: h, overflow: 'hidden', pointerEvents: 'none' }}>
      {layers.map((l) => (
        <div key={l.key} style={{ position: 'absolute', inset: 0, opacity: l.opacity }}>{l.node}</div>
      ))}
      {cur.kind !== 'title' && <Grade crisis={crisis} t={t} w={w} h={h} />}
      {black > 0.001 && <div style={{ position: 'absolute', inset: 0, background: '#000', opacity: black }} />}
      {cur.kind !== 'title' && <Captions tl={tl} t={t} w={w} h={h} />}
    </div>
  );
}
