"""character.py — real 3D hero character: sphere head with a flat painted face (projected on the sphere),
elliptical knit sweater body, capsule limbs, glossy ball hands, faceted hair cap + spikes.
The face texture is drawn in 2D (PIL) and mapped onto the sphere in the tracer's face pass.
"""
from __future__ import annotations
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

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


@lru_cache(maxsize=128)
def face_texture(expression='neutral', mouth=0.0, blink=False, look=(0.0, 0.0), style='hero', size=384):
    """Ink alpha map (float32 H×W in [0,1]) for the head sphere. u: az -AZ_W..+AZ_W (left→right on texture),
    v: el EL_TOP..EL_BOT (top→bottom)."""
    ss = 3
    S = size * ss
    img = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(img)
    # px per radian (horizontal / vertical)
    prh = S / (2 * AZ_W)
    prv = S / (EL_TOP - EL_BOT)
    lw = max(2, int(0.060 * prh * 0.82))

    def P(az, el):
        return ((az + AZ_W) / (2 * AZ_W) * S, (EL_TOP - el) / (EL_TOP - EL_BOT) * S)

    def stroke(pts, width, fill=255):
        w = max(2, int(width))
        d.line([P(a, e) for a, e in pts], fill=fill, width=w, joint='curve')
        for a, e in (pts[0], pts[-1]):
            x, y = P(a, e)
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)

    def ellipse(az, el, rx, ry, fill=255):
        x, y = P(az, el)
        d.ellipse([x - rx * prh, y - ry * prv, x + rx * prh, y + ry * prv], fill=fill)

    def brow(side, tilt=0.0, lift=0.0, thick=1.0, arch=0.5):
        ex = side * EYE_DX
        by = BROW_Y + lift
        L = 0.27
        outer = tilt * (1.0 if side < 0 else -1.0) * 0.135
        p0 = (ex - L, by + outer)
        p1 = (ex, by + arch * 0.075)
        p2 = (ex + L, by - outer * 0.35)
        pts = []
        for t in np.linspace(0, 1, 9):
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
        stroke(pts, lw * 2.1 * thick)

    def ring_eye(side, rx=0.165, ry=0.195, pupil=0.062, lift=0.0, dx=0.0):
        ex = side * EYE_DX + dx
        ey = EYE_Y + lift
        ellipse(ex, ey, rx, ry, fill=0)
        # ring
        x, y = P(ex, ey)
        d.ellipse([x - rx * prh, y - ry * prv, x + rx * prh, y + ry * prv], outline=255, width=int(max(2, lw * 1.35)))
        # pupil + highlight
        px_ = ex + look[0] * rx * 0.35 + 0.015
        py_ = ey - 0.02 + look[1] * ry * 0.3
        ellipse(px_, py_, pupil, pupil)
        ellipse(px_ - 0.025, py_ + 0.028, pupil * 0.34, pupil * 0.34, fill=0)

    def lid_eye(side, drop=0.35, lift=0.0):
        ex = side * EYE_DX
        ey = EYE_Y + lift
        rx, ry = 0.17, 0.175
        # white below the lid (cleared hole) + lid line + pupil
        ellipse(ex, ey - ry * 0.42, rx, ry * 0.62, fill=0)
        ellipse(ex + 0.02 + look[0] * 0.05, ey - ry * 0.30, 0.058, 0.062)
        y_lid = ey + ry * (0.25 + drop * 0.42)
        stroke([(ex - rx * 1.08, y_lid + 0.012), (ex, y_lid), (ex + rx * 1.08, y_lid + 0.012)], lw * 2.3)

    def closed_eye(side, lift=0.0):
        ex = side * EYE_DX
        ey = EYE_Y + lift
        rx = 0.165
        stroke([(ex - rx, ey + 0.012), (ex - rx * 0.4, ey - 0.048), (ex + rx * 0.4, ey - 0.048), (ex + rx, ey + 0.012)], lw * 1.85)

    def mouth_shape(kind, open_amt=0.0):
        mx, my = 0.0, MOUTH_Y
        w = 0.16
        if kind == 'dot':
            ellipse(mx + 0.02, my + 0.01, 0.052, 0.036, 0.3) if False else ellipse(mx + 0.02, my + 0.01, 0.052, 0.034)
        elif kind == 'flat':
            stroke([(mx - w, my), (mx + w, my)], lw * 1.5)
        elif kind == 'smile':
            stroke([(mx - w, my + 0.03), (mx, my - 0.065), (mx + w, my + 0.03)], lw * 1.6)
        elif kind == 'smirk':
            stroke([(mx - w, my - 0.01), (mx, my - 0.05), (mx + w * 0.9, my + 0.045)], lw * 1.6)
        elif kind == 'frown':
            stroke([(mx - w * 0.9, my - 0.05), (mx, my + 0.03), (mx + w * 0.9, my - 0.05)], lw * 1.6)
        elif kind == 'o':
            ellipse(mx, my, 0.062, 0.085)
        elif kind == 'open':
            ry = 0.05 + 0.095 * open_amt
            rx = 0.085 + 0.035 * open_amt
            ellipse(mx, my, rx, ry)
            if open_amt > 0.45:
                ellipse(mx, my - ry * 0.35, rx * 0.55, ry * 0.32, fill=0)

    expr = expression
    if expr == 'shock':
        brow(-1, -0.5, lift=0.12); brow(1, -0.5, lift=0.12)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1, rx=0.185, ry=0.215, pupil=0.058); ring_eye(1, rx=0.185, ry=0.215, pupil=0.058)
        mouth_shape('o' if mouth < 0.3 else 'open', mouth)
    elif expr == 'worried':
        brow(-1, 0.65, lift=0.02, thick=0.95); brow(1, 0.65, lift=0.02, thick=0.95)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1, rx=0.155, ry=0.175, pupil=0.07); ring_eye(1, rx=0.155, ry=0.175, pupil=0.07)
        mouth_shape('frown')
    elif expr == 'angry':
        brow(-1, -0.8, lift=0.02, thick=1.15); brow(1, -0.8, lift=0.02, thick=1.15)
        lid_eye(-1, drop=0.45); lid_eye(1, drop=0.45)
        mouth_shape('flat')
    elif expr == 'happy':
        brow(-1, 0.2, lift=0.08); brow(1, 0.2, lift=0.08)
        for side in (-1, 1):
            ex = side * EYE_DX
            stroke([(ex - 0.16, EYE_Y + 0.06), (ex, EYE_Y - 0.075), (ex + 0.16, EYE_Y + 0.06)], lw * 1.9)
        mouth_shape('smile')
    elif expr == 'smug':
        brow(-1, -0.15, lift=0.02); brow(1, -0.45, lift=0.09)
        if blink: closed_eye(-1); closed_eye(1)
        else: lid_eye(-1, drop=0.25); lid_eye(1, drop=0.40)
        mouth_shape('smirk')
    elif expr == 'sleepy':
        brow(-1, 0.15, lift=0.02); brow(1, 0.15, lift=0.02)
        if blink: closed_eye(-1); closed_eye(1)
        else: lid_eye(-1, drop=0.62); lid_eye(1, drop=0.62)
        mouth_shape('dot' if mouth < 0.15 else 'open', mouth)
    elif expr == 'closed':   # eyes fully closed, content (the "everything/heavy" beat)
        brow(-1, 0.1, lift=0.04); brow(1, 0.1, lift=0.04)
        closed_eye(-1, lift=-0.04); closed_eye(1, lift=-0.04)
        mouth_shape('flat' if mouth < 0.15 else 'open', mouth)
    elif expr == 'talk':
        brow(-1, -0.15, lift=0.05); brow(1, -0.15, lift=0.05)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1, rx=0.155, ry=0.18, pupil=0.062); ring_eye(1, rx=0.155, ry=0.18, pupil=0.062)
        mouth_shape('open', max(0.12, mouth))
    else:  # neutral
        brow(-1, 0.08); brow(1, 0.08)
        if blink: closed_eye(-1); closed_eye(1)
        else: ring_eye(-1); ring_eye(1)
        mouth_shape('flat' if mouth < 0.15 else 'open', mouth)

    if style == 'friend':
        for side in (-1, 1):
            ex = side * EYE_DX
            ellipse(ex - side * 0.02, EYE_Y - 0.27, 0.115, 0.07, 0)  # (blush handled via alpha 0 no-op)
            for k in range(3):
                lx = ex + side * (0.17 + 0.012 * k)
                stroke([(lx, EYE_Y + 0.14), (lx + side * 0.055, EYE_Y + 0.22 + 0.02 * k)], lw * 0.9)

    out = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    return out


class Character3D:
    """Builds and adds the character into a Scene3D. All dimensions in world units (head radius ≈ 0.62)."""

    def __init__(self, sc: Scene3D, style='hero', position=(0, 0, 0), facing=(0.0, 1.0, 0.0), pose='sit',
                 head_tilt=(0.0, 0.0), lean=0.0):
        self.sc = sc
        self.style = style
        knit = sc.add_tex(_tex('knit_green.png' if style == 'hero' else 'knit_orange.png', (192, 192)))
        self.m_ink = sc.mat((0.115, 0.075, 0.10), spec=0.10)            # dark aubergine ink (limbs, outline tone)
        if style == 'hero':
            body_col = (0.30, 0.50, 0.17)
            self.m_hair = sc.mat((0.20, 0.115, 0.07), spec=0.10)
            self.m_collar = sc.mat((0.92, 0.60, 0.38), spec=0.05)
        else:
            body_col = (0.80, 0.40, 0.15)
            self.m_hair = sc.mat((0.66, 0.17, 0.10), spec=0.10)
            self.m_collar = sc.mat((0.95, 0.83, 0.70), spec=0.05)
        self.m_body = sc.mat(body_col, spec=0.03, tex=knit, pat=3, tsc=(4.2, 4.2), emit=(0.045, 0.06, 0.03))
        self.m_head = sc.mat((1.0, 0.955, 0.905), spec=0.05, emit=(0.46, 0.41, 0.36))
        self.m_hand = sc.mat((0.035, 0.025, 0.04), spec=0.55)
        self.m_shoe = sc.mat((0.075, 0.05, 0.08), spec=0.2)
        self.px, self.py, self.pz = position
        self.facing = facing  # (yaw_deg, unused) -> we store yaw
        self.yaw = facing[0]
        self.pose = pose
        self.head_tilt = head_tilt
        self.lean = lean
        self.R = 0.60

    def build(self, expression='neutral', mouth=0.0, blink=False, look=(0.0, 0.0), arm_pose='type',
              head_turn=0.0, head_nod=0.0, hand_l=None, hand_r=None, bob=0.0, float_y=0.0, head_tilt=(0.0, 0.0)):
        """Add the primitives to the scene. Returns dict(face_prim, face_frame, anchor=(x,y,z))."""
        sc = self.sc
        yaw = self.yaw
        # unit vectors in world: forward (facing dir) and right
        fyaw = math.radians(yaw)
        fx, fz = math.sin(fyaw), math.cos(fyaw)
        rx_, rz_ = math.cos(fyaw), -math.sin(fyaw)
        px, py, pz = self.px, self.py + float(bob) + float(float_y), self.pz
        R = self.R
        self.head_tilt = (float(head_tilt[0]), float(head_tilt[1]))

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

        # ---------- body (knit egg) ----------
        sc.ellip((px, body_cy, pz), (0.44, body_h / 2 + 0.06, 0.40), self.m_body, rot=rot_xyz(0, yaw, 0))

        # ---------- collar ----------
        col_y = py + body_bot + body_h - 0.02
        sc.cyl(px + fx * 0.02, pz + fz * 0.02, col_y - 0.02, col_y + 0.10, 0.30, 0.24, self.m_collar)

        # ---------- arms ----------
        sh_y = py + body_bot + body_h * 0.80
        sx = 0.36
        defaults_l = (px - rx_ * (sx + 0.14) + fx * 0.30, sh_y - 0.48, pz - rz_ * (sx + 0.14) + fz * 0.30)
        defaults_r = (px + rx_ * (sx + 0.14) + fx * 0.30, sh_y - 0.48, pz + rz_ * (sx + 0.14) + fz * 0.30)
        if self.pose == 'stand':
            defaults_l = (px - rx_ * (sx + 0.20), sh_y - 0.62, pz - rz_ * (sx + 0.20))
            defaults_r = (px + rx_ * (sx + 0.20), sh_y - 0.62, pz + rz_ * (sx + 0.20))
        hl = hand_l if hand_l is not None else defaults_l
        hr = hand_r if hand_r is not None else defaults_r
        if arm_pose == 'type':
            # hands reach forward onto the keyboard (which sits slightly to the character's left: local right = -0.44)
            hl = (px + fx * 1.18 - rx_ * 0.59, sh_y - 0.47, pz + fz * 1.18 - rz_ * 0.59)
            hr = (px + fx * 1.18 - rx_ * 0.29, sh_y - 0.47, pz + fz * 1.18 - rz_ * 0.29)
        for side, hand in ((-1, hl), (1, hr)):
            sh = (px + rx_ * side * sx, sh_y, pz + rz_ * side * sx)
            elbow = ((sh[0] + hand[0]) / 2 - rx_ * side * 0.08, (sh[1] + hand[1]) / 2 + 0.02, (sh[2] + hand[2]) / 2 - rz_ * side * 0.08)
            sc.caps(sh, elbow, 0.052, self.m_ink)
            sc.caps(elbow, hand, 0.052, self.m_ink)
            sc.sphere(hand, 0.140, self.m_hand, occ=0)

        # ---------- head ----------
        hx = px + fx * 0.10 + rx_ * 0.0
        hz = pz + fz * 0.10
        hy = head_cy
        # face orientation: local +Z -> facing dir, plus head_turn / nod / tilt
        face_yaw = yaw + head_turn
        rot = rot_xyz(-head_nod, face_yaw, self.head_tilt[1])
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

        # 1) sculpted hair: oblate mass sitting on the top of the head (leaves the face clear in front)
        hc_local = hw_dir((0.0, 0.20, -0.10))
        cc = (hx + hc_local[0] * R, hy + hc_local[1] * R, hz + hc_local[2] * R)
        sc.ellip(cc, (R * 1.03, R * 0.84, R * 0.985), self.m_hair, rot=head_rot, occ=0)
        # 2) back shell: covers the whole back hemisphere of the head (hair flows down to the neck)
        hc2 = hw_dir((0.0, 0.00, -0.30))
        sc.ellip((hx + hc2[0] * R, hy + hc2[1] * R, hz + hc2[2] * R), (R * 0.965, R * 0.995, R * 0.92), self.m_hair, rot=head_rot, occ=0)
        def hvec(a, e):
            return hl(a, e, 1.0)

        def addv(u, v, k=1.0):
            return (u[0] + v[0] * k, u[1] + v[1] * k, u[2] + v[2] * k)

        def norm(u):
            L = math.sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]) + 1e-9
            return (u[0] / L, u[1] / L, u[2] / L)

        # 3) front fringe: chunky tufts lying on the forehead, sweeping to the character's left (az +)
        n_f = 8
        for i in range(n_f):
            a0 = math.radians(-66 + i * (116.0 / (n_f - 1)))
            e0 = math.radians(46)
            a1 = a0 + math.radians(15 + 7 * (i % 2))
            e1 = math.radians(27 + 5 * ((i * 3) % 4))
            pb = hw_pt(a0, e0, 1.0)
            pm = hw_pt((a0 + a1) / 2 + 0.03, (e0 + e1) / 2 + 0.05, 1.05)
            pt_ = hw_pt(a1, e1, 1.03)
            sc.caps(pb, pm, R * 0.095, self.m_hair, occ=0)
            sc.caps(pm, pt_, R * 0.050, self.m_hair, occ=0)

        # 3b) side locks framing the face (hang down past the temples)
        for side in (-1, 1):
            a = math.radians(side * 66)
            pb = hw_pt(a, math.radians(44), 0.98)
            pm = hw_pt(a, math.radians(28), 1.02)
            pt_ = hw_pt(a + side * 0.04, math.radians(12), 1.0)
            sc.caps(pb, pm, R * 0.10, self.m_hair, occ=0)
            sc.caps(pm, pt_, R * 0.052, self.m_hair, occ=0)

        # 4) crown spikes: chunky tapered tufts sticking up and slightly out (two-capsule taper)
        #    (az_deg, el_deg, length, lean_out, base_r)
        spikes = [(0.30, 54, 0.50, 0.55, 0.130), (-0.48, 58, 0.48, -0.50, 0.125),
                  (0.95, 48, 0.44, 0.45, 0.115), (-1.05, 46, 0.42, -0.42, 0.115),
                  (1.55, 42, 0.38, 0.32, 0.105), (-1.65, 40, 0.36, -0.32, 0.105),
                  (0.08, 72, 0.44, 0.28, 0.120), (-0.72, 74, 0.42, -0.28, 0.115),
                  (0.85, 66, 0.38, 0.26, 0.105), (-1.32, 60, 0.36, -0.24, 0.10),
                  (2.20, 36, 0.30, 0.15, 0.092), (-2.30, 36, 0.32, -0.15, 0.092)]
        for (ad, ed, L, lean, br) in spikes:
            a = math.radians(ad); e = math.radians(ed)
            rad = norm(hvec(a, e))
            upv = norm(addv(hvec(a, e + 0.12), rad, -1.0))
            tanv = norm(addv(hvec(a + 0.12, e), rad, -math.cos(0.12)))
            d = norm(addv(addv(upv, rad, 1.0), tanv, lean))
            pb = hw_pt(a, e, 0.88)
            dirw = hw_dir(d)
            pm = (pb[0] + dirw[0] * R * L * 0.5, pb[1] + dirw[1] * R * L * 0.5, pb[2] + dirw[2] * R * L * 0.5)
            pt_ = (pb[0] + dirw[0] * R * L, pb[1] + dirw[1] * R * L, pb[2] + dirw[2] * R * L)
            sc.caps(pb, pm, R * br, self.m_hair, occ=0)
            sc.caps(pm, pt_, R * br * 0.45, self.m_hair, occ=0)

        # 4) neck + white shirt collar points
        sc.caps((hx - fx * 0.02, col_y - 0.04, hz - fz * 0.02), (hx, hy - R * 0.86, hz), 0.105, self.m_ink, occ=0)
        col_r = rot_xyz(0, yaw, 0)
        for side in (-1, 1):
            cpos = (px + fx * 0.27 + rx_ * side * 0.11, col_y - 0.10, pz + fz * 0.27 + rz_ * side * 0.11)
            sc.ellip(cpos, (0.105, 0.035, 0.085), self.m_collar, rot=mat_mul(col_r, rot_xyz(0, 0, side * 24)), occ=0)

        self.face_frame = dict(c=(hx, hy, hz), R=R, rot=head_rot)
        self.head_center = (hx, hy, hz)
        sc.face_prim = self.face_prim
        self.face_tex = face_texture(expression, round(mouth * 3) / 3.0, blink, look, self.style)
        return dict(face_prim=self.face_prim, face_frame=self.face_frame, face_tex=self.face_tex,
                    anchor=(px, py, pz), head=(hx, hy, hz), head_r=R)
