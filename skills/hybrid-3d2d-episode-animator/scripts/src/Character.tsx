/**
 * Character.tsx — the signature "3D body + flat 2D face" hero.
 *
 *  - head      : big cream sphere (3D shading) + inverted-hull aubergine outline ring
 *  - face      : FLAT painted canvas texture on a spherical cap (brows, ring-eyes, tiny mouth)
 *  - hair      : chunky faceted brown shards (flatShading) – the 3D "tell"
 *  - body      : egg/avocado shaped knit sweater (zig-zag chevron texture) + orange collar
 *  - limbs     : thin dark tubes, no elbows; hands = glossy black spheres with 2 amber glints
 *
 * Works inside ANY react-three-fiber canvas (web preview or @remotion/three ThreeCanvas).
 * It is a pure function of (state, t, crisis) → deterministic for video rendering.
 */
import * as THREE from 'three';
import { useLayoutEffect, useMemo } from 'react';
import { PALETTE } from './tokens';
import { lerp } from './easing';
import type { CharacterState, Expression } from './timeline';

type V3 = [number, number, number];

const STYLE = {
  hero: { hair: PALETTE.hair, sweater: PALETTE.sweater, collar: PALETTE.collar, zig: '#6FA043' },
  friend: { hair: '#B8321F', sweater: '#D9702B', collar: '#F7D9B5', zig: '#F0954A' },
  extra: { hair: '#2A2A33', sweater: '#4A6FA5', collar: '#E8E8E8', zig: '#6E92C7' },
} as const;

/* ---------- face painter (2D layer) ---------- */
const FW = 512, FH = 448;

function drawFace(ctx: CanvasRenderingContext2D, expr: Expression, blink: boolean, mouth: number) {
  ctx.clearRect(0, 0, FW, FH);
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  const ink = '#1A0F14';
  const eyes: [number, number][] = [[168, 212], [344, 212]];

  const brow = (x: number, y: number, tilt: number, len = 62, w = 17) => {
    ctx.strokeStyle = ink; ctx.lineWidth = w;
    ctx.beginPath();
    ctx.moveTo(x - len / 2, y + tilt); // outer end
    ctx.quadraticCurveTo(x, y - 8, x + len / 2, y - tilt);
    ctx.stroke();
  };
  const ringEye = (x: number, y: number, rx: number, ry: number, pupil: number) => {
    ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = ink; ctx.lineWidth = 9;
    ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = ink;
    ctx.beginPath(); ctx.arc(x + 2, y + 2, pupil, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath(); ctx.arc(x + 8, y - 5, pupil * 0.28, 0, Math.PI * 2); ctx.fill();
  };
  const lidEye = (x: number, y: number, drop: number) => {
    // half-lidded "unimpressed" eye: thick flat lid + small pupil underneath
    ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = ink; ctx.lineWidth = 9;
    ctx.beginPath(); ctx.ellipse(x, y + 4, 36, 18 - drop, 0, 0, Math.PI); ctx.fill();
    ctx.beginPath(); ctx.moveTo(x - 40, y - 2); ctx.lineTo(x + 40, y - 2); ctx.lineWidth = 15; ctx.stroke();
    ctx.fillStyle = ink; ctx.beginPath(); ctx.arc(x + 4, y + 8, 9, 0, Math.PI * 2); ctx.fill();
  };
  const closed = (x: number, y: number) => {
    ctx.strokeStyle = ink; ctx.lineWidth = 14;
    ctx.beginPath(); ctx.moveTo(x - 34, y); ctx.quadraticCurveTo(x, y + 14, x + 34, y); ctx.stroke();
  };
  const smileEye = (x: number, y: number) => {
    ctx.strokeStyle = ink; ctx.lineWidth = 14;
    ctx.beginPath(); ctx.moveTo(x - 30, y + 8); ctx.quadraticCurveTo(x, y - 22, x + 30, y + 8); ctx.stroke();
  };
  const mouthPath = (kind: 'dot' | 'o' | 'smile' | 'frown' | 'flat' | 'open') => {
    ctx.fillStyle = ink; ctx.strokeStyle = ink; ctx.lineWidth = 12;
    const cx = FW / 2, cy = 334;
    ctx.beginPath();
    if (kind === 'dot') { ctx.ellipse(cx + 8, cy, 16, 9, 0.25, 0, Math.PI * 2); ctx.fill(); }
    else if (kind === 'o') { ctx.ellipse(cx, cy + 4, 15, 22, 0, 0, Math.PI * 2); ctx.fill(); }
    else if (kind === 'smile') { ctx.moveTo(cx - 34, cy - 6); ctx.quadraticCurveTo(cx, cy + 28, cx + 34, cy - 6); ctx.stroke(); }
    else if (kind === 'frown') { ctx.moveTo(cx - 28, cy + 10); ctx.quadraticCurveTo(cx, cy - 14, cx + 28, cy + 10); ctx.stroke(); }
    else if (kind === 'flat') { ctx.moveTo(cx - 26, cy); ctx.lineTo(cx + 26, cy); ctx.stroke(); }
    else { ctx.ellipse(cx, cy + 4, 24, 8 + mouth * 20, 0, 0, Math.PI * 2); ctx.fill(); }
  };

  switch (expr) {
    case 'shock':
      brow(eyes[0][0], 120, -8); brow(eyes[1][0], 120, -8);
      eyes.forEach(([x, y]) => ringEye(x, y, 40, 48, 11));
      mouthPath('o'); break;
    case 'worried':
      brow(eyes[0][0], 134, -16); brow(eyes[1][0], 134, 16);
      eyes.forEach(([x, y]) => (blink ? closed(x, y) : ringEye(x, y, 34, 38, 14)));
      mouthPath('frown'); break;
    case 'angry':
      brow(eyes[0][0], 148, 18); brow(eyes[1][0], 148, -18);
      eyes.forEach(([x, y]) => lidEye(x, y, 4));
      mouthPath('flat'); break;
    case 'happy':
      brow(eyes[0][0], 130, -4); brow(eyes[1][0], 130, 4);
      eyes.forEach(([x, y]) => smileEye(x, y));
      mouthPath('smile'); break;
    case 'smug':
      brow(eyes[0][0], 140, 6); brow(eyes[1][0], 130, -10);
      eyes.forEach(([x, y]) => (blink ? closed(x, y) : lidEye(x, y, 0)));
      mouthPath('smile'); break;
    case 'sleepy':
      brow(eyes[0][0], 146, 4); brow(eyes[1][0], 146, -4);
      eyes.forEach(([x, y]) => (blink ? closed(x, y) : lidEye(x, y, 2)));
      mouthPath('dot'); break;
    case 'talk':
      brow(eyes[0][0], 132, -3); brow(eyes[1][0], 132, 3);
      eyes.forEach(([x, y]) => (blink ? closed(x, y) : ringEye(x, y, 32, 36, 13)));
      mouthPath('open'); break;
    default:
      brow(eyes[0][0], 134, -2); brow(eyes[1][0], 134, 2);
      eyes.forEach(([x, y]) => (blink ? closed(x, y) : ringEye(x, y, 32, 36, 13)));
      mouthPath('dot');
  }
}

function useFaceTexture(expr: Expression, blink: boolean, mouth: number) {
  const { canvas, tex } = useMemo(() => {
    const c = document.createElement('canvas');
    c.width = FW; c.height = FH;
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return { canvas: c, tex: t };
  }, []);
  const key = `${expr}|${blink ? 1 : 0}|${Math.round(mouth * 3)}`;
  useLayoutEffect(() => {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    drawFace(ctx, expr, blink, mouth);
    tex.needsUpdate = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return tex;
}

function useSweaterTexture(base: string, zig: string) {
  return useMemo(() => {
    const c = document.createElement('canvas');
    c.width = 128; c.height = 128;
    const g = c.getContext('2d')!;
    g.fillStyle = base; g.fillRect(0, 0, 128, 128);
    g.strokeStyle = zig; g.lineWidth = 3; g.globalAlpha = 0.55;
    for (let y = 0; y < 128; y += 12) {
      g.beginPath();
      for (let x = 0; x <= 128; x += 16) g.lineTo(x, y + ((x / 16) % 2 ? 6 : 0));
      g.stroke();
    }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(3, 4);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  }, [base, zig]);
}

/* ---------- limb helper ---------- */
function Limb({ a, b, r = 0.065, color = PALETTE.outline }: { a: V3; b: V3; r?: number; color?: string }) {
  const { pos, quat, len } = useMemo(() => {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const d = B.clone().sub(A);
    const l = d.length() || 0.0001;
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    return { pos: A.clone().add(B).multiplyScalar(0.5), quat: q, len: l };
  }, [a, b]);
  return (
    <mesh position={pos} quaternion={quat}>
      <cylinderGeometry args={[r, r, len, 10]} />
      <meshStandardMaterial color={color} roughness={0.7} />
    </mesh>
  );
}

function Hand({ p }: { p: V3 }) {
  return (
    <group position={p}>
      <mesh>
        <sphereGeometry args={[0.17, 20, 16]} />
        <meshStandardMaterial color={PALETTE.handBlack} roughness={0.25} metalness={0.15} />
      </mesh>
      {[[0.07, 0.08, 0.14], [-0.02, 0.1, 0.15]].map((o, i) => (
        <mesh key={i} position={o as V3}>
          <sphereGeometry args={[0.022, 8, 8]} />
          <meshBasicMaterial color={PALETTE.handGlint} toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
}

/* ---------- the character ---------- */
export interface CharacterProps {
  state: CharacterState;
  t: number;
  crisis?: number; // 0..1 grade → head turns pink
  pose?: 'stand' | 'sit';
}

export function Character({ state, t, crisis = 0, pose = 'stand' }: CharacterProps) {
  const style = STYLE[state.style ?? 'hero'];
  const phase = (state.id.length * 1.7) % 4;

  // blink: 0.14 s every ~4.2 s, offset per character
  const blink = ((t + phase) % 4.2) < 0.14;
  // mouth flap while speaking (≈ 7 Hz envelope, deterministic)
  const mouth = state.speaking ? 0.5 + 0.5 * Math.sin(t * 2 * Math.PI * 3.5 + phase) : 0;
  const expr: Expression = state.speaking && (state.expression ?? 'neutral') === 'neutral' ? 'talk' : state.expression ?? 'neutral';
  const faceTex = useFaceTexture(expr, blink, mouth);
  const sweaterTex = useSweaterTexture(style.sweater, style.zig);

  const breathe = 1 + 0.012 * Math.sin(2 * Math.PI * 0.25 * t + phase); // 0.25 Hz, 1.2 %
  const bob = state.speaking ? 0.03 * Math.sin(t * 2 * Math.PI * 1.8 + phase) : 0.012 * Math.sin(2 * Math.PI * 0.25 * t);
  const [yaw, pitch] = state.look ?? [0, 0];
  const headColor = new THREE.Color(PALETTE.head).lerp(new THREE.Color(PALETTE.headCrisis), crisis);
  const sc = state.scale ?? 1;

  const handL: V3 = state.handL ?? [-1.25, -2.7, 0.25];
  const handR: V3 = state.handR ?? [1.25, -2.7, 0.25];
  const shL: V3 = [-0.72, -1.35, 0.1];
  const shR: V3 = [0.72, -1.35, 0.1];
  const hipL: V3 = [-0.35, -3.0, 0], hipR: V3 = [0.35, -3.0, 0];
  const legs: [V3, V3, V3, V3] =
    pose === 'sit'
      ? [[-0.4, -3.1, 1.25], [-0.4, -4.5, 1.35], [0.4, -3.1, 1.25], [0.4, -4.5, 1.35]]
      : [[-0.4, -3.8, 0.05], [-0.42, -4.6, 0.12], [0.4, -3.8, 0.05], [0.42, -4.6, 0.12]];

  return (
    <group position={state.pos} rotation={[0, state.rotY ?? 0, 0]} scale={sc}>
      <group scale={[1, breathe, 1]}>
        {/* HEAD */}
        <group position={[0, bob, 0]} rotation={[pitch, yaw, 0]}>
          <mesh>
            <sphereGeometry args={[1, 48, 32]} />
            <meshStandardMaterial color={headColor} roughness={0.9} emissive={headColor} emissiveIntensity={0.28} />
          </mesh>
          {/* inverted-hull outline ring */}
          <mesh scale={1.055}>
            <sphereGeometry args={[1, 48, 32]} />
            <meshBasicMaterial color={PALETTE.outline} side={THREE.BackSide} />
          </mesh>
          {/* 2D face on a spherical cap (front = +z) */}
          <mesh>
            <sphereGeometry args={[1.004, 48, 32, Math.PI / 2 - 0.8, 1.6, Math.PI / 2 - 0.7, 1.4]} />
            <meshBasicMaterial map={faceTex} transparent toneMapped={false} polygonOffset polygonOffsetFactor={-2} />
          </mesh>
          {/* hair: faceted cap + spikes + fringe */}
          <group rotation={[-0.3, 0, 0]}>
            <mesh scale={1.07}>
              <sphereGeometry args={[1, 14, 10, 0, Math.PI * 2, 0, 1.15]} />
              <meshStandardMaterial color={style.hair} flatShading roughness={0.8} side={THREE.DoubleSide} />
            </mesh>
          </group>
          {[
            [-0.55, 1.0, 0.1, 0.35], [-0.15, 1.12, 0.0, 0.1], [0.3, 1.08, 0.05, -0.2], [0.7, 0.88, 0.0, -0.5], [-0.85, 0.75, 0.0, 0.7],
          ].map(([x, y, z, rz], i) => (
            <mesh key={i} position={[x, y, z]} rotation={[0, 0, rz]}>
              <coneGeometry args={[0.16, 0.5 + (i % 2) * 0.15, 4]} />
              <meshStandardMaterial color={i % 2 ? PALETTE.hairLight : style.hair} flatShading />
            </mesh>
          ))}
          {[-0.5, -0.15, 0.2, 0.55].map((x, i) => (
            <mesh key={i} position={[x, 0.88 - Math.abs(x) * 0.3, 0.55]} rotation={[-0.5, 0, -x * 0.9]}>
              <boxGeometry args={[0.4, 0.12, 0.1]} />
              <meshStandardMaterial color={style.hair} flatShading />
            </mesh>
          ))}
        </group>

        {/* BODY */}
        <mesh position={[0, -2.05, 0]} scale={[0.85, 1.15, 0.72]}>
          <sphereGeometry args={[1, 28, 20]} />
          <meshStandardMaterial map={sweaterTex} roughness={1} />
        </mesh>
        <mesh position={[0, -1.12, 0.52]} rotation={[-0.55, 0, Math.PI]}>
          <coneGeometry args={[0.36, 0.3, 3]} />
          <meshStandardMaterial color={style.collar} flatShading />
        </mesh>

        {/* LIMBS */}
        <Limb a={shL} b={handL} />
        <Limb a={shR} b={handR} />
        <Hand p={handL} />
        <Hand p={handR} />
        <Limb a={hipL} b={legs[0]} />
        <Limb a={legs[0]} b={legs[1]} />
        <Limb a={hipR} b={legs[2]} />
        <Limb a={legs[2]} b={legs[3]} />
      </group>
    </group>
  );
}

export const lerpV3 = (a: V3, b: V3, t: number): V3 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
