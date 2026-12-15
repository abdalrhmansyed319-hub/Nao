"""fx.py — crack-growth overlay (T13), dust motes, falling mug, handheld shake helpers."""
from __future__ import annotations
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .gfx import hex_rgb, over_centered, over, solid_sprite, scale_sprite, rotate_sprite
from .easing import prog, EASE, clamp01, lerp, noise1


class Crack:
    """One crack burst: 8–14 jagged branches growing from an impact point + ballistic debris chips."""

    def __init__(self, x, y, at, branches=11, seed=7):
        self.x, self.y, self.at, self.branches, self.seed = x, y, at, branches, seed
        rng = np.random.default_rng(seed)
        self.lines = []   # list of (points[(x,y)], birth_delay)
        cx, cy = x, y
        for b in range(branches):
            ang = (b / branches) * math.tau + float(rng.uniform(-0.22, 0.22))
            n = int(rng.integers(4, 8))
            pts = [(cx, cy)]
            px, py = cx, cy
            a = ang
            for k in range(n):
                step = float(rng.uniform(0.035, 0.085)) * (1.0 - k * 0.07)
                a += float(rng.uniform(-0.55, 0.55))
                px += math.cos(a) * step
                py += math.sin(a) * step * 0.72
                pts.append((px, py))
            self.lines.append((pts, b * 0.012))
            # sub-branch
            if rng.random() < 0.45 and len(pts) > 3:
                j = int(rng.integers(2, len(pts)))
                sx, sy = pts[j]
                sa = a + float(rng.uniform(-1.1, 1.1))
                sp2 = [(sx, sy)]
                qx, qy = sx, sy
                for k in range(3):
                    sa += float(rng.uniform(-0.5, 0.5))
                    qx += math.cos(sa) * 0.032
                    qy += math.sin(sa) * 0.032 * 0.72
                    sp2.append((qx, qy))
                self.lines.append((sp2, b * 0.012 + 0.22))
        # debris chips: spawn at at+0.2 s, ballistic
        self.chips = []
        for c in range(18):
            a = float(rng.uniform(0, math.tau))
            v = float(rng.uniform(0.25, 0.85))
            self.chips.append(dict(vx=math.cos(a) * v * 0.5, vy=math.sin(a) * v * 0.35 - 0.15,
                                   size=float(rng.uniform(4, 11)), rot=float(rng.uniform(0, 360)),
                                   vr=float(rng.uniform(-360, 360)), delay=float(rng.uniform(0, 0.28)),
                                   tone=float(rng.uniform(0.78, 1.1)), shape=int(rng.integers(0, 3))))

    def draw(self, frame: np.ndarray, t_local: float):
        """Draw cracks that started at self.at (seconds from shot start)."""
        age = t_local - self.at
        if age < 0:
            return
        h, w = frame.shape[:2]
        grow = prog(age, 0.0, 0.95, EASE['outExpo'])
        layer = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(layer)
        ink = hex_rgb('#2B1B2B')
        for pts, delay in self.lines:
            g = clamp01((grow - delay) / max(0.2, 1.0 - delay)) if delay > 0 else grow
            if g <= 0:
                continue
            total = len(pts) - 1
            nfull = int(g * total)
            partial = (g * total) - nfull
            draw_pts = [(pts[i][0] * w, pts[i][1] * h) for i in range(nfull + 1)]
            if nfull < total and partial > 0:
                a, b = pts[nfull], pts[nfull + 1]
                draw_pts.append(((a[0] + (b[0] - a[0]) * partial) * w, (a[1] + (b[1] - a[1]) * partial) * h))
            if len(draw_pts) >= 2:
                d.line(draw_pts, fill=255, width=4, joint='curve')
                # small branch tip
                ex, ey = draw_pts[-1]
                d.ellipse([ex - 3, ey - 3, ex + 3, ey + 3], fill=255)
        la = np.asarray(layer, dtype=np.float32) / 255.0
        # soft dark halo + ink core
        from scipy.ndimage import gaussian_filter
        halo = gaussian_filter(la, 1.8) * 0.35
        a = np.clip(np.maximum(la * 0.95, halo), 0, 1)
        frame[:] = frame * (1 - a[..., None] * 0.9) + ink[None, None, :] * a[..., None] * 0.9

        # debris chips
        age_c = age - 0.2
        if age_c > 0:
            for ch in self.chips:
                tc = age_c - ch['delay']
                if tc <= 0:
                    continue
                # pseudo-physics: fast decel (slow-mo feel) — position saturates gently
                tau = 1.0 - math.exp(-tc * 1.6)
                px = (self.x + ch['vx'] * tau * 0.72) * w
                py = (self.y + ch['vy'] * tau * 0.72 + 0.20 * tc * tc) * h
                s = int(ch['size'])
                if s < 2 or px < -20 or px > w + 20 or py < -20 or py > h + 20:
                    continue
                ang = ch['rot'] + ch['vr'] * tc
                col = np.array([0.79, 0.545, 0.333]) * ch['tone'] * (1 - 0.35 * clamp01(tc * 0.4))
                pts = self._chip_poly(s, ch['shape'], ang)
                xs = [p[0] + px for p in pts]; ys = [p[1] + py for p in pts]
                x0, x1 = max(0, int(min(xs))), min(w, int(max(xs)) + 1)
                y0, y1 = max(0, int(min(ys))), min(h, int(max(ys)) + 1)
                if x1 <= x0 or y1 <= y0:
                    continue
                mask_img = Image.new('L', (x1 - x0, y1 - y0), 0)
                md = ImageDraw.Draw(mask_img)
                md.polygon([(p[0] + px - x0, p[1] + py - y0) for p in pts], fill=255)
                m = np.asarray(mask_img, dtype=np.float32) / 255.0 * 0.95
                reg = frame[y0:y1, x0:x1]
                reg[:] = reg * (1 - m[..., None]) + col[None, None, :] * m[..., None]

    @staticmethod
    def _chip_poly(s, shape, ang):
        if shape == 0:
            p = [(-s, -s * 0.5), (s * 0.8, -s * 0.8), (s, s * 0.6), (-s * 0.4, s * 0.9)]
        elif shape == 1:
            p = [(-s, 0), (0, -s * 0.8), (s, 0), (0, s * 0.8)]
        else:
            p = [(-s * 0.9, -s * 0.7), (s, -s * 0.2), (s * 0.5, s * 0.9), (-s * 0.7, s * 0.5)]
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        return [(x * c - y * sn, x * sn + y * c) for x, y in p]


def draw_dust(frame: np.ndarray, seed: int, t: float, count=26, intensity=1.0, warm=(1.0, 0.86, 0.62)):
    """Soft floating dust motes (bokeh-ish) drifting slowly."""
    h, w = frame.shape[:2]
    rng = np.random.default_rng(seed)
    for i in range(count):
        bx = rng.uniform(0, 1); by = rng.uniform(0, 1)
        r = rng.uniform(1.2, 4.2)
        phase = rng.uniform(0, math.tau)
        sp = rng.uniform(0.3, 0.9)
        x = (bx + 0.015 * math.sin(t * 0.25 * sp + phase) + t * 0.004 * sp) % 1.0 * w
        y = (by + 0.02 * math.sin(t * 0.18 * sp + phase * 2.0) - t * 0.003 * sp) % 1.0 * h
        tw = 0.55 + 0.45 * math.sin(t * 0.9 * sp + phase)
        a = 0.22 * tw * intensity
        size = int(r * 2 + 3)
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / r
        m = np.clip(1 - d, 0, 1) ** 2.2 * a
        x0, y0 = int(x) - size // 2, int(y) - size // 2
        if x0 < 0 or y0 < 0 or x0 + size >= w or y0 + size >= h:
            continue
        reg = frame[y0:y0 + size, x0:x0 + size]
        reg[:] = reg * (1 - m[..., None]) + np.array(warm, np.float32)[None, None, :] * m[..., None]


def mug_sprite(px_w=260) -> np.ndarray:
    """Procedural glossy red mug cutout (RGBA, premultiplied) with handle & coffee."""
    w, h = px_w, int(px_w * 1.12)
    ss = 3
    W, H = w * ss, h * ss
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = W * 0.44
    body_w = W * 0.50
    top = H * 0.16
    bot = H * 0.92
    # handle (ring on the right)
    hx0, hy0, hx1, hy1 = cx + body_w * 0.38, top + (bot - top) * 0.18, cx + body_w * 1.02, top + (bot - top) * 0.74
    d.rounded_rectangle([hx0, hy0, hx1, hy1], radius=(hy1 - hy0) * 0.48, fill=(150, 22, 28, 255))
    d.rounded_rectangle([hx0 + W * 0.045, hy0 + (hy1 - hy0) * 0.2, hx1 - W * 0.045, hy1 - (hy1 - hy0) * 0.2], radius=(hy1 - hy0) * 0.34, fill=(0, 0, 0, 0))
    # body (slightly tapered rounded rect)
    d.rounded_rectangle([cx - body_w / 2, top, cx + body_w / 2, bot], radius=W * 0.05, fill=(155, 24, 30, 255))
    # shading highlight band (left) and core shadow (right)
    hl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(hl)
    dh.rounded_rectangle([cx - body_w * 0.40, top + (bot - top) * 0.08, cx - body_w * 0.18, bot - (bot - top) * 0.10], radius=W * 0.04, fill=(255, 120, 100, 120))
    hl = hl.filter(ImageFilter.GaussianBlur(W * 0.03))
    img.alpha_composite(hl)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle([cx + body_w * 0.18, top + 2, cx + body_w * 0.5, bot], radius=W * 0.04, fill=(60, 8, 12, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(W * 0.035))
    img.alpha_composite(sh)
    # rim ellipse (cream ring + dark coffee)
    d = ImageDraw.Draw(img)
    rim_box = [cx - body_w / 2, top - H * 0.075, cx + body_w / 2, top + H * 0.075]
    d.ellipse(rim_box, fill=(200, 60, 50, 255))
    d.ellipse([rim_box[0] + W * 0.022, rim_box[1] + H * 0.018, rim_box[2] - W * 0.022, rim_box[3] - H * 0.018], fill=(60, 26, 18, 255))
    # coffee sheen
    d.ellipse([rim_box[0] + W * 0.06, rim_box[1] + H * 0.03, rim_box[0] + W * 0.16, rim_box[1] + H * 0.055], fill=(160, 110, 70, 160))
    out = np.asarray(img.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255.0
    out[..., :3] *= out[..., 3:4]
    return out


def composite_mug(frame: np.ndarray, t: float, keys, base_layout='room'):
    """Composite the falling mug at slow-mo progress defined by keys [(t,x,y,rot,scale)]."""
    if t < keys[0][0]:
        return
    if t >= keys[-1][0]:
        x, y, rot, sc = keys[-1][1:]
    else:
        for i in range(len(keys) - 1):
            a, b = keys[i], keys[i + 1]
            if a[0] <= t <= b[0]:
                p = (t - a[0]) / (b[0] - a[0])
                # slow-mo gravity: ease-in
                pe = p * p * (1.6 - 0.6 * p)
                x = lerp(a[1], b[1], pe); y = lerp(a[2], b[2], pe)
                rot = lerp(a[3], b[3], pe); sc = lerp(a[4], b[4], pe)
                break
    sp = mug_sprite(int(240 * sc / 0.35))
    # soft contact shadow on the desk when close to landing
    if y > 0.36:
        k = clamp01((y - 0.36) / 0.16)
        h, w = frame.shape[:2]
        cx, cy = int(x * w + sp.shape[1] * 0.06), int((y + 0.155) * h)
        rx, ry = int(sp.shape[1] * 0.55 * (0.6 + 0.4 * k)), int(sp.shape[0] * 0.10 * (0.6 + 0.4 * k))
        yy, xx = np.mgrid[-ry:ry + 1, -rx:rx + 1].astype(np.float32)
        d = (xx / rx) ** 2 + (yy / ry) ** 2
        m = np.clip(1 - d, 0, 1) ** 1.2 * 0.42 * k
        x0, y0 = cx - rx, cy - ry
        if x0 >= 0 and y0 >= 0 and x0 + 2 * rx + 1 < w and y0 + 2 * ry + 1 < h:
            reg = frame[y0:y0 + 2 * ry + 1, x0:x0 + 2 * rx + 1]
            reg *= (1 - m[..., None] * 0.8)
    sp_r = rotate_sprite(sp, rot)
    over_centered(frame, sp_r, x * frame.shape[1], y * frame.shape[0])

