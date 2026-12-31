"""character.py — real 3D hero character: sphere head with a flat painted face (projected on the sphere),
elliptical knit sweater body, capsule limbs, glossy ball hands, faceted hair cap + spikes.
The face texture is drawn in 2D (PIL) and mapped onto the sphere in the tracer's face pass.
"""
from __future__ import annotations
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageChops

from tracer import Scene3D
from room import rot_xyz, mat_mul

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
INK = (20, 13, 18)

# angular face layout (radians on the sphere, +el = up)
AZ_W, EL_TOP, EL_BOT = 1.05, 0.95, -0.85
EYE_DX, EYE_Y, BROW_Y, MOUTH_Y = 0.40, 0.12, 0.46, -0.46


def _tex(name, size=(256, 256)):
    im = Image.open(ASSETS / 'tex' / name).convert('RGB').resize(size, Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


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


class Character3D:
    """Builds and adds the character into a Scene3D. All dimensions in world units (head radius ≈ 0.62)."""

    def __init__(self, sc: Scene3D, style='hero', position=(0, 0, 0), facing=(0.0, 1.0, 0.0), pose='sit',
                 head_tilt=(0.0, 0.0), lean=0.0):
        self.sc = sc
        self.style = style
        knit_tex = sc.add_tex(_tex('knit_green.png' if style == 'hero' else 'knit_orange.png', (384, 384)))
        knit_fine = sc.add_tex(_tex('knit_fine.png', (256, 256)))
        hair_tex = sc.add_tex(_tex('hair_strand.png', (256, 256)))
        self.m_ink = sc.mat((0.115, 0.075, 0.10), spec=0.16)            # dark aubergine ink (limbs, outline tone)
        if style == 'hero':
            body_col = (0.32, 0.54, 0.19)
            hair_col = (0.30, 0.170, 0.10)
            self.m_collar = sc.mat((0.95, 0.90, 0.82), spec=0.06)        # cream shirt collar
        else:
            body_col = (0.82, 0.42, 0.16)
            hair_col = (0.70, 0.19, 0.11)
            self.m_collar = sc.mat((0.96, 0.86, 0.74), spec=0.06)
        # hair: strand texture along the locks + bump, satin sheen (spec) + warm rim
        self.m_hair = sc.mat(hair_col, spec=0.40, tex=hair_tex, pat=3, tsc=(1.25, 1.15), bump=0.55)
        self.m_hair_cap = sc.mat(tuple(c * 0.86 for c in hair_col), spec=0.34)
        # sweater: knit chevron texture + fine bump + soft sheen
        self.m_body = sc.mat(body_col, spec=0.16, tex=knit_tex, pat=3, tsc=(4.6, 4.6), bump=0.55)
        self.m_knit = sc.mat(body_col, spec=0.12, tex=knit_fine, pat=3, tsc=(1.9, 1.9), bump=0.85)
        self.m_head = sc.mat((1.0, 0.96, 0.91), spec=0.12, emit=(0.50, 0.445, 0.39))
        self.m_hand = sc.mat((0.045, 0.032, 0.05), spec=0.85)
        self.m_shoe = sc.mat((0.085, 0.058, 0.09), spec=0.30)
        self.px, self.py, self.pz = position
        self.facing = facing  # (yaw_deg, unused) -> we store yaw
        self.yaw = facing[0]
        self.pose = pose
        self.head_tilt = head_tilt
        self.lean = lean
        self.R = 0.60

    def build(self, expression='neutral', mouth=0.0, blink=False, look=(0.0, 0.0), arm_pose='type',
              head_turn=0.0, head_nod=0.0, hand_l=None, hand_r=None, bob=0.0, float_y=0.0, head_tilt=(0.0, 0.0),
              viseme='rest', mouth_open=0.0, expr2=None, expr_w=0.0, face_params=None,
              sway=(0.0, 0.0), breath=0.0, twist=0.0, lean_back=0.0, head_lead=(0.0, 0.0), typing=None,
              arms=None, arm_spread=0.0):
        """Add the primitives to the scene. Returns dict(face_prim, face_frame, anchor=(x,y,z)).

        Fluidity inputs (all continuous, driven per frame):
          blink: 0=open .. 1=closed      viseme/mouth_open: lip-sync
          expr2/expr_w: blend between two expressions 0..1
          sway (x,z): degrees of body sway around the hips; breath: 0..1 chest expansion;
          twist: degrees of shoulder twist; lean_back: degrees torso lean; typing: (phase, amp) hand motion.
        """
        sc = self.sc
        yaw = self.yaw
        # unit vectors in world: forward (facing dir) and right
        fyaw = math.radians(yaw)
        fx, fz = math.sin(fyaw), math.cos(fyaw)
        rx_, rz_ = math.cos(fyaw), -math.sin(fyaw)
        R = self.R
        self.head_tilt = (float(head_tilt[0]), float(head_tilt[1]))
        # ---- breathing: chest rises a hair and the whole body lifts by ~1 cm at the peak ----
        breathe_y = 0.012 * float(breath)
        px, py, pz = self.px, self.py + float(bob) + float(float_y) + breathe_y, self.pz
        # ---- sway / twist: rotate shoulders around the hip pivot (continuous, no hinges) ----
        sw_r = math.radians(float(sway[0]))
        sw_f = math.radians(float(sway[1]))
        tw = math.radians(float(twist))
        lb = math.radians(float(lean_back))
        # shoulder line offset (lateral sway + forward sway + twist)
        sh_dx = math.sin(sw_r) * 0.22 + math.sin(tw) * 0.05
        sh_dz = math.sin(sw_f) * 0.22 + math.sin(lb) * 0.10
        sh_dy = -0.012 * float(twist) * 0.0

        if self.pose == 'sit':
            body_bot = 0.04
            body_h = 0.80
        else:
            body_bot = 0.06
            body_h = 0.92
        body_cy = py + body_bot + body_h / 2
        head_cy = py + body_bot + body_h + R * 0.72

        # ---------- legs (dark capsules) ----------
        for side in (-1, 1):
            hipx = px + rx_ * side * 0.19
            hipz = pz + rz_ * side * 0.19
            if self.pose == 'sit':
                hip_y = py + 0.16
                knee = (hipx + fx * 0.50, py + 0.14, hipz + fz * 0.50)
                foot = (hipx + fx * 0.56 + rx_ * side * 0.05, 0.11, hipz + fz * 0.56 + rz_ * side * 0.05)
                sc.caps((hipx, hip_y, hipz), knee, 0.075, self.m_ink)
                sc.caps(knee, foot, 0.075, self.m_ink)
                sc.ellip((foot[0] + fx * 0.07, 0.075, foot[2] + fz * 0.07), (0.12, 0.070, 0.15), self.m_shoe,
                         rot=rot_xyz(0, yaw, 0))
            else:
                foot = (hipx + rx_ * side * 0.05, 0.09, hipz + rz_ * side * 0.05)
                sc.caps((hipx, py + body_bot + 0.12, hipz), foot, 0.075, self.m_ink)
                sc.ellip((foot[0] + fx * 0.06, 0.065, foot[2] + fz * 0.06), (0.12, 0.07, 0.15), self.m_shoe,
                         rot=rot_xyz(0, yaw, 0))

        # ---------- body (knit egg): breathes, leans and twists continuously ----------
        by = 1.0 + 0.018 * float(breath)
        bxz = 1.0 + 0.010 * float(breath)
        body_rot = rot_xyz(-math.degrees(lb) * 0.6, yaw + math.degrees(tw) * 0.55, math.degrees(sw_r) * 0.35)
        body_c = (px + math.sin(sw_r) * 0.06 + sh_dx * 0.25, body_cy + math.sin(lb) * 0.03, pz + sh_dz * 0.25)
        sc.ellip(body_c, (0.44 * bxz, (body_h / 2 + 0.06) * by, 0.40 * bxz), self.m_body, rot=body_rot)

        # ---------- ribbed knit collar + cream shirt collar (ride on the breathing/leaning chest) ----------
        col_y = py + body_bot + body_h - 0.02 + 0.010 * float(breath)
        col_x = px + fx * 0.02 + sh_dx * 0.70
        col_z = pz + fz * 0.02 + sh_dz * 0.70
        sc.cyl(col_x, col_z, col_y - 0.06, col_y + 0.075, 0.315, 0.245, self.m_knit)
        sc.cyl(col_x, col_z, col_y + 0.06, col_y + 0.115, 0.235, 0.215, self.m_collar)

        # ---------- arms ----------
        sh_y = py + body_bot + body_h * 0.80 + 0.010 * float(breath)
        sx = 0.36
        sh_cx = px + sh_dx
        sh_cz = pz + sh_dz
        defaults_l = (sh_cx - rx_ * (sx + 0.14) + fx * 0.30, sh_y - 0.48, sh_cz - rz_ * (sx + 0.14) + fz * 0.30)
        defaults_r = (sh_cx + rx_ * (sx + 0.14) + fx * 0.30, sh_y - 0.48, sh_cz + rz_ * (sx + 0.14) + fz * 0.30)
        if self.pose == 'stand':
            defaults_l = (sh_cx - rx_ * (sx + 0.20), sh_y - 0.62, sh_cz - rz_ * (sx + 0.20))
            defaults_r = (sh_cx + rx_ * (sx + 0.20), sh_y - 0.62, sh_cz + rz_ * (sx + 0.20))
        hl = hand_l if hand_l is not None else defaults_l
        hr = hand_r if hand_r is not None else defaults_r
        if arm_pose == 'type':
            # hands reach forward onto the keyboard (which sits slightly to the character's left: local right = -0.44)
            hl = (sh_cx + fx * 1.18 - rx_ * 0.59, sh_y - 0.47, sh_cz + fz * 1.18 - rz_ * 0.59)
            hr = (sh_cx + fx * 1.18 - rx_ * 0.29, sh_y - 0.47, sh_cz + fz * 1.18 - rz_ * 0.29)
        if typing is not None:
            # (phase, amp): fingers tap — small alternating lift + sideways scatter, continuous
            tp, ta = float(typing[0]), float(typing[1])
            tl_ = 0.018 * ta * math.sin(tp * 7.1 + 0.4) + 0.012 * ta * math.sin(tp * 2.3)
            tr_ = 0.018 * ta * math.sin(tp * 7.1 + 2.6) + 0.012 * ta * math.sin(tp * 2.3 + 0.7)
            sx_l = 0.045 * ta * math.sin(tp * 3.4 + 1.1)
            sx_r = 0.045 * ta * math.sin(tp * 3.7 + 3.0)
            hl = (hl[0] + rx_ * sx_l, hl[1] + tl_, hl[2] + rz_ * sx_l + fz * 0.010 * ta * math.sin(tp * 3.4))
            hr = (hr[0] + rx_ * sx_r, hr[1] + tr_, hr[2] + rz_ * sx_r + fz * 0.010 * ta * math.sin(tp * 3.7 + 1.2))
        if arms == 'float':
            # hands drift up and outward as the body levitates (continuous, caller passes arm_spread 0..1)
            k = float(arm_spread)
            hl = (sh_cx - rx_ * (0.62 + 0.16 * k) + fx * 0.42, sh_y - 0.62 + 0.30 * k, sh_cz - rz_ * (0.62 + 0.16 * k) + fz * 0.42)
            hr = (sh_cx + rx_ * (0.62 + 0.16 * k) + fx * 0.42, sh_y - 0.62 + 0.30 * k, sh_cz + rz_ * (0.62 + 0.16 * k) + fz * 0.42)
        for side, hand in ((-1, hl), (1, hr)):
            sh = (sh_cx + rx_ * side * sx, sh_y, sh_cz + rz_ * side * sx)
            # elbow: bowed outward + slightly down (natural arm arc, not a hinge)
            bow = 0.115
            elbow = ((sh[0] + hand[0]) / 2 - rx_ * side * bow, (sh[1] + hand[1]) / 2 - 0.055, (sh[2] + hand[2]) / 2 - rz_ * side * bow)
            sc.caps(sh, elbow, 0.060, self.m_ink)
            sc.caps(elbow, hand, 0.056, self.m_ink)
            # sleeve cuff near the wrist
            cxu = hand[0] * 0.78 + elbow[0] * 0.22 - sh[0] * 0.0
            cyu = hand[1] * 0.78 + elbow[1] * 0.22
            czu = hand[2] * 0.78 + elbow[2] * 0.22
            sc.sphere((cxu, cyu, czu), 0.072, self.m_knit, occ=0)
            # mitten hand: squashed ellipsoid oriented along the forearm + thumb bump
            fdx = hand[0] - elbow[0]; fdy = hand[1] - elbow[1]; fdz = hand[2] - elbow[2]
            fl = math.sqrt(fdx * fdx + fdy * fdy + fdz * fdz) + 1e-9
            fdx /= fl; fdy /= fl; fdz /= fl
            # build a rotation whose local Z is the forearm direction
            if abs(fdy) < 0.95:
                ux_ = -fdz; uy_ = 0.0; uz_ = fdx
            else:
                ux_ = 1.0; uy_ = 0.0; uz_ = 0.0
            ul = math.sqrt(ux_ * ux_ + uy_ * uy_ + uz_ * uz_) + 1e-9
            ux_ /= ul; uy_ /= ul; uz_ /= ul
            vx_ = fdy * uz_ - fdz * uy_; vy_ = fdz * ux_ - fdx * uz_; vz_ = fdx * uy_ - fdy * ux_
            hr = (ux_, vx_, fdx, uy_, vy_, fdy, uz_, vz_, fdz)
            hc_ = (hand[0] + fdx * 0.02, hand[1] + fdy * 0.02, hand[2] + fdz * 0.02)
            sc.ellip(hc_, (0.125, 0.105, 0.155), self.m_hand, rot=hr, occ=0)
            th = (hc_[0] + vx_ * 0.085 * side, hc_[1] + vy_ * 0.085 * side, hc_[2] + vz_ * 0.085 * side)
            sc.ellip(th, (0.060, 0.050, 0.085), self.m_hand, rot=hr, occ=0)

        # ---------- head ----------
        hx = px + fx * 0.10 + sh_dx * 0.55 + rx_ * float(head_lead[0]) + fx * float(head_lead[1])
        hz = pz + fz * 0.10 + sh_dz * 0.55 + rz_ * float(head_lead[0]) + fz * float(head_lead[1])
        hy = head_cy + breathe_y * 0.5 - 0.018 * float(breath) + 0.0
        # face orientation: local +Z -> facing dir, plus head_turn / nod / tilt (+ body twist carried through)
        face_yaw = yaw + head_turn + math.degrees(tw) * 0.45
        rot = rot_xyz(-head_nod - math.degrees(lb) * 0.35, face_yaw, self.head_tilt[1] + math.degrees(sw_r) * 0.6)
        # head sphere slightly oblate; tilt applied in the head's own frame (local z)
        Rl_tilt = rot_xyz(0, 0, self.head_tilt[0])
        head_rot = mat_mul(rot, Rl_tilt)
        self.face_prim = sc.ellip((hx, hy, hz), (R * 1.0, R * 0.985, R * 1.0), self.m_head, rot=head_rot)

        # ---------- hair (local head frame: +Z face, +Y up, +X = character's left) ----------
        def hl(a, e, rr):
            """unit vector at azimuth a (rad, 0 = front) and elevation e (rad) in head-local coords"""
            ce = math.cos(e)
            return (ce * math.sin(a) * rr, math.sin(e) * rr, ce * math.cos(a) * rr)

        def hw_pt(a, e, rr):
            v = hl(a, e, rr)
            return (hx + (head_rot[0] * v[0] + head_rot[1] * v[1] + head_rot[2] * v[2]) * R,
                    hy + (head_rot[3] * v[0] + head_rot[4] * v[1] + head_rot[5] * v[2]) * R,
                    hz + (head_rot[6] * v[0] + head_rot[7] * v[1] + head_rot[8] * v[2]) * R)

        def hw_dir(v):
            return (head_rot[0] * v[0] + head_rot[1] * v[1] + head_rot[2] * v[2],
                    head_rot[3] * v[0] + head_rot[4] * v[1] + head_rot[5] * v[2],
                    head_rot[6] * v[0] + head_rot[7] * v[1] + head_rot[8] * v[2])

        def hl_rot(a, e):
            """rotation matrix whose local +Y is the radial dir at (a,e), +X tangent around"""
            ce, se = math.cos(e), math.sin(e)
            uy = (ce * math.sin(a), se, ce * math.cos(a))
            ux = (math.cos(a), 0.0, -math.sin(a))
            uz = (uy[1] * ux[2] - uy[2] * ux[1], uy[2] * ux[0] - uy[0] * ux[2], uy[0] * ux[1] - uy[1] * ux[0])
            Rl = (ux[0], uy[0], uz[0], ux[1], uy[1], uz[1], ux[2], uy[2], uz[2])
            return mat_mul(head_rot, Rl)

        rng = np.random.default_rng(3 if self.style == 'hero' else 5)

        def hvec(a, e):
            return hl(a, e, 1.0)

        def addv(u, v, k=1.0):
            return (u[0] + v[0] * k, u[1] + v[1] * k, u[2] + v[2] * k)

        def norm(u):
            L = math.sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]) + 1e-9
            return (u[0] / L, u[1] / L, u[2] / L)

        def lock(a0, e0, a1, e1, r0, r1, r2, rr_out=1.0, mid_out=1.06):
            """A tapered hair lock lying on the scalp from (a0,e0) to (a1,e1): 2 capsules (fat root -> point tip)."""
            pb = hw_pt(a0, e0, rr_out)
            pm = hw_pt((a0 + a1) / 2, (e0 + e1) / 2, mid_out)
            pt_ = hw_pt(a1, e1, rr_out + 0.015)
            sc.caps(pb, pm, R * r0, self.m_hair, occ=0)
            sc.caps(pm, pt_, R * r1, self.m_hair, occ=0)
            # pointed tip
            d = norm(addv(hw_pt(a1, e1, 1.0), pm, -1.0))
            tip = (pt_[0] + d[0] * R * r2 * 2.2, pt_[1] + d[1] * R * r2 * 2.2, pt_[2] + d[2] * R * r2 * 2.2)
            sc.caps(pt_, tip, R * r2, self.m_hair, occ=0)

        # 1) skull cap: oblate mass over the top + back (hair volume; face stays clear)
        hc_local = hw_dir((0.0, 0.22, -0.10))
        cc = (hx + hc_local[0] * R, hy + hc_local[1] * R, hz + hc_local[2] * R)
        sc.ellip(cc, (R * 1.015, R * 0.82, R * 0.975), self.m_hair_cap, rot=head_rot, occ=0)
        # 2) back shell down to the nape
        hc2 = hw_dir((0.0, -0.02, -0.34))
        sc.ellip((hx + hc2[0] * R, hy + hc2[1] * R, hz + hc2[2] * R), (R * 0.935, R * 0.98, R * 0.90), self.m_hair_cap, rot=head_rot, occ=0)

        # 3) fringe: slim pointed locks rooted just above the brows, sweeping to the left
        fringe = [  # (a0_deg, e0_deg, da_deg, e1_deg, r0)
            (-72, 40, 10, 22, 0.058), (-58, 43, 12, 25, 0.064), (-44, 45, 13, 27, 0.068),
            (-30, 46, 14, 28, 0.070), (-16, 47, 14, 28, 0.072), (-2, 47, 15, 29, 0.072),
            (12, 47, 15, 29, 0.072), (26, 46, 14, 28, 0.070), (40, 45, 13, 27, 0.068),
            (54, 43, 12, 25, 0.064), (68, 40, 10, 22, 0.058),
        ]
        for (a0d, e0d, dad, e1d, r0) in fringe:
            lock(math.radians(a0d), math.radians(e0d), math.radians(a0d + dad), math.radians(e1d),
                 r0, r0 * 0.80, r0 * 0.42, rr_out=0.98, mid_out=1.055)

        # 3b) short sideburn locks in front of the ears
        for side in (-1, 1):
            lock(math.radians(side * 76), math.radians(36), math.radians(side * 82), math.radians(6),
                 0.062, 0.050, 0.026, rr_out=0.985, mid_out=1.03)

        # 3c) crown chunks: chunky tufts covering the whole dome (gives a clumped, sculpted silhouette)
        crown_locks = [(0, 84, 0, 60, 0.095), (0, 84, 60, 64, 0.090), (0, 84, -60, 64, 0.090),
                       (0, 84, 120, 66, 0.090), (0, 84, -120, 66, 0.090), (0, 82, 180, 62, 0.092),
                       (0, 70, 30, 48, 0.092), (0, 70, -30, 48, 0.092), (0, 70, 90, 50, 0.088),
                       (0, 70, -90, 50, 0.088), (0, 70, 150, 52, 0.088), (0, 70, -150, 52, 0.088),
                       (0, 58, 15, 34, 0.084), (0, 58, -15, 34, 0.084), (0, 58, 105, 38, 0.080),
                       (0, 58, -105, 38, 0.080), (0, 58, 165, 40, 0.082), (0, 58, -165, 40, 0.082)]
        for (a0d, e0d, a1d, e1d, r0) in crown_locks:
            lock(math.radians(a0d), math.radians(e0d), math.radians(a1d), math.radians(e1d),
                 r0, r0 * 0.90, r0 * 0.55, rr_out=0.86, mid_out=1.055)

        # 3d) back hair strands (visible from behind): rows flowing from crown down to the nape
        back_rows = [(160, 44, 158, 2, 0.080), (180, 42, 180, -6, 0.084), (200, 44, 202, 0, 0.080),
                     (142, 38, 146, 10, 0.072), (218, 38, 214, 10, 0.072),
                     (170, 30, 170, -20, 0.074), (190, 30, 190, -20, 0.074)]
        for (a0d, e0d, a1d, e1d, r0) in back_rows:
            lock(math.radians(a0d), math.radians(e0d), math.radians(a1d), math.radians(e1d),
                 r0, r0 * 0.78, r0 * 0.40, rr_out=0.975, mid_out=1.03)

        # 4) crown spikes: chunky tapered tufts sticking up and outward
        spikes = [(0.30, 58, 0.50, 0.55, 0.118), (-0.48, 62, 0.48, -0.50, 0.114),
                  (0.95, 52, 0.44, 0.45, 0.106), (-1.05, 50, 0.42, -0.42, 0.104),
                  (1.52, 46, 0.38, 0.32, 0.096), (-1.62, 44, 0.36, -0.32, 0.094),
                  (0.08, 76, 0.44, 0.28, 0.110), (-0.72, 78, 0.42, -0.28, 0.106),
                  (0.85, 70, 0.38, 0.26, 0.098), (-1.32, 64, 0.36, -0.24, 0.092),
                  (2.20, 40, 0.30, 0.15, 0.084), (-2.30, 40, 0.32, -0.15, 0.084)]
        for (ad, ed, L, lean, br) in spikes:
            a = math.radians(ad); e = math.radians(ed)
            rad = norm(hvec(a, e))
            upv = norm(addv(hvec(a, e + 0.12), rad, -1.0))
            tanv = norm(addv(hvec(a + 0.12, e), rad, -math.cos(0.12)))
            d = norm(addv(addv(upv, rad, 1.0), tanv, lean))
            pb = hw_pt(a, e, 0.86)
            dirw = hw_dir(d)
            pm = (pb[0] + dirw[0] * R * L * 0.48, pb[1] + dirw[1] * R * L * 0.48, pb[2] + dirw[2] * R * L * 0.48)
            pt_ = (pb[0] + dirw[0] * R * L * 0.82, pb[1] + dirw[1] * R * L * 0.82, pb[2] + dirw[2] * R * L * 0.82)
            tip = (pb[0] + dirw[0] * R * L, pb[1] + dirw[1] * R * L, pb[2] + dirw[2] * R * L)
            sc.caps(pb, pm, R * br, self.m_hair, occ=0)
            sc.caps(pm, pt_, R * br * 0.62, self.m_hair, occ=0)
            sc.caps(pt_, tip, R * br * 0.26, self.m_hair, occ=0)

        # 4) neck + white shirt collar points
        sc.caps((hx - fx * 0.02, col_y - 0.04, hz - fz * 0.02), (hx, hy - R * 0.86, hz), 0.105, self.m_ink, occ=0)
        col_r = rot_xyz(0, yaw, 0)
        for side in (-1, 1):
            cpos = (px + fx * 0.27 + rx_ * side * 0.11, col_y - 0.10, pz + fz * 0.27 + rz_ * side * 0.11)
            sc.ellip(cpos, (0.105, 0.035, 0.085), self.m_collar, rot=mat_mul(col_r, rot_xyz(0, 0, side * 24)), occ=0)

        self.face_frame = dict(c=(hx, hy, hz), R=R, rot=head_rot)
        self.head_center = (hx, hy, hz)
        sc.face_prim = self.face_prim
        # ---- expression blending: lerp every EXPR key between expr and expr2 by expr_w ----
        e1 = EXPR.get(expression, EXPR['neutral'])
        fp = dict(face_params or {})
        if expr2 is not None and float(expr_w) > 0.001:
            e2 = EXPR.get(expr2, EXPR['neutral'])
            w = float(expr_w)
            blended = {}
            for k in e1:
                v1, v2 = e1[k], e2.get(k, e1[k])
                if isinstance(v1, (int, float)) and isinstance(v2, (int, float)) and k not in ('mouth',):
                    blended[k] = v1 + (v2 - v1) * w
            if 'mouth' in e1 and e1['mouth'] == e2.get('mouth'):
                blended['mouth'] = e1['mouth']
            elif w > 0.5:
                blended['mouth'] = e2.get('mouth', e1['mouth'])
            fp = {**blended, **fp}
            if w > 0.92:
                expression = expr2
                fp.pop('mouth', None)
        # blink is continuous 0..1 (or bool -> boosted to a crisp 0.14 s event by the caller)
        bl = float(blink) if not isinstance(blink, bool) else (1.0 if blink else 0.0)
        fp_key = tuple(sorted(fp.items())) if fp else None
        self.face_tex = face_texture(expression, 0.0, bl, look, self.style, 384, viseme=viseme,
                                     mouth_open=float(mouth_open) if mouth_open else float(mouth),
                                     params=fp_key)
        return dict(face_prim=self.face_prim, face_frame=self.face_frame, face_tex=self.face_tex,
                    anchor=(px, py, pz), head=(hx, hy, hz), head_r=R)
