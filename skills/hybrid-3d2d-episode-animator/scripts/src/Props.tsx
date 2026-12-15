/** Props.tsx — hero props. Each is a simple stylised primitive group (3D, flat-ish colours). */
import { PALETTE } from './tokens';
import { EASE } from './easing';

type V3 = [number, number, number];

export function Mug({ pos, rot = 0 }: { pos: V3; rot?: number }) {
  return (
    <group position={pos} rotation={[0, rot, 0]}>
      <mesh>
        <cylinderGeometry args={[0.36, 0.32, 0.6, 20]} />
        <meshStandardMaterial color={PALETTE.mugRed} roughness={0.35} />
      </mesh>
      <mesh position={[0, 0.299, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.31, 20]} />
        <meshStandardMaterial color="#3A1A10" />
      </mesh>
      <mesh position={[0.4, 0, 0]}>
        <torusGeometry args={[0.18, 0.045, 10, 20]} />
        <meshStandardMaterial color={PALETTE.mugRed} roughness={0.35} />
      </mesh>
    </group>
  );
}

export function Glass({ pos, water = 0.7 }: { pos: V3; water?: number }) {
  return (
    <group position={pos}>
      <mesh>
        <cylinderGeometry args={[0.45, 0.35, 1.0, 24, 1, true]} />
        <meshPhysicalMaterial color={PALETTE.glass} transparent opacity={0.28} roughness={0.05} side={2} />
      </mesh>
      <mesh position={[0, -0.5 + (water * 1.0) / 2, 0]} scale={[1, water, 1]}>
        <cylinderGeometry args={[0.43, 0.36, 1.0, 24]} />
        <meshStandardMaterial color="#B9D9E8" transparent opacity={0.45} />
      </mesh>
    </group>
  );
}

export function Board({ pos, rot = 0 }: { pos: V3; rot?: number }) {
  return (
    <group position={pos} rotation={[0, rot, 0]}>
      <mesh>
        <boxGeometry args={[1.0, 0.07, 0.65]} />
        <meshStandardMaterial color={PALETTE.board} roughness={0.5} />
      </mesh>
      {[[-0.2, 0.06, 0.0, 0.3, 0.2], [0.2, 0.06, 0.1, 0.22, 0.22], [0.05, 0.05, -0.2, 0.4, 0.08]].map(([x, y, z, w, d], i) => (
        <mesh key={i} position={[x, y, z]}>
          <boxGeometry args={[w, 0.05, d]} />
          <meshStandardMaterial color="#14161A" roughness={0.4} />
        </mesh>
      ))}
    </group>
  );
}

/** Slow-motion drop: eased fall used for the "mug falls slowly" beat. */
export function fallY(t: number, fall?: { from: number; to: number; dropY: number }) {
  if (!fall) return 0;
  const p = EASE.inCubic(Math.min(1, Math.max(0, (t - fall.from) / (fall.to - fall.from))));
  return -fall.dropY * p;
}
