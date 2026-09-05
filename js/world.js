import {
  WORLD, CITY0, CITY1, BLOCK, TILE, DIST, hash2, mulberry32
} from "./core.js";
import { pickBuilding } from "./sprites.js";

const NAMES = [
  "Palm Exchange", "Typhoon Lane", "Genghis Court", "Club One",
  "Hat World", "Swiss Watch Co", "Sammy's", "Cold Store",
  "Elixir House", "Westwind", "Tasty Cottage", "Beastle Central",
  "Shoe World", "Beauty Salon", "Radio Park", "Neon Dock",
  "Harbor Lofts", "Maple Residences", "River Press", "Atlas Bank",
  "Copper Works", "Little Orchard", "Civic Hall", "North Yard"
];

function idx(x, y) {
  return y * WORLD + x;
}

function inb(x, y) {
  return x >= 0 && y >= 0 && x < WORLD && y < WORLD;
}

export function generateWorld(atlas, seed = 2026) {
  const rng = mulberry32(seed);
  const tiles = new Uint8Array(WORLD * WORLD);
  const occ = new Uint8Array(WORLD * WORLD);
  const district = new Uint8Array(WORLD * WORLD);
  const buildings = [];
  const props = [];

  const cx = (CITY0 + CITY1) / 2;
  const cy = (CITY0 + CITY1) / 2;

  for (let y = 0; y < WORLD; y++) {
    for (let x = 0; x < WORLD; x++) {
      const n = hash2(x * 0.17, y * 0.17);
      const n2 = hash2(x * 0.05 + 9, y * 0.05);
      let t = TILE.GRASS;
      if (n2 > 0.72) t = TILE.DIRT;
      if (n > 0.93) t = TILE.SHRUB;
      if (y > WORLD - 28 - Math.sin(x * 0.03) * 6) t = TILE.WATER;
      else if (y > WORLD - 34 - Math.sin(x * 0.03) * 6) t = TILE.SAND;
      tiles[idx(x, y)] = t;

      const inCity = x >= CITY0 && x < CITY1 && y >= CITY0 && y < CITY1;
      const inSub = x >= CITY0 - 28 && x < CITY1 + 28 && y >= CITY0 - 28 && y < CITY1 + 28;
      const dx = x - cx, dy = y - cy;
      const dist = Math.hypot(dx, dy);
      const ang = Math.atan2(dy, dx);
      let d = DIST.WILD;
      if (inCity) {
        if (dist < 22) d = DIST.PLAZA;
        else if (dist < 40) d = DIST.DOWNTOWN;
        else if (ang > -0.6 && ang < 0.8) d = DIST.MARKET;
        else if (ang >= 0.8 && ang < 2.2) d = DIST.RES;
        else if (ang >= 2.2 || ang < -2.2) d = DIST.IND;
        else d = DIST.HARBOR;
        if (Math.abs(dx) < 4 && dist > 18) d = DIST.PARK;
      } else if (inSub) d = DIST.SUBURB;
      district[idx(x, y)] = d;
    }
  }

  const river = [];
  for (let x = 0; x < WORLD; x++) {
    const y = (cy + 18 + Math.sin(x * 0.045) * 10 + Math.sin(x * 0.01) * 6) | 0;
    for (let k = -2; k <= 2; k++) {
      const yy = y + k;
      if (!inb(x, yy)) continue;
      if (x < CITY0 - 8 || x >= CITY1 + 8) {
        tiles[idx(x, yy)] = TILE.WATER;
      } else if (Math.abs(k) === 2) {
        tiles[idx(x, yy)] = TILE.WALK;
      } else {
        tiles[idx(x, yy)] = TILE.WATER;
      }
      river.push([x, yy]);
    }
  }

  const isRoadRow = (v) => {
    const rel = v - CITY0;
    if (rel < 0) return false;
    return rel % BLOCK === 0 || rel % BLOCK === 1;
  };
  const isAve = (v) => {
    const rel = v - CITY0;
    if (rel < 0) return false;
    const b = Math.floor(rel / BLOCK);
    return b % 3 === 0 && (rel % BLOCK === 2);
  };

  for (let y = CITY0; y < CITY1; y++) {
    for (let x = CITY0; x < CITY1; x++) {
      if (tiles[idx(x, y)] === TILE.WATER) continue;
      const road = isRoadRow(x) || isRoadRow(y) || isAve(x) || isAve(y);
      if (road) {
        tiles[idx(x, y)] = TILE.ROAD;
      }
    }
  }

  for (let y = CITY0; y < CITY1; y++) {
    for (let x = CITY0; x < CITY1; x++) {
      if (tiles[idx(x, y)] !== TILE.ROAD) continue;
      const n = tiles[idx(x, y - 1)] === TILE.ROAD;
      const s = tiles[idx(x, y + 1)] === TILE.ROAD;
      const e = tiles[idx(x + 1, y)] === TILE.ROAD;
      const w = tiles[idx(x - 1, y)] === TILE.ROAD;
      if ((n || s) && (e || w)) {
        const horiz = e && w && !(n && s);
        tiles[idx(x, y)] = horiz ? TILE.XH : TILE.XV;
      }
    }
  }

  for (let y = CITY0 + 1; y < CITY1 - 1; y++) {
    for (let x = CITY0 + 1; x < CITY1 - 1; x++) {
      const t = tiles[idx(x, y)];
      if (t === TILE.ROAD || t === TILE.XH || t === TILE.XV || t === TILE.WATER) continue;
      let nearRoad = false;
      for (let k = 0; k < 4; k++) {
        const nx = x + [1, -1, 0, 0][k];
        const ny = y + [0, 0, 1, -1][k];
        const tt = tiles[idx(nx, ny)];
        if (tt === TILE.ROAD || tt === TILE.XH || tt === TILE.XV) nearRoad = true;
      }
      if (nearRoad) tiles[idx(x, y)] = TILE.WALK;
    }
  }

  const midX = ((CITY0 + CITY1) / 2) | 0;
  const midY = ((CITY0 + CITY1) / 2) | 0;
  const carve = (x0, y0, x1, y1, type, width) => {
    let x = x0 | 0, y = y0 | 0;
    x1 |= 0; y1 |= 0;
    const dx = Math.abs(x1 - x), dy = Math.abs(y1 - y);
    const sx = x < x1 ? 1 : -1, sy = y < y1 ? 1 : -1;
    let err = dx - dy;
    while (true) {
      for (let wy = -width; wy <= width; wy++) {
        for (let wx = -width; wx <= width; wx++) {
          const xx = x + wx, yy = y + wy;
          if (!inb(xx, yy)) continue;
          const inside = xx >= CITY0 && xx < CITY1 && yy >= CITY0 && yy < CITY1;
          if (!inside && tiles[idx(xx, yy)] !== TILE.WATER) tiles[idx(xx, yy)] = type;
        }
      }
      if (x === x1 && y === y1) break;
      const e2 = err << 1;
      if (e2 > -dy) { err -= dy; x += sx; }
      if (e2 < dx) { err += dx; y += sy; }
    }
  };
  carve(midX, CITY0, midX, 12, TILE.DIRT, 1);
  carve(midX, CITY1, midX, WORLD - 14, TILE.DIRT, 1);
  carve(CITY0, midY, 12, midY, TILE.DIRT, 1);
  carve(CITY1, midY, WORLD - 14, midY, TILE.DIRT, 1);
  carve(CITY0, CITY0, 20, 20, TILE.DIRT, 0);
  carve(CITY1, CITY0, WORLD - 20, 24, TILE.DIRT, 0);

  for (let f = 0; f < 18; f++) {
    const fx = (rng() * WORLD) | 0;
    const fy = (rng() * WORLD) | 0;
    if (fx > CITY0 - 8 && fx < CITY1 + 8 && fy > CITY0 - 8 && fy < CITY1 + 8) continue;
    const fw = 4 + (rng() * 7) | 0, fd = 3 + (rng() * 6) | 0;
    for (let j = 0; j < fd; j++) {
      for (let i = 0; i < fw; i++) {
        if (!inb(fx + i, fy + j)) continue;
        if (tiles[idx(fx + i, fy + j)] === TILE.GRASS) tiles[idx(fx + i, fy + j)] = TILE.FARM;
      }
    }
  }

  for (let x = CITY0; x < CITY1; x++) {
    for (let k = -2; k <= 2; k++) {
      const y = ((cy + 18 + Math.sin(x * 0.045) * 10) | 0) + k;
      if (!inb(x, y)) continue;
      if (tiles[idx(x, y)] === TILE.WATER && (isRoadRow(x) || isAve(x))) {
        tiles[idx(x, y)] = TILE.BRIDGE;
      }
    }
  }

  const plazaR = 7;
  for (let y = -plazaR; y <= plazaR; y++) {
    for (let x = -plazaR; x <= plazaR; x++) {
      if (Math.abs(x) + Math.abs(y) < plazaR + 3) {
        const xx = (cx + x) | 0, yy = (cy + y) | 0;
        if (inb(xx, yy) && tiles[idx(xx, yy)] !== TILE.WATER) {
          tiles[idx(xx, yy)] = TILE.PLAZA;
        }
      }
    }
  }

  for (let y = CITY0 - 26; y < CITY1 + 26; y++) {
    for (let x = CITY0 - 26; x < CITY1 + 26; x++) {
      if (!inb(x, y)) continue;
      const inside = x >= CITY0 && x < CITY1 && y >= CITY0 && y < CITY1;
      if (inside) continue;
      if ((x === CITY0 - 2 || x === CITY1 + 1 || y === CITY0 - 2 || y === CITY1 + 1) &&
          (x > CITY0 - 8 && x < CITY1 + 8 && y > CITY0 - 8 && y < CITY1 + 8)) {
        if (tiles[idx(x, y)] !== TILE.WATER) tiles[idx(x, y)] = TILE.HIGHWAY;
      }
    }
  }

  const used = new Uint8Array(WORLD * WORLD);
  const mark = (x, y, w, d) => {
    for (let j = 0; j < d; j++) {
      for (let i = 0; i < w; i++) {
        const xx = x + i, yy = y + j;
        used[idx(xx, yy)] = 1;
        occ[idx(xx, yy)] = 1;
      }
    }
  };

  const canPlace = (x, y, w, d) => {
    if (x < 1 || y < 1 || x + w >= WORLD - 1 || y + d >= WORLD - 1) return false;
    for (let j = 0; j < d; j++) {
      for (let i = 0; i < w; i++) {
        const t = tiles[idx(x + i, y + j)];
        if (used[idx(x + i, y + j)]) return false;
        if (t === TILE.ROAD || t === TILE.XH || t === TILE.XV || t === TILE.WATER ||
            t === TILE.BRIDGE || t === TILE.HIGHWAY || t === TILE.PLAZA || t === TILE.WALK) return false;
      }
    }
    return true;
  };

  for (let by = CITY0; by < CITY1; by += BLOCK) {
    for (let bx = CITY0; bx < CITY1; bx += BLOCK) {
      const dist = district[idx(bx + 4, by + 4)];
      if (dist === DIST.PARK || dist === DIST.PLAZA) {
        for (let y = by + 2; y < by + BLOCK && y < CITY1; y++) {
          for (let x = bx + 2; x < bx + BLOCK && x < CITY1; x++) {
            const t = tiles[idx(x, y)];
            if (t !== TILE.ROAD && t !== TILE.XH && t !== TILE.XV && t !== TILE.WATER) {
              tiles[idx(x, y)] = dist === DIST.PLAZA ? TILE.PLAZA : TILE.PARK;
            }
          }
        }
        if (dist === DIST.PLAZA) {
          props.push({ x: cx, y: cy, kind: "fountain" });
        }
        continue;
      }

      const preferTall = dist === DIST.DOWNTOWN || dist === DIST.MARKET;
      for (let attempt = 0; attempt < 18; attempt++) {
        const ox = bx + 2 + (rng() * 6) | 0;
        const oy = by + 2 + (rng() * 6) | 0;
          const pool = atlas.buildings.filter((b) => canPlace(ox, oy, b.w, b.d));
          if (!pool.length) continue;
          pool.sort((a, b) => preferTall
            ? (b.floors - a.floors) || (b.w * b.d - a.w * a.d)
            : (b.w * b.d - a.w * a.d));
          const tmpl = pool[(rng() * Math.min(4, pool.length)) | 0];
        mark(ox, oy, tmpl.w, tmpl.d);
        buildings.push({
          x: ox, y: oy, w: tmpl.w, d: tmpl.d,
          tmpl,
          name: NAMES[(buildings.length) % NAMES.length],
          district: dist
        });
      }
    }
  }

  for (let y = CITY0 - 24; y < CITY1 + 24; y++) {
    for (let x = CITY0 - 24; x < CITY1 + 24; x++) {
      if (!inb(x, y)) continue;
      if (district[idx(x, y)] !== DIST.SUBURB) continue;
      if (tiles[idx(x, y)] !== TILE.GRASS && tiles[idx(x, y)] !== TILE.DIRT) continue;
      if (rng() > 0.012) continue;
      const tmpl = pickBuilding(atlas, 3, 3, false);
      if (tmpl && canPlace(x, y, tmpl.w, tmpl.d)) {
        mark(x, y, tmpl.w, tmpl.d);
        buildings.push({
          x, y, w: tmpl.w, d: tmpl.d, tmpl,
          name: "Cottage",
          district: DIST.SUBURB
        });
      }
    }
  }

  for (let i = 0; i < 2200; i++) {
    const x = (rng() * WORLD) | 0;
    const y = (rng() * WORLD) | 0;
    const t = tiles[idx(x, y)];
    if (occ[idx(x, y)]) continue;
    if (t === TILE.GRASS || t === TILE.PARK || t === TILE.SHRUB || t === TILE.DIRT) {
      if (rng() < (t === TILE.PARK ? 0.9 : 0.45)) {
        props.push({ x, y, kind: "tree", v: (rng() * atlas.trees.length) | 0 });
        if (t !== TILE.PARK) occ[idx(x, y)] = 1;
      }
    }
  }

  for (let y = CITY0; y < CITY1; y++) {
    for (let x = CITY0; x < CITY1; x++) {
      if (tiles[idx(x, y)] !== TILE.WALK) continue;
      const h = hash2(x, y);
      if (h > 0.985) props.push({ x: x + 0.5, y: y + 0.5, kind: "lamp" });
      else if (h > 0.97) props.push({ x: x + 0.4, y: y + 0.6, kind: "hydrant" });
      else if (h > 0.958) props.push({ x: x + 0.5, y: y + 0.5, kind: "bench" });
    }
  }

  const walkable = (x, y) => {
    if (!inb(x, y) || occ[idx(x, y)]) return false;
    const t = tiles[idx(x, y)];
    return t !== TILE.WATER;
  };

  let spawnX = cx, spawnY = cy + 8;
  for (let i = 0; i < 40; i++) {
    if (walkable(spawnX | 0, (spawnY + i) | 0)) {
      spawnY = spawnY + i;
      break;
    }
  }

  return {
    w: WORLD, h: WORLD, tiles, occ, district, buildings, props,
    spawnX, spawnY, walkable,
    tileAt(x, y) {
      x |= 0; y |= 0;
      if (!inb(x, y)) return TILE.WATER;
      return tiles[idx(x, y)];
    },
    distAt(x, y) {
      x |= 0; y |= 0;
      if (!inb(x, y)) return DIST.WILD;
      return district[idx(x, y)];
    },
    blocked(x, y) {
      x |= 0; y |= 0;
      if (!inb(x, y)) return true;
      if (occ[idx(x, y)]) return true;
      const t = tiles[idx(x, y)];
      return t === TILE.WATER;
    }
  };
}

export function astar(world, sx, sy, gx, gy, limit = 1800) {
  sx |= 0; sy |= 0; gx |= 0; gy |= 0;
  if (world.blocked(gx, gy)) return null;
  const key = (x, y) => y * WORLD + x;
  const open = [[sx, sy]];
  const came = new Map();
  const g = new Map([[key(sx, sy), 0]]);
  const seen = new Set([key(sx, sy)]);
  const dir = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  let steps = 0;
  while (open.length && steps++ < limit) {
    let bi = 0, bv = Infinity;
    for (let i = 0; i < open.length; i++) {
      const [x, y] = open[i];
      const v = g.get(key(x, y)) + Math.abs(gx - x) + Math.abs(gy - y);
      if (v < bv) { bv = v; bi = i; }
    }
    const [x, y] = open.splice(bi, 1)[0];
    if (x === gx && y === gy) {
      const path = [{ x, y }];
      let k = key(x, y);
      while (came.has(k)) {
        const p = came.get(k);
        path.push(p);
        k = key(p.x, p.y);
      }
      path.reverse();
      return path;
    }
    for (const [dx, dy] of dir) {
      const nx = x + dx, ny = y + dy;
      if (world.blocked(nx, ny)) continue;
      const nk = key(nx, ny);
      const ng = g.get(key(x, y)) + 1;
      if (!g.has(nk) || ng < g.get(nk)) {
        g.set(nk, ng);
        came.set(nk, { x, y });
        if (!seen.has(nk)) {
          seen.add(nk);
          open.push([nx, ny]);
        }
      }
    }
  }
  return null;
}
