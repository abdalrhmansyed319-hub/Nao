# -*- coding: utf-8 -*-
"""chars3d.py — 3D chibi characters for «سبعةٌ على سبعة» (blende of painterly 3D body + flat 2D painted face).

Reuses the 2D face-ink system (expressions, blink, visemes) from the KHAYAL 3D engine.
Each character: sphere head (flat painted face), hair / beard / cap, coat body, capsule arms, mitten hands.
"""
from __future__ import annotations
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageChops

from tracer import Scene3D

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent.parent / 'sample' / 'assets'
INK = (20, 13, 18)

AZ_W, EL_TOP, EL_BOT = 1.05, 0.95, -0.85
EYE_DX, EYE_Y, BROW_Y, MOUTH_Y = 0.40, 0.12, 0.46, -0.46


def _tex(name, size=(256, 256)):
    im = Image.open(ASSETS / 'tex' / name).convert('RGB').resize(size, Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def rot_y(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return (c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c)


def rot_x(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return (1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c)


def rot_z(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return (c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0)


def mat_mul(a, b):
    return tuple(sum(a[r * 3 + k] * b[k * 3 + c] for k in range(3)) for r in range(3) for c in range(3))


def rot_xyz(rx=0.0, ry=0.0, rz=0.0):
    return mat_mul(rot_y(ry), mat_mul(rot_x(rx), rot_z(rz)))


# ----------------------------------------------------------------------------------------------
#  FACE SYSTEM v2 — continuous eyelid blink, viseme mouth shapes, rich expression params
# ----------------------------------------------------------------------------------------------
EXPR = {
    'neutral': dict(brow_y=0.0, brow_tilt=0.12, brow_arch=0.55, brow_thick=1.0, brow_asym=0.0,
                    eye_open=0.88, eye_w=1.0, eye_h=1.0, lid_tilt=0.0, happy=0.0, look_gain=1.0,
                    mouth='line', mouth_curve=0.0, mouth_w=1.0),
    'talk': dict(brow_y=0.10, brow_tilt=-0.08, brow_arch=0.62, brow_thick=1.0, brow_asym=0.0,
                 eye_open=0.86, eye_w=1.0, eye_h=1.0, lid_tilt=0.0, happy=0.0, look_gain=1.0,
                 mouth='talk', mouth_curve=0.15, mouth_w=1.0),
    'smug': dict(brow_y=0.04, brow_tilt=-0.30, brow_arch=0.50, brow_thick=1.02, brow_asym=1.0,
                 eye_open=0.50, eye_w=1.0, eye_h=1.0, lid_tilt=-0.10, happy=0.0, look_gain=1.0,
                 mouth='smirk', mouth_curve=1.0, mouth_w=1.0),
    'happy': dict(brow_y=0.14, brow_tilt=0.25, brow_arch=0.85, brow_thick=1.0, brow_asym=0.0,
                  eye_open=1.0, eye_w=1.0, eye_h=1.0, lid_tilt=0.0, happy=1.0, look_gain=0.0,
                  mouth='smile', mouth_curve=1.0, mouth_w=1.05),
    'sleepy': dict(brow_y=-0.02, brow_tilt=0.16, brow_arch=0.45, brow_thick=0.95, brow_asym=0.0,
                   eye_open=0.32, eye_w=1.0, eye_h=1.0, lid_tilt=0.0, happy=0.0, look_gain=1.0,
                   mouth='line', mouth_curve=-0.15, mouth_w=0.9),
    'closed': dict(brow_y=0.02, brow_tilt=0.10, brow_arch=0.55, brow_thick=0.95, brow_asym=0.0,
                   eye_open=0.0, eye_w=1.0, eye_h=1.0, lid_tilt=0.0, happy=0.0, look_gain=0.0,
                   mouth='line', mouth_curve=0.05, mouth_w=0.95),
    'worried': dict(brow_y=0.08, brow_tilt=0.85, brow_arch=0.75, brow_thick=0.95, brow_asym=0.0,
                    eye_open=0.90, eye_w=0.97, eye_h=1.02, lid_tilt=0.0, happy=0.0, look_gain=1.0,
                    mouth='frown', mouth_curve=-1.0, mouth_w=0.95),
    'angry': dict(brow_y=-0.06, brow_tilt=-0.85, brow_arch=0.35, brow_thick=1.15, brow_asym=0.0,
                  eye_open=0.62, eye_w=1.0, eye_h=1.0, lid_tilt=0.18, happy=0.0, look_gain=1.0,
                  mouth='frown', mouth_curve=-0.8, mouth_w=1.0),
    'shock': dict(brow_y=0.22, brow_tilt=0.35, brow_arch=0.95, brow_thick=1.0, brow_asym=0.0,
                  eye_open=1.0, eye_w=1.10, eye_h=1.12, lid_tilt=0.0, happy=0.0, look_gain=0.7,
                  mouth='o', mouth_curve=0.0, mouth_w=0.85),
}


@lru_cache(maxsize=512)
def face_texture(expression='neutral', mouth=0.0, blink=0.0, look=(0.0, 0.0), style='hero', size=384,
                 viseme='rest', brow_lift=0.0, brow_tilt_add=0.0, eye_squint=0.0, mouth_curve=0.0, mouth_open=0.0,
                 params=None):
    """Ink alpha map (float32 H×W in [0,1]) for the head sphere.
    u: az -AZ_W..+AZ_W (left→right on texture), v: el EL_TOP..EL_BOT (top→bottom).
    blink: 0 = open, 1 = fully closed (continuous eyelid animation).
    viseme: rest|a|e|o|u|m|f — mouth shape for lip-sync; mouth_open 0..1 adds lip separation.
    """
    ss = 3
    S = size * ss
    img = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(img)
    prh = S / (2 * AZ_W)
    prv = S / (EL_TOP - EL_BOT)
    lw = max(2, int(0.060 * prh * 0.82))

    ex = dict(EXPR.get(expression, EXPR['neutral']))
    if params:
        ex.update(dict(params))
    blink = min(1.0, max(0.0, float(blink)))

    def P(az, el):
        return ((az + AZ_W) / (2 * AZ_W) * S, (EL_TOP - el) / (EL_TOP - EL_BOT) * S)

    def stroke(pts, width, fill=255):
        w = max(2, int(round(width)))
        d.line([P(a, e) for a, e in pts], fill=fill, width=w, joint='curve')
        for a, e in (pts[0], pts[-1]):
            x, y = P(a, e)
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)

    def ellipse(az, el, rx, ry, fill=255, outline=None, width=0):
        x, y = P(az, el)
        if outline is not None:
            d.ellipse([x - rx * prh, y - ry * prv, x + rx * prh, y + ry * prv], outline=outline, width=width)
        else:
            d.ellipse([x - rx * prh, y - ry * prv, x + rx * prh, y + ry * prv], fill=fill)

    def bez(p0, p1, p2, n=12):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]

    # ---- brows: one continuous ribbon per brow, tilt/thickness/asymmetry driven by the expression ----
    def brow(side):
        tilt = (ex['brow_tilt'] + brow_tilt_add) * (1.0 if side < 0 else -1.0)
        if ex['brow_asym'] > 0 and side > 0:
            tilt *= 0.35            # smug: one brow relaxed, the other cocked
        lift = ex['brow_y'] + brow_lift + (0.075 * ex['brow_asym'] if side > 0 else 0.0)
        by = BROW_Y + lift
        L = 0.255
        cx = side * EYE_DX
        tilt_amt = tilt * 0.145
        # outer end (away from nose) and inner end (near nose)
        o = (cx + side * L, by + tilt_amt)
        inn = (cx - side * L, by - tilt_amt * 0.55)
        arch = ex['brow_arch'] * 0.075
        mid = (cx, by + arch + tilt_amt * 0.15)
        pts = bez(o, (cx + side * L * 0.45, mid[1] + arch * 0.25), mid, 8)
        pts += bez(mid, (cx - side * L * 0.45, mid[1] + arch * 0.25), inn, 8)[1:]
        wid = lw * 2.05 * ex['brow_thick']
        w = max(2, int(round(wid)))
        d.line([P(a, e) for a, e in pts], fill=255, width=w, joint='curve')
        for a, e in (pts[0], pts[-1]):
            x, y = P(a, e)
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)

    # ---- eyes: eyeball ring+pupil on a layer, clipped by eyelids that hug the ring when open and meet when closed ----
    def eye(side):
        cxe = side * EYE_DX
        cye = EYE_Y
        rx = 0.170 * ex['eye_w']
        ry = 0.198 * ex['eye_h']
        open_amt = max(0.0, min(1.0, ex['eye_open'] * (1.0 - blink) * (1.0 - 0.40 * eye_squint)))
        lt = ex['lid_tilt'] + 0.45 * eye_squint
        if ex['happy'] > 0.5:
            pts = [(cxe - rx * 0.95, cye + 0.045), (cxe - rx * 0.45, cye - 0.070), (cxe, cye - 0.092),
                   (cxe + rx * 0.45, cye - 0.070), (cxe + rx * 0.95, cye + 0.045)]
            stroke(pts, lw * 2.05)
            return
        if open_amt < 0.07:
            pts = [(cxe - rx * 0.98, cye + 0.010), (cxe - rx * 0.45, cye - 0.048), (cxe, cye - 0.058),
                   (cxe + rx * 0.45, cye - 0.048), (cxe + rx * 0.98, cye + 0.010)]
            stroke(pts, lw * 1.95)
            return

        def lid_el(t, sign):
            """elevation of the lid at normalised x t∈[-1,1]; sign=+1 upper, -1 lower"""
            circ = math.sqrt(max(0.0, 1.0 - t * t))
            base = (-0.045 if sign > 0 else -0.055) * (1.0 - 0.25 * circ)
            return cye + lt * t * ry * 0.85 + ry * (base * (1.0 - open_amt) + sign * circ * open_amt)

        # ---- eye layer (ring + pupil + highlight), clipped by the lids ----
        lay = Image.new('L', (S, S), 0)
        ld = ImageDraw.Draw(lay)
        ring_w = max(2, int(round(lw * 1.32)))
        x0, y0 = P(cxe, cye)
        ld.ellipse([x0 - rx * prh, y0 - ry * prv, x0 + rx * prh, y0 + ry * prv], outline=255, width=ring_w)
        pup = 0.064 * (0.72 + 0.28 * ex['eye_w'])
        px_ = cxe + look[0] * rx * 0.36 * ex['look_gain'] + 0.008
        py_ = cye - 0.012 + look[1] * ry * 0.30 * ex['look_gain']
        X, Y = P(px_, py_)
        ld.ellipse([X - pup * prh, Y - pup * prv, X + pup * prh, Y + pup * prv], fill=255)
        hx_, hy_ = P(px_ - pup * 0.42, py_ + pup * 0.46)
        hr_ = pup * 0.30
        ld.ellipse([hx_ - hr_ * prh, hy_ - hr_ * prv, hx_ + hr_ * prh, hy_ + hr_ * prv], fill=0)
        la = np.asarray(lay, dtype=np.uint8).copy()
        # clip mask: per-column lid curves in texture px
        cols = (np.arange(S, dtype=np.float32) + 0.5) / S * 2.0 * AZ_W - AZ_W     # az per column
        tc = (cols - cxe) / rx
        tc = np.clip(tc, -1.0, 1.0)
        # vectorised lid elevation
        circ = np.sqrt(np.maximum(0.0, 1.0 - tc * tc))
        base_u = -0.045 * (1.0 - 0.25 * circ)
        base_l = -0.055 * (1.0 - 0.25 * circ)
        f = min(1.0, open_amt * 1.06)
        el_up = cye + lt * tc * ry * 0.85 + ry * (base_u * (1.0 - f) + circ * f * 1.02)
        el_lo = cye + lt * tc * ry * 0.85 + ry * (base_l * (1.0 - f) - circ * f * 1.02)
        row_of = lambda el: (EL_TOP - el) / (EL_TOP - EL_BOT) * S
        y_up_cols = row_of(el_up).astype(np.float32)
        y_lo_cols = row_of(el_lo).astype(np.float32)
        rows = np.arange(S, dtype=np.float32)[:, None]
        in_x = np.abs(cols - cxe) <= rx * 1.02
        mask = (rows >= y_up_cols[None, :]) & (rows <= y_lo_cols[None, :]) & in_x[None, :]
        la = np.where(mask, la, 0).astype(np.uint8)
        ia = np.asarray(img, dtype=np.uint8)
        img.paste(Image.fromarray(np.maximum(ia, la)))

        # ---- lid strokes (hugging the ring when open, meeting near centre when closed) ----
        if open_amt < 0.80:
            ts = np.linspace(-1.0, 1.0, 15)
            up_pts = [(cxe + float(tv) * rx, lid_el(float(tv), +1)) for tv in ts]
            stroke(up_pts, lw * 2.05)
            if open_amt > 0.22:
                lo_pts = [(cxe + float(tv) * rx, lid_el(float(tv), -1)) for tv in ts]
                stroke(lo_pts, lw * 1.25)

    # ---- mouth: continuous curve + viseme shapes + lip separation ----
    def mouth():
        mx, my = 0.0, MOUTH_Y
        w = 0.175 * ex['mouth_w']
        curve = (ex['mouth_curve'] + mouth_curve)      # -1 frown .. 0 line .. +1 smile/smirk
        open_v = max(0.0, float(mouth_open))
        kind = viseme if viseme and viseme != 'rest' else None
        if kind in ('talk', None) and ex['mouth'] in ('line', 'talk') and (open_v > 0.06 or kind in ('a', 'e', 'o', 'u', 'f')):
            kind = kind or 'a'
        # --- visemes: smooth dark lens between an upper lip curve and a lower lip curve ---
        if kind == 'm':
            stroke([(mx - w * 0.82, my), (mx, my - 0.010), (mx + w * 0.82, my)], lw * 1.55)
            return
        if kind in ('a', 'e', 'o', 'u', 'f'):
            spec = {  # (width mult, open mult, roundness)
                'a': (1.02, 1.00, 0.35), 'e': (1.08, 0.60, 0.18), 'o': (0.80, 0.92, 0.85),
                'u': (0.68, 0.68, 0.92), 'f': (0.98, 0.26, 0.06),
            }[kind]
            wv = w * spec[0] * (0.85 + 0.18 * open_v)
            op = max(0.030, (0.030 + 0.105 * open_v) * spec[1])
            rnd = spec[2]
            ts = np.linspace(-1.0, 1.0, 25)
            up = [(mx + t * wv, my + op * (0.30 + 0.16 * (1.0 - t * t))) for t in ts]
            depth = 0.55 + 0.55 * rnd + 0.0
            lo = [(mx + t * wv * (1.0 - 0.06 * rnd), my - op * (0.25 + depth * (1.0 - t * t) ** (0.55 + 0.45 * rnd))) for t in ts[::-1]]
            poly = up + lo
            d.polygon([P(a, e) for a, e in poly], fill=255)
            if kind == 'a' and open_v > 0.50:
                # tongue hint: small cleared oval near the bottom
                tl = [(mx + t * wv * 0.52, my - op * 0.62 - 0.012 * (1.0 - t * t)) for t in np.linspace(-1, 1, 9)]
                tb = [(mx + t * wv * 0.46, my - op * 0.98) for t in np.linspace(1, -1, 9)]
                d.polygon([P(a, e) for a, e in (tl + tb)], fill=0)
            return
        # --- curved line mouths (smirk / smile / frown / neutral) ---
        k = 0.070
        if ex['mouth'] == 'smirk':
            ts = np.linspace(-1.0, 1.0, 15)
            # asymmetric: left corner low, right corner pulled up
            pts = [(mx + float(tv) * w, my - 0.052 + 0.030 * float(tv) + 0.026 * float(tv) ** 2 * (1.0 + curve)) for tv in ts]
            stroke(pts, lw * 1.70)
        else:
            ts = np.linspace(-1.0, 1.0, 21)
            pts = [(mx + float(tv) * w, my + curve * k * (float(tv) ** 2) - 0.010 * (1.0 - abs(curve)) * (1.0 - float(tv) ** 2)) for tv in ts]
            stroke(pts, lw * 1.65)
            # when talking on a line/smile: small lip separation under the line
            if open_v > 0.34 and ex['mouth'] in ('talk',):
                op = 0.020 + 0.060 * open_v
                ellipse(mx, my - op * 0.80, w * 0.42, op, fill=255)
                ellipse(mx, my - op * 0.50, w * 0.30, op * 0.42, fill=0)

    # ---- draw in order: brow, eye, mouth ----
    brow(-1); brow(1)
    eye(-1); eye(1)
    mouth()

    if style == 'friend':
        for side in (-1, 1):
            ex_ = side * EYE_DX
            for k in range(3):
                lx = ex_ + side * (0.185 + 0.014 * k)
                stroke([(lx, EYE_Y + 0.15), (lx + side * 0.055, EYE_Y + 0.235 + 0.02 * k)], lw * 0.9)

    out = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    return out




# ----------------------------------------------------------------------------------------------
#  Character3D — parametric chibi builder for the film's cast
# ----------------------------------------------------------------------------------------------
STYLES = {
    # Salem: old keeper — pale face, white moustache, flat cap, grey patched sweater, dark trousers
    'salem': dict(head=(1.0, 0.93, 0.84), hair=(0.72, 0.70, 0.68), cloth=(0.42, 0.40, 0.38), pants=(0.16, 0.14, 0.12),
                  collar=(0.86, 0.82, 0.74), cap=True, cap_col=(0.20, 0.18, 0.15), moustache=True, patches=True,
                  scale=1.0, coat=False),
    # Rushdi: young inspector — pale, dark heavy suit, dark hair, glasses (drawn via brow/lids), red tie, briefcase
    'rushdi': dict(head=(1.0, 0.88, 0.78), hair=(0.10, 0.09, 0.09), cloth=(0.13, 0.15, 0.20), pants=(0.10, 0.11, 0.15),
                   collar=(0.90, 0.88, 0.82), tie=(0.55, 0.12, 0.14), glasses=True, scale=0.96, slim=0.86),
    # Fathy: huge captain — tanned, dark blue oilskin coat, yellow collar, captain cap, big beard
    'fathy': dict(head=(0.86, 0.62, 0.46), hair=(0.10, 0.10, 0.10), cloth=(0.10, 0.16, 0.24), pants=(0.07, 0.09, 0.12),
                  collar=(0.80, 0.58, 0.14), cap=True, cap_col=(0.08, 0.13, 0.19), beard=True, broad=1.28, scale=1.22),
    # Fishermen (3 palettes)
    'fisher0': dict(head=(0.82, 0.62, 0.46), hair=(0.08, 0.08, 0.08), cloth=(0.28, 0.36, 0.22), pants=(0.14, 0.15, 0.12),
                    collar=(0.85, 0.80, 0.70), cap=True, cap_col=(0.45, 0.18, 0.14), beard=True, scale=1.05),
    'fisher1': dict(head=(0.80, 0.58, 0.42), hair=(0.08, 0.08, 0.08), cloth=(0.42, 0.28, 0.18), pants=(0.12, 0.10, 0.08),
                    collar=(0.85, 0.80, 0.70), cap=True, cap_col=(0.20, 0.28, 0.38), beard=True, scale=1.05),
    'fisher2': dict(head=(0.84, 0.64, 0.48), hair=(0.08, 0.08, 0.08), cloth=(0.22, 0.26, 0.36), pants=(0.10, 0.10, 0.12),
                    collar=(0.85, 0.80, 0.70), cap=True, cap_col=(0.3, 0.3, 0.34), beard=True, scale=1.05),
}


class Character3D:
    def __init__(self, sc, style='salem', position=(0, 0, 0), facing=0.0, scale=1.0, height=1.0):
        self.sc = sc
        self.style = style
        self.cfg = dict(STYLES[style])
        self.px, self.py, self.pz = position
        self.yaw = facing
        self.scale = scale * self.cfg.get('scale', 1.0)
        self.R = 0.52 * self.scale          # head radius
        self.h = 1.0 * self.scale           # unit for body proportions
        self.mats = self._mats()

    def _mats(self):
        sc = self.sc; c = self.cfg
        m = {}
        m['ink'] = sc.mat((0.12, 0.08, 0.10), spec=0.12)
        m['head'] = sc.mat(c['head'], spec=0.16, emit=(0.22, 0.19, 0.16))
        m['hair'] = sc.mat(c['hair'], spec=0.30)
        m['cloth'] = sc.mat(c['cloth'], spec=0.10)
        m['pants'] = sc.mat(c['pants'], spec=0.08)
        m['collar'] = sc.mat(c['collar'], spec=0.10)
        m['hand'] = sc.mat((0.05, 0.035, 0.045), spec=0.5)
        m['shoe'] = sc.mat((0.05, 0.04, 0.045), spec=0.3)
        if 'tie' in c: m['tie'] = sc.mat(c['tie'], spec=0.2)
        if 'cap_col' in c: m['cap'] = sc.mat(c['cap_col'], spec=0.18)
        if c.get('patches'):
            m['p0'] = sc.mat((0.48, 0.24, 0.14), spec=0.1); m['p1'] = sc.mat((0.20, 0.34, 0.44), spec=0.1); m['p2'] = sc.mat((0.55, 0.40, 0.14), spec=0.1)
        return m

    def add_pose(self, arm_r=0.0, arm_l=0.0, head_turn=0.0, head_nod=0.0, bob=0.0):
        """arm_r/arm_l in [-0.6 .. 1.0] (raise), head_turn deg (relative to facing)."""
        sc = self.sc; m = self.mats; c = self.cfg
        s = self.scale
        px, py, pz = self.px, self.py + bob, self.pz
        yaw = self.yaw
        fy = math.radians(yaw); fx, fz = math.sin(fy), math.cos(fy); rx_, rz_ = math.cos(fy), -math.sin(fy)
        R = self.R
        slim = c.get('slim', 1.0); broad = c.get('broad', 1.0)
        body_h = 0.86 * s; body_w = 0.34 * s * broad * slim; body_d = 0.30 * s * broad * slim
        body_cy = py + 0.16 * s + body_h / 2
        head_cy = py + 0.16 * s + body_h + R * 0.78

        # legs
        for side in (-1, 1):
            hx = px + rx_ * side * 0.16 * s
            hz = pz + rz_ * side * 0.16 * s
            foot = (hx + rx_ * side * 0.02 * s, py + 0.08 * s, hz + rz_ * side * 0.02 * s)
            sc.caps((hx, py + 0.44 * s, hz), foot, 0.085 * s * broad, m['pants'], occ=1)
            sc.ellip((foot[0] + fx * 0.05 * s, py + 0.045 * s, foot[2] + fz * 0.05 * s), (0.13 * s, 0.07 * s, 0.16 * s), m['shoe'], rot=rot_xyz(0, yaw, 0), occ=1)
        # body: coat (ellipsoid) + lapels/collar
        sc.ellip((px, body_cy, pz), (body_w + 0.10 * s, body_h / 2 + 0.05 * s, body_d + 0.08 * s), m['cloth'], rot=rot_xyz(0, yaw, 0), occ=1)
        col_y = py + 0.16 * s + body_h - 0.03 * s
        sc.cyl(px + fx * 0.02 * s, pz + fz * 0.02 * s, col_y - 0.02 * s, col_y + 0.09 * s, 0.24 * s * slim, 0.19 * s * slim, m['collar'], occ=0)
        if 'tie' in m:
            sc.ellip((px + fx * (body_d + 0.075 * s), col_y - 0.22 * s, pz + fz * (body_d + 0.075 * s)), (0.05 * s, 0.16 * s, 0.03 * s), m['tie'], rot=rot_xyz(0, yaw, 0), occ=0)
        if c.get('patches'):
            # 3 stitched patches on the chest
            for k, (dx, dy, mk) in enumerate(((-0.10, -0.10, 'p0'), (0.06, 0.04, 'p1'), (0.12, -0.18, 'p2'))):
                sc.ellip((px + fx * (body_d + 0.03 * s) + rx_ * dx * s, col_y + dy * s, pz + fz * (body_d + 0.03 * s) + rz_ * dx * s),
                         (0.07 * s, 0.07 * s, 0.02 * s), m[mk], occ=0)

        # arms: hang at the sides; raise by arm_r/arm_l
        sh_y = py + 0.16 * s + body_h * 0.80
        for side, lift in ((-1, arm_l), (1, arm_r)):
            sh = (px + rx_ * side * body_w * 0.92, sh_y, pz + rz_ * side * body_d * 0.92)
            # hand: rest low, or raised forward-up
            rest = (sh[0] + rx_ * side * 0.06 * s + fx * 0.10 * s, sh_y - 0.50 * s, sh[2] + rz_ * side * 0.06 * s + fz * 0.10 * s)
            up = (sh[0] + fx * 0.42 * s + rx_ * side * 0.16 * s, sh_y - 0.06 * s, sh[2] + fz * 0.42 * s + rz_ * side * 0.16 * s)
            k = max(0.0, min(1.0, lift))
            hand = tuple(rest[i] + (up[i] - rest[i]) * k for i in range(3))
            elbow = ((sh[0] + hand[0]) / 2 + rx_ * side * 0.10 * s, (sh[1] + hand[1]) / 2 - 0.03 * s, (sh[2] + hand[2]) / 2 + rz_ * side * 0.10 * s)
            sc.caps(sh, elbow, 0.058 * s, m['ink'], occ=1)
            sc.caps(elbow, hand, 0.055 * s, m['ink'], occ=1)
            sc.sphere(hand, 0.13 * s, m['hand'], occ=0)
            # mitten thumb
            sc.ellip((hand[0] + fx * 0.05 * s, hand[1] + 0.03 * s, hand[2] + fz * 0.05 * s), (0.05 * s, 0.04 * s, 0.06 * s), m['hand'], occ=0)

        # head (+ face)
        hx = px + fx * 0.08 * s; hz = pz + fz * 0.08 * s; hy = head_cy
        face_yaw = yaw + head_turn
        rot = rot_xyz(-head_nod, face_yaw, 0.0)
        self.face_prim = sc.ellip((hx, hy, hz), (R, R * 0.98, R), m['head'], rot=rot, occ=1)
        sc.face_prim = self.face_prim

        def hp(a, e, rr):
            ce = math.cos(e)
            v = (ce * math.sin(a) * rr, math.sin(e) * rr, ce * math.cos(a) * rr)
            return (hx + (rot[0] * v[0] + rot[1] * v[1] + rot[2] * v[2]) * R,
                    hy + (rot[3] * v[0] + rot[4] * v[1] + rot[5] * v[2]) * R,
                    hz + (rot[6] * v[0] + rot[7] * v[1] + rot[8] * v[2]) * R)

        # hair cap + side locks (skip cap if cap-hat covers it, keep back hair)
        if not c.get('cap'):
            sc.ellip((hx, hy + R * 0.16, hz), (R * 1.02, R * 0.86, R * 1.0), m['hair'], rot=rot, occ=0)
        else:
            # hair under the hat: thin back shell
            sc.ellip((hx - fx * 0.10 * R, hy - R * 0.02, hz - fz * 0.10 * R), (R * 0.95, R * 0.94, R * 0.92), m['hair'], rot=rot, occ=0)
        # ears
        for side in (-1, 1):
            sc.ellip(hp(side * 1.45, 0.0, 1.0), (R * 0.16, R * 0.20, R * 0.14), m['head'], rot=rot, occ=0)
        # beard / moustache
        if c.get('beard'):
            sc.ellip(hp(0.0, -0.62, 1.02), (R * 0.62, R * 0.38, R * 0.36), m['hair'], rot=rot, occ=0)
        if c.get('moustache'):
            for side in (-1, 1):
                sc.ellip(hp(side * 0.26, -0.52, 1.02), (R * 0.20, R * 0.085, R * 0.08), sc.mat((0.92, 0.90, 0.86), spec=0.2), rot=rot, occ=0)
        # cap (flat cap / captain hat)
        if c.get('cap'):
            capm = m['cap']
            sc.ellip(hp(0.0, 0.62, 0.92), (R * 0.98, R * 0.46, R * 0.98), capm, rot=rot, occ=0)
            sc.ellip(hp(0.0, 0.34, 1.04), (R * 0.66, R * 0.12, R * 0.50), capm, rot=rot, occ=0)   # peak
            sc.sphere(hp(0.0, 0.86, 0.90), R * 0.075, sc.mat((0.85, 0.68, 0.30), spec=0.8), occ=0)   # badge
        # glasses (thin torus-like rings in 3D) for Rushdi
        if c.get('glasses'):
            gm = sc.mat((0.08, 0.08, 0.10), spec=0.7)
            for side in (-1, 1):
                ctr = hp(side * 0.46, 0.12, 1.02)
                sc.ellip(ctr, (R * 0.20, R * 0.18, R * 0.05), gm, rot=rot, occ=0)

        self.face_frame = dict(c=(hx, hy, hz), R=R, rot=rot)
        return self.face_frame

    def face(self, expression='neutral', blink=0.0, viseme='rest', mouth_open=0.0, look=(0.0, 0.0), params=None):
        bl = float(blink)
        return face_texture(expression, 0.0, bl, look, self.style, 384, viseme=viseme,
                            mouth_open=float(mouth_open), params=(tuple(sorted(params.items())) if params else None))
