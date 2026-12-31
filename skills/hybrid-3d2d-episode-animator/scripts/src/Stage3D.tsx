/**
 * Stage3D.tsx — everything that lives INSIDE the three.js canvas, driven by (timeline, t).
 * Mount inside <Canvas flat> (web) or <ThreeCanvas> (Remotion). `t` is seconds.
 */
import * as THREE from 'three';
import { useLayoutEffect } from 'react';
import { useThree } from '@react-three/fiber';
import { Room } from './Room';
import { Character, lerpV3 } from './Character';
import { Mug, Glass, Board, fallY } from './Props';
import { EASE, lerp, noise1, prog } from './easing';
import type { CamKey, Shot, Timeline } from './timeline';

export const shotAt = (tl: Timeline, t: number): Shot =>
  tl.shots.find((s) => t >= s.start && t < s.end) ?? tl.shots[tl.shots.length - 1];

export const gradeAt = (shot: Shot, t: number): number => {
  if (!shot.grade) return 0;
  const p = prog(t - shot.start, 0, shot.end - shot.start, 'inOut');
  return lerp(shot.grade.from, shot.grade.to, p);
};

export const DEFAULT_CAM: CamKey = { pos: [4, 1.2, 10], look: [-2, -1.5, 0], fov: 38 };

function CameraRig({ shot, t }: { shot: Shot; t: number }) {
  const { camera } = useThree();
  const cam = shot.cam ?? { from: DEFAULT_CAM, to: DEFAULT_CAM };
  const p = prog(t - shot.start, 0, shot.end - shot.start, cam.ease ?? 'inOut');
  const pos = lerpV3(cam.from.pos, cam.to.pos, p);
  const look = lerpV3(cam.from.look, cam.to.look, p);
  const fov = lerp(cam.from.fov ?? 38, cam.to.fov ?? 38, p);
  const roll = lerp(cam.from.roll ?? 0, cam.to.roll ?? 0, p);
  const sh = shot.shake ?? 0;

  useLayoutEffect(() => {
    const pc = camera as THREE.PerspectiveCamera;
    // handheld: two slow noise channels, ≤ 0.012 world units for subtle, never a rhythmic wobble
    const nx = sh * noise1(t * 0.9, 1), ny = sh * noise1(t * 1.1, 2);
    pc.position.set(pos[0] + nx, pos[1] + ny, pos[2]);
    pc.up.set(Math.sin(roll), Math.cos(roll), 0);
    pc.lookAt(look[0], look[1], look[2]);
    pc.fov = fov;
    pc.updateProjectionMatrix();
  });
  return null;
}

export function Stage3D({ tl, t }: { tl: Timeline; t: number }) {
  const shot = shotAt(tl, t);
  const crisis = gradeAt(shot, t);
  const screenOn = shot.kind === 'screen' || shot.template === 'monitor-dive-out';
  return (
    <>
      <CameraRig shot={shot} t={t} />
      <Room crisis={crisis} t={t} screenGlow={screenOn ? '#FFF7E6' : '#F4E6C8'} />
      {shot.characters?.map((c) => (
        <Character key={c.id} state={c} t={t} crisis={crisis} pose={c.pose ?? 'stand'} />
      ))}
      {shot.props?.map((p, i) => {
        const y = p.pos[1] + fallY(t, p.fall);
        const pos: [number, number, number] = [p.pos[0], y, p.pos[2]];
        return p.type === 'mug' ? <Mug key={i} pos={pos} /> : p.type === 'glass' ? <Glass key={i} pos={pos} /> : <Board key={i} pos={pos} />;
      })}
    </>
  );
}

/** CSS filter for whip-pan motion blur on the canvas wrapper. */
export function canvasFilter(tl: Timeline, t: number): string {
  const s = shotAt(tl, t);
  const tr = s.transitionIn;
  if (tr?.type === 'whip') {
    const p = prog(t - s.start, 0, tr.dur, 'outExpo');
    const blur = (1 - p) * 22; // 22 px → 0
    return blur > 0.3 ? `blur(${blur.toFixed(1)}px)` : 'none';
  }
  return 'none';
}

export { EASE };
