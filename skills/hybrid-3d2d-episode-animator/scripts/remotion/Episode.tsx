/**
 * Episode.tsx — Remotion composition. Frame → seconds → (Stage3D, StageOverlay).
 * Identical layer stack to src/Preview.tsx, so browser preview == final render.
 */
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { Stage3D, canvasFilter } from '../src/Stage3D';
import { StageOverlay } from '../src/StageOverlay';
import type { Timeline } from '../src/timeline';

export const Episode: React.FC<{ timeline: Timeline }> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  const mix = timeline.audio?.mix ?? timeline.audio?.voice;

  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <AbsoluteFill style={{ filter: canvasFilter(timeline, t) }}>
        <ThreeCanvas
          width={width}
          height={height}
          flat
          camera={{ fov: 38, position: [4, 1, 10] }}
          gl={{ antialias: true, preserveDrawingBuffer: true }}
        >
          <Stage3D tl={timeline} t={t} />
        </ThreeCanvas>
      </AbsoluteFill>
      <StageOverlay tl={timeline} t={t} w={width} h={height} />
      {mix ? <Audio src={staticFile(mix)} /> : null}
    </AbsoluteFill>
  );
};
