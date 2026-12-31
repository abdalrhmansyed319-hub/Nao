"""title.py — title card: near-black bg, dark-red radial glow, crack draw, heavy title, red rule, sub-label."""
from __future__ import annotations
import math

import numpy as np
from PIL import Image, ImageDraw

from . import text as T
from .gfx import hex_rgb, over_centered, over, new_frame
from .easing import prog, EASE, clamp01, lerp

TITLE_BG = '#0B0508'
TITLE_GLOW = '#5A0C12'
TITLE_TEXT = '#F5EDE4'
TITLE_RULE = '#C0392B'
TITLE_SUB = '#C9B8AE'


def _radial(w, h, cx, cy, r_inner, col_in, col_out, r_outer):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx) / r_outer) ** 2 + ((yy - cy) / (r_outer * 0.86)) ** 2)
    t = np.clip((d - r_inner) / (1.0 - r_inner), 0, 1)
    t = t * t * (3 - 2 * t)
    return col_in[None, None, :] * (1 - t[..., None]) + col_out[None, None, :] * t[..., None]


def draw_title(t: float, t0: float, main: str, sub: str, w=1920, h=1080) -> np.ndarray:
    age = t - t0
    fade = prog(age, 0.0, 0.45, EASE['outCubic'])
    crack = prog(age, 0.15, 0.9, EASE['outExpo'])
    rule = prog(age, 0.45, 0.4, EASE['outCubic'])
    sub_a = prog(age, 0.70, 0.4, EASE['outCubic'])
    # slow breathing glow
    pulse = 0.5 + 0.5 * math.sin(age * 0.9)
    fr = _radial(w, h, w * 0.5, h * 0.46, 0.0, hex_rgb(TITLE_GLOW) * (0.92 + 0.12 * pulse), hex_rgb(TITLE_BG), min(w, h) * 0.72)
    # subtle vertical darkening
    yy = np.linspace(-1, 1, h, dtype=np.float32)[:, None, None]
    fr *= (1.0 - 0.35 * np.clip(np.abs(yy) - 0.3, 0, 1) ** 1.4)
    fr = np.clip(fr, 0, 1).astype(np.float32)

    # jagged vertical crack (SVG path from TitleCard.tsx, mapped to 1920x1080)
    pts = [(0.52, 0.0), (0.49, 0.12), (0.53, 0.25), (0.48, 0.40), (0.51, 0.55), (0.47, 0.72), (0.50, 0.86), (0.48, 1.0)]
    crack_img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(crack_img)
    # partial reveal along the polyline
    total = sum(math.hypot((pts[i + 1][0] - pts[i][0]) * w, (pts[i + 1][1] - pts[i][1]) * h) for i in range(len(pts) - 1))
    want = total * crack
    acc = 0.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i][0] * w, pts[i][1] * h
        bx, by = pts[i + 1][0] * w, pts[i + 1][1] * h
        seg = math.hypot(bx - ax, by - ay)
        if acc + seg <= want:
            d.line([(ax, ay), (bx, by)], fill=255, width=4)
            acc += seg
        else:
            k = clamp01((want - acc) / seg)
            d.line([(ax, ay), (ax + (bx - ax) * k, ay + (by - ay) * k)], fill=255, width=4)
            break
    # small side branches near the middle
    for (bx, by, dx, dy, ln) in [(0.49, 0.40, 0.09, -0.08, 0.8), (0.51, 0.55, -0.08, 0.07, 0.7), (0.48, 0.12, -0.06, 0.05, 0.6)]:
        k = clamp01((crack - by / 1.0) * 3.0)
        if k > 0:
            d.line([(bx * w, by * h), ((bx + dx * ln * k) * w, (by + dy * ln * k) * h)], fill=200, width=2)
    ca = np.asarray(crack_img, dtype=np.float32) / 255.0
    fr *= (1 - ca[..., None] * 0.86)

    # title text
    size = min(w, h) * 0.155
    main_sp, _ = T.text_block(main, 'cairo', 900, size, fill=TITLE_TEXT, rtl=True)
    if main_sp is not None:
        # slight settle scale
        sc = 0.985 + 0.015 * prog(age, 0.05, 0.9, EASE['outCubic'])
        if abs(sc - 1.0) > 1e-3:
            from .gfx import scale_sprite
            main_sp = scale_sprite(main_sp, sc)
        ov = prog(age, 0.05, 0.6, EASE['outCubic'])
        over_centered(fr, main_sp, w * 0.5, h * 0.44, ov)
    # rule
    if rule > 0:
        rw = int(size * 1.1 * rule)
        rh = max(3, int(size * 0.03))
        x0 = int(w / 2 - rw / 2)
        y0 = int(h * 0.44 + size * 0.72)
        c = hex_rgb(TITLE_RULE)
        fr[y0:y0 + rh, x0:x0 + rw] = fr[y0:y0 + rh, x0:x0 + rw] * (1 - 0.95) + c * 0.95
    # sub label
    if sub_a > 0 and sub:
        sub_sp, _ = T.text_block(sub, 'cairo', 700, size * 0.22, fill=TITLE_SUB, rtl=True)
        if sub_sp is not None:
            over_centered(fr, sub_sp, w * 0.5, h * 0.44 + size * 1.12, sub_a)
    # fade in from black
    fr *= fade
    return fr
