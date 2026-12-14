/**
 * Room.tsx — the warm, painterly, slightly-miniature bedroom/study.
 * All textures are generated procedurally on <canvas> (no external assets required);
 * swap in real PBR textures from assets/ for higher fidelity.
 * `crisis` (0..1) cross-fades lights + fog from AMBER to CRIMSON.
 */
import * as THREE from 'three';
import { useMemo } from 'react';
import { PALETTE } from './tokens';
import { lerp } from './easing';

type V3 = [number, number, number];

function rng(seed: number) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

function paintedTexture(base: string, blotch: string, seed: number, repeat = 3) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  const r = rng(seed);
  for (let i = 0; i < 70; i++) {
    const x = r() * 256, y = r() * 256, rad = 20 + r() * 60;
    const grad = g.createRadialGradient(x, y, 0, x, y, rad);
    grad.addColorStop(0, blotch + '33'); grad.addColorStop(1, blotch + '00');
    g.fillStyle = grad; g.fillRect(0, 0, 256, 256);
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeat, repeat);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function plankTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  const r = rng(7);
  for (let i = 0; i < 8; i++) {
    const tone = 0.85 + r() * 0.3;
    g.fillStyle = `rgb(${Math.round(122 * tone)},${Math.round(68 * tone)},${Math.round(34 * tone)})`;
    g.fillRect(0, i * 32, 256, 32);
    g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillRect(0, i * 32, 256, 2);
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(4, 3);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

const BOOK_COLORS = ['#C0392B', '#2E6F8E', '#E1A93B', '#3D7A4A', '#7A4B8C', '#D9703A', '#E8DCC2', '#2B3A55'];

function Books({ pos, rows = 4, cols = 11, seed = 3 }: { pos: V3; rows?: number; cols?: number; seed?: number }) {
  const items = useMemo(() => {
    const r = rng(seed);
    const out: { x: number; y: number; h: number; w: number; c: string }[] = [];
    for (let row = 0; row < rows; row++) {
      let x = -1.6;
      for (let i = 0; i < cols; i++) {
        const w = 0.12 + r() * 0.1, h = 0.55 + r() * 0.3;
        out.push({ x: x + w / 2, y: row * 1.3 + h / 2, h, w, c: BOOK_COLORS[Math.floor(r() * BOOK_COLORS.length)] });
        x += w + 0.015;
      }
    }
    return out;
  }, [rows, cols, seed]);
  return (
    <group position={pos}>
      {items.map((b, i) => (
        <mesh key={i} position={[b.x, b.y, 0]}>
          <boxGeometry args={[b.w, b.h, 0.7]} />
          <meshStandardMaterial color={b.c} roughness={0.8} />
        </mesh>
      ))}
    </group>
  );
}

export interface RoomProps {
  crisis: number;
  t: number;
  screenGlow?: string;
}

export function Room({ crisis, t, screenGlow = PALETTE.uiBg }: RoomProps) {
  const wallTex = useMemo(() => paintedTexture(PALETTE.wallWarm, '#5A2E10', 11, 2), []);
  const ceilTex = useMemo(() => paintedTexture(PALETTE.ceiling, '#40200A', 5, 2), []);
  const floorTex = useMemo(() => plankTexture(), []);
  const dust = useMemo(() => {
    const r = rng(42);
    const a = new Float32Array(150 * 3);
    for (let i = 0; i < 150; i++) { a[i * 3] = -9 + r() * 20; a[i * 3 + 1] = -4 + r() * 8; a[i * 3 + 2] = -6 + r() * 16; }
    return a;
  }, []);

  const mix = (a: string, b: string) => new THREE.Color(a).lerp(new THREE.Color(b), crisis);
  const wallTint = mix('#FFFFFF', '#FF8A6A');
  const ambient = mix('#FFD9B0', '#FF6A4A');
  const sun = mix('#FFC27A', '#FF4A2A');
  const fog = mix('#7A4A2A', '#5A1A10');

  return (
    <group>
      <color attach="background" args={[fog.getStyle()]} />
      <fog attach="fog" args={[fog.getStyle(), 16, 42]} />
      <ambientLight color={ambient} intensity={lerp(0.85, 0.7, crisis)} />
      <directionalLight color={sun} intensity={lerp(1.5, 1.1, crisis)} position={[2, 6, 8]} />
      <pointLight color={mix('#FFF3D6', '#FF7A5A')} intensity={lerp(26, 18, crisis)} position={[-3.6, -1.2, 0]} distance={14} />

      {/* shell */}
      <mesh position={[0, 0, -6]}><planeGeometry args={[26, 12]} /><meshStandardMaterial map={wallTex} color={wallTint} roughness={1} /></mesh>
      <mesh position={[-6.8, 0, 2]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[24, 12]} /><meshStandardMaterial map={wallTex} color={wallTint} roughness={1} /></mesh>
      <mesh position={[9.5, 0, 2]} rotation={[0, -Math.PI / 2, 0]}><planeGeometry args={[24, 12]} /><meshStandardMaterial map={wallTex} color={wallTint} roughness={1} /></mesh>
      <mesh position={[0, 4.6, 2]} rotation={[Math.PI / 2, 0, 0]}><planeGeometry args={[26, 24]} /><meshStandardMaterial map={ceilTex} color={wallTint} roughness={1} /></mesh>
      <mesh position={[0, -4.7, 2]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[26, 24]} /><meshStandardMaterial map={floorTex} color={mix('#FFFFFF', '#FF8A6A')} roughness={0.8} /></mesh>

      {/* rug */}
      <mesh position={[0.5, -4.68, 1.5]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[7, 5]} /><meshStandardMaterial color={PALETTE.rugCream} /></mesh>
      <mesh position={[0.5, -4.67, 1.5]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[6.2, 4.2]} /><meshStandardMaterial color={PALETTE.rugRed} /></mesh>

      {/* desk (left wall) */}
      <mesh position={[-5.0, -2.7, 0]}><boxGeometry args={[3.2, 0.25, 7]} /><meshStandardMaterial color={PALETTE.woodDesk} roughness={0.7} /></mesh>
      <mesh position={[-5.0, -3.75, -2.2]}><boxGeometry args={[3.0, 1.9, 2.4]} /><meshStandardMaterial color="#6E3A1B" roughness={0.8} /></mesh>
      {[-3.3, -2.5, -1.7].map((z, i) => (
        <mesh key={i} position={[-3.48, -3.75 + (i - 1) * 0.0, z + 0.1]}><sphereGeometry args={[0.07, 8, 8]} /><meshStandardMaterial color="#E0B060" metalness={0.5} roughness={0.4} /></mesh>
      ))}
      <mesh position={[-5.0, -3.75, 2.9]}><boxGeometry args={[2.8, 1.9, 0.2]} /><meshStandardMaterial color="#6E3A1B" /></mesh>
      {/* monitor */}
      <mesh position={[-5.35, -1.35, 0]}><boxGeometry args={[0.2, 1.9, 2.8]} /><meshStandardMaterial color="#17131A" roughness={0.5} /></mesh>
      <mesh position={[-5.22, -1.35, 0]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[2.55, 1.65]} />
        <meshBasicMaterial color={screenGlow} toneMapped={false} />
      </mesh>
      <mesh position={[-5.3, -2.3, 0]}><boxGeometry args={[0.5, 0.5, 0.5]} /><meshStandardMaterial color="#17131A" /></mesh>
      {/* keyboard + mouse pad */}
      <mesh position={[-4.2, -2.55, 0.1]}><boxGeometry args={[0.8, 0.08, 2.0]} /><meshStandardMaterial color="#1E1B22" /></mesh>
      <mesh position={[-4.2, -2.56, 2.0]}><boxGeometry args={[1.2, 0.05, 1.2]} /><meshStandardMaterial color="#9B2D24" /></mesh>
      <mesh position={[-4.2, -2.47, 2.0]}><sphereGeometry args={[0.2, 16, 12]} /><meshStandardMaterial color="#0E0A0F" roughness={0.3} /></mesh>
      {/* chair */}
      <mesh position={[-3.0, -3.25, 0]}><boxGeometry args={[1.5, 0.2, 1.6]} /><meshStandardMaterial color="#8E5A2E" /></mesh>
      <mesh position={[-2.2, -2.3, 0]}><boxGeometry args={[0.18, 1.9, 1.6]} /><meshStandardMaterial color="#8E5A2E" /></mesh>
      <mesh position={[-3.0, -3.95, 0]}><cylinderGeometry args={[0.08, 0.08, 1.3, 8]} /><meshStandardMaterial color="#17131A" /></mesh>
      <mesh position={[-3.0, -4.55, 0]}><cylinderGeometry args={[0.9, 0.9, 0.08, 5]} /><meshStandardMaterial color="#17131A" /></mesh>
      {/* bookshelf + window + poster + plant */}
      <group position={[4.6, -4.7, -5.4]}>
        <mesh position={[0, 3.2, -0.1]}><boxGeometry args={[4.2, 6.4, 0.3]} /><meshStandardMaterial color="#6E3A1B" /></mesh>
        <Books pos={[0, 0.1, 0.1]} rows={5} cols={13} seed={9} />
        {[1.3, 2.6, 3.9, 5.2].map((y) => <mesh key={y} position={[0, y, 0.1]}><boxGeometry args={[4.2, 0.1, 0.8]} /><meshStandardMaterial color="#8A4B24" /></mesh>)}
      </group>
      <group position={[-1.2, 0.6, -5.9]}>
        <mesh><planeGeometry args={[3.2, 3.2]} /><meshBasicMaterial color={mix('#FFE2B0', '#FF9A6A')} toneMapped={false} /></mesh>
        <mesh position={[0, 0, 0.05]}><boxGeometry args={[0.1, 3.3, 0.1]} /><meshStandardMaterial color="#6E3A1B" /></mesh>
        <mesh position={[0, 0, 0.05]}><boxGeometry args={[3.3, 0.1, 0.1]} /><meshStandardMaterial color="#6E3A1B" /></mesh>
      </group>
      <mesh position={[-3.6, 1.2, -5.9]}><planeGeometry args={[1.2, 1.7]} /><meshStandardMaterial color="#25305A" /></mesh>
      <mesh position={[1.0, 1.9, -5.7]}><boxGeometry args={[2.4, 0.1, 0.7]} /><meshStandardMaterial color="#6E3A1B" /></mesh>
      <mesh position={[-5.0, -2.2, -2.8]}><sphereGeometry args={[0.35, 12, 10]} /><meshStandardMaterial color="#2F6B3A" flatShading /></mesh>

      {/* floating dust (drifts 0.3 units / 10 s, deterministic) */}
      <points position={[0, Math.sin(t * 0.3) * 0.2, 0]} rotation={[0, t * 0.02, 0]}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[dust, 3]} />
        </bufferGeometry>
        <pointsMaterial color="#FFE2B8" size={0.05} transparent opacity={0.55} depthWrite={false} />
      </points>
    </group>
  );
}
