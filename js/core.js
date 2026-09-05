export const TW = 48;
export const TH = 24;
export const FLOOR_H = 9;
export const WORLD = 480;
export const CHUNK = 16;
export const CITY0 = 160;
export const CITY1 = 320;
export const BLOCK = 12;

export const TILE = {
  GRASS: 0, DIRT: 1, WATER: 2, SAND: 3, ROAD: 4, WALK: 5,
  XH: 6, XV: 7, PLAZA: 8, PARK: 9, RAIL: 10, BRIDGE: 11,
  HIGHWAY: 12, COBBLE: 13, FARM: 14, CONCRETE: 15, SHRUB: 16
};

export const DIST = {
  WILD: 0, DOWNTOWN: 1, MARKET: 2, RES: 3, IND: 4,
  PARK: 5, HARBOR: 6, SUBURB: 7, PLAZA: 8
};

export const DIST_NAME = [
  "Open Country", "Downtown", "Neon Market", "Townhouses",
  "Yards & Warehouses", "Greenbelt", "Harbor", "Suburbs", "Civic Plaza"
];

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function rng() {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hash2(x, y) {
  let n = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
}

export function iso(x, y, z = 0) {
  return {
    x: (x - y) * (TW * 0.5),
    y: (x + y) * (TH * 0.5) - z
  };
}

export function screenToMap(sx, sy) {
  const mx = (sx / (TW * 0.5) + sy / (TH * 0.5)) * 0.5;
  const my = (sy / (TH * 0.5) - sx / (TW * 0.5)) * 0.5;
  return { x: mx, y: my };
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function clamp(v, a, b) {
  return v < a ? a : v > b ? b : v;
}

export function rgb(r, g, b) {
  return (r << 16) | (g << 8) | b;
}

export function unpack(c) {
  return [c >> 16 & 255, c >> 8 & 255, c & 255];
}

export function shade(c, k) {
  const r = clamp((c >> 16 & 255) * k, 0, 255) | 0;
  const g = clamp((c >> 8 & 255) * k, 0, 255) | 0;
  const b = clamp((c & 255) * k, 0, 255) | 0;
  return (r << 16) | (g << 8) | b;
}

export function mix(a, b, t) {
  const ar = a >> 16 & 255, ag = a >> 8 & 255, ab = a & 255;
  const br = b >> 16 & 255, bg = b >> 8 & 255, bb = b & 255;
  const r = (ar + (br - ar) * t) | 0;
  const g = (ag + (bg - ag) * t) | 0;
  const bl = (ab + (bb - ab) * t) | 0;
  return (r << 16) | (g << 8) | bl;
}

export class Pixmap {
  constructor(w, h) {
    this.w = w;
    this.h = h;
    this.canvas = document.createElement("canvas");
    this.canvas.width = w;
    this.canvas.height = h;
    this.ctx = this.canvas.getContext("2d");
    this.img = this.ctx.createImageData(w, h);
    this.data = this.img.data;
  }

  set(x, y, c, a = 255) {
    if ((x | 0) !== x || (y | 0) !== y) {
      x = x | 0;
      y = y | 0;
    }
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = (y * this.w + x) << 2;
    this.data[i] = c >> 16 & 255;
    this.data[i + 1] = c >> 8 & 255;
    this.data[i + 2] = c & 255;
    this.data[i + 3] = a;
  }

  setRgb(x, y, r, g, b, a = 255) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = (y * this.w + x) << 2;
    this.data[i] = r;
    this.data[i + 1] = g;
    this.data[i + 2] = b;
    this.data[i + 3] = a;
  }

  alpha(x, y) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return 0;
    return this.data[((y * this.w + x) << 2) + 3];
  }

  fillTri(ax, ay, bx, by, cx, cy, color, dither = 0) {
    ax |= 0; ay |= 0; bx |= 0; by |= 0; cx |= 0; cy |= 0;
    let minX = Math.max(0, Math.min(ax, bx, cx));
    let maxX = Math.min(this.w - 1, Math.max(ax, bx, cx));
    let minY = Math.max(0, Math.min(ay, by, cy));
    let maxY = Math.min(this.h - 1, Math.max(ay, by, cy));
    const area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
    if (area === 0) return;
    const s = area > 0 ? 1 : -1;
    const r = color >> 16 & 255, g = color >> 8 & 255, b = color & 255;
    const r2 = clamp(r * 0.86, 0, 255) | 0;
    const g2 = clamp(g * 0.86, 0, 255) | 0;
    const b2 = clamp(b * 0.86, 0, 255) | 0;
    for (let y = minY; y <= maxY; y++) {
      for (let x = minX; x <= maxX; x++) {
        const w0 = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) * s;
        const w1 = ((cx - bx) * (y - by) - (cy - by) * (x - bx)) * s;
        const w2 = ((ax - cx) * (y - cy) - (ay - cy) * (x - cx)) * s;
        if (w0 >= 0 && w1 >= 0 && w2 >= 0) {
          if (dither && ((x ^ y) & 1)) this.setRgb(x, y, r2, g2, b2);
          else this.setRgb(x, y, r, g, b);
        }
      }
    }
  }

  fillQuad(a, b, c, d, color, dither = 0) {
    this.fillTri(a.x, a.y, b.x, b.y, c.x, c.y, color, dither);
    this.fillTri(a.x, a.y, c.x, c.y, d.x, d.y, color, dither);
  }

  fillDiamond(topX, topY, color, dither = 0) {
    const data = this.data;
    const w = this.w, h = this.h;
    const r = color >> 16 & 255, g = color >> 8 & 255, b = color & 255;
    const r2 = (r * 0.88) | 0, g2 = (g * 0.88) | 0, b2 = (b * 0.88) | 0;
    const mid = TH * 0.5;
    const hw = TW * 0.5;
    topX |= 0;
    topY |= 0;
    for (let row = 0; row < TH; row++) {
      const y = topY + row;
      if (y < 0 || y >= h) continue;
      const t = 1 - Math.abs(row + 0.5 - mid) / mid;
      const half = Math.max(1, (t * hw + 0.5) | 0);
      let x0 = topX - half;
      let x1 = topX + half;
      if (x1 < 0 || x0 >= w) continue;
      if (x0 < 0) x0 = 0;
      if (x1 >= w) x1 = w - 1;
      let i = (y * w + x0) << 2;
      for (let x = x0; x <= x1; x++) {
        const use = dither && ((x ^ y) & 1);
        data[i] = use ? r2 : r;
        data[i + 1] = use ? g2 : g;
        data[i + 2] = use ? b2 : b;
        data[i + 3] = 255;
        i += 4;
      }
    }
  }

  line(x0, y0, x1, y1, color) {
    x0 |= 0; y0 |= 0; x1 |= 0; y1 |= 0;
    const dx = Math.abs(x1 - x0), dy = Math.abs(y1 - y0);
    const sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let err = dx - dy;
    while (true) {
      this.set(x0, y0, color);
      if (x0 === x1 && y0 === y1) break;
      const e2 = err << 1;
      if (e2 > -dy) { err -= dy; x0 += sx; }
      if (e2 < dx) { err += dx; y0 += sy; }
    }
  }

  rect(x, y, w, h, color) {
    for (let j = 0; j < h; j++) {
      for (let i = 0; i < w; i++) this.set(x + i, y + j, color);
    }
  }

  silhouette(color = 0x2a2430) {
    const { w, h, data } = this;
    const a = new Uint8Array(w * h);
    for (let i = 0, p = 3; i < a.length; i++, p += 4) a[i] = data[p];
    const r = color >> 16 & 255, g = color >> 8 & 255, b = color & 255;
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        if (!a[i]) continue;
        if (
          (x === 0 || !a[i - 1]) ||
          (x === w - 1 || !a[i + 1]) ||
          (y === 0 || !a[i - w]) ||
          (y === h - 1 || !a[i + w])
        ) {
          const p = i << 2;
          data[p] = r; data[p + 1] = g; data[p + 2] = b; data[p + 3] = 255;
        }
      }
    }
  }

  dropShadow(alpha = 70) {
    const { w, h, data } = this;
    const a = new Uint8Array(w * h);
    for (let i = 0, p = 3; i < a.length; i++, p += 4) a[i] = data[p];
    for (let y = h - 1; y >= 2; y--) {
      for (let x = w - 1; x >= 1; x--) {
        const i = y * w + x;
        if (a[i]) continue;
        if (a[i - w - 1]) {
          const p = i << 2;
          data[p] = 20; data[p + 1] = 16; data[p + 2] = 24; data[p + 3] = alpha;
        }
      }
    }
  }

  flush() {
    this.ctx.putImageData(this.img, 0, 0);
    return this.canvas;
  }
}

export const FONT = {
  A: ["010", "101", "111", "101", "101"],
  B: ["110", "101", "110", "101", "110"],
  C: ["011", "100", "100", "100", "011"],
  D: ["110", "101", "101", "101", "110"],
  E: ["111", "100", "110", "100", "111"],
  F: ["111", "100", "110", "100", "100"],
  G: ["011", "100", "101", "101", "011"],
  H: ["101", "101", "111", "101", "101"],
  I: ["111", "010", "010", "010", "111"],
  J: ["001", "001", "001", "101", "010"],
  K: ["101", "101", "110", "101", "101"],
  L: ["100", "100", "100", "100", "111"],
  M: ["101", "111", "101", "101", "101"],
  N: ["101", "111", "111", "101", "101"],
  O: ["010", "101", "101", "101", "010"],
  P: ["110", "101", "110", "100", "100"],
  Q: ["010", "101", "101", "111", "001"],
  R: ["110", "101", "110", "101", "101"],
  S: ["011", "100", "010", "001", "110"],
  T: ["111", "010", "010", "010", "010"],
  U: ["101", "101", "101", "101", "111"],
  V: ["101", "101", "101", "101", "010"],
  W: ["101", "101", "101", "111", "101"],
  X: ["101", "101", "010", "101", "101"],
  Y: ["101", "101", "010", "010", "010"],
  Z: ["111", "001", "010", "100", "111"],
  " ": ["000", "000", "000", "000", "000"],
  "&": ["010", "101", "010", "101", "010"]
};

export function blitText(p, x, y, str, color) {
  let cx = x;
  for (const ch of str.toUpperCase()) {
    const g = FONT[ch];
    if (!g) { cx += 4; continue; }
    for (let row = 0; row < 5; row++) {
      for (let col = 0; col < 3; col++) {
        if (g[row][col] === "1") p.set(cx + col, y + row, color);
      }
    }
    cx += 4;
  }
}
