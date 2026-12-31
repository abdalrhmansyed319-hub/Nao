"""characters.py — the signature "3D lit body + flat 2D painted face" hero and friend.

Everything is drawn analytically into a premultiplied RGBA float32 sprite (no external
drawing libs): sphere-shaded cream head, aubergine outline ring, faceted hair shards,
knit egg-shaped sweater (AI-painted knit texture), orange collar, thin dark tube limbs,
glossy black sphere hands with amber glints, and a flat hand-painted face whose
expression is a pure function of (expression, mouth, blink).
"""
from __future__ import annotations
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .gfx import hex_rgb, solid_sprite
from .easing import clamp01, lerp

ASSETS = Path(__file__).resolve().parents[2] / 'assets'
PX = 360.0  # pixels per world unit at sprite scale 1.0

COL = dict(
    head='#F7EFE4', head_sh='#C9A183', head_warm='#FFD9A8', outline='#2B1B2B',
    hair='#4A2B1A', hair_hi='#6A4128', ink='#1A0F14',
    sweater='#4F7A2E', collar='#F2A06A', hand='#0E0A0F', glint='#FFB347',
    friend_hair='#B8321F', friend_hair_hi='#D9503A', friend_sweater='#D9702B', friend_collar='#F7D9B5',
    blush='#F4A09A',
)


@lru_cache(maxsize=4)
def _tex(name: str, size=384) -> np.ndarray:
    im = Image.open(ASSETS / 'tex' / name).convert('RGB').resize((size, size), Image.LANCZOS)
    return (np.asarray(im, dtype=np.float32) / 255.0).copy()


def _alpha_shape(H, W, fn):
    """Evaluate an implicit function on the pixel grid. fn(X, Y) -> signed distance-ish (<=0 inside)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return fn(xx, yy)


def _smooth_inside(sd: np.ndarray, aa=1.2):
    return np.clip(0.5 - sd / aa, 0, 1)


def _seg_dist(xx, yy, ax, ay, bx, by):
    """Unsigned distance from points to segment AB."""
    pax, pay = xx - ax, yy - ay
    bax, bay = bx - ax, by - ay
    h = np.clip((pax * bax + pay * bay) / max(bax * bax + bay * bay, 1e-6), 0, 1)
    dx = pax - bax * h
    dy = pay - bay * h
    return np.sqrt(dx * dx + dy * dy)


class Sprite:
    """Premultiplied RGBA float32 canvas with simple analytic composite ops."""

    def __init__(self, w, h):
        self.w, self.h = int(w), int(h)
        self.rgba = np.zeros((self.h, self.w, 4), dtype=np.float32)
        self.yy, self.xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)

    def paint(self, mask: np.ndarray, color, alpha=1.0, shade=None):
        """Composite a flat/premultiplied colour through mask (0..1). shade: optional (H,W) multiplier."""
        if mask is None:
            return
        m = np.clip(mask * alpha, 0, 1)
        c = hex_rgb(color) if isinstance(color, str) else np.asarray(color, dtype=np.float32)
        if c.ndim == 1:
            if c.shape[0] == 3:
                src_rgb = c[None, None, :] * m[..., None]
            else:
                src_rgb = c[None, None, :3] * m[..., None]
        else:
            src_rgb = c[..., :3] * m[..., None]
        if shade is not None:
            src_rgb = src_rgb * shade[..., None]
        self._blend(src_rgb, m)

    def paint_rgb(self, rgb: np.ndarray, mask: np.ndarray, alpha=1.0):
        m = np.clip(mask * alpha, 0, 1)
        self._blend(rgb * m[..., None], m)

    def _blend(self, src_premult_rgb, a):
        dst = self.rgba
        inv = (1.0 - a)[..., None]
        dst[..., :3] = dst[..., :3] * inv + src_premult_rgb
        dst[..., 3:4] = dst[..., 3:4] * inv + a[..., None]


def _sphere_shade(nx, ny, nz, light=(-0.42, 0.62, 0.66), base='#F7EFE4', shadow='#C9A183', warm='#FFD9A8'):
    """Return (rgb_array, mask, curve) for a shaded sphere cap."""
    L = np.asarray(light, dtype=np.float32)
    L /= np.linalg.norm(L)
    d = nx * L[0] + ny * L[1] + nz * L[2]
    lit = np.clip(d * 0.5 + 0.5, 0, 1)
    base_c = hex_rgb(base) if isinstance(base, str) else np.asarray(base, dtype=np.float32)
    sh_c = hex_rgb(shadow)
    warm_c = hex_rgb(warm)
    # soft terminator
    k = np.clip((lit - 0.18) / 0.72, 0, 1) ** 0.85
    rgb = sh_c[None, None, :] * (1 - k[..., None]) + base_c[None, None, :] * k[..., None]
    # warm bounce from below-right
    bounce = np.clip((-nx * 0.35 + ny * -0.55 + nz * 0.25), 0, 1) * 0.16
    rgb = rgb + warm_c[None, None, :] * bounce[..., None]
    # specular dot
    return rgb, lit


def _hair_polygons(rng_seed=3, style='hero', R=1.0, yaw_deg=0.0, cx=0.0, cy=0.0):
    """Chunky faceted hair shards around the top arc of the head (returns list of polys in unit space)."""
    rng = np.random.default_rng(rng_seed)
    polys = []
    if style == 'hero':
        # fringe + top shards
        n = 11
        for i in range(n):
            a = math.radians(-168 + i * (156 / (n - 1)) + 6)  # from left-lower over the top to right
            a += float(rng.uniform(-3, 3))
            bx = cx + math.cos(a) * R * 0.93
            by = cy + math.sin(a) * R * 0.93
            tip_len = float(rng.uniform(0.10, 0.30)) + (0.10 if -2 < i - n / 2 < 2 else 0)
            tip_a = a + float(rng.uniform(-0.25, 0.25)) + (0.0 if i < n / 2 else 0.0)
            tx = bx + math.cos(tip_a) * R * 0.36 * tip_len * 4.0
            ty = by + math.sin(tip_a) * R * 0.36 * tip_len * 4.0
            # base width perpendicular
            w = R * 0.20
            px_, py_ = -math.sin(a), math.cos(a)
            p1 = (bx + px_ * w + math.cos(a) * -R * 0.10, by + py_ * w + math.sin(a) * -R * 0.10)
            p2 = (bx - px_ * w + math.cos(a) * -R * 0.10, by - py_ * w + math.sin(a) * -R * 0.10)
            polys.append([p1, (tx, ty), p2])
        # side burns
        for s in (-1, 1):
            a = math.radians(196 if s < 0 else -16)
            bx = cx + math.cos(a) * R * 0.96
            by = cy + math.sin(a) * R * 0.96
            polys.append([(bx - R * 0.10, by), (bx + R * 0.06, by + R * 0.34), (bx + R * 0.16, by - R * 0.04)])
    else:
        # long straight hair: cap + two long side locks (polygons)
        n = 9
        for i in range(n):
            a = math.radians(-176 + i * (172 / (n - 1)))
            bx = cx + math.cos(a) * R * 1.0
            by = cy + math.sin(a) * R * 1.0
            w = R * 0.18
            tx = bx + math.cos(a) * R * 0.10
            ty = by + math.sin(a) * R * 0.10
            px_, py_ = -math.sin(a), math.cos(a)
            polys.append([(bx + px_ * w, by + py_ * w), (tx, ty), (bx - px_ * w, by - py_ * w)])
        # long left & right locks
        polys.append([(cx - R * 1.05, cy + R * 0.25), (cx - R * 0.72, cy + R * 0.1), (cx - R * 0.62, cy - R * 1.55), (cx - R * 0.95, cy - R * 1.35)])
        polys.append([(cx + R * 1.05, cy + R * 0.25), (cx + R * 0.72, cy + R * 0.1), (cx + R * 0.62, cy - R * 1.55), (cx + R * 0.95, cy - R * 1.35)])
        # fringe pieces
        for k in range(3):
            a = math.radians(120 - k * 28)
            bx = cx + math.cos(a) * R * 0.85
            by = cy + math.sin(a) * R * 0.85
            polys.append([(bx - R * 0.16, by), (bx + R * 0.05, by - R * 0.30), (bx + R * 0.20, by + R * 0.02)])
    return polys


def _draw_polys(H, W, polys, to_px, ss=2):
    """Rasterise unit-space polygons into an alpha mask with supersampling."""
    big = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(big)
    for poly in polys:
        pts = [tuple(v * ss for v in to_px(x, y)) for (x, y) in poly]
        d.polygon(pts, fill=255)
    big = big.resize((W, H), Image.LANCZOS)
    return np.asarray(big, dtype=np.float32) / 255.0


# ------------------------------------------------------------------ face
def _stroke_curve(sprite: Sprite, pts, width, color, alpha=1.0):
    """Round-capped thick polyline through pts (already in px)."""
    xx, yy = sprite.xx, sprite.yy
    d = np.full((sprite.h, sprite.w), 1e9, dtype=np.float32)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, _seg_dist(xx, yy, ax, ay, bx, by))
    m = np.clip((width / 2 + 0.8 - d) / 1.4, 0, 1)
    sprite.paint(m, color, alpha)


def _ellipse_mask(sprite: Sprite, cx, cy, rx, ry, rot=0.0):
    xx, yy = sprite.xx, sprite.yy
    dx, dy = xx - cx, yy - cy
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        dx, dy = dx * c + dy * s, -dx * s + dy * c
    v = np.sqrt((dx / max(rx, 0.01)) ** 2 + (dy / max(ry, 0.01)) ** 2)
    # approx distance in px
    sd = (v - 1.0) * min(rx, ry)
    return np.clip(0.5 - sd / 1.3, 0, 1)


def _draw_face(sp: Sprite, cx, cy, R, expression='neutral', mouth_open=0.0, blink=False,
               yaw=0.0, look=(0.0, 0.0), style='hero'):
    """Flat 2D painted face projected onto the sphere at (cx, cy) radius R.
    yaw: radians, negative = facing screen-left; foreshortens x by cos(yaw)."""
    ink = COL['ink']
    cyaw = math.cos(yaw)
    syaw = math.sin(yaw)
    f = 0.62 + 0.38 * abs(cyaw)          # horizontal foreshortening (min 0.62 so it stays readable)
    if cyaw < 0:
        f = 0.62 + 0.38 * abs(cyaw)
    fcx = cx + R * syaw * 0.74            # face centre shifts toward the facing edge
    fcy = cy + R * 0.06 + look[1] * R * 0.35
    # eye / brow / mouth anchor offsets (unit = R)
    eye_dx = 0.40 * f * (1.0 if cyaw >= 0 else 1.0)
    eye_y = fcy - R * 0.10 + look[0] * 0.0
    brow_y = fcy - R * 0.40
    mouth_y = fcy + R * 0.44
    lw = max(2.0, R * 0.062)  # ink line width

    # --- brows ---------------------------------------------------------
    def brow(side, tilt, lift=0.0, thick=1.0, arch=0.05):
        # side -1 = screen-left eye, +1 = screen-right
        ex = fcx + side * eye_dx
        by = brow_y - lift * R
        L = R * 0.27 * f
        w = lw * 1.75 * thick
        pts = []
        # outer end slightly lower/higher by tilt
        outer_tilt = tilt * (1.0 if side < 0 else -1.0) * R * 0.13
        p0 = (ex - L, by + outer_tilt)
        p1 = (ex, by - R * arch * 2.2)
        p2 = (ex + L, by - outer_tilt * 0.35)
        for t in np.linspace(0, 1, 9):
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        _stroke_curve(sp, pts, w, ink)

    def ring_eye(side, rx=0.155, ry=0.185, pupil=0.062, lift=0.0):
        ex = fcx + side * eye_dx
        ey = eye_y - lift * R
        rx_px, ry_px = R * rx * f, R * ry
        m = _ellipse_mask(sp, ex, ey, rx_px, ry_px)
        sp.paint(m, '#FFFFFF')
        # ink ring
        ring = _ellipse_mask(sp, ex, ey, rx_px, ry_px) - _ellipse_mask(sp, ex, ey, rx_px - lw * 0.72, ry_px - lw * 0.72)
        sp.paint(np.clip(ring, 0, 1), ink)
        # pupil (shifted by look)
        px_, py_ = ex + look[0] * rx_px * 0.35 + R * 0.012, ey + R * 0.02 + look[1] * ry_px * 0.3
        sp.paint(_ellipse_mask(sp, px_, py_, R * pupil * f, R * pupil), ink)
        # highlight
        sp.paint(_ellipse_mask(sp, px_ + R * 0.022, py_ - R * 0.024, R * pupil * 0.32, R * pupil * 0.32), '#FFFFFF')

    def lidded_eye(side, drop=0.4, lift=0.0):
        ex = fcx + side * eye_dx
        ey = eye_y - lift * R
        rx_px, ry_px = R * 0.165 * f, R * 0.16
        m = _ellipse_mask(sp, ex, ey + ry_px * 0.35, rx_px, ry_px)
        sp.paint(m, '#FFFFFF')
        # pupil peeking under the lid
        sp.paint(_ellipse_mask(sp, ex + R * 0.02 + look[0] * rx_px * 0.3, ey + ry_px * 0.5, R * 0.052 * f, R * 0.052), ink)
        # heavy flat lid line
        y_lid = ey - ry_px * (0.15 + drop * 0.5)
        half = rx_px * 1.12
        _stroke_curve(sp, [(ex - half, y_lid), (ex, y_lid + R * 0.012), (ex + half, y_lid)], lw * 2.1, ink)

    def closed_eye(side, lift=0.0):
        ex = fcx + side * eye_dx
        ey = eye_y - lift * R
        rx_px = R * 0.16 * f
        pts = [(ex - rx_px, ey), (ex - rx_px * 0.4, ey + R * 0.045), (ex + rx_px * 0.4, ey + R * 0.045), (ex + rx_px, ey)]
        _stroke_curve(sp, pts, lw * 1.9, ink)

    def happy_eye(side):
        ex = fcx + side * eye_dx
        ey = eye_y + R * 0.03
        rx_px = R * 0.16 * f
        pts = [(ex - rx_px, ey + R * 0.04), (ex, ey - R * 0.075), (ex + rx_px, ey + R * 0.04)]
        _stroke_curve(sp, pts, lw * 1.9, ink)

    def mouth(kind, open_amt=0.0):
        mx, my = fcx, mouth_y
        w = R * 0.16 * f
        if kind == 'dot':
            sp.paint(_ellipse_mask(sp, mx + R * 0.02, my, R * 0.055, R * 0.035, 0.3), ink)
        elif kind == 'flat':
            _stroke_curve(sp, [(mx - w, my), (mx + w, my)], lw * 1.5, ink)
        elif kind == 'smile':
            pts = [(mx - w, my - R * 0.03), (mx, my + R * 0.07), (mx + w, my - R * 0.03)]
            _stroke_curve(sp, pts, lw * 1.6, ink)
        elif kind == 'smirk':
            pts = [(mx - w, my + R * 0.01), (mx, my + R * 0.055), (mx + w * 0.9, my - R * 0.045)]
            _stroke_curve(sp, pts, lw * 1.6, ink)
        elif kind == 'frown':
            pts = [(mx - w * 0.9, my + R * 0.05), (mx, my - R * 0.03), (mx + w * 0.9, my + R * 0.05)]
            _stroke_curve(sp, pts, lw * 1.6, ink)
        elif kind == 'o':
            sp.paint(_ellipse_mask(sp, mx, my + R * 0.01, R * 0.062 * f, R * 0.085), ink)
        elif kind == 'open':
            ry = R * (0.045 + 0.085 * open_amt)
            rx = R * (0.085 + 0.03 * open_amt) * f
            sp.paint(_ellipse_mask(sp, mx, my + R * 0.01, rx, ry), ink)
            # little tongue/highlight when wide open
            if open_amt > 0.45:
                sp.paint(_ellipse_mask(sp, mx, my + ry * 0.35, rx * 0.55, ry * 0.32), '#7A2E2E')

    # expression switch
    if expression == 'shock':
        brow(-1, -0.6, lift=0.14); brow(1, -0.6, lift=0.14)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1, rx=0.175, ry=0.205, pupil=0.055); ring_eye(1, rx=0.175, ry=0.205, pupil=0.055)
        mouth('o' if mouth_open < 0.3 else 'open', mouth_open)
    elif expression == 'worried':
        brow(-1, 0.65, lift=0.02, thick=0.9); brow(1, 0.65, lift=0.02, thick=0.9)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1, rx=0.15, ry=0.17, pupil=0.07); ring_eye(1, rx=0.15, ry=0.17, pupil=0.07)
        mouth('frown')
    elif expression == 'angry':
        brow(-1, -0.8, lift=0.06, thick=1.1); brow(1, -0.8, lift=0.06, thick=1.1)
        lidded_eye(-1, drop=0.35); lidded_eye(1, drop=0.35)
        mouth('flat')
    elif expression == 'happy':
        brow(-1, 0.25, lift=0.08); brow(1, 0.25, lift=0.08)
        happy_eye(-1); happy_eye(1)
        mouth('smile')
    elif expression == 'smug':
        brow(-1, -0.15, lift=0.02); brow(1, -0.5, lift=0.10)
        if blink: closed_eye(-1); closed_eye(1)
        else: lidded_eye(-1, drop=0.25); lidded_eye(1, drop=0.38)
        mouth('smirk')
    elif expression == 'sleepy':
        brow(-1, 0.15, lift=0.02); brow(1, 0.15, lift=0.02)
        if blink: closed_eye(-1); closed_eye(1)
        else: lidded_eye(-1, drop=0.62); lidded_eye(1, drop=0.62)
        mouth('dot' if mouth_open < 0.15 else 'open')
    elif expression == 'talk':
        brow(-1, -0.15, lift=0.06); brow(1, -0.15, lift=0.06)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1, rx=0.15, ry=0.175, pupil=0.06); ring_eye(1, rx=0.15, ry=0.175, pupil=0.06)
        mouth('open', max(0.15, mouth_open))
    else:  # neutral
        brow(-1, 0.1); brow(1, 0.1)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1); ring_eye(1)
        mouth('flat' if mouth_open < 0.15 else 'open', mouth_open)

    if style == 'friend':
        # blush circles + lashes
        for side in (-1, 1):
            ex = fcx + side * eye_dx
            sp.paint(_ellipse_mask(sp, ex - side * R * 0.02, eye_y + R * 0.26, R * 0.115 * f, R * 0.075), COL['blush'], 0.55)
            for k in range(3):
                lx = ex + side * R * (0.16 + 0.01 * k)
                _stroke_curve(sp, [(lx, eye_y - R * 0.12), (lx + side * R * 0.055, eye_y - R * (0.20 + 0.02 * k))], lw * 0.9, ink)


# ------------------------------------------------------------------ full character
def render_character(style='hero', pose='sit', expression='neutral', mouth=0.0, blink=False,
                     yaw_deg=0.0, look=(0.0, 0.0), hand_l=None, hand_r=None, crisis=0.0,
                     sprite_scale=1.0, noise_seed=3):
    """Draw the character sprite.

    Returns dict(sprite=np.float32 RGBA premult, anchor=(ax, ay), height_px, width_px, head_px)
    The anchor is the sprite-local pixel of the character's 'root' point:
      pose 'sit'  -> seat contact point (bottom of the body)
      pose 'stand'-> ground point between the feet
    """
    R = 0.62  # head radius in units
    PXl = PX * sprite_scale
    yaw = math.radians(yaw_deg)
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    face_dir = -1 if yaw < -0.05 else (1 if yaw > 0.05 else 0)  # screen direction the character faces
    fwd = abs(syaw)  # how much forward (screen-x) offset legs/arms get

    if pose == 'sit':
        body_bot = 0.06
        body_h = 1.22
        body_cx = 0.0
        body_cy = body_bot + body_h / 2
        head_cy = body_bot + body_h + R * 0.74
        sh_y = body_bot + body_h * 0.80
        sh_x = 0.40
        hip_y = body_bot + 0.16
        leg_fwd = 0.42 * fwd * math.copysign(1, syaw if syaw != 0 else 1)
        knee_y = hip_y - 0.42
        foot_y = hip_y - 0.98
    else:
        body_bot = 0.52
        body_h = 1.24
        body_cx = 0.0
        body_cy = body_bot + body_h / 2
        head_cy = body_bot + body_h + R * 0.74
        sh_y = body_bot + body_h * 0.80
        sh_x = 0.40
        hip_y = body_bot + 0.10
        leg_fwd = 0.10 * fwd * math.copysign(1, syaw if syaw != 0 else 1)
        knee_y = hip_y - 0.34
        foot_y = 0.06

    head_cx = body_cx + syaw * 0.14
    # default hands
    if hand_l is None:
        hand_l = (-sh_x - 0.22, sh_y - 0.55) if pose == 'stand' else (-sh_x - 0.16, sh_y - 0.42)
    if hand_r is None:
        hand_r = (sh_x + 0.22, sh_y - 0.55) if pose == 'stand' else (sh_x + 0.16, sh_y - 0.42)

    top = head_cy + R * 1.42
    bottom = min(0.0 if pose == 'stand' else foot_y - 0.1, foot_y - 0.1)
    left = -1.25
    right = 1.25
    W = int((right - left) * PXl) + 40
    H = int((top - bottom) * PXl) + 40
    ox = (0 - left) * PXl + 20
    oy = (top - 0) * PXl + 20  # pixel y of unit y=0 (anchor line)

    def to_px(x, y):
        return (ox + x * PXl, oy - y * PXl)

    sp = Sprite(W, H)
    xx, yy = sp.xx, sp.yy
    U = lambda x, y: ((xx - ox) / PXl, (oy - yy) / PXl)  # pixel -> unit

    # ---------- legs (behind body) ----------
    limb_core = COL['outline']
    tube_w = 0.115 * PXl
    for side in (-1, 1):
        hx_ = side * 0.19
        if pose == 'sit':
            kx = hx_ + leg_fwd
            fx_ = hx_ + leg_fwd * 0.85
            pts = [to_px(hx_, hip_y), to_px((hx_ + kx) / 2, (hip_y + knee_y) / 2 + 0.02), to_px(kx, knee_y), to_px(fx_, foot_y)]
        else:
            pts = [to_px(hx_, hip_y), to_px(hx_ + leg_fwd * 0.5, (hip_y + foot_y) / 2), to_px(hx_ + leg_fwd, foot_y)]
        _stroke_curve(sp, pts, tube_w, limb_core)
        # shoe: small dark ellipse
        fx_, fy_ = (pts[-1][0] - ox) / PXl, (oy - pts[-1][1]) / PXl
        em = _ellipse_mask(sp, pts[-1][0] + (face_dir if face_dir else 1) * 0.05 * PXl, pts[-1][1] + 0.01 * PXl,
                           0.17 * PXl, 0.095 * PXl)
        sp.paint(em, limb_core)

    # ---------- far arm behind body ----------
    arm_far_side = 1 if face_dir < 0 else -1
    arms = [(arm_far_side, hand_r if arm_far_side == 1 else hand_l, 'far'),
            (-arm_far_side, hand_l if arm_far_side == 1 else hand_r, 'near')]
    # NOTE: hand_l is the character's own left hand = screen-right when facing camera... keep simple:
    # screen-left hand uses hand_l when facing camera; we simply map by screen side.
    screen_hands = {(-1): hand_l, 1: hand_r}

    def draw_arm(side, hand, layer):
        sh = to_px(side * sh_x, sh_y)
        hp = to_px(hand[0], hand[1])
        mid = ((sh[0] + hp[0]) / 2, (sh[1] + hp[1]) / 2 + 0.06 * PXl)
        _stroke_curve(sp, [sh, mid, hp], tube_w * 0.95, limb_core)
        # hand sphere
        hx_, hy_ = hp
        r = 0.16 * PXl
        nx = (xx - hx_) / r
        ny = (hy_ - yy) / r
        rr = nx * nx + ny * ny
        mask = np.clip((1.0 - np.sqrt(rr)) * r / 1.5, 0, 1)
        nz = np.sqrt(np.clip(1 - rr, 0, 1))
        rgb, lit = _sphere_shade(nx, ny, nz, base=COL['hand'], shadow='#000000', warm='#3A2A20')
        sp.paint_rgb(rgb, mask)
        # rim light (warm)
        rim = np.clip(1.0 - np.sqrt(rr), 0, 1) ** 0.35 * np.clip(nx * -0.5 + ny * 0.7, 0, 1) * 0.5
        sp.paint_rgb(np.array(hex_rgb('#FFB347'))[None, None, :] * np.ones((H, W, 1), np.float32), mask * rim)
        # two amber glints
        g1 = _ellipse_mask(sp, hx_ - r * 0.34, hy_ - r * 0.30, r * 0.16, r * 0.10, -0.6)
        g2 = _ellipse_mask(sp, hx_ + r * 0.10, hy_ + r * 0.34, r * 0.10, r * 0.06, -0.6)
        sp.paint(g1, COL['glint'], 0.95)
        sp.paint(g2, COL['glint'], 0.75)

    draw_arm(arm_far_side, screen_hands[arm_far_side], 'far')

    # ---------- body (knit egg) ----------
    bx, by = to_px(body_cx, body_cy)
    a_px = 0.46 * PXl
    b_px = (body_h / 2) * PXl
    ux = (xx - bx) / a_px
    uy = (by - yy) / b_px  # +1 top, -1 bottom
    # half-width profile: wider bottom, narrower shoulders
    hw = np.sqrt(np.clip(1 - uy * uy, 0, 1)) * (0.86 - 0.20 * uy)
    # distance-ish
    edge = (np.abs(ux) - hw) * a_px
    # vertical clamp for top/bottom rounding
    vedge = (np.abs(uy) - 1.0) * b_px
    sd = np.maximum(edge, vedge * 0.9)
    # approximate rounded corner: combine
    corner = np.sqrt(np.maximum(edge, 0) ** 2 + np.maximum(vedge, 0) ** 2)
    sd = np.where((edge > 0) & (vedge > 0), corner, np.maximum(edge, vedge))
    body_mask = np.clip(0.5 - sd / 1.5, 0, 1)

    # knit texture mapped in unit space
    knit = _tex('knit_green.png' if style == 'hero' else 'knit_orange.png')
    ks = knit.shape[0]
    tu = ((xx - bx) / (0.50 * PXl)) % 1.0
    tv = ((yy - by) / (0.50 * PXl)) % 1.0
    ti = (tv * (ks - 1)).astype(np.int32)
    tj = (tu * (ks - 1)).astype(np.int32)
    kcol = knit[ti, tj]  # (H, W, 3)
    if style == 'friend':
        # orange sweater already from texture; multiply lightly with palette for consistency
        kcol = kcol * np.array([1.0, 0.96, 0.9], dtype=np.float32)
    else:
        # green texture is the palette source; nudge toward #4F7A2E/#6FA043
        kcol = kcol * np.array([1.0, 1.02, 0.96], dtype=np.float32)

    # shading: light from upper-left-front
    shade = 0.72 + 0.42 * np.clip(0.55 - 0.55 * ux - 0.35 * uy, 0, 1)
    # bottom contact shadow + top shadow under collar
    shade *= 0.80 + 0.20 * np.clip((uy + 1.0) * 2.2, 0, 1)
    collar_shadow = np.clip(1.0 - np.clip((head_cy - R * 0.9 - (oy - yy) / PXl) * 2.4, 0, 1), 0.42, 1.0)
    shade *= collar_shadow
    # rim light right side
    rim = np.clip((ux - 0.55) * 1.6, 0, 1) * np.clip(1 - np.abs(uy), 0, 1) * 0.30
    rgb = np.clip(kcol * shade[..., None] + hex_rgb('#FFB37A')[None, None, :] * rim[..., None], 0, 1)
    # dark outline edge (aubergine) — thin ring around body
    sp.paint(body_mask, COL['outline'])
    body_inner = np.clip(0.5 - (sd + 0.035 * PXl) / 1.5, 0, 1)
    sp.paint_rgb(rgb, body_inner)

    # ---------- collar ----------
    col_y = to_px(body_cx, body_bot + body_h - 0.02)
    cm = _ellipse_mask(sp, col_y[0], col_y[1], 0.335 * PXl, 0.115 * PXl)
    col_rgb = hex_rgb(COL['collar'] if style == 'hero' else COL['friend_collar'])
    cshade = 0.78 + 0.28 * np.clip(0.5 - (xx - col_y[0]) / (0.7 * PXl), 0, 1)
    sp.paint_rgb(col_rgb[None, None, :] * cshade[..., None], cm)

    # ---------- near arm (in front) ----------
    draw_arm(-arm_far_side, screen_hands[-arm_far_side], 'near')

    # ---------- head ----------
    hx_px, hy_px = to_px(head_cx, head_cy)
    R_px = R * PXl
    # outline ring
    ring_m = _ellipse_mask(sp, hx_px, hy_px, R_px * 1.075, R_px * 1.075)
    sp.paint(ring_m, COL['outline'])
    # head sphere
    nx = (xx - hx_px) / R_px
    ny = (hy_px - yy) / R_px
    rr = nx * nx + ny * ny
    head_m = np.clip((1.0 - np.sqrt(rr)) * R_px / 1.5, 0, 1)
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    base_col = COL['head']
    if crisis > 0.001:
        c0, c1 = hex_rgb(COL['head']), hex_rgb('#F0A59B')
        base_col = tuple((c0 * (1 - crisis) + c1 * crisis).tolist())
    rgb_h, lit = _sphere_shade(nx, ny, nz, base=base_col, shadow=COL['head_sh'], warm=COL['head_warm'])
    # subtle bounce from the monitor (cool cream) at lower-left
    bounce = np.clip(-nx * 0.5 - ny * 0.4 + nz * 0.2, 0, 1) * 0.10
    rgb_h = rgb_h + hex_rgb('#FFF3D6')[None, None, :] * bounce[..., None]
    sp.paint_rgb(np.clip(rgb_h, 0, 1), head_m)

    # face
    _draw_face(sp, hx_px, hy_px, R_px, expression=expression, mouth_open=mouth, blink=blink,
               yaw=yaw, look=look, style=style)

    # hair (drawn on top of the head): jagged fringe cap + top spikes (hero) or long locks (friend)
    hxx = (xx - hx_px) / R_px
    hyy = (hy_px - yy) / R_px  # y up
    rr_u = np.sqrt(hxx * hxx + hyy * hyy)
    if style == 'hero':
        # fringe: sawtooth hairline across the forehead
        teeth = 6.0
        phase = (hxx * teeth + 0.5) % 1.0
        hairline = 0.30 + 0.20 * (phase ** 1.4) * (0.55 + 0.45 * np.abs(phase - 0.5) * 2.0)
        # side burns dip lower near the ears
        side = np.clip((np.abs(hxx) - 0.62) / 0.38, 0, 1)
        hairline = hairline - side * 0.42
        cap = (rr_u <= 1.055) & (hyy >= hairline)
        # soften edge slightly
        from scipy.ndimage import gaussian_filter
        cap_a = gaussian_filter(cap.astype(np.float32), 1.2)
        # top spikes (unit-space polygons)
        spikes = [
            [(-0.46, 0.62), (-0.30, 1.02), (-0.14, 0.74)],
            [(-0.06, 0.86), (0.10, 1.24), (0.26, 0.80)],
            [(0.20, 0.66), (0.40, 1.08), (0.52, 0.60)],
            [(0.46, 0.46), (0.70, 0.78), (0.68, 0.34)],
            [(-0.70, 0.42), (-0.80, 0.74), (-0.52, 0.62)],
        ]
        spike_a = _draw_polys(H, W, spikes, lambda ux_, uy_: to_px(head_cx + ux_ * R, head_cy + uy_ * R), ss=2)
        hair_alpha = np.clip(np.maximum(cap_a, spike_a), 0, 1)
    else:
        teeth = 5.0
        phase = (hxx * teeth + 0.5) % 1.0
        hairline = 0.22 + 0.16 * phase
        cap = (rr_u <= 1.055) & (hyy >= hairline)
        # long side locks down past the head
        locks = [
            [(-1.02, 0.30), (-0.74, 0.16), (-0.70, -1.55), (-1.00, -1.30)],
            [(1.02, 0.30), (0.74, 0.16), (0.70, -1.55), (1.00, -1.30)],
        ]
        lock_a = _draw_polys(H, W, locks, lambda ux_, uy_: to_px(head_cx + ux_ * R, head_cy + uy_ * R), ss=2)
        from scipy.ndimage import gaussian_filter
        cap_a = gaussian_filter(cap.astype(np.float32), 1.2)
        hair_alpha = np.clip(np.maximum(cap_a, lock_a), 0, 1)

    hair_col = hex_rgb(COL['hair'] if style == 'hero' else COL['friend_hair'])
    hair_hi = hex_rgb(COL['hair_hi'] if style == 'hero' else COL['friend_hair_hi'])
    # shading: lighter on the light side (upper-left)
    hs = 0.66 + 0.52 * np.clip(0.5 - hxx * 0.5 + hyy * 0.25, 0, 1)
    hair_rgb = hair_col[None, None, :] * hs[..., None]
    sp.paint(hair_alpha, COL['hair'] if style == 'hero' else COL['friend_hair'])
    sp.paint_rgb(np.clip(hair_rgb, 0, 1), hair_alpha * 0.85)
    # dark outline rim of the hair mask
    from scipy.ndimage import binary_erosion
    ha = hair_alpha > 0.5
    rim_a = ha & ~binary_erosion(ha, iterations=3)
    sp.paint(rim_a.astype(np.float32), '#22141F', 0.85)
    # a few lighter highlight facets on the spikes
    if style == 'hero':
        hl = [
            [(-0.40, 0.72), (-0.31, 0.96), (-0.24, 0.76)],
            [(0.02, 0.92), (0.10, 1.14), (0.18, 0.86)],
            [(0.30, 0.72), (0.40, 0.98), (0.44, 0.66)],
        ]
        hla = _draw_polys(H, W, hl, lambda ux_, uy_: to_px(head_cx + ux_ * R, head_cy + uy_ * R), ss=2)
        sp.paint(hla * hair_alpha, hair_hi, 0.55)

    # crisis tint over everything (slight warm shift)
    if crisis > 0.001:
        warm = hex_rgb('#FF5A3A')
        sp.rgba[..., :3] = sp.rgba[..., :3] * (1 - 0.18 * crisis) + warm[None, None, :] * 0.18 * crisis * sp.rgba[..., 3:4]

    return dict(sprite=sp.rgba, anchor=(ox, oy), head=(hx_px, hy_px), head_r=R_px,
                width=W, height=H, px_per_unit=PXl)


def soft_shadow_sprite(w, h, strength=0.5, color=(0.07, 0.035, 0.02)):
    """Soft elliptical ground shadow (premultiplied RGBA)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip(1 - v, 0, 1) ** 1.6 * strength
    s = np.zeros((h, w, 4), dtype=np.float32)
    s[..., 0] = color[0] * a
    s[..., 1] = color[1] * a
    s[..., 2] = color[2] * a
    s[..., 3] = a
    return s
