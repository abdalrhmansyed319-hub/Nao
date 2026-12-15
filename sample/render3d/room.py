"""room.py — the 3D diorama room (geometry, materials, lights, props) for the 3D renderer."""
from __future__ import annotations
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / 'assets'

BOOK_COLORS = [(0.72, 0.24, 0.18), (0.20, 0.41, 0.52), (0.84, 0.60, 0.22), (0.26, 0.45, 0.28),
               (0.45, 0.29, 0.50), (0.82, 0.42, 0.20), (0.88, 0.82, 0.70), (0.16, 0.22, 0.32),
               (0.58, 0.20, 0.14), (0.70, 0.52, 0.30), (0.32, 0.50, 0.44), (0.76, 0.30, 0.22)]


def _tex(name, size=(256, 256)):
    im = Image.open(ASSETS / 'tex' / name).convert('RGB').resize(size, Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c)


def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c)


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0)


def mat_mul(a, b):
    return tuple(sum(a[r * 3 + k] * b[k * 3 + c] for k in range(3)) for r in range(3) for c in range(3))


def rot_xyz(rx=0.0, ry=0.0, rz=0.0):
    return mat_mul(rot_y(ry), mat_mul(rot_x(rx), rot_z(rz)))


def build_room(sc, wood_mug=True, crisis=False, screen_gradient=True):
    """Add the room to scene `sc`. Units: 1 unit ~ 30 cm; floor y=0, walls x=±5.1, z=-4.3..4.3."""
    plaster = sc.add_tex(_tex('wall_plaster.png'))
    wood = sc.add_tex(_tex('floor_wood.png'))
    poster = sc.add_tex(_tex('poster_planet.png', (128, 170)))

    wall_col = (0.80, 0.545, 0.325) if not crisis else (0.70, 0.30, 0.17)
    m_wall = sc.mat(wall_col, spec=0.02, tex=plaster, pat=1, tsc=(0.22, 0.22))
    m_ceil = sc.mat((0.72, 0.475, 0.29), spec=0.02, tex=plaster, pat=1, tsc=(0.2, 0.2))
    m_floor = sc.mat((0.50, 0.28, 0.14), spec=0.05, tex=wood, pat=4, tsc=(0.16, 0.16))
    m_wood = sc.mat((0.56, 0.30, 0.145), spec=0.06, tex=wood, pat=4, tsc=(0.35, 0.30))
    m_wood_dk = sc.mat((0.42, 0.22, 0.105), spec=0.05, tex=wood, pat=4, tsc=(0.35, 0.30))
    m_dark = sc.mat((0.075, 0.062, 0.075), spec=0.25)
    m_metal = sc.mat((0.86, 0.68, 0.36), spec=0.6)
    m_screen = sc.mat((0.0, 0.0, 0.0), spec=0.0, emit=(1.25, 1.21, 1.08))
    m_window = sc.mat((0.0, 0.0, 0.0), spec=0.0, emit=(1.9, 1.5, 0.92))
    m_frame = sc.mat((0.36, 0.20, 0.10), spec=0.05, tex=wood, pat=4, tsc=(0.6, 0.5))
    m_mat = sc.mat((0.90, 0.84, 0.74), spec=0.02)
    m_rug = sc.mat((0.68, 0.22, 0.16), spec=0.01, pat=7)
    m_bulb = sc.mat((0.0, 0.0, 0.0), spec=0.0, emit=(3.2, 2.25, 1.15))
    m_shade = sc.mat((0.80, 0.42, 0.24), spec=0.08, emit=(0.42, 0.20, 0.075))
    m_mug = sc.mat((0.62, 0.075, 0.085), spec=0.55)
    m_pot = sc.mat((0.70, 0.34, 0.16), spec=0.08, tex=wood, pat=4, tsc=(1.2, 0.6))
    m_leaf = sc.mat((0.16, 0.36, 0.16), spec=0.06)
    m_black = sc.mat((0.10, 0.085, 0.10), spec=0.16)

    # room shell
    sc.quad(0, -5.15, -4.45, 4.45, -0.3, 4.7, m_wall)     # left wall x=-5.15 (a=z, b=y)
    sc.quad(0, 5.15, -4.45, 4.45, -0.3, 4.7, m_wall)      # right wall
    sc.quad(2, -4.30, -5.15, 5.15, -0.3, 4.7, m_wall)     # back wall z=-4.30 (a=x, b=y)
    sc.quad(1, 0.0, -5.15, 5.15, -4.4, 4.45, m_floor)     # floor
    sc.quad(1, 4.65, -5.15, 5.15, -4.4, 4.45, m_ceil)     # ceiling

    # window on the back wall (left)
    wx0, wx1, wy0, wy1 = -4.15, -2.65, 2.05, 3.55
    sc.quad(2, -4.27, wx0, wx1, wy0, wy1, m_window, occ=0)
    for (fx0, fx1, fy0, fy1) in [(wx0 - 0.11, wx0, wy0 - 0.11, wy1 + 0.11), (wx1, wx1 + 0.11, wy0 - 0.11, wy1 + 0.11),
                                 (wx0 - 0.02, wx1 + 0.02, wy1, wy1 + 0.11), (wx0 - 0.02, wx1 + 0.02, wy0 - 0.16, wy0)]:
        sc.box(((fx0 + fx1) / 2, (fy0 + fy1) / 2, -4.2), ((fx1 - fx0) / 2, (fy1 - fy0) / 2, 0.045), m_frame)
    sc.box(((wx0 + wx1) / 2, (wy0 + wy1) / 2, -4.2), (0.028, (wy1 - wy0) / 2, 0.04), m_frame)
    sc.box(((wx0 + wx1) / 2, (wy0 + wy1) / 2, -4.2), ((wx1 - wx0) / 2, 0.028, 0.04), m_frame)

    # poster with planet on the back wall
    px0, px1, py0, py1 = -2.05, -1.2, 2.1, 3.1
    sc.rbox(((px0 + px1) / 2, (py0 + py1) / 2, -4.25), ((px1 - px0) / 2 + 0.05, (py1 - py0) / 2 + 0.05, 0.02), 0.01, m_mat)
    m_poster = sc.mat((1, 1, 1), spec=0.02, tex=poster, pat=2)
    sc.quad(2, -4.21, px0, px1, py0, py1, m_poster)

    # desk (left wall)
    dx0, dx1, dy, dz0, dz1 = -5.12, -3.35, 1.12, -1.55, 1.75
    sc.rbox(((dx0 + dx1) / 2, dy - 0.055, (dz0 + dz1) / 2), ((dx1 - dx0) / 2, 0.055, (dz1 - dz0) / 2), 0.018, m_wood, occ=1)
    sc.rbox(((dx0 + dx1) / 2, dy - 0.20, (dz0 + dz1) / 2), ((dx1 - dx0) / 2 - 0.06, 0.11, 0.08), 0.012, m_wood_dk)  # apron back
    # drawer pedestal
    sc.rbox((-4.70, 0.52, -0.95), (0.36, 0.40, 0.42), 0.02, m_wood_dk)
    for k, yy in enumerate((0.26, 0.58, 0.88)):
        sc.rbox((-4.33, yy, -0.95), (0.012, 0.10, 0.36), 0.008, m_wood)
        sc.sphere((-4.31, yy, -0.95), 0.035, m_metal)

    # desk legs (front two)
    for lz in (dz0 + 0.1, dz1 - 0.12):
        sc.rbox((-3.42, (dy - 0.11) / 2, lz), (0.055, (dy - 0.11) / 2, 0.055), 0.014, m_wood_dk)

    # monitor (on the desk, facing right/+x)
    sc.rbox((-4.52, dy + 0.03, 0.45), (0.20, 0.03, 0.26), 0.015, m_black)           # foot
    sc.rbox((-4.58, dy + 0.22, 0.45), (0.05, 0.20, 0.05), 0.012, m_black)           # neck
    sc.rbox((-4.80, dy + 0.72, 0.45), (0.075, 0.46, 0.66), 0.03, m_black)           # body
    sc.quad(0, -4.722, 0.45 - 0.60, 0.45 + 0.60, dy + 0.30, dy + 1.14, m_screen, occ=0)    # glowing screen face
    # keyboard + mouse
    sc.rbox((-4.02, dy + 0.025, 0.51), (0.36, 0.022, 0.30), 0.012, m_black)
    sc.ellip((-3.50, dy + 0.035, 0.88), (0.085, 0.04, 0.115), m_black)

    # desk lamp (arm + shade over the desk)
    sc.cyl(-4.86, 0.55, dy, dy + 0.03, 0.11, 0.09, m_dark)
    sc.caps((-4.86, dy + 0.03, 0.55), (-4.52, dy + 0.62, 0.62), 0.028, m_dark)
    sc.caps((-4.52, dy + 0.62, 0.62), (-4.12, dy + 0.74, 0.62), 0.028, m_dark)
    sc.cyl(-4.12, 0.62, dy + 0.50, dy + 0.80, 0.21, 0.09, m_shade, occ=0)   # desk-lamp shade
    sc.sphere((-4.12, dy + 0.55, 0.62), 0.085, m_bulb, occ=0)

    # cactus pot on the desk
    sc.cyl(-4.80, 1.42, dy, dy + 0.18, 0.10, 0.13, m_pot)
    sc.ellip((-4.80, dy + 0.33, 1.42), (0.135, 0.155, 0.135), m_leaf)
    sc.ellip((-4.72, dy + 0.47, 1.40), (0.06, 0.07, 0.06), m_leaf)

    # red mug on the desk
    if wood_mug:
        mx, mz, my = -3.78, 1.22, dy
        sc.cyl(mx, mz, my, my + 0.30, 0.15, 0.158, m_mug)
        sc.cyl(mx, mz, my + 0.265, my + 0.30, 0.138, 0.138, m_dark)   # coffee
        # handle: capsule ring on +z side
        sc.caps((mx, my + 0.24, mz + 0.145), (mx, my + 0.24, mz + 0.27), 0.035, m_mug)
        sc.caps((mx, my + 0.06, mz + 0.145), (mx, my + 0.06, mz + 0.27), 0.035, m_mug)
        sc.caps((mx, my + 0.06, mz + 0.27), (mx, my + 0.24, mz + 0.27), 0.035, m_mug)

    # chair (facing the desk, -x): low backrest so the character reads from behind
    sx, sz = -2.85, 0.95
    sc.rbox((sx, 1.00, sz), (0.44, 0.045, 0.46), 0.028, m_wood)               # seat
    sc.rbox((sx + 0.40, 1.30, sz), (0.05, 0.24, 0.34), 0.03, m_wood, occ=1)    # backrest panel
    sc.rbox((sx + 0.40, 1.56, sz), (0.055, 0.04, 0.40), 0.025, m_wood, occ=1)  # top rail
    sc.rbox((sx + 0.40, 1.04, sz), (0.055, 0.035, 0.40), 0.02, m_wood)
    for bz in (-0.34, 0.34):
        sc.rbox((sx + 0.40, 1.28, sz + bz), (0.04, 0.26, 0.04), 0.02, m_wood)  # side stiles
    sc.cyl(sx, sz, 0.20, 0.96, 0.055, 0.055, m_dark, occ=1)                    # post
    sc.cyl(sx, sz, 0.14, 0.21, 0.10, 0.07, m_dark)
    for a in range(5):
        ang = a * 2 * math.pi / 5 + 0.4
        ex, ez = sx + 0.42 * math.cos(ang), sz + 0.42 * math.sin(ang)
        sc.caps((sx, 0.16, sz), (ex, 0.12, ez), 0.04, m_dark)
        sc.sphere((ex, 0.085, ez), 0.075, m_dark)

    # bookshelf on the back wall (right)
    bx0, bx1, bz0, bz1 = 1.75, 4.65, -4.28, -3.5
    sc.rbox((bx0 + 0.05, 1.75, (bz0 + bz1) / 2), (0.05, 1.73, 0.39), 0.015, m_wood_dk)
    sc.rbox((bx1 - 0.05, 1.75, (bz0 + bz1) / 2), (0.05, 1.73, 0.39), 0.015, m_wood_dk)
    sc.rbox(((bx0 + bx1) / 2, 0.07, (bz0 + bz1) / 2), ((bx1 - bx0) / 2, 0.07, 0.39), 0.015, m_wood_dk)
    sc.rbox(((bx0 + bx1) / 2, 3.44, (bz0 + bz1) / 2), ((bx1 - bx0) / 2, 0.05, 0.40), 0.015, m_wood)
    sc.rbox(((bx0 + bx1) / 2, 1.75, bz0 + 0.02), ((bx1 - bx0) / 2, 1.73, 0.02), 0.01, m_wood_dk)
    n_shelves = 5
    shelf_h = (3.38 - 0.14) / n_shelves
    rnd = np.random.default_rng(11 + (3 if crisis else 0))
    for k in range(n_shelves):
        sy = 0.14 + k * shelf_h
        sc.rbox(((bx0 + bx1) / 2, sy + 0.025, (bz0 + bz1) / 2 - 0.01), ((bx1 - bx0) / 2 - 0.05, 0.025, 0.36), 0.01, m_wood)
        x = bx0 + 0.16
        while x < bx1 - 0.22:
            w = float(rnd.uniform(0.075, 0.15))
            h = float(rnd.uniform(0.42, 0.60)) * min(shelf_h / 0.62, 1.0)
            d = float(rnd.uniform(0.42, 0.52))
            col = BOOK_COLORS[int(rnd.integers(0, len(BOOK_COLORS)))]
            sh = float(rnd.uniform(0.72, 1.0))
            m = sc.mat((col[0] * sh, col[1] * sh, col[2] * sh), spec=0.05, pat=6)
            sc.box((x + w / 2, sy + 0.05 + h / 2, bz1 - 0.06 - d / 2), (w / 2, h / 2, d / 2), m)
            x += w + float(rnd.uniform(0.0, 0.02))
            if rnd.random() < 0.08:
                x += float(rnd.uniform(0.08, 0.18))

    # plant on the bookshelf top
    sc.cyl(4.05, -3.9, 3.49, 3.72, 0.13, 0.17, m_pot)
    for (ox, oy, rr) in ((0.0, 0.12, 0.18), (-0.12, 0.06, 0.12), (0.12, 0.05, 0.12)):
        sc.sphere((4.05 + ox, 3.82 + oy, -3.9), rr, m_leaf)


    # rug
    sc.quad(1, 0.02, -3.2, 1.55, -2.2, 2.35, m_rug)

    # pendant lamp over the desk
    px_, pz_ = -3.75, 0.55
    sc.cyl(px_, pz_, 3.5, 4.6, 0.018, 0.018, m_dark, occ=0)
    sc.cyl(px_, pz_, 2.78, 3.5, 0.33, 0.09, m_shade, occ=0)
    sc.sphere((px_, 2.74, pz_), 0.115, m_bulb, occ=0)

    # small frame on the left wall
    sc.rbox((-5.12, 2.45, -1.0), (0.02, 0.36, 0.42), 0.01, m_mat)
    sc.quad(0, -5.09, -1.35, -0.65, 2.15, 2.75, m_poster)

    # lights
    sc.light((px_, 2.62, pz_), (1.0, 0.72, 0.42), 11.0, 9.5)          # pendant key
    sc.light((-3.35, 2.85, -3.9), (1.0, 0.86, 0.62), 6.0, 9.0)         # window glow
    sc.light((-4.35, 1.95, 0.45), (1.0, 0.96, 0.86), 3.2, 5.5)         # monitor fill
    sc.light((0.8, 3.7, 1.2), (0.95, 0.78, 0.58), 3.0, 10.0)           # room fill
    # desk lamp bulb
    sc.light((-4.12, dy + 0.50, 0.62), (1.0, 0.80, 0.52), 2.6, 3.4)
    sc.amb = (1.0, 0.85, 0.69, 0.46) if not crisis else (1.0, 0.42, 0.30, 0.46)
    sc.fogcol = (0.42, 0.25, 0.14) if not crisis else (0.36, 0.11, 0.07)
    sc.fog_near, sc.fog_far = 9.0, 26.0
    sc.bg = (0.085, 0.052, 0.036) if not crisis else (0.07, 0.02, 0.015)
    return sc
