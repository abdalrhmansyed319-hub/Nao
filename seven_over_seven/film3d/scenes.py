# -*- coding: utf-8 -*-
"""scenes.py — 3D diorama scenes for «سبعةٌ على سبعة» (ray-traced, Wes-Anderson tableau framing).

Each scene function builds a Scene3D (room/props/lights) + characters + per-frame camera/pose,
returns dict(sc=..., faces=[(prim, frame, tex)...], cam=(pos, tgt, fov), expo, look).
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tracer import Scene3D  # noqa
import chars3d as C  # noqa

TEX = HERE / 'textures'


def tex(name, size=(256, 256)):
    return np.asarray(Image.open(TEX / f'{name}.png').convert('RGB').resize(size, Image.LANCZOS), np.float32) / 255.0


def smooth(a, b, t):
    p = min(1.0, max(0.0, (t - a) / max(1e-6, b - a)))
    return p * p * (3 - 2 * p)


# ---------------------------------------------------------------- shared builders
def sky_tex(stops):
    """Vertical gradient texture from list of (pos 0..1 top→bottom, hex colour)."""
    h = 256
    arr = np.zeros((h, 16, 3), np.float32)
    cols = []
    for p, hx in stops:
        hx = hx.lstrip('#'); cols.append((p, tuple(int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))))
    for y in range(h):
        p = y / (h - 1)
        for k in range(len(cols) - 1):
            if cols[k][0] <= p <= cols[k + 1][0]:
                f = (p - cols[k][0]) / max(1e-6, cols[k + 1][0] - cols[k][0])
                c = tuple(cols[k][1][i] + (cols[k + 1][1][i] - cols[k][1][i]) * f for i in range(3))
                arr[y, :, :] = c
                break
    return arr


def add_sky(sc, stops, y0=-4.0, y1=30.0, z=-60.0, emit=1.0):
    t = sc.add_tex(sky_tex(stops))
    m = sc.mat((1, 1, 1), spec=0.0, emit=(emit, emit, emit), tex=t, pat=2, tsc=(1.0, 1.0))
    sc.quad(2, z, -120, 120, y0, y1, m, occ=0)


def add_sea(sc, y=0.0, col=(0.08, 0.17, 0.22), spec=0.35, z0=-150.0, z1=30.0, x0=-90.0, x1=90.0):
    t = sc.add_tex(tex('wood'))
    m = sc.mat(col, spec=spec, tex=t, pat=1, tsc=(0.03, 0.03), bump=0.15)
    sc.quad(1, y, x0, x1, z0, z1, m, occ=0)


def lighthouse(sc, cx, cz, base_y=0.0, h=11.0, r0=1.25, r1=0.72, white=(0.93, 0.90, 0.84), lamp_emit=0.0, red=True):
    m_tow = sc.mat(white, spec=0.12, bump=0.15)
    m_dark = sc.mat((0.12, 0.13, 0.15), spec=0.25)
    m_band = sc.mat((0.62, 0.16, 0.13), spec=0.15) if red else m_tow
    seg = 4
    for k in range(seg):
        y0 = base_y + h * k / seg; y1 = base_y + h * (k + 1) / seg
        ra = r0 + (r1 - r0) * k / seg; rb = r0 + (r1 - r0) * (k + 1) / seg
        sc.cyl(cx, cz, y0, y1, ra, rb, m_band if k == 1 else m_tow, occ=0)
    gy = base_y + h
    sc.cyl(cx, cz, gy, gy + 0.16, r1 + 0.28, r1 + 0.28, m_dark, occ=0)                 # gallery
    sc.cyl(cx, cz, gy + 0.16, gy + 1.15, r1 * 0.82, r1 * 0.82, sc.mat((0.75, 0.86, 0.90), spec=0.5, emit=(0.05, 0.05, 0.05)), occ=0)  # lantern glass
    sc.cyl(cx, cz, gy + 1.15, gy + 1.5, r1 * 1.05, 0.02, m_dark, occ=0)                 # roof
    if lamp_emit > 0:
        sc.sphere((cx, gy + 0.62, cz), 0.30, sc.mat((0, 0, 0), spec=0.0, emit=(lamp_emit, lamp_emit * 0.82, lamp_emit * 0.5)), occ=0)
    # door
    sc.box((cx, base_y + 0.75, cz + r0 - 0.02), (0.42, 0.75, 0.05), sc.mat((0.22, 0.36, 0.26), spec=0.2), occ=0)


def pier(sc, z, x0, x1, y=0.55, w=1.4, col=(0.42, 0.30, 0.18), post=True):
    t = sc.add_tex(tex('wood'))
    m = sc.mat(col, spec=0.12, tex=t, pat=4, tsc=(0.7, 0.6), bump=0.4)
    n = max(1, int((x1 - x0) / 2.4))
    for k in range(n):
        xa = x0 + (x1 - x0) * k / n; xb = x0 + (x1 - x0) * (k + 1) / n - 0.06
        sc.box(((xa + xb) / 2, y, z), ((xb - xa) / 2, 0.05, w), m, occ=0)
    if post:
        for k in range(int((x1 - x0) / 3.0) + 1):
            px = x0 + 0.3 + k * 3.0
            sc.cyl(px, z + w * 0.8, -0.6, y + 0.35, 0.10, 0.09, sc.mat((0.22, 0.15, 0.09), spec=0.1), occ=0)
            sc.cyl(px, z - w * 0.8, -0.6, y + 0.35, 0.10, 0.09, sc.mat((0.22, 0.15, 0.09), spec=0.1), occ=0)


def boat(sc, x, z, y=0.0, s=1.0, yaw=0.0, hull=(0.80, 0.56, 0.12), cabin=(0.86, 0.82, 0.70), lantern=0.0, horn=False, mast=False):
    r = C.rot_xyz(0, yaw, 0)
    m_hull = sc.mat(hull, spec=0.18)
    # hull: squashed ellipsoid + a box keel line
    sc.ellip((x, y + 0.22 * s, z), (1.65 * s, 0.30 * s, 0.62 * s), m_hull, rot=r, occ=0)
    sc.box((x, y + 0.72 * s, z), (0.55 * s, 0.28 * s, 0.36 * s), sc.mat(cabin, spec=0.15), occ=0)
    sc.box((x + 0.1 * s, y + 0.80 * s, z + 0.38 * s), (0.28 * s, 0.11 * s, 0.03 * s), sc.mat((0.10, 0.13, 0.16), spec=0.3), occ=0)
    if mast:
        sc.caps((x - 0.6 * s, y + 0.7 * s, z), (x - 0.6 * s, y + 2.1 * s, z), 0.045 * s, sc.mat((0.30, 0.20, 0.12), spec=0.15), occ=0)
    if lantern > 0:
        sc.sphere((x + 1.1 * s, y + 0.9 * s, z), 0.13 * s, sc.mat((0, 0, 0), spec=0.0, emit=(lantern * 2.4, lantern * 1.9, lantern * 1.0)), occ=0)
    if horn:
        sc.caps((x - 0.2 * s, y + 1.05 * s, z), (x + 0.25 * s, y + 1.2 * s, z), 0.07 * s, sc.mat((0.75, 0.72, 0.66), spec=0.3), occ=0)


def make_char(sc, style, pos, facing=0.0, scale=1.0):
    c = C.Character3D(sc, style, position=pos, facing=facing, scale=scale)
    c.add_pose()
    return c


# ---------------------------------------------------------------- SCENE 1 — keeper's room (0–40)
def scene1(tl, dur, t):
    sc = Scene3D(); sc.interior = True
    plaster = sc.add_tex(tex('plaster')); wood = sc.add_tex(tex('wood'))
    m_wall = sc.mat((0.80, 0.55, 0.36), spec=0.05, tex=plaster, pat=1, tsc=(0.55, 0.55), bump=0.35)
    m_floor = sc.mat((0.44, 0.29, 0.19), spec=0.16, tex=wood, pat=4, tsc=(0.45, 0.45), bump=0.45)
    m_ceil = sc.mat((0.60, 0.40, 0.27), spec=0.02, tex=plaster, pat=1, tsc=(0.4, 0.4))
    m_wood = sc.mat((0.50, 0.30, 0.16), spec=0.18, tex=wood, pat=4, tsc=(0.8, 0.6), bump=0.45)
    m_dark = sc.mat((0.10, 0.085, 0.09), spec=0.25)
    R = 4.4; CH = 2.75
    sc.cyl(0.0, 0.0, -0.2, CH, R, R, m_wall, occ=0)
    sc.quad(1, 0.0, -6, 6, -6, 6, m_floor)
    sc.quad(1, CH, -6, 6, -6, 6, m_ceil)
    # window slit on the left (sunset beam)
    m_glow = sc.mat((0, 0, 0), spec=0.0, emit=(2.6, 1.35, 0.55))
    sc.quad(0, -R + 0.04, -0.45, 0.45, 1.25, 2.35, m_glow, occ=0)
    # table (center) + legs
    sc.rbox((0.0, 0.70, 0.05), (0.86, 0.045, 0.46), 0.02, m_wood, occ=0)
    for (lx, lz) in ((-0.70, -0.30), (0.70, -0.30), (-0.70, 0.40), (0.70, 0.40)):
        sc.cyl(lx, lz, 0.0, 0.68, 0.055, 0.05, m_wood, occ=0)
    # ledger (open book: two thin white slabs) + cups + salt box
    m_paper = sc.mat((0.92, 0.88, 0.78), spec=0.05, emit=(0.05, 0.045, 0.04))
    sc.rbox((-0.30, 0.755, 0.10), (0.30, 0.012, 0.22), 0.005, m_paper, occ=0)
    sc.rbox((0.22, 0.755, 0.10), (0.24, 0.012, 0.22), 0.005, m_paper, occ=0)
    m_tin = sc.mat((0.62, 0.60, 0.55), spec=0.6)
    for k, (cx, rr, hh) in enumerate(((-0.66, 0.055, 0.10), (-0.52, 0.07, 0.13), (-0.36, 0.085, 0.16))):
        sc.cyl(cx, 0.30, 0.745, 0.745 + hh, rr, rr, m_tin, occ=0)
    # carved board standing on the table (in a wooden frame facing camera)
    board = sc.add_tex(tex('board_flip', (512, 128)))
    sc.rbox((0.68, 0.85, -0.22), (0.72, 0.19, 0.025), 0.01, m_wood, occ=0)
    sc.quad(2, -0.19, 0.0, 1.36, 0.68, 1.02, sc.mat((1, 1, 1), spec=0.06, tex=board, pat=2, tsc=(1.0 / 1.36, 1.0 / 0.34)), occ=0)
    # stove right + kettle + fire glow
    m_stove = sc.mat((0.16, 0.16, 0.18), spec=0.35)
    sc.rbox((2.15, 0.62, -0.55), (0.42, 0.62, 0.42), 0.03, m_stove, occ=0)
    sc.rbox((2.15, 1.28, -0.55), (0.48, 0.05, 0.48), 0.02, m_stove, occ=0)
    sc.quad(2, -0.12, 1.88, 2.42, 0.28, 0.66, sc.mat((0, 0, 0), spec=0.0, emit=(2.2, 0.85, 0.22)), occ=0)
    sc.ellip((2.15, 1.47, -0.55), (0.22, 0.16, 0.22), sc.mat((0.62, 0.30, 0.12), spec=0.5), occ=0)   # copper kettle
    # pocket watch on the wall (left, above the window)
    sc.cyl(-2.15, -0.9, 1.9, 2.16, 0.17, 0.17, sc.mat((0.85, 0.80, 0.62), spec=0.3, emit=(0.08, 0.075, 0.06)), occ=0)
    # door on the right wall
    sc.box((R - 0.10, 1.05, 0.45), (0.06, 1.05, 0.48), sc.mat((0.30, 0.19, 0.10), spec=0.12), occ=0)
    # rope with knots (capsules) from door to stove
    m_rope = sc.mat((0.72, 0.64, 0.46), spec=0.1)
    sc.caps((R - 0.2, 1.9, 0.45), (2.15, 1.55, -0.55), 0.035, m_rope, occ=0)
    sc.caps((2.15, 1.55, -0.55), (-2.0, 1.35, -3.6), 0.035, m_rope, occ=0)

    # Salem by the table, writing the board; turns toward the camera as he works
    sw = math.sin(t * 0.7) * 0.015
    salem = make_char(sc, 'salem', (-0.78 + sw, 0.0, 0.62), facing=22.0 - 8.0 * smooth(6, 14, tl))

    # lights: warm pendant + slit glow
    sc.light((0.0, 2.45, 0.15), (1.0, 0.78, 0.50), 7.0, 8.0)
    sc.light((-R + 0.45, 1.75, 0.0), (1.0, 0.50, 0.22), 3.6, 6.5)
    sc.amb = (1.0, 0.84, 0.68, 0.50)
    sc.fogcol = (0.34, 0.21, 0.12); sc.fog_near = 8; sc.fog_far = 24
    sc.bg = (0.03, 0.02, 0.015)

    # camera: centred tableau, slow push-in + slight lateral drift
    p = smooth(0, dur, tl)
    # centred tableau: camera looks straight at the table + Salem (front 3/4), slow push-in
    cam_pos = (0.0 + 0.20 * p, 1.46, 3.35 - 0.45 * p)
    cam_tgt = (-0.05, 1.16, 0.10)
    fov = 50.0 - 3.5 * p
    expr = 'neutral' if tl < 20 else ('talk' if 24.0 <= t <= 29.5 else 'sleepy')
    ft = salem.face(expr)
    return dict(sc=sc, faces=[(salem.face_prim, salem.face_frame, ft)], cam=(cam_pos, cam_tgt, fov), expo=1.30, chars=[salem])


# ---------------------------------------------------------------- SCENE 2 — the pier at dusk (40–95)
def scene2(tl, dur, t):
    sc = Scene3D()
    add_sky(sc, [(0.0, '#17323a'), (0.35, '#3c6763'), (0.55, '#8a8a66'), (0.70, '#d99055'), (0.80, '#f2a65a'), (1.0, '#f7c27a')], y0=-3, y1=34, z=-70)
    add_sea(sc, y=0.0, col=(0.10, 0.24, 0.25))
    # sun disk (emissive sphere far away)
    sc.sphere((0.0, 3.4, -62.0), 2.4, sc.mat((0, 0, 0), spec=0.0, emit=(2.6, 1.5, 0.6)), occ=0)
    lighthouse(sc, 0.0, -16.0, h=13.0)
    pier(sc, z=0.0, x0=-14.0, x1=14.0)
    # Fathy's yellow boat docked right
    boat(sc, 4.6, -1.8, y=-0.1, s=1.15, yaw=-20.0)
    # characters: Salem centre-left at the door, Rushdi stumbling off the boat, Fathy by the boat
    sway = math.sin(t * 0.8) * 0.012
    salem = make_char(sc, 'salem', (-1.35 + sway, 0.6, 0.15), facing=-8.0)
    lurch = math.sin(tl * 1.4) * 0.06
    rushdi = make_char(sc, 'rushdi', (-2.35, 0.6, 0.3), facing=6.0 + 10 * math.sin(tl * 0.9), scale=1.0)
    fathy = make_char(sc, 'fathy', (2.4, 0.6, 0.2), facing=-10.0)
    # lights
    sc.light((-3.0, 4.5, 4.5), (1.0, 0.74, 0.50), 8.0, 16.0)          # dusk sky key
    sc.light((4.0, 2.5, -2.0), (1.0, 0.55, 0.30), 3.0, 10.0)           # low sun rim
    sc.amb = (0.55, 0.62, 0.70, 0.50)
    sc.fogcol = (0.45, 0.40, 0.36); sc.fog_near = 14; sc.fog_far = 55
    sc.bg = (0.08, 0.12, 0.14)
    p = smooth(0, dur, tl)
    cam_pos = (0.0 + 0.3 * p, 2.3, 7.2 - 1.3 * p)
    cam_tgt = (-0.2, 1.7, -0.4)
    fov = 44.0 - 3.0 * p
    # expressions / who talks (VO s02: fathy 45.5-49.8, salem 54.5-57, rushdi 57-63, salem 62.5-66, rushdi 66-76.5, salem 76.5-81, rushdi 81.5-83.5, rushdi 84-86.5, salem 86-88, fathy 89-90)
    ef, er, es = 'neutral', 'neutral', 'neutral'
    if 45 <= t <= 50: ef = 'talk'
    if 46 <= t <= 50: ef = 'talk'
    if 54 <= t <= 58: es = 'talk'
    if 57 <= t <= 76.6: er = 'talk'
    if 62 <= t <= 66: es = 'talk'
    if 76 <= t <= 81: es = 'talk'
    if 80.5 <= t <= 88.5: er = 'talk'
    if 85.5 <= t <= 88.5: es = 'talk'
    if 88.5 <= t <= 91: ef = 'talk'
    faces = [(salem.face_prim, salem.face_frame, salem.face(es)),
             (rushdi.face_prim, rushdi.face_frame, rushdi.face(er)),
             (fathy.face_prim, fathy.face_frame, fathy.face(ef))]
    return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, fov), expo=1.30, chars=[salem, rushdi, fathy])


# ---------------------------------------------------------------- SCENE 3 — the stair then the lamp room (95–140)
def scene3(tl, dur, t):
    if tl < 23.0:
        # helical stone stairwell around a central column
        sc = Scene3D(); sc.interior = True
        stone = sc.add_tex(tex('stone')); plaster = sc.add_tex(tex('plaster'))
        m_wall = sc.mat((0.58, 0.36, 0.20), spec=0.05, tex=stone, pat=1, tsc=(0.5, 0.5), bump=0.4)
        m_step = sc.mat((0.62, 0.44, 0.26), spec=0.12, tex=plaster, pat=1, tsc=(0.6, 0.6), bump=0.35)
        m_col = sc.mat((0.46, 0.28, 0.15), spec=0.06, tex=stone, pat=1, tsc=(0.6, 0.6))
        R = 3.6; Hh = 7.5
        sc.cyl(0.0, 0.0, -0.2, Hh, R, R, m_wall, occ=0)
        sc.cyl(0.0, 0.0, -0.2, Hh, 0.62, 0.62, m_col, occ=0)
        sc.quad(1, -0.2, -3, 3, -3, 3, m_step); sc.quad(1, Hh - 0.2, -3, 3, -3, 3, m_step)
        # steps twisting up (boxes rotated around the column)
        n = 22
        for k in range(n):
            a = k * 0.62
            rr = 1.75
            cx, cz = math.cos(a) * rr, math.sin(a) * rr
            y = 0.15 + k * 0.28
            sc.rbox((cx, y, cz), (0.62, 0.055, 0.34), 0.02, m_step, occ=0)
        # slit windows on the wall (emissive vertical slabs)
        m_win = sc.mat((0, 0, 0), spec=0.0, emit=(2.4, 1.15, 0.42))
        for k in range(4):
            a = 0.8 + k * 1.5
            sc.quad(0, -R + 0.05, math.sin(a) * 0.5 - 0.25, math.sin(a) * 0.5 + 0.25, 1.2 + k * 1.3, 2.2 + k * 1.3, m_win, occ=0)
        pr = min(1.0, tl / 18.0)
        p = smooth(0, 23.0, tl)
        # camera: in the gap between the column and the steps, to the side of the climbers, looking at them
        sa, ra = 1.0 + pr * 3.2, 0.5 + pr * 3.2
        ca = sa + 1.35
        cam_pos = (math.cos(ca) * 2.45, 1.65 + 2.45 * p, math.sin(ca) * 2.45)
        cam_tgt = (math.cos(sa) * 1.55, 1.05 + pr * 3.05, math.sin(sa) * 1.55)
        # characters climbing: Salem ahead (higher), Rushdi behind — both facing the camera
        sx, sz = math.cos(sa) * 1.70, math.sin(sa) * 1.70
        rx_, rz_ = math.cos(ra) * 1.70, math.sin(ra) * 1.70
        f_s = math.degrees(math.atan2(cam_pos[0] - sx, cam_pos[2] - sz))
        f_r = math.degrees(math.atan2(cam_pos[0] - rx_, cam_pos[2] - rz_))
        salem = make_char(sc, 'salem', (sx, 0.32 + pr * 3.2, sz), facing=f_s)
        rushdi = make_char(sc, 'rushdi', (rx_, 0.32 + pr * 2.2, rz_), facing=f_r)
        sc.light((0.0, 4.2, 0.0), (1.0, 0.66, 0.34), 9.0, 8.0)
        sc.light((-1.2, 2.2, 0.8), (1.0, 0.55, 0.25), 3.0, 6.0)
        sc.amb = (1.0, 0.80, 0.62, 0.42)
        sc.fogcol = (0.30, 0.17, 0.09); sc.fog_near = 5; sc.fog_far = 14
        sc.bg = (0.03, 0.02, 0.01)
        faces = [(salem.face_prim, salem.face_frame, salem.face('neutral')),
                 (rushdi.face_prim, rushdi.face_frame, rushdi.face('worried'))]
        return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, 78.0), expo=1.30, chars=[salem, rushdi])
    else:
        # lamp room: big round lens, clockwork, night sea outside (dark curved wall + moon glow)
        sc = Scene3D(); sc.interior = True
        plaster = sc.add_tex(tex('plaster')); wood = sc.add_tex(tex('wood'))
        m_wall = sc.mat((0.52, 0.34, 0.20), spec=0.05, tex=plaster, pat=1, tsc=(0.6, 0.6), bump=0.3)
        m_floor = sc.mat((0.30, 0.20, 0.13), spec=0.12, tex=wood, pat=4, tsc=(0.5, 0.5), bump=0.4)
        m_brass = sc.mat((0.78, 0.60, 0.26), spec=0.75)
        m_glass = sc.mat((0.82, 0.86, 0.72), spec=0.9, emit=(0.15, 0.14, 0.10))
        R = 3.3; CH = 3.2
        sc.cyl(0.0, 0.0, -0.2, CH, R, R, m_wall, occ=0)
        sc.quad(1, 0.0, -4, 4, -4, 4, m_floor)
        sc.quad(1, CH, -4, 4, -4, 4, sc.mat((0.30, 0.19, 0.12), spec=0.03), occ=0)
        # round window at the back: dark night sea + stars (use low-emit quad)
        sc.cyl(0.0, -R + 0.22, 0.95, 2.95, 1.05, 1.05, m_brass, occ=0)   # window rim ring
        sc.cyl(0.0, -R + 0.30, 1.0, 2.9, 0.92, 0.92, sc.mat((0.03, 0.06, 0.11), spec=0.5, emit=(0.02, 0.035, 0.06)), occ=0)
        # the great lens + stand in the centre
        sc.cyl(0.0, 0.0, 0.0, 0.55, 0.42, 0.30, m_brass, occ=0)                 # pedestal
        sc.cyl(0.0, 0.0, 0.55, 1.05, 0.20, 0.20, m_brass, occ=0)
        sc.ellip((0.0, 1.45, 0.0), (0.46, 0.52, 0.46), m_brass, occ=0)          # lens barrel
        sc.ellip((0.0, 1.45, 0.0), (0.34, 0.40, 0.50), m_glass, occ=0)
        # clockwork gears (flat cylinders) around the pedestal
        m_gear = sc.mat((0.42, 0.32, 0.14), spec=0.6)
        for k, (gx, gz, gr) in enumerate(((0.42, 0.18, 0.20), (-0.40, 0.15, 0.17), (0.10, -0.30, 0.15))):
            sc.cyl(gx, gz, 0.42, 0.50, gr, gr, m_gear, occ=0)
        # side table + ledger
        sc.rbox((1.6, 0.62, 0.2), (0.5, 0.04, 0.35), 0.02, sc.mat((0.44, 0.27, 0.14), spec=0.15, tex=wood, pat=4, tsc=(0.7, 0.6), bump=0.4), occ=0)
        sc.cyl(1.35, 0.0, 0.0, 0.60, 0.045, 0.04, sc.mat((0.34, 0.20, 0.10), spec=0.1), occ=0)
        sc.cyl(1.85, 0.0, 0.0, 0.60, 0.045, 0.04, sc.mat((0.34, 0.20, 0.10), spec=0.1), occ=0)
        sc.rbox((1.55, 0.675, 0.2), (0.30, 0.02, 0.22), 0.01, sc.mat((0.90, 0.86, 0.76), spec=0.05, emit=(0.06, 0.055, 0.05)), occ=0)
        # lantern on the table (emissive once lit)
        lit = smooth(4.0, 6.0, tl)
        sc.cyl(1.92, 0.15, 0.70, 0.88, 0.07, 0.07, sc.mat((0, 0, 0), spec=0.0, emit=(2.6 * lit + 0.1, 1.8 * lit + 0.08, 0.7 * lit + 0.02)), occ=0)
        salem = make_char(sc, 'salem', (-1.05, 0.0, 0.55), facing=118.0)
        rushdi = make_char(sc, 'rushdi', (0.95, 0.0, 0.65), facing=-138.0)
        sc.light((0.0, 2.7, 0.6), (1.0, 0.76, 0.46), 5.6, 7.5)
        sc.light((1.75, 1.0, 0.15), (1.0, 0.72, 0.36), 2.2 + 2.2 * lit, 4.5)
        sc.amb = (0.9, 0.74, 0.60, 0.36 + 0.08 * lit)
        sc.fogcol = (0.20, 0.13, 0.08); sc.fog_near = 6; sc.fog_far = 18
        sc.bg = (0.02, 0.015, 0.01)
        p = smooth(23.0, dur, tl)
        cam_pos = (0.15 + 0.25 * p, 1.55, 2.9 - 0.35 * p)
        cam_tgt = (0.05, 1.35, 0.0)
        es = 'talk' if (106 <= t <= 118) else 'neutral'
        er = 'talk' if (118 <= t <= 137) else 'neutral'
        faces = [(salem.face_prim, salem.face_frame, salem.face(es)),
                 (rushdi.face_prim, rushdi.face_frame, rushdi.face(er))]
        return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, 54.0), expo=1.35, chars=[salem, rushdi])


# ---------------------------------------------------------------- SCENE 4 — the lamp room at night (140–200): log, crack, blackout
def scene4(tl, dur, t):
    if 36.5 <= tl <= 44.5:
        return dict(sc=None, faces=[], cam=None, expo=1.0, chars=[], black=True)
    sc = Scene3D(); sc.interior = True
    plaster = sc.add_tex(tex('plaster')); wood = sc.add_tex(tex('wood'))
    m_wall = sc.mat((0.34, 0.26, 0.20), spec=0.05, tex=plaster, pat=1, tsc=(0.6, 0.6), bump=0.3)
    m_floor = sc.mat((0.22, 0.16, 0.12), spec=0.10, tex=wood, pat=4, tsc=(0.5, 0.5), bump=0.4)
    R = 3.3; CH = 3.2
    sc.cyl(0.0, 0.0, -0.2, CH, R, R, m_wall, occ=0)
    sc.quad(1, 0.0, -4, 4, -4, 4, m_floor)
    sc.quad(1, CH, -4, 4, -4, 4, sc.mat((0.20, 0.14, 0.10), spec=0.03), occ=0)
    # round window: night sea + the weak beam sweeping
    sc.cyl(0.0, -R + 0.22, 0.95, 2.95, 1.05, 1.05, sc.mat((0.20, 0.15, 0.09), spec=0.3), occ=0)
    m_night = sc.mat((1, 1, 1), spec=0.2, tex=sc.add_tex(tex('night', (256, 192))), pat=2, emit=(0.55, 0.55, 0.55))
    sc.cyl(0.0, -R + 0.30, 1.0, 2.9, 0.92, 0.92, m_night, occ=0)
    # cross of the window frame
    m_frame = sc.mat((0.08, 0.08, 0.09), spec=0.3)
    sc.box((0.0, 1.95, -R + 0.34), (0.045, 0.92, 0.035), m_frame, occ=0)
    sc.box((0.0, 1.95, -R + 0.34), (0.92, 0.045, 0.035), m_frame, occ=0)
    # lens + pedestal at right, dark
    m_brass = sc.mat((0.40, 0.30, 0.14), spec=0.6)
    sc.cyl(1.45, -0.4, 0.0, 0.55, 0.40, 0.28, m_brass, occ=0)
    sc.ellip((1.45, 1.35, -0.4), (0.44, 0.50, 0.44), m_brass, occ=0)
    # table left with the huge ledger (opened, pages catch the lantern)
    m_tab = sc.mat((0.34, 0.21, 0.11), spec=0.14, tex=wood, pat=4, tsc=(0.7, 0.6), bump=0.4)
    sc.rbox((-1.55, 0.66, 0.25), (0.62, 0.045, 0.42), 0.02, m_tab, occ=0)
    for (lx, lz) in ((-1.05, -0.05), (-2.05, -0.05), (-1.05, 0.55), (-2.05, 0.55)):
        sc.cyl(lx, lz, 0.0, 0.63, 0.05, 0.045, m_tab, occ=0)
    m_paper = sc.mat((0.88, 0.83, 0.70), spec=0.06, emit=(0.10, 0.085, 0.06))
    sc.rbox((-1.55, 0.715, 0.25), (0.46, 0.014, 0.30), 0.006, m_paper, occ=0)
    # lantern on the table (lit unless blown out after the crack)
    lit = 1.0 if tl < 33.5 else 0.0
    sc.cyl(-0.82, 0.05, 0.70, 0.92, 0.075, 0.075, sc.mat((0, 0, 0), spec=0.0, emit=(2.4 * lit, 1.65 * lit, 0.72 * lit)), occ=0)
    # crack on the glass (thin bright line) once tl > 21
    if tl > 21.0:
        sc.caps((0.15, 2.45, -R + 0.30), (0.42, 2.10, -R + 0.30), 0.022, sc.mat((0.9, 0.95, 1.0), spec=0.0, emit=(0.6, 0.7, 0.8)), occ=0)
        sc.caps((0.42, 2.10, -R + 0.30), (0.30, 1.75, -R + 0.30), 0.02, sc.mat((0.9, 0.95, 1.0), spec=0.0, emit=(0.6, 0.7, 0.8)), occ=0)
        sc.caps((0.30, 1.75, -R + 0.30), (0.55, 1.45, -R + 0.30), 0.018, sc.mat((0.9, 0.95, 1.0), spec=0.0, emit=(0.6, 0.7, 0.8)), occ=0)
    # characters: Rushdi at the table reading the log; Salem standing at the window
    rushdi = make_char(sc, 'rushdi', (-1.35, 0.0, 0.95), facing=38.0)
    salem = make_char(sc, 'salem', (0.55, 0.0, -1.35), facing=10.0)
    sc.light((-0.82, 1.05, 0.1), (1.0, 0.70, 0.36), 3.0 * lit + 0.25, 5.0)
    sc.light((0.0, 2.6, 1.2), (0.75, 0.80, 1.0), 1.2, 7.0)          # cold fill
    sc.amb = (0.55, 0.60, 0.74, 0.30 + 0.10 * lit)
    sc.fogcol = (0.08, 0.09, 0.14); sc.fog_near = 6; sc.fog_far = 18
    sc.bg = (0.01, 0.012, 0.02)
    p = smooth(0, dur, tl)
    cam_pos = (0.35 + 0.15 * p, 1.45, 2.75 - 0.35 * p)
    cam_tgt = (-0.15, 1.28, 0.05)
    er = 'talk' if (146 <= t <= 165) else ('shock' if 178 <= t <= 190 else ('worried' if t > 190 else 'neutral'))
    es = 'talk' if ((157 <= t <= 159) or (162 <= t <= 164) or (170 <= t <= 173) or (181.5 <= t <= 189) or (192.5 <= t <= 199)) else 'neutral'
    faces = [(rushdi.face_prim, rushdi.face_frame, rushdi.face(er)),
             (salem.face_prim, salem.face_frame, salem.face(es))]
    return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, 52.0), expo=1.45 if lit > 0.5 else 1.9, chars=[rushdi, salem])


# ---------------------------------------------------------------- SCENE 5 — fog and storm (200–290)
def scene5(tl, dur, t):
    sc = Scene3D()
    add_sky(sc, [(0.0, '#1a2226'), (0.5, '#39464c'), (0.78, '#6f7f86'), (1.0, '#93a2a8')], y0=-4, y1=34, z=-70)
    add_sea(sc, y=0.0, col=(0.09, 0.13, 0.15), spec=0.3)
    # black rocks (flattened dark ellipsoids) with foam lines
    m_rock = sc.mat((0.05, 0.065, 0.075), spec=0.25)
    for (rx, rz, sx, sz) in ((-6.5, -6.0, 3.2, 2.0), (-4.4, -9.0, 2.2, 1.6), (5.6, -7.0, 3.0, 2.0), (8.2, -10.0, 2.4, 1.8)):
        sc.ellip((rx, 0.25, rz), (sx, 0.75, sz), m_rock, occ=0)
    # the lighthouse gallery: foreground railing + brass bell right
    m_rail = sc.mat((0.12, 0.14, 0.16), spec=0.3)
    sc.box((-1.2, 0.42, 2.6), (2.4, 0.05, 0.06), m_rail, occ=0)
    for k in range(7):
        sc.caps((-3.5 + k * 0.78, 0.0, 2.6), (-3.5 + k * 0.78, 0.92, 2.6), 0.035, m_rail, occ=0)
    sc.box((-1.2, 0.90, 2.6), (2.4, 0.04, 0.05), m_rail, occ=0)
    # floor of the gallery (dark deck)
    sc.quad(1, 0.0, -6, 6, 2.0, 4.0, sc.mat((0.12, 0.11, 0.10), spec=0.15), occ=0)
    # bell on a gallows post
    m_bell = sc.mat((0.72, 0.55, 0.22), spec=0.7)
    sw = math.sin(t * 6.0) * 0.14 if (262 <= t <= 278) else 0.02
    sc.caps((2.1, 0.92, 2.55), (2.1, 1.62, 2.55), 0.04, m_rail, occ=0)
    sc.ellip((2.1 + sw * 0.5, 1.36, 2.55), (0.16, 0.20, 0.16), m_bell, occ=0)
    sc.sphere((2.1 + sw * 0.5, 1.16, 2.55), 0.05, m_bell, occ=0)
    # the beam sweeps across the fog (thin emissive bar rotating)
    ang = -0.25 + 0.10 * math.sin(t * 0.30)
    bx = 12.0 * math.cos(ang); bz = -10.0 * math.sin(ang) - 14.0
    m_beam = sc.mat((0, 0, 0), spec=0.0, emit=(0.95, 0.88, 0.68))
    sc.caps((12.0, 9.0, -8.0), (bx, 1.4 + 4.0 * math.sin(ang + 0.3), bz), 0.22, m_beam, occ=0)
    # the lost boat: dark hull + one lantern dot, drifting in from deep left
    k = smooth(0, dur, tl)
    boat_x = -16.0 + 9.0 * k
    boat(sc, boat_x, -11.0, y=-0.1, s=1.0, yaw=10.0, hull=(0.10, 0.11, 0.12), cabin=(0.10, 0.11, 0.12), lantern=1.0)
    sc.light((11.0, 7.5, -8.0), (2.2, 1.7, 1.0), 26.0, 40.0)        # beam source
    sc.light((boat_x, 1.1, -10.0), (1.0, 0.75, 0.35), 4.0, 9.0)      # lantern light on the water
    sc.light((0.0, 3.5, 3.5), (0.62, 0.70, 0.78), 5.0, 12.0)          # storm sky fill
    sc.amb = (0.52, 0.60, 0.66, 0.46)
    sc.fogcol = (0.42, 0.48, 0.52); sc.fog_near = 7; sc.fog_far = 32
    sc.bg = (0.06, 0.08, 0.10)
    # chars: Salem at the rail (right-centre, ringing), Rushdi behind him at the lens (left)
    ring = 1.0 if (262 <= t <= 278) else 0.25
    salem = make_char(sc, 'salem', (1.05, 0.0, 2.55), facing=12.0)
    # Salem's raised right arm toward the bell: fake via a capsule + ball hand
    sc.caps((1.25, 0.95, 2.2), (1.72, 1.5 + 0.12 * math.sin(t * 6), 2.5), 0.055, sc.mat((0.32, 0.30, 0.28), spec=0.1), occ=0)
    sc.sphere((1.74, 1.52 + 0.12 * math.sin(t * 6), 2.52), 0.11, sc.mat((0.05, 0.035, 0.045), spec=0.5), occ=0)
    rushdi = make_char(sc, 'rushdi', (-1.55, 0.0, 2.45), facing=-6.0)
    p = smooth(0, dur, tl)
    # camera outside/above the gallery looking back at both men on the deck (rail cuts only the very bottom)
    cam_pos = (0.25 - 0.08 * p, 2.05, 8.0 - 0.5 * p)
    cam_tgt = (0.10, 1.55, 0.4)
    fov = 50.0 - 2.0 * p
    es = 'talk' if (203 <= t <= 225 and not (215 <= t <= 217)) else ('shock' if 240 <= t <= 250 else 'neutral')
    er = 'talk' if (210 <= t <= 215 or 225 <= t <= 235 or 242 <= t <= 270 or 278 <= t <= 286) else 'worried'
    faces = [(salem.face_prim, salem.face_frame, salem.face(es)),
             (rushdi.face_prim, rushdi.face_frame, rushdi.face(er))]
    return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, fov), expo=1.25, chars=[salem, rushdi])


# ---------------------------------------------------------------- SCENE 6 — the pier at dawn (290–330)
def scene6(tl, dur, t):
    sc = Scene3D()
    add_sky(sc, [(0.0, '#2c1d2c'), (0.30, '#5c3344'), (0.52, '#b56a66'), (0.68, '#e8a082'), (0.82, '#f7cf9c'), (1.0, '#fde7c2')], y0=-3, y1=32, z=-70)
    add_sea(sc, y=0.0, col=(0.22, 0.32, 0.36))
    sc.sphere((0.0, 2.8, -62.0), 2.2, sc.mat((0, 0, 0), spec=0.0, emit=(2.8, 2.1, 1.1)), occ=0)
    lighthouse(sc, 0.0, -16.0, h=13.0)
    pier(sc, z=0.0, x0=-14.0, x1=14.0)
    # seven yellow boats moored in a row behind the pier
    for k in range(7):
        bx = -9.6 + k * 3.2
        if abs(bx) < 1.4: continue
        boat(sc, bx, -3.0 - (k % 2) * 0.6, y=-0.15, s=0.92, yaw=180.0 if k % 2 else 0.0)
    sway = math.sin(t * 0.8) * 0.01
    salem = make_char(sc, 'salem', (-1.5 + sway, 0.6, 0.2), facing=-6.0)
    rushdi = make_char(sc, 'rushdi', (-0.75, 0.6, 0.25), facing=-10.0)
    # three fishermen walking in from the right + Fathy last at far right
    f0 = make_char(sc, 'fisher0', (1.5, 0.6, 0.15), facing=-14.0, scale=1.0)
    f1 = make_char(sc, 'fisher1', (2.55, 0.6, 0.2), facing=-10.0, scale=1.0)
    f2 = make_char(sc, 'fisher2', (3.6, 0.6, 0.12), facing=-8.0, scale=1.0)
    fathy = make_char(sc, 'fathy', (5.3, 0.6, 0.1), facing=-12.0)
    sc.light((-4.0, 4.0, 5.0), (1.0, 0.76, 0.60), 8.0, 18.0)
    sc.light((3.5, 2.2, -2.0), (1.0, 0.62, 0.40), 3.0, 10.0)
    sc.amb = (0.66, 0.60, 0.64, 0.52)
    sc.fogcol = (0.72, 0.55, 0.50); sc.fog_near = 12; sc.fog_far = 50
    sc.bg = (0.10, 0.08, 0.09)
    p = smooth(0, dur, tl)
    cam_pos = (0.6 + 0.25 * p, 2.45, 8.6 - 1.4 * p)
    cam_tgt = (0.5, 1.8, -0.4)
    fov = 44.0 - 3.0 * p
    def ex(a, b, base='neutral'):
        return 'talk' if a <= t <= b else base
    faces = [
        (salem.face_prim, salem.face_frame, salem.face('talk' if (296.6 <= t <= 307.5 or 316 <= t <= 317.5) else 'neutral')),
        (rushdi.face_prim, rushdi.face_frame, rushdi.face('neutral')),
        (f0.face_prim, f0.face_frame, f0.face(ex(295.0, 296.1))),
        (f1.face_prim, f1.face_frame, f1.face(ex(299.0, 300.0))),
        (f2.face_prim, f2.face_frame, f2.face(ex(303.0, 304.0))),
        (fathy.face_prim, fathy.face_frame, fathy.face(ex(314.0, 315.2))),
    ]
    return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, fov), expo=1.28, chars=[salem, rushdi, f0, f1, f2, fathy])


# ---------------------------------------------------------------- SCENE 7 — noon: seven over seven (330–350)
def scene7(tl, dur, t):
    sc = Scene3D()
    add_sky(sc, [(0.0, '#0d3550'), (0.35, '#1c5a7a'), (0.7, '#5aa0c0'), (1.0, '#bfe6f5')], y0=-3, y1=32, z=-70)
    add_sea(sc, y=0.0, col=(0.10, 0.36, 0.52), spec=0.5)
    sc.sphere((0.0, 8.0, -62.0), 1.8, sc.mat((0, 0, 0), spec=0.0, emit=(3.0, 3.0, 2.9)), occ=0)   # noon sun
    lighthouse(sc, -5.0, -14.0, h=9.0, lamp_emit=2.0 if (tl > 8) else 0.0)
    # the seven moored boats (left-to-right line)
    for k in range(7):
        boat(sc, -12.0 + k * 3.3, -5.0 - (k % 2) * 0.7, y=-0.1, s=0.95, yaw=180.0 if k % 2 else 0.0, lantern=0.0)
    # Fathy's boat crossing the foreground (centre-right), Fathy rowing + Rushdi at the stern
    k = smooth(0, dur, tl)
    bx = 1.6 - 0.9 * k
    boat(sc, bx, 1.6, y=-0.2, s=1.55, yaw=-8.0, horn=True, mast=True)
    fathy = make_char(sc, 'fathy', (bx - 0.55, 0.45, 1.85), facing=-150.0)
    rushdi = make_char(sc, 'rushdi', (bx + 0.75, 0.40, 1.62), facing=-170.0)
    # the form card (quad with the 7/7 texture) — appears at tl>11
    form_tex = sc.add_tex(tex('form77_use', (512, 384)))
    if tl > 11.0:
        sc.quad(2, 3.30, 1.6, 3.2, 1.21, 2.42, sc.mat((1, 1, 1), spec=0.05, tex=form_tex, pat=2, tsc=(1.0 / 1.6, 1.0 / 1.21), emit=(0.10, 0.10, 0.10)), occ=0)
    sc.light((-6.0, 9.0, 6.0), (1.0, 0.96, 0.88), 12.0, 30.0)
    sc.light((2.0, 3.0, 4.0), (1.0, 0.90, 0.76), 3.5, 14.0)
    sc.amb = (0.72, 0.80, 0.90, 0.55)
    sc.fogcol = (0.55, 0.70, 0.80); sc.fog_near = 20; sc.fog_far = 70
    sc.bg = (0.10, 0.25, 0.35)
    p = smooth(0, dur, tl)
    cam_pos = (0.4 + 0.2 * p, 2.6, 8.8 - 0.9 * p)
    cam_tgt = (0.2, 1.5, 0.5)
    fov = 44.0
    faces = [(fathy.face_prim, fathy.face_frame, fathy.face('neutral')),
             (rushdi.face_prim, rushdi.face_frame, rushdi.face('happy'))]
    return dict(sc=sc, faces=faces, cam=(cam_pos, cam_tgt, fov), expo=1.22, chars=[fathy, rushdi])


SCENES = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5, 6: scene6, 7: scene7}
