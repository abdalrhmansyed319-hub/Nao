/**
 * Preview.tsx — browser host for the renderer (used for fast look-dev and QA scrubbing).
 * The Remotion composition (../remotion/Episode.tsx) mounts the SAME Stage3D + StageOverlay,
 * so what you see here is what renders.
 *
 * NOTE: the <Canvas> must NOT live inside a CSS-scaled element (R3F measures the scaled rect
 * and mis-sizes the drawing buffer). Only the DOM overlay is scaled from its logical 1920×1080.
 */
import { Canvas } from '@react-three/fiber';
import { useEffect, useRef, useState } from 'react';
import { Stage3D, canvasFilter } from './Stage3D';
import { StageOverlay } from './StageOverlay';
import { CANVAS } from './tokens';
import type { Timeline } from './timeline';

export function Preview({ tl, t }: { tl: Timeline; t: number }) {
  const { w, h } = CANVAS[tl.meta.orientation];
  const box = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.4);

  useEffect(() => {
    if (!box.current) return;
    const ro = new ResizeObserver(([e]) => setScale(e.contentRect.width / w));
    ro.observe(box.current);
    return () => ro.disconnect();
  }, [w]);

  return (
    <div ref={box} style={{ width: '100%', aspectRatio: `${w} / ${h}`, position: 'relative', overflow: 'hidden', background: '#000' }}>
      <div style={{ position: 'absolute', inset: 0, filter: canvasFilter(tl, t) }}>
        <Canvas flat dpr={1} camera={{ fov: 38, position: [4, 1, 10] }} style={{ width: '100%', height: '100%' }}>
          <Stage3D tl={tl} t={t} />
        </Canvas>
      </div>
      <div style={{ position: 'absolute', left: 0, top: 0, width: w, height: h, transform: `scale(${scale})`, transformOrigin: '0 0' }}>
        <StageOverlay tl={tl} t={t} w={w} h={h} />
      </div>
    </div>
  );
}
