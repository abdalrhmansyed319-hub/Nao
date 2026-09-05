import {
  TW, TH, WORLD, CHUNK, TILE, DIST, DIST_NAME, iso, screenToMap,
  lerp, clamp, hash2, shade, Pixmap
} from "./core.js";
import { buildAtlas } from "./sprites.js";
import { generateWorld, astar } from "./world.js";

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d", { alpha: false });
const mini = document.getElementById("minimap");
const mctx = mini.getContext("2d");

const state = {
  atlas: null,
  world: null,
  chunks: new Map(),
  player: { x: 0, y: 0, vx: 0, vy: 0, dir: 0, frame: 0, bob: 0, path: null },
  cam: { x: 0, y: 0, z: 2.15, locked: true },
  keys: new Set(),
  drag: { on: false, moved: false, lx: 0, ly: 0 },
  npcs: [],
  cars: [],
  time: 8 * 60,
  fps: 60,
  last: 0,
  inspect: null,
  running: false
};

const TILECOL = {
  [TILE.GRASS]: [0x5e8c50, 0x4e7a42],
  [TILE.DIRT]: [0x8a6a48, 0x7a5a3c],
  [TILE.WATER]: [0x3a78a8, 0x2f628c],
  [TILE.SAND]: [0xd2c08a, 0xc2b07a],
  [TILE.ROAD]: [0x3d424c, 0x353a44],
  [TILE.WALK]: [0xb9b3a8, 0xaaa49a],
  [TILE.XH]: [0x4a4e58, 0x3d424c],
  [TILE.XV]: [0x4a4e58, 0x3d424c],
  [TILE.PLAZA]: [0xc8c0b4, 0xb8b0a4],
  [TILE.PARK]: [0x5a9450, 0x4a7e42],
  [TILE.RAIL]: [0x5a5854, 0x3a3834],
  [TILE.BRIDGE]: [0x6e6864, 0x5a5450],
  [TILE.HIGHWAY]: [0x353840, 0x2c2f36],
  [TILE.COBBLE]: [0x9a948c, 0x8a847c],
  [TILE.FARM]: [0x8a7a40, 0x7a6a34],
  [TILE.CONCRETE]: [0x8a9098, 0x7a8088],
  [TILE.SHRUB]: [0x4e7a42, 0x3e6a34]
};

function setLoad(p, msg) {
  document.getElementById("bar-fill").style.width = `${(p * 100) | 0}%`;
  document.getElementById("load-msg").textContent = msg;
}

function resize() {
  canvas.width = innerWidth;
  canvas.height = innerHeight;
}

function chunkKey(cx, cy) {
  return cx * 1024 + cy;
}

function paintChunk(cx, cy) {
  const { world } = state;
  const pad = TW;
  const cw = CHUNK * TW + pad * 2;
  const ch = CHUNK * TH + pad * 2;
  const p = new Pixmap(cw, ch);
  const ox = pad + (CHUNK * TW) / 2;
  const oy = pad;

  const x0 = cx * CHUNK, y0 = cy * CHUNK;
  for (let ly = 0; ly < CHUNK; ly++) {
    for (let lx = 0; lx < CHUNK; lx++) {
      const tx = x0 + lx, ty = y0 + ly;
      if (tx < 0 || ty < 0 || tx >= WORLD || ty >= WORLD) continue;
      const t = world.tiles[ty * WORLD + tx];
      const pair = TILECOL[t] || TILECOL[TILE.GRASS];
      const n = hash2(tx, ty);
      const col = n > 0.5 ? pair[0] : pair[1];
      const top = iso(lx, ly);
      const right = iso(lx + 1, ly);
      const bot = iso(lx + 1, ly + 1);
      const left = iso(lx, ly + 1);
      const a = { x: ox + top.x, y: oy + top.y };
      const b = { x: ox + right.x, y: oy + right.y };
      const c = { x: ox + bot.x, y: oy + bot.y };
      const d = { x: ox + left.x, y: oy + left.y };
      p.fillQuad(a, b, c, d, col, t === TILE.GRASS || t === TILE.PARK ? 1 : 0);

      if (t === TILE.ROAD || t === TILE.HIGHWAY || t === TILE.BRIDGE) {
        const edge = shade(col, 0.72);
        p.line(a.x, a.y, b.x, b.y, edge);
        p.line(a.x, a.y, d.x, d.y, edge);
        const horiz = world.tileAt(tx - 1, ty) === t || world.tileAt(tx + 1, ty) === t;
        const vert = world.tileAt(tx, ty - 1) === t || world.tileAt(tx, ty + 1) === t;
        if (horiz && !vert && (tx + ty) % 2 === 0) {
          p.line((a.x + d.x) / 2, (a.y + d.y) / 2, (b.x + c.x) / 2, (b.y + c.y) / 2, 0xcfc6a0);
        } else if (vert && !horiz && (tx + ty) % 2 === 0) {
          p.line((a.x + b.x) / 2, (a.y + b.y) / 2, (d.x + c.x) / 2, (d.y + c.y) / 2, 0xcfc6a0);
        }
      }
      if (t === TILE.XH || t === TILE.XV) {
        p.line(a.x, a.y, c.x, c.y, 0xeee6d6);
        p.line(b.x, b.y, d.x, d.y, 0xeee6d6);
      }
      if (t === TILE.WALK) {
        p.line(a.x, a.y, b.x, b.y, shade(col, 0.82));
      }
      if (t === TILE.WATER && n > 0.85) {
        p.set((a.x + c.x) / 2 | 0, (a.y + c.y) / 2 | 0, 0xb8e0f0);
      }
    }
  }

  for (const bld of world.buildings) {
    if (bld.x + bld.w < x0 || bld.y + bld.d < y0 || bld.x >= x0 + CHUNK || bld.y >= y0 + CHUNK) continue;
    for (let j = 0; j < bld.d; j++) {
      for (let i = 0; i < bld.w; i++) {
        const lx = bld.x + i - x0, ly = bld.y + j - y0;
        if (lx < -1 || ly < -1 || lx > CHUNK || ly > CHUNK) continue;
        const top = iso(lx, ly);
        p.fillDiamond((ox + top.x) | 0, (oy + top.y) | 0, 0x1c1820);
      }
    }
  }

  p.flush();
  return { canvas: p.canvas, ox, oy, cx, cy };
}

function getChunk(cx, cy) {
  const k = chunkKey(cx, cy);
  let ch = state.chunks.get(k);
  if (!ch) {
    if (cx < -1 || cy < -1 || cx > WORLD / CHUNK + 1 || cy > WORLD / CHUNK + 1) return null;
    ch = paintChunk(cx, cy);
    state.chunks.set(k, ch);
  }
  return ch;
}

function spawnActors() {
  const { world, atlas } = state;
  const npcs = [];
  const cars = [];
  let guard = 0;
  while (npcs.length < 90 && guard++ < 8000) {
    const x = CITY0 + (Math.random() * (CITY1 - CITY0)) | 0;
    const y = CITY0 + (Math.random() * (CITY1 - CITY0)) | 0;
    const t = world.tileAt(x, y);
    if (world.blocked(x, y)) continue;
    if (t !== TILE.WALK && t !== TILE.PLAZA && t !== TILE.PARK && t !== TILE.COBBLE) continue;
    npcs.push({
      x: x + 0.5, y: y + 0.5,
      dir: (Math.random() * 4) | 0,
      frame: 0,
      wait: Math.random() * 2,
      skin: (Math.random() * atlas.people.length) | 0,
      vx: 0, vy: 0
    });
  }
  guard = 0;
  while (cars.length < 42 && guard++ < 8000) {
    const x = CITY0 + (Math.random() * (CITY1 - CITY0)) | 0;
    const y = CITY0 + (Math.random() * (CITY1 - CITY0)) | 0;
    const t = world.tileAt(x, y);
    if (t !== TILE.ROAD && t !== TILE.HIGHWAY && t !== TILE.BRIDGE && t !== TILE.XH && t !== TILE.XV) continue;
    cars.push({
      x: x + 0.5, y: y + 0.5,
      dir: (Math.random() * 4) | 0,
      color: (Math.random() * 8) | 0,
      speed: 1.6 + Math.random() * 1.4
    });
  }
  state.npcs = npcs;
  state.cars = cars;
}

function tryMove(ent, dx, dy) {
  const { world } = state;
  const r = 0.22;
  const nx = ent.x + dx, ny = ent.y + dy;
  const blockedAt = (x, y) => {
    return world.blocked(x - r, y - r) || world.blocked(x + r, y - r) ||
      world.blocked(x - r, y + r) || world.blocked(x + r, y + r);
  };
  if (!blockedAt(nx, ent.y)) ent.x = nx;
  if (!blockedAt(ent.x, ny)) ent.y = ny;
}

function updatePlayer(dt) {
  const p = state.player;
  let ix = 0, iy = 0;
  if (state.keys.has("KeyW") || state.keys.has("ArrowUp")) { ix -= 1; iy -= 1; }
  if (state.keys.has("KeyS") || state.keys.has("ArrowDown")) { ix += 1; iy += 1; }
  if (state.keys.has("KeyA") || state.keys.has("ArrowLeft")) { ix -= 1; iy += 1; }
  if (state.keys.has("KeyD") || state.keys.has("ArrowRight")) { ix += 1; iy -= 1; }

  if (ix || iy) p.path = null;

  if (p.path && p.path.length) {
    const t = p.path[0];
    const dx = t.x + 0.5 - p.x, dy = t.y + 0.5 - p.y;
    const m = Math.hypot(dx, dy);
    if (m < 0.12) p.path.shift();
    else { ix = dx / m; iy = dy / m; }
  }

  const len = Math.hypot(ix, iy) || 1;
  const sprint = state.keys.has("ShiftLeft") || state.keys.has("ShiftRight");
  const sp = (sprint ? 5.4 : 2.7) * dt;
  p.vx = (ix / len) * sp;
  p.vy = (iy / len) * sp;
  if (ix || iy) {
    tryMove(p, p.vx, p.vy);
    p.bob += dt * (sprint ? 14 : 9);
    p.frame = ((p.bob * 0.5) | 0) & 1;
    if (Math.abs(ix) > Math.abs(iy)) p.dir = ix > 0 ? 0 : 2;
    else p.dir = iy > 0 ? 1 : 3;
  } else {
    p.vx = p.vy = 0;
    p.frame = 0;
  }

  p.x = clamp(p.x, 1, WORLD - 2);
  p.y = clamp(p.y, 1, WORLD - 2);
}

function roadish(t) {
  return t === TILE.ROAD || t === TILE.HIGHWAY || t === TILE.BRIDGE || t === TILE.XH || t === TILE.XV;
}

function updateCars(dt) {
  const dirs = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  const { world, player } = state;
  for (const c of state.cars) {
    if (Math.abs(c.x - player.x) > 70 || Math.abs(c.y - player.y) > 70) continue;
    const [dx, dy] = dirs[c.dir];
    const nx = c.x + dx * c.speed * dt;
    const ny = c.y + dy * c.speed * dt;
    const t = world.tileAt(nx, ny);
    if (roadish(t) && !world.occ[(ny | 0) * WORLD + (nx | 0)]) {
      c.x = nx; c.y = ny;
    } else {
      const opts = [];
      for (let d = 0; d < 4; d++) {
        if (d === (c.dir + 2) % 4) continue;
        const tx = (c.x + dirs[d][0]) | 0, ty = (c.y + dirs[d][1]) | 0;
        if (roadish(world.tileAt(tx, ty))) opts.push(d);
      }
      c.dir = opts.length ? opts[(Math.random() * opts.length) | 0] : (c.dir + 1) & 3;
    }
  }
}

function updateNpcs(dt) {
  const { world, player } = state;
  const dirs = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  for (const n of state.npcs) {
    if (Math.abs(n.x - player.x) > 55 || Math.abs(n.y - player.y) > 55) continue;
    n.wait -= dt;
    if (n.wait < 0) {
      n.dir = (Math.random() * 4) | 0;
      n.wait = 1.2 + Math.random() * 2.5;
    }
    const [dx, dy] = dirs[n.dir];
    tryMove(n, dx * 1.15 * dt, dy * 1.15 * dt);
    n.frame = (n.frame + dt * 6) % 2;
  }
}

function updateCam(dt) {
  const p = iso(state.player.x, state.player.y);
  if (state.cam.locked) {
    state.cam.x = lerp(state.cam.x, p.x, 1 - Math.pow(0.001, dt));
    state.cam.y = lerp(state.cam.y, p.y, 1 - Math.pow(0.001, dt));
  }
}

function view() {
  const z = state.cam.z;
  const w = canvas.width / z;
  const h = canvas.height / z;
  return { z, w, h, cx: state.cam.x, cy: state.cam.y };
}

function drawSprite(spr, mapx, mapy, z = 0, alpha = 1) {
  if (!spr) return;
  const s = iso(mapx, mapy, z);
  const v = view();
  const x = Math.round((s.x - v.cx) + v.w / 2 - spr.ax);
  const y = Math.round((s.y - v.cy) + v.h / 2 - spr.ay);
  ctx.globalAlpha = alpha;
  ctx.drawImage(spr.canvas, x, y);
  ctx.globalAlpha = 1;
}

function playerScreenBox() {
  const v = view();
  const s = iso(state.player.x, state.player.y);
  const x = (s.x - v.cx) + v.w / 2;
  const y = (s.y - v.cy) + v.h / 2;
  return { x: x - 10, y: y - 24, w: 20, h: 28 };
}

function sprBox(spr, mapx, mapy) {
  const v = view();
  const s = iso(mapx, mapy);
  const x = (s.x - v.cx) + v.w / 2 - spr.ax;
  const y = (s.y - v.cy) + v.h / 2 - spr.ay;
  return { x, y, w: spr.canvas.width, h: spr.canvas.height };
}

function overlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

function render() {
  const { world, atlas, player } = state;
  const v = view();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#8fb7d4";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.setTransform(v.z, 0, 0, v.z, 0, 0);

  const corners = [
    screenToMap(v.cx - v.w / 2, v.cy - v.h / 2),
    screenToMap(v.cx + v.w / 2, v.cy - v.h / 2),
    screenToMap(v.cx - v.w / 2, v.cy + v.h / 2),
    screenToMap(v.cx + v.w / 2, v.cy + v.h / 2)
  ];
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const c of corners) {
    minX = Math.min(minX, c.x); minY = Math.min(minY, c.y);
    maxX = Math.max(maxX, c.x); maxY = Math.max(maxY, c.y);
  }
  minX = (minX | 0) - 2; minY = (minY | 0) - 2;
  maxX = (maxX | 0) + 4; maxY = (maxY | 0) + 4;

  const cx0 = Math.floor(minX / CHUNK), cy0 = Math.floor(minY / CHUNK);
  const cx1 = Math.floor(maxX / CHUNK), cy1 = Math.floor(maxY / CHUNK);
  for (let cy = cy0; cy <= cy1; cy++) {
    for (let cx = cx0; cx <= cx1; cx++) {
      const ch = getChunk(cx, cy);
      if (!ch) continue;
      const origin = iso(cx * CHUNK, cy * CHUNK);
      const x = Math.round(origin.x - v.cx + v.w / 2 - ch.ox);
      const y = Math.round(origin.y - v.cy + v.h / 2 - ch.oy);
      ctx.drawImage(ch.canvas, x, y);
    }
  }

  if (player.path && player.path.length) {
    ctx.fillStyle = "rgba(232, 195, 106, 0.55)";
    for (const node of player.path) {
      const s = iso(node.x + 0.5, node.y + 0.5);
      const x = (s.x - v.cx) + v.w / 2;
      const y = (s.y - v.cy) + v.h / 2;
      ctx.fillRect(x - 1, y - 1, 2, 2);
    }
  }

  const drawList = [];
  const pb = playerScreenBox();
  const pDepth = player.x + player.y;

  for (const b of world.buildings) {
    if (b.x > maxX || b.y > maxY || b.x + b.w < minX || b.y + b.d < minY) continue;
    const depth = b.x + b.w * 0.55 + b.y + b.d * 0.55;
    drawList.push({ kind: "bld", b, depth });
  }
  for (const pr of world.props) {
    if (pr.x < minX || pr.y < minY || pr.x > maxX || pr.y > maxY) continue;
    drawList.push({ kind: "prop", pr, depth: pr.x + pr.y });
  }
  for (const n of state.npcs) {
    if (n.x < minX || n.y < minY || n.x > maxX || n.y > maxY) continue;
    drawList.push({ kind: "npc", n, depth: n.x + n.y });
  }
  for (const c of state.cars) {
    if (c.x < minX || c.y < minY || c.x > maxX || c.y > maxY) continue;
    drawList.push({ kind: "car", c, depth: c.x + c.y });
  }
  drawList.push({ kind: "player", depth: pDepth });
  drawList.sort((a, b) => a.depth - b.depth);

  for (const item of drawList) {
    if (item.kind === "bld") {
      const spr = item.b.tmpl;
      let alpha = 1;
      if (item.depth > pDepth - 0.2) {
        const box = sprBox(spr, item.b.x, item.b.y);
        if (overlap(box, pb)) alpha = 0.28;
      }
      drawSprite(spr, item.b.x, item.b.y, 0, alpha);
    } else if (item.kind === "prop") {
      const pr = item.pr;
      if (pr.kind === "tree") drawSprite(atlas.trees[pr.v % atlas.trees.length], pr.x, pr.y);
      else if (pr.kind === "lamp") drawSprite(atlas.lamp, pr.x, pr.y);
      else if (pr.kind === "hydrant") drawSprite(atlas.hydrant, pr.x, pr.y);
      else if (pr.kind === "bench") drawSprite(atlas.bench, pr.x, pr.y);
      else if (pr.kind === "fountain") drawSprite(atlas.fountain, pr.x, pr.y);
    } else if (item.kind === "npc") {
      const n = item.n;
      const skin = atlas.people[n.skin];
      const fr = skin[n.dir][n.frame | 0];
      drawSprite(fr, n.x, n.y);
    } else if (item.kind === "car") {
      const c = item.c;
      const spr = atlas.cars[c.color * 4 + c.dir];
      drawSprite(spr, c.x, c.y);
    } else if (item.kind === "player") {
      const ring = iso(player.x, player.y);
      const rx = (ring.x - v.cx) + v.w / 2;
      const ry = (ring.y - v.cy) + v.h / 2;
      ctx.strokeStyle = "#e8c36a";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(rx, ry, 8, 4, 0, 0, Math.PI * 2);
      ctx.stroke();
      const spr = atlas.player[player.dir][player.frame];
      drawSprite(spr, player.x, player.y);
    }
  }

  ctx.setTransform(1, 0, 0, 1, 0, 0);
  const hour = (state.time / 60) % 24;
  let dusk = 0;
  if (hour < 6) dusk = 0.42;
  else if (hour < 8) dusk = lerp(0.42, 0, (hour - 6) / 2);
  else if (hour > 19) dusk = lerp(0, 0.42, Math.min(1, (hour - 19) / 2));
  if (dusk > 0.02) {
    ctx.fillStyle = `rgba(12, 18, 40, ${dusk})`;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }
}

function paintMinimap() {
  const { world, player } = state;
  const w = mini.width, h = mini.height;
  const img = mctx.createImageData(w, h);
  const d = img.data;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const tx = (x / w) * WORLD | 0;
      const ty = (y / h) * WORLD | 0;
      const t = world.tileAt(tx, ty);
      const dist = world.distAt(tx, ty);
      let r = 94, g = 140, b = 80;
      if (t === TILE.WATER) { r = 58; g = 120; b = 168; }
      else if (t === TILE.ROAD || t === TILE.XH || t === TILE.XV || t === TILE.HIGHWAY) { r = 52; g = 56; b = 64; }
      else if (t === TILE.SAND) { r = 210; g = 186; b = 130; }
      else if (t === TILE.PLAZA) { r = 200; g = 190; b = 170; }
      else if (world.occ[ty * WORLD + tx]) {
        if (dist === DIST.DOWNTOWN) { r = 196; g = 92; b = 74; }
        else if (dist === DIST.MARKET) { r = 220; g = 120; b = 90; }
        else if (dist === DIST.IND) { r = 120; g = 118; b = 110; }
        else { r = 180; g = 140; b = 110; }
      } else if (dist === DIST.PARK) { r = 70; g = 140; b = 78; }
      const i = (y * w + x) << 2;
      d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = 255;
    }
  }
  mctx.putImageData(img, 0, 0);
  const px = (player.x / WORLD) * w, py = (player.y / WORLD) * h;
  mctx.fillStyle = "#e8c36a";
  mctx.fillRect(px - 2, py - 2, 4, 4);
  const v = view();
  const c1 = screenToMap(v.cx - v.w / 2, v.cy - v.h / 2);
  const c2 = screenToMap(v.cx + v.w / 2, v.cy + v.h / 2);
  mctx.strokeStyle = "rgba(232,195,106,.85)";
  mctx.strokeRect(
    (c1.x / WORLD) * w, (c1.y / WORLD) * h,
    ((c2.x - c1.x) / WORLD) * w, ((c2.y - c1.y) / WORLD) * h
  );
}

function hud() {
  const p = state.player;
  const dist = DIST_NAME[state.world.distAt(p.x, p.y)];
  document.getElementById("district").textContent = dist;
  document.getElementById("coords").textContent = `${p.x.toFixed(1)} , ${p.y.toFixed(1)}`;
  const minutes = state.time | 0;
  const hh = String(Math.floor(minutes / 60) % 24).padStart(2, "0");
  const mm = String(minutes % 60).padStart(2, "0");
  document.getElementById("tod").textContent = `${hh}:${mm}`;
  document.getElementById("fps").textContent = `${state.fps | 0} FPS`;
}

function loop(ts) {
  if (!state.running) return;
  const dt = Math.min(0.05, (ts - state.last) / 1000 || 0.016);
  state.last = ts;
  state.fps = lerp(state.fps, 1 / Math.max(dt, 0.001), 0.1);
  state.time += dt * 8;
  updatePlayer(dt);
  updateNpcs(dt);
  updateCars(dt);
  updateCam(dt);
  render();
  hud();
  if ((ts / 400 | 0) !== ((ts - dt * 1000) / 400 | 0)) paintMinimap();
  requestAnimationFrame(loop);
}

function canvasToMap(clientX, clientY) {
  const r = canvas.getBoundingClientRect();
  const v = view();
  const sx = (clientX - r.left) / v.z - v.w / 2 + v.cx;
  const sy = (clientY - r.top) / v.z - v.h / 2 + v.cy;
  return screenToMap(sx, sy);
}

function bind() {
  window.addEventListener("keydown", (e) => {
    state.keys.add(e.code);
    if (e.code === "Space") {
      e.preventDefault();
      state.cam.locked = true;
    }
    if (e.code === "KeyM") {
      document.querySelector(".minimap-wrap").classList.toggle("hidden");
    }
  });
  window.addEventListener("keyup", (e) => state.keys.delete(e.code));

  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    state.drag = { on: true, moved: false, lx: e.clientX, ly: e.clientY };
    canvas.classList.add("dragging");
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!state.drag.on) return;
    const dx = e.clientX - state.drag.lx;
    const dy = e.clientY - state.drag.ly;
    if (Math.hypot(dx, dy) > 4) state.drag.moved = true;
    if (state.drag.moved) {
      state.cam.locked = false;
      state.cam.x -= dx / state.cam.z;
      state.cam.y -= dy / state.cam.z;
    }
    state.drag.lx = e.clientX;
    state.drag.ly = e.clientY;
  });
  canvas.addEventListener("pointerup", (e) => {
    canvas.classList.remove("dragging");
    if (state.drag.on && !state.drag.moved) {
      const m = canvasToMap(e.clientX, e.clientY);
      const tx = m.x | 0, ty = m.y | 0;
      const b = state.world.buildings.find((b) =>
        tx >= b.x && ty >= b.y && tx < b.x + b.w && ty < b.y + b.d
      );
      const panel = document.getElementById("inspect");
      if (b) {
        panel.classList.remove("hidden");
        panel.innerHTML = `<h3>${b.name}</h3><p>${DIST_NAME[b.district]} · ${b.tmpl.floors} floors · lot ${b.w}×${b.d}</p><div class="chip">Rooftop visible from every heading</div>`;
      } else {
        panel.classList.add("hidden");
        if (!state.world.blocked(tx, ty)) {
          const path = astar(state.world, state.player.x, state.player.y, tx, ty);
          state.player.path = path;
          state.cam.locked = true;
        }
      }
    }
    state.drag.on = false;
  });
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const next = clamp(state.cam.z * (e.deltaY > 0 ? 0.92 : 1.08), 1.15, 3.6);
    state.cam.z = next;
  }, { passive: false });
}

async function boot() {
  resize();
  window.addEventListener("resize", resize);
  setLoad(0.05, "Mixing pigment…");
  await new Promise((r) => requestAnimationFrame(r));
  const atlas = buildAtlas((p, msg) => setLoad(0.08 + p * 0.55, msg));
  state.atlas = atlas;
  setLoad(0.7, "Surveying the basin…");
  await new Promise((r) => requestAnimationFrame(r));
  state.world = generateWorld(atlas, 319);
  state.player.x = state.world.spawnX;
  state.player.y = state.world.spawnY;
  const s = iso(state.player.x, state.player.y);
  state.cam.x = s.x; state.cam.y = s.y;
  setLoad(0.84, "Caching streets…");
  await new Promise((r) => requestAnimationFrame(r));
  const pcx = Math.floor(state.player.x / CHUNK);
  const pcy = Math.floor(state.player.y / CHUNK);
  for (let y = pcy - 3; y <= pcy + 3; y++) {
    for (let x = pcx - 3; x <= pcx + 3; x++) getChunk(x, y);
  }
  spawnActors();
  paintMinimap();
  setLoad(1, "Gates open");
  await new Promise((r) => setTimeout(r, 220));
  document.getElementById("loading").classList.add("hidden");
  bind();
  document.getElementById("enter-btn").addEventListener("click", () => {
    document.getElementById("title-screen").classList.add("fade");
    setTimeout(() => document.getElementById("title-screen").classList.add("hidden"), 560);
    document.getElementById("hud").classList.remove("hidden");
    state.running = true;
    state.last = performance.now();
    requestAnimationFrame(loop);
  });
}

boot();
