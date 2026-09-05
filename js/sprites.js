import {
  TW, TH, FLOOR_H, Pixmap, iso, shade, mix, blitText, mulberry32
} from "./core.js";

export const PAL = {
  outline: 0x2a2430,
  roofLite: 0xd9d2c5,
  sidewalk: 0xb9b3a8,
  asphalt: 0x3d424c,
  grass: 0x5e8c50,
  water: 0x3a78a8
};

const BODY = [
  0xe07a62, 0xd4a574, 0xf2d6b3, 0x4aa39a, 0x6b8fc4, 0xc45c7a,
  0x8b5e3c, 0xcfc6b8, 0x7a9e6e, 0xb85c4a, 0x5c6b8a, 0xe2b84a,
  0x9b6bb8, 0xd98b4a, 0x3e7c7a, 0xde8aa0
];

const ROOF = [
  0xcfc6b8, 0xa8b0b8, 0x8a9098, 0xd8c4a0, 0x6e8b7a, 0xb07060, 0x5a6578
];

const SIGNS = [
  "PIZZA", "CAFE", "CLUB", "SHOP", "BAR", "HOTEL", "BANK", "GYM",
  "TOYS", "BOOKS", "RADIO", "NEON", "TAXI", "SUSHI", "DINER", "LAB",
  "ELITE", "MOD", "PALM", "HATS", "FILM", "SOAP", "TEA", "VINYL"
];

function P(x, y) {
  return { x: x | 0, y: y | 0 };
}

function boxFaces(ox, oy, w, d, z0, z1) {
  const a = (x, y, z) => {
    const s = iso(x, y, z);
    return P(ox + s.x, oy + s.y);
  };
  const left = [a(0, 0, z1), a(0, d, z1), a(0, d, z0), a(0, 0, z0)];
  const right = [a(0, 0, z1), a(w, 0, z1), a(w, 0, z0), a(0, 0, z0)];
  const south = [a(0, d, z1), a(w, d, z1), a(w, d, z0), a(0, d, z0)];
  const east = [a(w, 0, z1), a(w, d, z1), a(w, d, z0), a(w, 0, z0)];
  const roof = [a(0, 0, z1), a(w, 0, z1), a(w, d, z1), a(0, d, z1)];
  return { left, right, south, east, roof };
}

function windowsOnFace(p, quad, floors, along, rng, lit, frame) {
  const [tl, tr, br, bl] = quad;
  for (let f = 0; f < floors; f++) {
    const fy0 = (f + 0.22) / floors;
    const fy1 = (f + 0.78) / floors;
    const cols = Math.max(1, along);
    for (let c = 0; c < cols; c++) {
      if (rng() < 0.08) continue;
      const cx0 = (c + 0.22) / cols;
      const cx1 = (c + 0.78) / cols;
      const q = (u, v) => {
        const x0 = tl.x + (tr.x - tl.x) * u;
        const y0 = tl.y + (tr.y - tl.y) * u;
        const x1 = bl.x + (br.x - bl.x) * u;
        const y1 = bl.y + (br.y - bl.y) * u;
        return P(x0 + (x1 - x0) * v, y0 + (y1 - y0) * v);
      };
      const a = q(cx0, fy0), b = q(cx1, fy0), cpt = q(cx1, fy1), d = q(cx0, fy1);
      const on = rng() < (lit ? 0.55 : 0.12);
      const glass = on ? 0xffd56a : mix(0x6ec0d4, 0x2a4058, rng() * 0.4);
      p.fillQuad(a, b, cpt, d, glass);
      if (frame) {
        p.line(a.x, a.y, b.x, b.y, shade(frame, 0.7));
      }
    }
  }
}

function roofBits(p, ox, oy, w, d, z, rng, style) {
  const put = (x, y, zz, ww, dd, hh, col) => {
    const f = boxFaces(ox, oy, ww, dd, zz, zz + hh);
    const shift = iso(x, y, 0);
    const move = (q) => q.map((pt) => P(pt.x + shift.x, pt.y + shift.y));
    const L = move(f.south), R = move(f.east), Rf = move(f.roof);
    p.fillQuad(L[0], L[1], L[2], L[3], shade(col, 0.72), 1);
    p.fillQuad(R[0], R[1], R[2], R[3], shade(col, 0.55), 1);
    p.fillQuad(Rf[0], Rf[1], Rf[2], Rf[3], shade(col, 1.05));
  };

  const nAC = 1 + (rng() * 2) | 0;
  for (let i = 0; i < nAC; i++) {
    put(0.25 + rng() * (w - 0.7), 0.25 + rng() * (d - 0.7), z, 0.42, 0.32, 3, 0xb8c0c8);
  }

  if (style === "neon" || rng() < 0.28) {
    const bw = 0.7 + rng() * Math.min(1.6, w - 0.4);
    put(0.2 + rng() * 0.3, 0.15, z, bw, 0.18, 10 + rng() * 8, BODY[(rng() * BODY.length) | 0]);
  }

  if (rng() < 0.22 && w > 2 && d > 2) {
    const pw = Math.min(1.6, w - 0.6), pd = Math.min(1.2, d - 0.6);
    const px = 0.3 + rng() * (w - pw - 0.4);
    const py = 0.3 + rng() * (d - pd - 0.4);
    const f = boxFaces(ox, oy, pw, pd, z, z + 2);
    const sh = iso(px, py, 0);
    const move = (q) => q.map((pt) => P(pt.x + sh.x, pt.y + sh.y));
    const Rf = move(f.roof);
    p.fillQuad(Rf[0], Rf[1], Rf[2], Rf[3], 0x4ec4d4);
    p.fillQuad(move(f.south)[0], move(f.south)[1], move(f.south)[2], move(f.south)[3], 0x2f7a88);
  }

  if (rng() < 0.3) {
    put(w * 0.55, d * 0.55, z, 0.28, 0.28, 7, 0xd8d0c4);
  }

  if (rng() < 0.35) {
    const sx = 0.3, sy = 0.3;
    const sw = Math.min(w - 0.6, 1.8), sd = Math.min(d - 0.6, 1.1);
    const f = boxFaces(ox, oy, sw, sd, z, z + 1);
    const sh = iso(sx + rng() * 0.2, sy + rng() * 0.2, 0);
    const move = (q) => q.map((pt) => P(pt.x + sh.x, pt.y + sh.y));
    p.fillQuad(move(f.roof)[0], move(f.roof)[1], move(f.roof)[2], move(f.roof)[3], 0x3a6ea8, 1);
  }

  if (rng() < 0.4) {
    for (let i = 0; i < 3 + rng() * 4; i++) {
      const s = iso(0.2 + rng() * (w - 0.4), 0.2 + rng() * (d - 0.4), z + 2);
      p.set((ox + s.x) | 0, (oy + s.y) | 0, rng() < 0.5 ? 0x3e8a4a : 0x6bb86a);
      p.set((ox + s.x) | 0, (oy + s.y - 1) | 0, 0x4e9a58);
    }
  }
}

export function makeBuilding(spec) {
  const { w, d, floors, style, seed } = spec;
  const rng = mulberry32(seed);
  const wall = FLOOR_H * floors;
  const pad = 6;
  const sw = ((w + d) * TW) / 2 + pad * 2 + 8;
  const sh = ((w + d) * TH) / 2 + wall + pad * 2 + 22;
  const p = new Pixmap(sw | 0, sh | 0);
  const ox = pad + (d * TW) / 2;
  const oy = pad + wall + 12;

  const body = BODY[spec.colorIndex % BODY.length];
  const roof = ROOF[(seed + floors) % ROOF.length];
  const leftC = shade(body, 0.78);
  const rightC = shade(body, 0.58);
  const southC = shade(body, 0.84);
  const eastC = shade(body, 0.62);

  const faces = boxFaces(ox, oy, w, d, 0, wall);
  p.fillQuad(faces.south[0], faces.south[1], faces.south[2], faces.south[3], southC, 1);
  p.fillQuad(faces.east[0], faces.east[1], faces.east[2], faces.east[3], eastC, 1);

  const lit = style === "neon" || style === "downtown" || rng() < 0.35;
  windowsOnFace(p, faces.south, floors, Math.max(1, Math.round(w * 1.6)), rng, lit, body);
  windowsOnFace(p, faces.east, floors, Math.max(1, Math.round(d * 1.6)), rng, lit, body);

  if (style === "neon" || style === "market" || rng() < 0.45) {
    const awn = BODY[(seed * 3) % BODY.length];
    const z1 = wall * (0.28 + rng() * 0.15);
    const z0 = z1 - 4;
    const aw = boxFaces(ox, oy, w * 0.86, 0.16, z0, z1);
    const sh = iso(0.07, d, 0);
    const move = (q) => q.map((pt) => P(pt.x + sh.x, pt.y + sh.y));
    const q = move(aw.south);
    p.fillQuad(q[0], q[1], q[2], q[3], awn);
    const word = SIGNS[seed % SIGNS.length];
    const mid = iso(w * 0.5, d + 0.05, z1 + 2);
    blitText(p, (ox + mid.x - word.length * 2) | 0, (oy + mid.y) | 0, word, 0xfff4d4);
  }

  if (floors >= 1) {
    const doorW = Math.min(0.55, w * 0.28);
    const door = boxFaces(ox, oy, doorW, 0.06, 0, 11);
    const sh = iso(w * 0.5 - doorW * 0.5, d, 0);
    const move = (q) => q.map((pt) => P(pt.x + sh.x, pt.y + sh.y));
    const q = move(door.south);
    p.fillQuad(q[0], q[1], q[2], q[3], shade(0x3a322c, 0.9));
  }

  p.fillQuad(faces.roof[0], faces.roof[1], faces.roof[2], faces.roof[3], roof);
  const ridge = mix(roof, 0xffffff, 0.18);
  p.line(faces.roof[0].x, faces.roof[0].y, faces.roof[1].x, faces.roof[1].y, ridge);
  p.line(faces.roof[0].x, faces.roof[0].y, faces.roof[3].x, faces.roof[3].y, shade(roof, 0.82));

  roofBits(p, ox, oy, w, d, wall, rng, style);

  if (style === "neon") {
    const s = iso(w * 0.5, d * 0.15, wall + 8);
    p.rect((ox + s.x - 6) | 0, (oy + s.y - 4) | 0, 12, 5, BODY[seed % BODY.length]);
  }

  p.silhouette(0x2a2430);
  p.dropShadow(58);
  p.flush();
  return { canvas: p.canvas, ax: ox, ay: oy, w, d, floors, wall };
}

export function makeTree(seed, kind = 0) {
  const rng = mulberry32(seed);
  const p = new Pixmap(44, 52);
  const ox = 22, oy = 40;
  const trunk = 0x6a4a32;
  p.rect(ox - 1, oy - 10, 3, 12, trunk);
  p.rect(ox, oy - 11, 1, 12, shade(trunk, 1.15));
  const cols = kind === 1
    ? [0x3e7a48, 0x4e9458, 0x2f5e38]
    : [0x3c8a52, 0x5ab464, 0x2f6a3c];
  const r = 9 + (rng() * 4) | 0;
  for (let y = -r; y <= r; y++) {
    for (let x = -r * 2; x <= r * 2; x++) {
      const e = (x * x) / (r * r * 4) + (y * y) / (r * r);
      if (e < 1 && rng() > e * 0.35) {
        const c = cols[(rng() * cols.length) | 0];
        p.set(ox + x, oy - 16 + y, c);
      }
    }
  }
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: ox, ay: oy };
}

export function makeCar(color, dir) {
  const p = new Pixmap(36, 28);
  const ox = 18, oy = 18;
  const w = dir % 2 === 0 ? 1.15 : 0.7;
  const d = dir % 2 === 0 ? 0.7 : 1.15;
  const faces = boxFaces(ox, oy, w, d, 0, 7);
  p.fillQuad(faces.south[0], faces.south[1], faces.south[2], faces.south[3], shade(color, 0.85));
  p.fillQuad(faces.east[0], faces.east[1], faces.east[2], faces.east[3], shade(color, 0.6));
  p.fillQuad(faces.roof[0], faces.roof[1], faces.roof[2], faces.roof[3], shade(color, 1.08));
  const cab = boxFaces(ox, oy, w * 0.55, d * 0.7, 7, 12);
  const sh = iso(w * 0.22, d * 0.15, 0);
  const move = (q) => q.map((pt) => P(pt.x + sh.x, pt.y + sh.y));
  p.fillQuad(...move(cab.south), 0x89c8de);
  p.fillQuad(...move(cab.east), 0x4a7a90);
  p.fillQuad(...move(cab.roof), 0xcfe8f2);
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: ox, ay: oy };
}

export function makePerson(seed, outfit) {
  const dirs = [];
  for (let dir = 0; dir < 4; dir++) {
    const frames = [];
    for (let f = 0; f < 2; f++) {
      const p = new Pixmap(18, 26);
      const ox = 9, oy = 22;
      const skin = 0xe0b090;
      const hair = [0x2a2430, 0x6a3a22, 0xd8c46a, 0x1a1a1a][seed % 4];
      const bob = f ? 1 : 0;
      p.set(ox, oy - 14 - bob, hair);
      p.rect(ox - 1, oy - 13 - bob, 3, 3, skin);
      p.set(ox - 1, oy - 13 - bob, hair);
      p.set(ox + 1, oy - 13 - bob, hair);
      p.rect(ox - 1, oy - 10 - bob, 3, 5, outfit);
      p.set(ox, oy - 10 - bob, shade(outfit, 1.15));
      const leg = 0x3a3a48;
      if (dir === 0 || dir === 3) {
        p.set(ox - 1, oy - 5, leg);
        p.set(ox + 1, oy - 4 - f, leg);
      } else {
        p.set(ox + 1, oy - 5, leg);
        p.set(ox - 1, oy - 4 - f, leg);
      }
      p.set(ox - 1, oy - 1, 0x2a2430);
      p.set(ox + 1, oy - 1, 0x2a2430);
      p.silhouette(0x2a2430);
      p.flush();
      frames.push({ canvas: p.canvas, ax: ox, ay: oy });
    }
    dirs.push(frames);
  }
  return dirs;
}

export function makeLamp() {
  const p = new Pixmap(14, 36);
  const ox = 7, oy = 34;
  p.rect(ox, oy - 22, 1, 22, 0x5a5460);
  p.rect(ox - 3, oy - 24, 7, 3, 0x3a3640);
  p.rect(ox - 2, oy - 23, 5, 2, 0xffe08a);
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: ox, ay: oy };
}

export function makeHydrant() {
  const p = new Pixmap(10, 14);
  p.rect(4, 4, 3, 8, 0xc45c4a);
  p.rect(3, 6, 5, 2, 0xa0483c);
  p.set(5, 3, 0xc45c4a);
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: 5, ay: 12 };
}

export function makeBench() {
  const p = new Pixmap(22, 14);
  const ox = 11, oy = 12;
  const f = boxFaces(ox, oy, 0.9, 0.28, 0, 4);
  p.fillQuad(f.south[0], f.south[1], f.south[2], f.south[3], 0x6a4a32);
  p.fillQuad(f.east[0], f.east[1], f.east[2], f.east[3], 0x4a3224);
  p.fillQuad(f.roof[0], f.roof[1], f.roof[2], f.roof[3], 0x8a6a48);
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: ox, ay: oy };
}

export function makeFountain() {
  const p = new Pixmap(40, 32);
  const ox = 20, oy = 22;
  const f = boxFaces(ox, oy, 1.2, 1.2, 0, 4);
  p.fillQuad(f.south[0], f.south[1], f.south[2], f.south[3], 0xb8b0a4);
  p.fillQuad(f.east[0], f.east[1], f.east[2], f.east[3], 0x8a8478);
  p.fillQuad(f.roof[0], f.roof[1], f.roof[2], f.roof[3], 0x4ec0d8);
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: ox, ay: oy };
}

export function makeSignpost() {
  const p = new Pixmap(16, 28);
  p.rect(7, 8, 2, 18, 0x6a646c);
  p.rect(3, 6, 10, 6, 0xe8c36a);
  blitText(p, 4, 7, "GO", 0x2a2430);
  p.silhouette(0x2a2430);
  p.flush();
  return { canvas: p.canvas, ax: 8, ay: 26 };
}

const CAR_COLORS = [0xc45c4a, 0xe8c36a, 0x4aa39a, 0x6b8fc4, 0xf2f0ea, 0xd98b4a, 0x2a2430, 0xde8aa0];

export function buildAtlas(onProgress) {
  const buildings = [];
  const styles = ["pastel", "brick", "neon", "downtown", "market", "townhouse", "warehouse"];
  const sizes = [
    [2, 2, 2], [2, 3, 2], [3, 2, 2], [3, 3, 3], [4, 3, 2], [3, 4, 3],
    [2, 2, 4], [4, 4, 3], [2, 4, 2], [4, 2, 3], [3, 3, 1], [5, 3, 2],
    [3, 5, 2], [2, 3, 3], [4, 3, 4], [3, 2, 4], [2, 2, 1], [5, 4, 3]
  ];
  let n = 0;
  const total = sizes.length * 3 + 40;
  for (let i = 0; i < sizes.length; i++) {
    for (let v = 0; v < 3; v++) {
      const [w, d, floors] = sizes[i];
      const style = styles[(i + v) % styles.length];
      buildings.push(makeBuilding({
        w, d, floors: floors + (v === 2 ? 1 : 0),
        style,
        seed: 1000 + i * 17 + v * 91,
        colorIndex: i * 3 + v
      }));
      n++;
      if (onProgress && n % 4 === 0) onProgress(n / total, "Painting facades…");
    }
  }

  const trees = [];
  for (let i = 0; i < 8; i++) trees.push(makeTree(200 + i, i % 2));

  const cars = [];
  for (const col of CAR_COLORS) {
    for (let dir = 0; dir < 4; dir++) cars.push(makeCar(col, dir));
  }

  const people = [];
  const outfits = [0xc45c4a, 0x4aa39a, 0x6b8fc4, 0xe8c36a, 0x2a4058, 0xde8aa0, 0xf2f0ea, 0x6a4a32];
  for (let i = 0; i < outfits.length; i++) people.push(makePerson(i + 3, outfits[i]));

  const player = makePerson(99, 0xff5a4a);

  onProgress && onProgress(1, "Atlas ready");
  return {
    buildings, trees, cars, people, player,
    lamp: makeLamp(),
    hydrant: makeHydrant(),
    bench: makeBench(),
    fountain: makeFountain(),
    sign: makeSignpost()
  };
}

export function pickBuilding(atlas, w, d, preferTall) {
  const pool = atlas.buildings.filter((b) => b.w <= w && b.d <= d);
  if (!pool.length) return null;
  if (preferTall) {
    pool.sort((a, b) => b.floors - a.floors);
    return pool[(Math.random() * Math.min(6, pool.length)) | 0];
  }
  return pool[(Math.random() * pool.length) | 0];
}
