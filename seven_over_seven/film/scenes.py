# -*- coding: utf-8 -*-
"""scenes.py — the seven scenes of «سبعةٌ على سبعة» (flat Wes-Anderson dioramas, 1920×1080).

draw_frame(scene, t_global, t_local) -> float32 RGB (H,W,3)
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2] if False else Path(__file__).resolve().parent

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib as L  # noqa
import timeline as TL  # noqa

W, H = L.W, L.H


# ------------------------------------------------------------------ shared pieces
def sky_bands(cv, y0, y1, cols, weights=None):
    """Horizontal colour bands from y0 to y1 (flat poster sky)."""
    n = len(cols)
    ws = weights or [1] * n
    tot = sum(ws); y = y0
    for c, w in zip(cols, ws):
        h = (y1 - y0) * w / tot
        cv.rect(0, y, W, y + h + 1, L.hexrgb(c))
        y += h


def sea(cv, y0, y1, base, hi, t, lines=26, amp=6.0, speed=22.0, seed=0):
    """Flat sea with slow horizontal highlight dashes."""
    cv.rect(0, y0, W, y1, base)
    r = np.random.default_rng(seed + 11)
    for i in range(lines):
        yy = y0 + (i + 0.5) * (y1 - y0) / lines + math.sin(t * 0.7 + i) * amp * 0.25
        wlen = r.uniform(90, 420) * (0.5 + (yy - y0) / (y1 - y0))
        x0 = (r.uniform(0, W) + t * speed * (0.4 + (yy - y0) / (y1 - y0))) % (W + wlen) - wlen
        a = 0.25 + 0.55 * ((yy - y0) / (y1 - y0))
        cv.blend_rect(int(max(0, x0)), int(yy), int(min(W, x0 + wlen)), int(yy + max(2, 3 + (yy - y0) / (y1 - y0) * 3)),
                      hi, a * 0.55)


def fog(cv, t, col, density=0.5, y0=300, y1=900, seed=3):
    r = np.random.default_rng(seed)
    for k in range(9):
        wl = r.uniform(700, 1500); x = (r.uniform(0, W) + t * r.uniform(8, 26)) % (W + wl) - wl
        yy = r.uniform(y0, y1)
        cv.blend_rect(int(max(0, x)), int(yy), int(min(W, x + wl)), int(yy + r.uniform(60, 170)), col, density * r.uniform(0.25, 0.55))


def lighthouse(cv, cx, base_y, h, p, lit=0.0, t=0.0, beam=None, detail=True):
    """White salt-stained tower (reads like an 'ا'), gallery, lantern room, green door."""
    w0 = h * 0.115; w1 = h * 0.075
    top_y = base_y - h
    tower = L.hexrgb('#efe9dc'); shadow = L.hexrgb('#c9bca8'); ink = p['ink']
    # tower body (trapezoid)
    cv.poly([(cx - w0, base_y), (cx - w1, top_y), (cx + w1, top_y), (cx + w0, base_y)], tower, outline=ink, width=5)
    # salt stains + shadow side
    cv.poly([(cx + w1 * 0.25, top_y), (cx + w1, top_y), (cx + w0, base_y), (cx + w0 * 0.28, base_y)], shadow)
    for k in range(6):
        sy = top_y + (base_y - top_y) * (0.12 + k * 0.14)
        cv.blend_rect(int(cx - w0 * 0.8), int(sy), int(cx + w0 * 0.2), int(sy + h * 0.02), L.hexrgb('#ffffff'), 0.25)
    # windows
    for k in range(3):
        wy = top_y + h * (0.18 + k * 0.22)
        cv.rect(cx - w0 * 0.16, wy, cx + w0 * 0.16, wy + h * 0.075, L.hexrgb('#2c3a44'), outline=ink, width=3)
        cv.rect(cx - w0 * 0.16, wy, cx + w0 * 0.16, wy + h * 0.022, L.hexrgb('#1f2a33'))
        if lit > 0.02:
            cv.blend_rect(int(cx - w0 * 0.14), int(wy + 2), int(cx + w0 * 0.14), int(wy + h * 0.07), L.hexrgb('#ffd179'), lit)
    # door (green)
    if detail:
        dw = w0 * 0.5; dh = h * 0.13
        cv.rect(cx - dw, base_y - dh, cx + dw, base_y, L.hexrgb('#4f7a5c'), outline=ink, width=4)
        cv.arc(cx, base_y - dh, dw, dh * 1.1, 180, 360, L.hexrgb('#4f7a5c'), width=10)
        cv.line([(cx - dw, base_y - dh), (cx - dw, base_y)], L.hexrgb('#2f4a38'), width=6)
        cv.line([(cx + dw, base_y - dh), (cx + dw, base_y)], L.hexrgb('#2f4a38'), width=6)
        cv.rect(cx + dw * 0.3, base_y - dh * 0.55, cx + dw * 0.62, base_y - dh * 0.42, L.hexrgb('#d8b04a'))
        cv.arc(cx, base_y - dh, dw, dh * 1.1, 180, 360, L.hexrgb('#4f7a5c'), width=10)
    # gallery
    gy = top_y - 6
    cv.rect(cx - w1 * 1.9, gy - 16, cx + w1 * 1.9, gy + 6, L.hexrgb('#3a3f45'), outline=ink, width=4)
    for k in range(9):
        rx = cx - w1 * 1.85 + k * (w1 * 3.7 / 8)
        cv.line([(rx, gy - 44), (rx, gy - 16)], ink, width=3)
    cv.line([(cx - w1 * 1.9, gy - 44), (cx + w1 * 1.9, gy - 44)], ink, width=4)
    # lantern room (glass)
    ly0 = gy - 16; ly1 = ly0 - h * 0.085
    cv.rect(cx - w1 * 1.18, ly1, cx + w1 * 1.18, ly0, L.hexrgb('#9cc2d1'), outline=ink, width=4)
    for k in range(1, 4):
        cv.line([(cx - w1 * 1.18 + k * (w1 * 2.36 / 4), ly1), (cx - w1 * 1.18 + k * (w1 * 2.36 / 4), ly0)], ink, width=2.5)
    # lamp core
    lamp_col = L.hexrgb('#ffd179') if lit > 0.02 else L.hexrgb('#4a5866')
    cv.ellipse(cx, (ly0 + ly1) / 2, w1 * 0.42, (ly0 - ly1) * 0.34, lamp_col)
    if lit > 0.02:
        gl = (1.0, 0.82, 0.47)
        L.lamp_glow(cv, cx, (ly0 + ly1) / 2, w1 * 3.6, gl, 0.16 * lit)
    # roof cap
    cv.poly([(cx - w1 * 1.35, ly1), (cx + w1 * 1.35, ly1), (cx, ly1 - h * 0.07)], L.hexrgb('#3a3f45'), outline=ink, width=4)
    cv.line([(cx, ly1 - h * 0.07), (cx, ly1 - h * 0.10)], ink, width=4)
    return dict(lantern=(cx, (ly0 + ly1) / 2, w1))


def pier(cv, y, x0, x1, p, deck='#8a6a48', dark='#5a4330', ink=None, posts_to=None):
    """Wooden pier: plank deck + posts into the water."""
    ink = p['ink']
    cv.rect(x0, y, x1, y + 26, L.hexrgb(deck), outline=ink, width=4)
    n = int((x1 - x0) / 64)
    for k in range(n):
        xx = x0 + (k + 0.5) * (x1 - x0) / n
        cv.line([(xx, y + 4), (xx, y + 24)], L.hexrgb(dark), width=3)
    if posts_to is not None:
        for k in range(int((x1 - x0) / 240) + 1):
            px = x0 + 30 + k * 240
            cv.rect(px - 9, y + 24, px + 9, posts_to, L.hexrgb(dark), outline=ink, width=3)
            cv.line([(px - 9, y + 60), (px + 9, y + 56)], L.hexrgb('#3f2f22'), width=2)


def yellow_boat(cv, cx, cy, s, p, face=1, horn=False, t=0.0, lantern=0.0):
    """Small yellow fishing boat (flat)."""
    ink = p['ink']
    hull = L.hexrgb('#d9a62d'); hull_d = L.hexrgb('#a87a1b')
    bob = math.sin(t * 1.3 + cx * 0.01) * 3 * s
    cy += bob
    cv.poly([(cx - 70 * s, cy), (cx + 70 * s * face, cy), (cx + 52 * s * face, cy + 26 * s), (cx - 54 * s, cy + 26 * s)], hull, outline=ink, width=max(2, 4 * s))
    cv.poly([(cx - 54 * s, cy + 14 * s), (cx + 54 * s * face, cy + 14 * s), (cx + 52 * s * face, cy + 26 * s), (cx - 54 * s, cy + 26 * s)], hull_d)
    cv.rect(cx - 24 * s, cy - 26 * s, cx + 22 * s, cy, L.hexrgb('#e8dcc2'), outline=ink, width=max(2, 3 * s))
    cv.rect(cx - 14 * s, cy - 18 * s, cx - 2 * s, cy - 6 * s, L.hexrgb('#2c3a44'), outline=ink, width=max(1, 2 * s))
    if lantern > 0.02:
        cv.ellipse(cx + 30 * s, cy - 30 * s, 7 * s, 9 * s, L.hexrgb('#ffd179'))
        L.lamp_glow(cv, cx + 30 * s, cy - 30 * s, 70 * s, (1.0, 0.82, 0.47), 0.16 * lantern)
    if horn:
        cv.poly([(cx - 34 * s, cy - 40 * s), (cx - 14 * s, cy - 34 * s), (cx - 16 * s, cy - 24 * s), (cx - 36 * s, cy - 28 * s)], L.hexrgb('#c9c2b2'), outline=ink, width=max(1, 2 * s))


def wave_cap(cv, x, y, w, col, alpha=0.6):
    cv.blend_rect(int(x), int(y), int(x + w), int(y + 5), col, alpha)


# ------------------------------------------------------------------ SCENE 1 — the keeper's room (0–40)
def scene1(cv, t, tl, dur, p, scene):
    warm_bg = L.hexrgb('#2a1c10')
    wall = L.hexrgb('#c98b55'); wall_d = L.hexrgb('#a86f40'); ink = L.hexrgb('#2a1a10')
    # round stone room: outer dark, big centered circle of light
    cv.rect(0, 0, W, H, warm_bg)
    cx, cy = W // 2, 560
    cv.ellipse(cx, cy, 760, 640, wall, outline=ink, width=8)
    # stone courses (arcs)
    for k in range(7):
        rr = 640 - k * 88
        if rr > 120:
            cv.arc(cx, cy, rr, rr * 0.84, 180, 360, wall_d, width=5)
    # floor
    cv.rect(0, 890, W, H, L.hexrgb('#5a3a22'))
    cv.line([(0, 890), (W, 890)], ink, width=6)
    # sunset slit on the left wall → orange beam across the table
    bx0, by0 = cx - 560, cy - 240
    cv.poly([(bx0, by0), (bx0 + 34, by0), (bx0 + 250, by0 + 560), (bx0 + 120, by0 + 560)], L.hexrgb('#ff9a3c'))
    cv.blend_rect(0, 0, W, H, L.hexrgb('#ff9a3c'), 0.0)
    # table (center) — big ledger, wooden board with carved letters
    ty = 760
    cv.rect(cx - 330, ty, cx + 330, ty + 34, L.hexrgb('#7a4e2a'), outline=ink, width=6)
    cv.rect(cx - 280, ty + 34, cx - 244, 1000, L.hexrgb('#5c3a1e'), outline=ink, width=5)
    cv.rect(cx + 244, ty + 34, cx + 280, 1000, L.hexrgb('#5c3a1e'), outline=ink, width=5)
    # ledger
    cv.rect(cx - 180, ty - 44, cx + 60, ty + 2, L.hexrgb('#efe4cc'), outline=ink, width=5)
    cv.line([(cx - 60, ty - 44), (cx - 60, ty + 2)], L.hexrgb('#b8a98c'), width=3)
    for k in range(3):
        cv.line([(cx - 165, ty - 32 + k * 12), (cx - 75, ty - 32 + k * 12)], L.hexrgb('#8a7a5f'), width=3)
        cv.line([(cx - 50, ty - 32 + k * 12), (cx + 45, ty - 32 + k * 12)], L.hexrgb('#8a7a5f'), width=3)
    # carved wooden board with giant letters — the board is the one the keeper places on the page
    bw, bh = 760, 132
    bx0 = cx - bw // 2; by0 = 384
    cv.rect(bx0, by0, bx0 + bw, by0 + bh, L.hexrgb('#e0a860'), outline=ink, width=8)
    cv.rect(bx0 + 12, by0 + 12, bx0 + bw - 12, by0 + bh - 12, L.hexrgb('#d39a50'), outline=L.hexrgb('#7a4e2a'), width=3)
    sp, meta = L.text_sprite('خرج ٧ — عاد ٧', 'cairo', 900, 64, '#3a2414', '#3a2414', 0.0, True)
    L.paste_sprite(cv, sp, cx, by0 + bh // 2 - 2)
    # the little pencil in Salem's hand (draw near him)
    cv.line([(760, 800), (820, 760)], L.hexrgb('#e8dcc0'), width=8)
    cv.line([(820, 760), (830, 753)], ink, width=6)
    # rope with knots from the door to the fireplace to the bed
    rope_y = 520
    pts = [(80, 700), (260, 560), (500, 520), (900, 500), (1300, 520), (1700, 560), (1860, 640)]
    cv.line(pts, L.hexrgb('#c9b68a'), width=7)
    for k, (px, py) in enumerate([(300, 550), (620, 512), (1000, 502), (1420, 528), (1700, 562)]):
        cv.ellipse(px, py, 11, 11, L.hexrgb('#a8946a'), outline=ink, width=3)
    # stove with copper kettle + three tin cups (sizes small→big) + salt box
    sx, sy = cx + 470, 760
    cv.rect(sx - 90, sy - 150, sx + 90, sy + 60, L.hexrgb('#3a3a40'), outline=ink, width=6)
    cv.rect(sx - 90, sy - 196, sx + 90, sy - 150, L.hexrgb('#4a4a52'), outline=ink, width=6)
    cv.rect(sx - 50, sy - 120, sx + 50, sy - 30, L.hexrgb('#1a1410'), outline=ink, width=5)
    cv.ellipse(sx, sy - 84, 30, 36, L.hexrgb('#ff8a2a'))     # fire
    cv.ellipse(sx, sy - 70, 18, 22, L.hexrgb('#ffd179'))
    for k in range(4):
        cv.ellipse(sx - 12 + k * 8, sy - 200 - k * 26, 12 + k * 4, 9 + k * 3, L.hexrgb('#c9c2b2'))
    # kettle (copper)
    kx, ky = sx - 30, sy - 206
    cv.ellipse(kx, ky, 44, 34, L.hexrgb('#b5652a'), outline=ink, width=5)
    cv.line([(kx + 40, ky - 6), (kx + 74, ky - 26)], L.hexrgb('#b5652a'), width=10)
    cv.arc(kx - 6, ky - 34, 30, 26, 195, 345, L.hexrgb('#8a4a1e'), width=6)
    # cups (three sizes)
    for k, (cw, ch) in enumerate([(22, 28), (30, 38), (40, 48)]):
        ux = cx - 300 + k * 66; uy = ty - 10
        cv.rect(ux - cw / 2, uy - ch, ux + cw / 2, uy, L.hexrgb('#b9b3a6'), outline=ink, width=4)
        cv.ellipse(ux, uy - ch, cw / 2, 6, L.hexrgb('#8a8478'))
    # salt box
    cv.rect(cx - 150, ty - 64, cx - 104, ty - 8, L.hexrgb('#e8e2d2'), outline=ink, width=4)
    cv.line([(cx - 144, ty - 48), (cx - 128, ty - 38)], ink, width=2); cv.line([(cx - 128, ty - 38), (cx - 114, ty - 46)], ink, width=2)
    # pocket watch on a nail (no glass, hanging)
    wx, wy = cx - 520, cy - 200
    cv.line([(wx, wy - 40), (wx, wy - 14)], ink, width=4)
    cv.ellipse(wx, wy, 30, 30, L.hexrgb('#e8dcb8'), outline=ink, width=5)
    cv.line([(wx, wy), (wx, wy - 20)], ink, width=3)
    cv.line([(wx, wy), (wx + 15, wy + 6 + math.sin(t * 0.6) * 2)], ink, width=3)
    # the door on the right
    cv.rect(cx + 580, 470, cx + 730, 890, L.hexrgb('#5c3a1e'), outline=ink, width=7)
    cv.rect(cx + 596, 486, cx + 714, 874, L.hexrgb('#6e4626'), outline=ink, width=4)
    cv.ellipse(cx + 700, 690, 9, 9, L.hexrgb('#d8b04a'), outline=ink, width=3)
    # window slit glowing on the left
    cv.rect(cx - 700, cy - 270, cx - 660, cy + 60, L.hexrgb('#ff9a3c'), outline=ink, width=5)
    # Salem near the table (centered slightly left), moving through his routine
    walk = 0.5 + 0.5 * math.sin(tl * 0.35)
    sx_char = 760 + 120 * math.sin(tl * 0.22)
    L.draw_char(cv, 'salem', sx_char, 1000, 400, face=1, arm=0.5 * (0.5 + 0.5 * math.sin(tl * 0.9)), t=t)
    # dust in the beam
    r = np.random.default_rng(5)
    for k in range(24):
        dx = (r.uniform(0, 1) * 300 + t * 8) % 300
        dy = (r.uniform(0, 1) * 520 + 10 * math.sin(t * 0.6 + k)) % 520
        cv.ellipse(bx0 + 80 + dx, by0 + dy * 0.9, 2.2, 2.2, L.hexrgb('#ffe2b0'))


# ------------------------------------------------------------------ SCENE 2 — the pier at dusk (40–95)
def scene2(cv, t, tl, dur, p, scene):
    sky_bands(cv, 0, 520, ['#1d3a3c', '#2f5a58', '#6a7f6a', '#c98b55', '#f2a65a'], [2.2, 2.0, 1.6, 1.4, 1.0])
    # low sun
    cv.ellipse(W // 2, 505, 120, 120, L.hexrgb('#ffd08a'))
    cv.blend_rect(0, 440, W, 520, L.hexrgb('#ffd08a'), 0.18)
    sea(cv, 520, H, L.hexrgb('#2f5450'), L.hexrgb('#9fc3b8'), t, lines=30, speed=14)
    # lighthouse centered
    lh = lighthouse(cv, W // 2, 890, 690, p, lit=0.0, t=t)
    # pier in front
    pier(cv, 880, 0, W, p, posts_to=1005)
    # yellow boat docked right, Fathy's
    yellow_boat(cv, 1500, 790, 1.25, p, face=-1, t=t)
    # small rope knots on the pier side
    for k in range(6):
        cv.ellipse(300 + k * 160, 878, 8, 8, L.hexrgb('#c9b68a'), outline=p['ink'], width=2)
    # gulls
    L.gulls(cv, [(420, 300), (480, 260), (1150, 240)], '#2c3a38', 1.2)
    # characters on the pier: Salem at the door (center-left), Rushdi stumbling off the boat
    L.draw_char(cv, 'salem', 800, 884, 380, face=0, arm=0.0, t=t)
    lurch = math.sin(tl * 1.6) * 6
    L.draw_char(cv, 'rushdi', 600, 884, 370, face=0, lean=0.4 + 0.4 * math.sin(tl * 1.1), glasses_glint=0.5 + 0.5 * math.sin(tl * 2.0), t=t)
    L.draw_char(cv, 'fathy', 1150, 884, 430, face=0, t=t)


# ------------------------------------------------------------------ SCENE 3 — the stair then the lamp room (95–140)
def scene3(cv, t, tl, dur, p, scene):
    # Two-part scene: stairs (95–118) then lamp room (118–140)
    if tl < 23.0:
        wall = L.hexrgb('#7a4b22'); deep = L.hexrgb('#2a1a0c'); ink = L.hexrgb('#241408')
        cv.rect(0, 0, W, H, deep)
        # central stone column
        cx = W // 2
        cv.rect(cx - 90, 0, cx + 90, H, L.hexrgb('#4a2e16'), outline=ink, width=8)
        for k in range(8):
            cv.line([(cx - 88, 80 + k * 130), (cx + 88, 80 + k * 130)], L.hexrgb('#2f1d0e'), width=5)
        # helical steps: a clean descending staircase wrapping the column
        n = 12
        prog = min(1.0, tl / 18.0)
        for k in range(n):
            yy = 1010 - k * 78 + 10 * math.sin(tl * 0.6 + k * 0.3)
            side = -1 if k % 2 == 0 else 1
            depth = 0.55 + 0.45 * abs(math.cos(k * 0.5))            # alternate near/far
            sw = 300 + 120 * depth
            sx = cx + side * (200 + 40 * depth)
            col = L.hexrgb('#a07a4e') if side < 0 else L.hexrgb('#7a5632')
            cv.rect(sx - sw / 2, yy, sx + sw / 2, yy + 34, col, outline=ink, width=6)
            cv.rect(sx - sw / 2, yy + 34, sx + sw / 2, yy + 52, L.hexrgb('#4a2e16'), outline=ink, width=5)
        # narrow windows throwing orange rectangles across the stair
        for k in range(3):
            wx = 300 + k * 610
            cv.rect(wx - 40, 150, wx + 40, 470, L.hexrgb('#ffb347'), outline=ink, width=8)
            cv.blend_rect(wx + 44, 230, wx + 300, 560, L.hexrgb('#ffb347'), 0.16)
        # Salem climbing higher, Rushdi behind panting
        L.draw_char(cv, 'salem', 960, 760 - prog * 150, 420, face=1, t=t)
        L.draw_char(cv, 'rushdi', 800, 900 - prog * 70, 400, face=1, lean=0.5, glasses_glint=1.0, t=t)
    else:
        # lamp room: circular glass looking at sea, big brass lens, clockwork, kerosene lamp
        wall = L.hexrgb('#1d1208')
        cv.rect(0, 0, W, H, wall)
        night = L.hexrgb('#16283a')
        # round glass window
        cx, cy = W // 2, 470
        cv.ellipse(cx, cy, 520, 440, night, outline=L.hexrgb('#2a180c'), width=14)
        cv.ellipse(cx, cy, 486, 408, L.hexrgb('#1e3b55'))
        # stars + far horizon
        r = np.random.default_rng(9)
        for k in range(40):
            cv.ellipse(cx + r.uniform(-440, 440), cy + r.uniform(-360, 120), 2.4, 2.4, L.hexrgb('#cfe3ee'))
        cv.rect(cx - 486, cy + 150, cx + 486, cy + 240, L.hexrgb('#12293c'))
        # the great lens (brass + glass) centered
        cv.ellipse(cx, cy + 190, 200, 80, L.hexrgb('#3a2a14'), outline=L.hexrgb('#120c06'), width=8)   # clockwork base
        for k in range(5):
            cv.ellipse(cx - 120 + k * 60, cy + 250, 34, 34, L.hexrgb('#6a4a1e'), outline=L.hexrgb('#120c06'), width=5)
        cv.rect(cx - 60, cy + 60, cx + 60, cy + 200, L.hexrgb('#8a6a2a'), outline=L.hexrgb('#120c06'), width=6)
        cv.ellipse(cx, cy - 40, 150, 170, L.hexrgb('#c9a24a'), outline=L.hexrgb('#120c06'), width=8)
        cv.ellipse(cx, cy - 40, 116, 136, L.hexrgb('#e6d9a8'), outline=L.hexrgb('#120c06'), width=6)
        cv.ellipse(cx, cy - 40, 80, 96, L.hexrgb('#fff2c4'))
        # flame lit after 118+5 → lit state
        lit = 1.0 if tl > 26.5 else 0.0
        if lit:
            L.lamp_glow(cv, cx, cy - 40, 420, (1.0, 0.82, 0.47), 0.26)
        # brass ring / handle
        cv.arc(cx, cy - 40, 150, 170, 200, 250, L.hexrgb('#7a5a20'), width=10)
        # lamp table right with ledger + small lantern
        cv.rect(cx + 540, 700, cx + 860, 740, L.hexrgb('#5a3a1e'), outline=L.hexrgb('#120c06'), width=6)
        cv.rect(cx + 560, 650, cx + 760, 702, L.hexrgb('#efe4cc'), outline=L.hexrgb('#120c06'), width=5)
        cv.rect(cx + 790, 650, cx + 840, 702, L.hexrgb('#d9b26a'), outline=L.hexrgb('#120c06'), width=4)
        if lit:
            L.lamp_glow(cv, cx + 815, 660, 140, (1.0, 0.82, 0.47), 0.3)
        # floor
        cv.rect(0, 1000, W, H, L.hexrgb('#120c06'))
        # characters: Salem at the lens (center), Rushdi at right, catching breath
        L.draw_char(cv, 'salem', cx - 260, 1000, 440, face=1, arm=0.8, t=t)
        L.draw_char(cv, 'rushdi', cx + 470, 1000, 410, face=-1, lean=0.3, glasses_glint=0.5, t=t)


# ------------------------------------------------------------------ SCENE 4 — the lamp room at night: log, crack, blackout (140–200)
def scene4(cv, t, tl, dur, p, scene):
    if 36.5 <= tl <= 44.5:
        cv.rect(0, 0, W, H, (0, 0, 0))
        return
    dark = L.hexrgb('#0a0c14'); ink = L.hexrgb('#05070c')
    cv.rect(0, 0, W, H, dark)
    # walls: a circular room in the lamp tower — big arch behind
    cx, cy = W // 2, 520
    cv.ellipse(cx, cy, 820, 660, L.hexrgb('#141a26'), outline=L.hexrgb('#26303e'), width=10)
    # the round glass window: night + the weak beam
    gx, gy = cx, cy - 40
    cv.ellipse(gx, gy, 430, 380, L.hexrgb('#0d1826'), outline=L.hexrgb('#060810'), width=16)
    cv.ellipse(gx, gy, 398, 348, L.hexrgb('#132a3e'))
    # stars over the sea + horizon
    r = np.random.default_rng(9)
    for k in range(50):
        cv.ellipse(gx + r.uniform(-380, 380), gy + r.uniform(-320, 120), 2.6, 2.6, L.hexrgb('#cfe3ee'))
    cv.rect(gx - 398, gy + 150, gx + 398, gy + 200, L.hexrgb('#0c1e2e'))
    # the ghost of the sweeping beam (weak, dying in the fog)
    ang = 0.25 * math.sin(tl * 0.25)
    cv.blend_rect(gx - 36 + 120 * math.sin(ang), gy - 330, gx + 36 + 200 * math.sin(ang), gy + 330, L.hexrgb('#cfd8e0'), 0.18 + 0.06 * math.sin(tl * 0.6))
    # iron cross of the window
    cv.line([(gx, gy - 372), (gx, gy + 372)], L.hexrgb('#060810'), width=10)
    cv.line([(gx - 420, gy), (gx + 420, gy)], L.hexrgb('#060810'), width=10)
    # hairline crack appears at 162 s
    if tl > 21:
        cr = min(1.0, (tl - 21) / 5.0)
        rr = np.random.default_rng(42)
        px, py = gx + 130, gy - 200
        pts = [(px, py)]
        a2 = math.pi * 0.72
        for k in range(int(14 * cr) + 1):
            a2 += rr.uniform(-0.45, 0.55)
            px += math.cos(a2) * 36; py += math.sin(a2) * 36
            pts.append((px, py))
        if len(pts) > 1:
            cv.line(pts, L.hexrgb('#e6eef5'), width=4)
    # burst flash 171–176 s
    if 31.0 < tl < 36.5:
        f = 1.0 - abs(tl - 33.0) / 3.2
        cv.blend_rect(0, 0, W, H, L.hexrgb('#dfe8ef'), max(0.0, f) * 0.55)
    # the lamp room interior: big lens silhouette right of centre, brass clockwork under it
    lx = cx + 470
    cv.ellipse(lx, 600, 200, 220, L.hexrgb('#1c2836'), outline=ink, width=10)
    cv.ellipse(lx, 600, 140, 156, L.hexrgb('#26384c'))
    for k in range(4):
        cv.ellipse(lx - 90 + k * 60, 860, 42, 42, L.hexrgb('#3a3a46'), outline=ink, width=6)
    cv.rect(lx - 70, 760, lx + 70, 830, L.hexrgb('#3a3a46'), outline=ink, width=6)
    # floor
    cv.rect(0, 1000, W, H, L.hexrgb('#05070c'))
    cv.line([(0, 1000), (W, 1000)], ink, width=6)
    # small table on the left with the heavy log-book, lantern
    tx = 300
    cv.rect(tx - 190, 830, tx + 190, 872, L.hexrgb('#3a2a1a'), outline=ink, width=7)
    cv.rect(tx - 160, 886, tx - 130, 1010, L.hexrgb('#2a1e12'), outline=ink, width=5)
    cv.rect(tx + 130, 886, tx + 160, 1010, L.hexrgb('#2a1e12'), outline=ink, width=5)
    cv.rect(tx - 150, 740, tx + 150, 832, L.hexrgb('#e8dcc0'), outline=ink, width=7)     # ledger open
    cv.line([(tx, 740), (tx, 832)], L.hexrgb('#b8a98c'), width=4)
    for k in range(5):
        cv.line([(tx - 132, 764 + k * 14), (tx - 14, 764 + k * 14)], L.hexrgb('#8a7a5f'), width=3.6)
        cv.line([(tx + 14, 764 + k * 14), (tx + 132, 764 + k * 14)], L.hexrgb('#8a7a5f'), width=3.6)
    lit = 0.0 if tl > 34 else 1.0
    # lantern on the table
    cv.rect(tx + 180, 760, tx + 240, 832, L.hexrgb('#ffd179') if lit else L.hexrgb('#2a2e36'), outline=ink, width=6)
    cv.rect(tx + 196, 744, tx + 224, 760, L.hexrgb('#2a2e36'), outline=ink, width=5)
    if lit:
        L.lamp_glow(cv, tx + 210, 796, 380, (1.0, 0.80, 0.42), 0.30)
    # characters: Rushdi at the table (left-centre), Salem at the glass (right-centre) — bigger
    L.draw_char(cv, 'rushdi', tx + 40, 1010, 420, face=1, lean=0.25, glasses_glint=0.5 + 0.5 * math.sin(tl * 1.7), t=t)
    L.draw_char(cv, 'salem', gx + 190, 1010, 450, face=-1, arm=0.0, t=t)
    if tl > 34.0:
        for k in range(12):
            yy = 200 + k * 60
            cv.blend_rect(0, yy, W, yy + 12, L.hexrgb('#c9d8e6'), 0.07 + 0.05 * math.sin(t * 6 + k))


# ------------------------------------------------------------------ SCENE 5 — fog and storm: bell, measurement, the seventh horn (200–290)
def scene5(cv, t, tl, dur, p, scene):
    bg = L.hexrgb('#1b2226'); fogc = L.hexrgb('#7f8f96'); ink = L.hexrgb('#10161a')
    cv.rect(0, 0, W, H, bg)
    # fog wall
    cv.rect(0, 180, W, 860, L.hexrgb('#55646b'))
    fog(cv, t, fogc, density=0.55, y0=180, y1=840, seed=4)
    # the black rocks & broken water at the bottom
    sea(cv, 760, H, L.hexrgb('#2a3438'), L.hexrgb('#9fb0b8'), t, lines=16, speed=20)
    rocks = [(-40, 760, 360, 300), (330, 800, 280, 260), (1470, 800, 300, 280), (1760, 770, 320, 300)]
    for (rx, ry, rw, rh) in rocks:
        cv.poly([(rx, ry + rh), (rx + rw * 0.2, ry + rh * 0.2), (rx + rw * 0.55, ry), (rx + rw * 0.85, ry + rh * 0.3), (rx + rw, ry + rh)], L.hexrgb('#131a1e'), outline=ink, width=6)
        for k in range(3):
            cv.ellipse(rx + rw * (0.3 + k * 0.22), ry + rh * 0.92, 26, 9, L.hexrgb('#c9d6dc'))
    # the beam: sweeps slowly (rotation), visible in fog; narrows when corrected
    beam_ang = -0.25 + 0.12 * math.sin(t * 0.35) + 0.02 * math.sin(t * 1.7)
    # the missing boat's small lantern
    boat_x = 560 + 240 * (1 - min(1.0, max(0.0, (tl - 40) / 25.0)))
    boat_y = 760 - 40 * (1 - min(1.0, max(0.0, (tl - 40) / 25.0)))
    # lighthouse lens is off-frame; the light source is the right edge
    src_x, src_y = W + 80, 420
    for k in range(6):
        a = beam_ang + (k - 2.5) * 0.035
        ex = src_x - 1900 * math.cos(a); ey = src_y - 1900 * math.sin(a)
        cv.line([(src_x, src_y), (ex, ey)], L.hexrgb('#efe6c8'), width=26 - k * 3) if k == 2 else None
    cv.blend_rect(0, 200, W, 760, L.hexrgb('#efe6c8'), 0.06)
    # lantern on the lost boat (one small yellow dot)
    glow = 1.0 if tl > 30 else 0.75
    cv.ellipse(boat_x, boat_y, 12, 14, L.hexrgb('#ffd179'))
    L.lamp_glow(cv, boat_x, boat_y, 120, (1.0, 0.82, 0.47), 0.22 * glow)
    boat_tilt = math.sin(t * 1.4) * 4
    cv.poly([(boat_x - 60, boat_y + 16 + boat_tilt), (boat_x + 60, boat_y + 16 - boat_tilt), (boat_x + 44, boat_y + 40), (boat_x - 44, boat_y + 40)], L.hexrgb('#2a3136'), outline=ink, width=4)
    # gallery railing + brass bell on the right (Salem rings)
    cv.rect(W - 560, 840, W, 868, L.hexrgb('#3a4448'), outline=ink, width=6)
    for k in range(8):
        rx = W - 540 + k * 72
        cv.line([(rx, 760), (rx, 842)], ink, width=4)
    cv.line([(W - 560, 760), (W, 760)], ink, width=6)
    # bell on the railing (swings after ring time)
    swing = max(0.0, math.sin((tl - 62) * 2.6) * math.exp(-(tl - 62) * 0.08)) if tl > 62 else 0.0
    bx = W - 300 + swing * 22
    cv.line([(W - 300, 760), (bx, 800)], ink, width=5)
    cv.poly([(bx - 34, 840), (bx - 22, 800), (bx + 22, 800), (bx + 34, 840)], L.hexrgb('#c9a24a'), outline=ink, width=5)
    cv.ellipse(bx, 846, 9, 9, L.hexrgb('#8a6a24'), outline=ink, width=3)
    # characters: Salem at the rail (right-center), Rushdi inside at the lens (small, left)
    L.draw_char(cv, 'salem', W - 560, 1010, 430, face=-1, arm=1.0 if 60 < tl < 70 else 0.2, t=t)
    L.draw_char(cv, 'rushdi', 400, 1010, 390, face=1, lean=0.15, glasses_glint=0.6, t=t)
    # rain / spray dashes
    r = np.random.default_rng(77)
    for k in range(70):
        x = (r.uniform(0, W) + t * 240) % W; y = (r.uniform(0, H) + t * 420) % H
        cv.line([(x, y), (x - 10, y + 22)], L.hexrgb('#c9d6dc'), width=2)


# ------------------------------------------------------------------ SCENE 6 — the pier at dawn (290–330)
def scene6(cv, t, tl, dur, p, scene):
    sky_bands(cv, 0, 520, ['#3a2230', '#6a3a46', '#c97a6a', '#f0a98a', '#ffe0b0', '#ffeccb'], [2.0, 1.8, 1.6, 1.4, 1.2, 1.0])
    cv.ellipse(W // 2, 520, 110, 110, L.hexrgb('#fff2cf'))
    cv.blend_rect(0, 360, W, 540, L.hexrgb('#ffd9a6'), 0.2)
    sea(cv, 520, H, L.hexrgb('#5a6a72'), L.hexrgb('#f2d3b6'), t, lines=28, speed=10)
    # pink mist
    fog(cv, t, L.hexrgb('#f2c1ad'), density=0.35, y0=500, y1=700, seed=6)
    # lighthouse in the mist behind, centred
    lh = lighthouse(cv, W // 2, 900, 660, p, lit=0.0, t=t)
    pier(cv, 880, 0, W, p, posts_to=1005)
    # the seven yellow boats docked in a row behind the pier (left & right of centre)
    for k in range(7):
        bx = 210 + k * 250
        if abs(bx - W // 2) < 170: continue
        yellow_boat(cv, bx, 830 + (k % 2) * 10, 1.0, p, face=1 if k % 2 else -1, t=t)
    L.gulls(cv, [(360, 300), (820, 250), (1300, 290), (1560, 340)], '#5a4250', 1.1)
    # characters: Salem at the end of the pier (left), Rushdi beside him with blanket, fishermen walking in from the right
    L.draw_char(cv, 'salem', 600, 884, 380, face=1, t=t)
    L.draw_char(cv, 'rushdi', 800, 884, 370, face=-1, glasses_glint=0.3, t=t)
    # blanket on Rushdi's shoulders
    cv.poly([(748, 620), (852, 620), (872, 720), (730, 720)], L.hexrgb('#c9b68a'), outline=p['ink'], width=5)
    # fishermen arriving (drawn with variant palettes), first three visible, Fathy last
    for k in range(3):
        L.char_fisher(cv, 1050 + k * 150, 884, 350, face=-1, variant=k, t=t, crate=(k == 0))
    L.draw_char(cv, 'fathy', 1730, 884, 430, face=-1, t=t, wet=0.6)


# ------------------------------------------------------------------ SCENE 7 — noon: seven over seven (330–350)
def scene7(cv, t, tl, dur, p, scene):
    sky_bands(cv, 0, 420, ['#0e3a52', '#1e5a7a', '#4a8fb0', '#9fd0e8', '#cfeaf5'], [1.6, 1.4, 1.2, 1.0, 0.9])
    cv.ellipse(W // 2, 150, 70, 70, L.hexrgb('#ffffff'))
    L.lamp_glow(cv, W // 2, 150, 260, (1.0, 1.0, 0.95), 0.2)
    sea(cv, 420, H, L.hexrgb('#1e6a8a'), L.hexrgb('#cfeef8'), t, lines=30, speed=18)
    # lighthouse far, small, centered-left
    lh = lighthouse(cv, 420, 620, 380, p, lit=0.0, t=t, detail=False)
    # the seven yellow boats moored
    for k in range(7):
        yellow_boat(cv, 190 + k * 250, 640 + (k % 3) * 6, 0.9, p, face=1 if k % 2 else -1, t=t)
    # Fathy's boat crossing the foreground (centre-right)
    bx = 1180 + math.sin(tl * 0.25) * 60
    yellow_boat(cv, bx, 800, 2.1, p, face=-1, horn=True, t=t)
    # Fathy rowing (in the boat), Rushdi at the stern with the form
    L.draw_char(cv, 'fathy', bx - 90, 800, 300, face=-1, arm=0.4 + 0.4 * math.sin(tl * 1.6), t=t)
    L.draw_char(cv, 'rushdi', bx + 120, 800, 270, face=-1, lean=0.1, glasses_glint=0.4 * math.sin(tl * 3.0) ** 2, t=t)
    # the glint from the lighthouse gallery (Salem turns the lens to the noon sun)
    gl = 0.5 + 0.5 * math.sin(tl * 1.4 + 1.0)
    if gl > 0.55:
        gx, gy = 420, 280
        for k in range(4):
            cv.line([(gx - 60 - k * 12, gy), (gx + 60 + k * 12, gy)], L.hexrgb('#ffffff'), width=4)
            cv.line([(gx, gy - 60 - k * 12), (gx, gy + 60 + k * 12)], L.hexrgb('#ffffff'), width=4)
        L.lamp_glow(cv, gx, gy, 160, (1.0, 1.0, 0.95), 0.3 * (gl - 0.55) / 0.45)
    # the form card (large, right-bottom) — fills with ٧/٧ at the end
    fx0, fy0, fx1, fy1 = 1280, 760, 1840, 1010
    cv.rect(fx0, fy0, fx1, fy1, L.hexrgb('#f4ecd8'), outline=L.hexrgb('#0a2434'), width=6)
    cv.rect(fx0 + 20, fy0 + 22, fx1 - 20, fy0 + 70, L.hexrgb('#cfe3ee'), outline=L.hexrgb('#0a2434'), width=3)
    sp_l, _ = L.text_sprite('حدّة بصر الحارس', 'cairo', 800, 26, '#0a2434', '#0a2434', 0.0, True)
    L.paste_sprite(cv, sp_l, (fx0 + fx1) / 2 - 80, fy0 + 48)
    cv.rect(fx0 + 520, fy0 + 24, fx0 + 540, fy0 + 68, L.hexrgb('#cfe3ee'), outline=L.hexrgb('#0a2434'), width=3)
    # the answer: 7/7 appears at tl >= 12
    if tl > 11.0:
        a = min(1.0, (tl - 11.0) / 1.5)
        # draw '٧' '٧' with a clean Latin slash between them (avoids bidi slash duplication)
        # draw 7 / 7 directly on the PIL canvas in Cairo digits with a single slash (bidi-safe)
        from PIL import ImageDraw as _ID
        dr = _ID.Draw(cv.img)
        ink = (10/255, 36/255, 52/255)
        fnt_path = str(ROOT.parent / 'sample' / 'assets' / 'fonts' / 'Cairo-Black.ttf')
        # rasterise the two digits via the shaper (shape first so they're proper glyphs) -> use sprites of '7'
        sp7, _ = L.text_sprite('٧', 'cairo', 900, 118, '#0a2434', '#0a2434', 0.0, True)
        cxm = (fx0 + fx1) / 2
        L.paste_sprite(cv, sp7, cxm - 120, fy0 + 152, a)
        L.paste_sprite(cv, sp7, cxm + 120, fy0 + 152, a)
        # single clean slash between them (canvas line, not text)
        cv.line([(cxm + 22, fy0 + 96), (cxm - 22, fy0 + 206)], ink, width=16)
        # pen dot
        cv.ellipse(fx0 + 90 + (tl - 11.0) * 40 % 560, fy0 + 196 + math.sin(tl * 9) * 4, 6, 6, L.hexrgb('#0a2434'))


SCENES = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5, 6: scene6, 7: scene7}


def draw_frame(scene, t_global, t_local):
    p = L.pal(scene)
    cv = L.Canvas(p['bg'])
    SCENES[scene['id']](cv, t_global, t_local, scene['t1'] - scene['t0'], p, scene)
    # chapter card at the head of each scene (first 3.6 s)
    L.chapter_card(cv, scene, t_local, dur=3.6)
    return L.finish(cv.img, grain=1.0, vig=0.34, grain_seed=scene['id'])
