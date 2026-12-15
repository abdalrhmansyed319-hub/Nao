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


def build_room(sc, wood_mug=True, crisis=False, screen_gradient=True, clock_time=(3, 7)):
    """Add the room to scene `sc`. Units: 1 unit ~ 30 cm; floor y=0, walls x=±5.15, z=-4.30..4.45."""
    plaster = sc.add_tex(_tex('wall_plaster2.png', (256, 256)))
    plaster_b = sc.add_tex(_tex('plaster_bump.png', (256, 256)))
    wood = sc.add_tex(_tex('floor_wood.png', (256, 256)))
    grain = sc.add_tex(_tex('wood_grain.png', (256, 256)))
    poster = sc.add_tex(_tex('poster_planet.png', (128, 170)))
    kilim = sc.add_tex(_tex('rug_kilim.png', (384, 384)))
    curtain = sc.add_tex(_tex('curtain.png', (256, 256)))
    clock_tex = sc.add_tex(_tex('clock_face.png', (256, 256)))

    wall_col = (0.84, 0.575, 0.345) if not crisis else (0.70, 0.30, 0.17)
    m_wall = sc.mat(wall_col, spec=0.03, tex=plaster, pat=1, tsc=(0.30, 0.30), bump=0.30)
    m_ceil = sc.mat((0.76, 0.50, 0.31) if not crisis else (0.62, 0.26, 0.15), spec=0.03, tex=plaster, pat=1, tsc=(0.26, 0.26), bump=0.4)
    m_trimp = sc.mat((0.42, 0.24, 0.12), spec=0.10, tex=grain, pat=4, tsc=(1.4, 1.1), bump=0.35)   # baseboards, trims
    m_floor = sc.mat((0.54, 0.30, 0.15), spec=0.14, tex=wood, pat=4, tsc=(0.17, 0.17), bump=0.45)
    m_wood = sc.mat((0.46, 0.245, 0.115), spec=0.07, tex=grain, pat=4, tsc=(1.5, 1.2), bump=0.45)
    m_wood_dk = sc.mat((0.33, 0.17, 0.08), spec=0.07, tex=grain, pat=4, tsc=(1.5, 1.2), bump=0.45)
    m_dark = sc.mat((0.075, 0.062, 0.075), spec=0.30)
    m_metal = sc.mat((0.88, 0.70, 0.38), spec=0.9)
    m_screen = sc.mat((0.0, 0.0, 0.0), spec=0.0, emit=(1.32, 1.27, 1.12))
    m_window = sc.mat((0.0, 0.0, 0.0), spec=0.0, emit=(2.05, 1.62, 0.98))
    m_frame = sc.mat((0.30, 0.165, 0.08), spec=0.10, tex=grain, pat=4, tsc=(2.0, 1.6), bump=0.4)
    m_mat = sc.mat((0.92, 0.86, 0.76), spec=0.04)
    m_cork = sc.mat((0.66, 0.46, 0.27), spec=0.03, tex=plaster_b, pat=1, tsc=(0.7, 0.7), bump=0.7)
    m_rug = sc.mat((1.0, 1.0, 1.0), spec=0.02, tex=kilim, pat=2, tsc=(0.215, 0.215), bump=0.35)
    m_curtain = sc.mat((1.0, 1.0, 1.0), spec=0.05, tex=curtain, pat=2, tsc=(0.9, 0.5), bump=0.6)
    m_bulb = sc.mat((0.0, 0.0, 0.0), spec=0.0, emit=(3.4, 2.4, 1.2))
    m_shade = sc.mat((0.82, 0.44, 0.25), spec=0.16, emit=(0.46, 0.22, 0.085))
    m_mug = sc.mat((0.66, 0.075, 0.085), spec=0.85)
    m_pot = sc.mat((0.50, 0.25, 0.115), spec=0.14, tex=plaster_b, pat=1, tsc=(1.6, 1.6), bump=0.5)
    m_leaf = sc.mat((0.17, 0.40, 0.17), spec=0.10)
    m_black = sc.mat((0.10, 0.085, 0.10), spec=0.22)
    m_clock_face = sc.mat((1.0, 1.0, 1.0), spec=0.08, tex=clock_tex, pat=2, emit=(0.03, 0.027, 0.024))
    m_clock_rim = sc.mat((0.26, 0.14, 0.08), spec=0.3, tex=grain, pat=4, tsc=(1.5, 1.5), bump=0.3)
    m_ink = sc.mat((0.09, 0.06, 0.085), spec=0.2)

    # room shell
    sc.quad(0, -5.15, -4.45, 4.45, -0.3, 4.7, m_wall)     # left wall x=-5.15 (a=z, b=y)
    sc.quad(0, 5.15, -4.45, 4.45, -0.3, 4.7, m_wall)      # right wall
    sc.quad(2, -4.30, -5.15, 5.15, -0.3, 4.7, m_wall)     # back wall z=-4.30 (a=x, b=y)
    sc.quad(1, 0.0, -5.15, 5.15, -4.4, 4.45, m_floor)     # floor
    sc.quad(1, 4.65, -5.15, 5.15, -4.4, 4.45, m_ceil)     # ceiling
    # baseboards (add a finished edge where wall meets floor)
    sc.box((0.0, 0.055, -4.275), (5.15, 0.055, 0.025), m_trimp)
    sc.box((-5.125, 0.055, 0.1), (0.025, 0.055, 4.45), m_trimp)
    sc.box((5.125, 0.055, 0.1), (0.025, 0.055, 4.45), m_trimp)
    # ceiling cornice
    sc.box((0.0, 4.60, -4.265), (5.15, 0.05, 0.035), m_trimp)
    sc.box((-5.115, 4.60, 0.1), (0.035, 0.05, 4.45), m_trimp)

    # window on the back wall (left)
    wx0, wx1, wy0, wy1 = -4.15, -2.65, 2.05, 3.55
    sc.quad(2, -4.27, wx0, wx1, wy0, wy1, m_window, occ=0)
    for (fx0, fx1, fy0, fy1) in [(wx0 - 0.11, wx0, wy0 - 0.11, wy1 + 0.11), (wx1, wx1 + 0.11, wy0 - 0.11, wy1 + 0.11),
                                 (wx0 - 0.02, wx1 + 0.02, wy1, wy1 + 0.11), (wx0 - 0.05, wx1 + 0.05, wy0 - 0.18, wy0)]:
        sc.box(((fx0 + fx1) / 2, (fy0 + fy1) / 2, -4.2), ((fx1 - fx0) / 2, (fy1 - fy0) / 2, 0.05), m_frame)
    sc.box(((wx0 + wx1) / 2, (wy0 + wy1) / 2, -4.2), (0.028, (wy1 - wy0) / 2, 0.045), m_frame)
    sc.box(((wx0 + wx1) / 2, (wy0 + wy1) / 2, -4.2), ((wx1 - wx0) / 2, 0.028, 0.045), m_frame)
    # curtain rod + two curtain panels (gently wavy via overlapping rounded boxes)
    rod_y = wy1 + 0.30
    sc.caps((wx0 - 0.55, rod_y, -4.10), (wx1 + 0.55, rod_y, -4.10), 0.035, m_metal, occ=0)
    sc.sphere((wx0 - 0.60, rod_y, -4.10), 0.075, m_metal, occ=0)
    sc.sphere((wx1 + 0.60, rod_y, -4.10), 0.075, m_metal, occ=0)
    for (cx0, cx1) in ((wx0 - 0.42, wx0 + 0.30), (wx1 - 0.30, wx1 + 0.42)):
        n_f = 5
        for k in range(n_f):
            x0 = cx0 + (cx1 - cx0) * k / n_f
            x1 = cx0 + (cx1 - cx0) * (k + 1) / n_f
            sc.rbox(((x0 + x1) / 2, (rod_y + wy0 - 0.35) / 2, -4.12 + 0.03 * math.sin(k * 2.1)), ((x1 - x0) * 0.58, (rod_y - wy0 + 0.35) / 2, 0.05), 0.03, m_curtain, occ=1)

    # poster with planet on the back wall
    px0, px1, py0, py1 = -2.05, -1.2, 2.1, 3.1
    sc.rbox(((px0 + px1) / 2, (py0 + py1) / 2, -4.25), ((px1 - px0) / 2 + 0.05, (py1 - py0) / 2 + 0.05, 0.025), 0.012, m_mat)
    m_poster = sc.mat((1, 1, 1), spec=0.04, tex=poster, pat=2)
    sc.quad(2, -4.205, px0, px1, py0, py1, m_poster, occ=0)

    # cork pin-board with coloured notes (between poster and bookshelf)
    bx0_, bx1_, by0_, by1_ = -0.85, 1.05, 2.30, 3.55
    sc.rbox(((bx0_ + bx1_) / 2, (by0_ + by1_) / 2, -4.26), ((bx1_ - bx0_) / 2 + 0.06, (by1_ - by0_) / 2 + 0.06, 0.03), 0.015, m_frame)
    sc.quad(2, -4.225, bx0_, bx1_, by0_, by1_, m_cork, occ=0)
    note_cols = [(0.95, 0.80, 0.36), (0.92, 0.55, 0.45), (0.55, 0.74, 0.86), (0.98, 0.93, 0.84), (0.72, 0.82, 0.55)]
    rng_n = np.random.default_rng(17)
    for k, nc in enumerate(note_cols):
        nx = bx0_ + 0.16 + k * 0.36
        ny = by1_ - 0.34 if k % 2 == 0 else by0_ + 0.40
        mr = rot_xyz(0, 0, float(rng_n.uniform(-8, 8)))
        m_note = sc.mat(nc, spec=0.05)
        sc.rbox((nx, ny, -4.20), (0.13, 0.15, 0.006), 0.004, m_note)
        sc.sphere((nx, ny + 0.115, -4.19), 0.026, m_mug, occ=0)   # red pin

    # wall clock stopped at 3:07 (the story beat) on the back wall, right of the pin-board
    cxk, cyk = 0.55, 3.05
    sc.ellip((cxk, cyk, -4.27), (0.46, 0.46, 0.045), m_clock_rim, occ=0)
    sc.ellip((cxk, cyk, -4.222), (0.40, 0.40, 0.035), m_clock_face, occ=0)
    for k in range(12):
        ang = k * math.pi / 6
        tx = cxk + math.sin(ang) * 0.335
        ty = cyk + math.cos(ang) * 0.335
        sc.sphere((tx, ty, -4.19), 0.022 if k % 3 else 0.032, m_ink, occ=0)
    hh, mm = clock_time
    a_h = math.radians((hh % 12) * 30 + mm * 0.5)
    a_m = math.radians(mm * 6)
    sc.caps((cxk, cyk, -4.195), (cxk + math.sin(a_h) * 0.21, cyk + math.cos(a_h) * 0.21, -4.195), 0.024, m_ink, occ=0)
    sc.caps((cxk, cyk, -4.19), (cxk + math.sin(a_m) * 0.30, cyk + math.cos(a_m) * 0.30, -4.19), 0.016, m_ink, occ=0)
    sc.sphere((cxk, cyk, -4.185), 0.038, m_ink, occ=0)

    # desk (left wall)
    dx0, dx1, dy, dz0, dz1 = -5.12, -3.35, 1.12, -1.55, 1.75
    sc.rbox(((dx0 + dx1) / 2, dy - 0.055, (dz0 + dz1) / 2), ((dx1 - dx0) / 2, 0.055, (dz1 - dz0) / 2), 0.018, m_wood, occ=1)
    sc.rbox(((dx0 + dx1) / 2, dy - 0.20, (dz0 + dz1) / 2), ((dx1 - dx0) / 2 - 0.06, 0.11, 0.08), 0.012, m_wood_dk)  # apron back
    # drawer pedestal
    sc.rbox((-4.70, 0.52, -0.95), (0.36, 0.40, 0.42), 0.02, m_wood_dk)
    for k, yy in enumerate((0.26, 0.58, 0.88)):
        sc.rbox((-4.33, yy, -0.95), (0.012, 0.10, 0.36), 0.008, m_wood)
        sc.sphere((-4.31, yy, -0.95), 0.038, m_metal)

    # desk legs (front two)
    for lz in (dz0 + 0.1, dz1 - 0.12):
        sc.rbox((-3.42, (dy - 0.11) / 2, lz), (0.055, (dy - 0.11) / 2, 0.055), 0.014, m_wood_dk)

    # paper stack + pencil cup on the desk
    sc.rbox((-4.30, dy + 0.014, 1.44), (0.15, 0.012, 0.20), 0.006, m_mat)
    sc.rbox((-4.30, dy + 0.036, 1.44), (0.145, 0.010, 0.19), 0.006, m_mat)
    sc.cyl(-4.72, 0.05, dy, dy + 0.14, 0.055, 0.062, m_pot)
    sc.caps((-4.73, dy + 0.13, 0.05), (-4.70, dy + 0.32, 0.07), 0.012, m_mug, occ=0)
    sc.caps((-4.71, dy + 0.13, 0.035), (-4.74, dy + 0.30, 0.02), 0.012, m_leaf, occ=0)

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
            m = sc.mat((col[0] * sh, col[1] * sh, col[2] * sh), spec=0.10, pat=6)
            sc.box((x + w / 2, sy + 0.05 + h / 2, bz1 - 0.06 - d / 2), (w / 2, h / 2, d / 2), m)
            x += w + float(rnd.uniform(0.0, 0.02))
            if rnd.random() < 0.08:
                x += float(rnd.uniform(0.08, 0.18))
        # a small prop on some shelves: tiny plant or jar
        if k == 2:
            sc.cyl(bx1 - 0.35, -3.85, sy + 0.05, sy + 0.24, 0.075, 0.09, m_pot)
            sc.sphere((bx1 - 0.35, sy + 0.33, -3.85), 0.10, m_leaf)
        if k == 0:
            sc.rbox(((bx0 + bx1) / 2 + 0.9, sy + 0.14, bz1 - 0.30), (0.20, 0.09, 0.14), 0.02, m_rug)

    # plant on the bookshelf top
    sc.cyl(4.05, -3.9, 3.49, 3.72, 0.13, 0.17, m_pot)
    for (ox, oy, rr) in ((0.0, 0.12, 0.18), (-0.12, 0.06, 0.12), (0.12, 0.05, 0.12)):
        sc.sphere((4.05 + ox, 3.82 + oy, -3.9), rr, m_leaf)

    # rug (kilim texture)
    sc.quad(1, 0.02, -3.2, 1.55, -2.2, 2.35, m_rug, occ=0)

    # pendant lamp over the desk
    px_, pz_ = -3.75, 0.55
    sc.cyl(px_, pz_, 3.5, 4.6, 0.018, 0.018, m_dark, occ=0)
    sc.cyl(px_, pz_, 2.78, 3.5, 0.33, 0.09, m_shade, occ=0)
    sc.sphere((px_, 2.74, pz_), 0.115, m_bulb, occ=0)

    # small frame on the left wall
    sc.rbox((-5.12, 2.45, -1.0), (0.02, 0.36, 0.42), 0.01, m_mat)
    sc.quad(0, -5.083, -1.35, -0.65, 2.15, 2.75, m_poster, occ=0)

    # lights
    sc.light((px_, 2.62, pz_), (1.0, 0.74, 0.46), 9.0, 9.5)          # pendant key
    sc.light((-3.35, 2.85, -3.9), (1.0, 0.86, 0.62), 6.0, 9.0)         # window glow
    sc.light((-4.35, 1.95, 0.45), (1.0, 0.96, 0.86), 3.2, 5.5)         # monitor fill
    sc.light((0.8, 3.7, 1.2), (0.95, 0.78, 0.58), 3.0, 10.0)           # room fill
    # desk lamp bulb
    sc.light((-4.12, dy + 0.50, 0.62), (1.0, 0.80, 0.52), 2.1, 3.2)
    sc.amb = (1.0, 0.85, 0.69, 0.46) if not crisis else (1.0, 0.42, 0.30, 0.46)
    sc.fogcol = (0.42, 0.25, 0.14) if not crisis else (0.36, 0.11, 0.07)
    sc.fog_near, sc.fog_far = 9.0, 26.0
    sc.bg = (0.085, 0.052, 0.036) if not crisis else (0.07, 0.02, 0.015)
    return sc
