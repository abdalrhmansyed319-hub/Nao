# -*- coding: utf-8 -*-
"""lib.py — flat-illustration engine for «سبعةٌ على سبعة» (Wes Anderson style).

- flat colour fields, thick ink lines, centred symmetry, tiny centred figures
- textured 'watercolour paper' grain, vignette, palette-driven scenes
- character silhouettes (Salem / Rushdi / Fathy / fishermen) with pose + simple animation
- Arabic text via the khayal text engine (HarfBuzz).

Coordinates: everything in a normalised 'stage' space  W×H with a virtual height 1000.
"""
from __future__ import annotations
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent          # repo root
sys.path.insert(0, str(ROOT / 'sample' / 'render'))
from khayal import text as TX  # noqa

W, H = 1920, 1080


# ------------------------------------------------------------------ colours
def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def pal(scene):
    """Palette dict with rgb floats for one scene."""
    p = scene['pal']
    return {k: hexrgb(v) for k, v in p.items()}


# ------------------------------------------------------------------ paper & finishing
@lru_cache(maxsize=4)
def paper_grain(seed=1):
    r = np.random.default_rng(seed)
    n = r.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255.0 - 0.5
    n2 = r.standard_normal((H // 8, W // 8)).astype(np.float32)
    n2 = np.array(Image.fromarray(((n2 - n2.min()) / (n2.max() - n2.min()) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255.0 - 0.5
    fib = r.standard_normal((H, W // 4)).astype(np.float32)
    fib = np.repeat(fib, 4, axis=1)[:, :W]
    fib = np.array(Image.fromarray(((fib - fib.min()) / (fib.max() - fib.min()) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0 - 0.5
    return n * 0.55 + n2 * 0.35 + fib * 0.25


@lru_cache(maxsize=1)
def vignette(strength=0.36):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2); dy = (yy - H / 2) / (H / 2)
    d = np.sqrt(dx * dx + dy * dy) / 1.42
    v = 1.0 - strength * np.clip(d, 0, 1) ** 2.2
    return v[..., None]


def finish(img, grain=1.0, vig=0.34, grain_seed=1):
    fr = np.asarray(img, np.float32) / 255.0
    g = paper_grain(grain_seed)[..., None]
    fr = fr + g * 0.055 * grain
    fr = fr * (1.0 - (1.0 - vignette(vig)) * 0.9)
    # gentle lift of shadows for a printerly feel
    fr = np.clip(fr, 0, 1)
    return fr


# ------------------------------------------------------------------ drawing helpers
class Canvas:
    def __init__(self, bg):
        self.img = Image.new('RGB', (W, H), tuple(int(c * 255) for c in bg))
        self.d = ImageDraw.Draw(self.img)

    def rect(self, x0, y0, x1, y1, col, outline=None, width=0):
        self.d.rectangle([x0, y0, x1, y1], fill=self.c(col), outline=self.c(outline) if outline else None, width=int(width))

    def ellipse(self, cx, cy, rx, ry, col, outline=None, width=0):
        self.d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=self.c(col), outline=self.c(outline) if outline else None, width=int(width))

    def poly(self, pts, col, outline=None, width=0):
        self.d.polygon([(float(x), float(y)) for x, y in pts], fill=self.c(col), outline=self.c(outline) if outline else None, width=int(width))

    def line(self, pts, col, width=4, joint='curve'):
        self.d.line([(float(x), float(y)) for x, y in pts], fill=self.c(col), width=int(round(width)), joint=joint)
        r = width / 2
        for (x, y) in (pts[0], pts[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=self.c(col))

    def arc(self, cx, cy, rx, ry, a0, a1, col, width=4):
        self.d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=a0, end=a1, fill=self.c(col), width=int(round(width)))

    def c(self, col):
        return tuple(int(max(0, min(1, c)) * 255) for c in col)

    def blend_rect(self, x0, y0, x1, y1, col, alpha):
        """Semi-transparent flat band (for light shafts, fog). Clipped to the canvas; no-op if empty."""
        if alpha <= 0.004: return
        X0 = max(0, int(round(x0))); Y0 = max(0, int(round(y0)))
        X1 = min(W, int(round(x1))); Y1 = min(H, int(round(y1)))
        if X1 <= X0 or Y1 <= Y0: return
        alpha = min(1.0, max(0.0, alpha))
        ov = Image.new('RGB', (X1 - X0, Y1 - Y0), self.c(col))
        base = self.img.crop((X0, Y0, X1, Y1))
        self.img.paste(Image.blend(base, ov, alpha), (X0, Y0))

    def paste(self, arr_rgb, x, y, alpha=1.0):
        """Paste a float32 numpy image (H,W,3) over the canvas at (x,y)."""
        h, w = arr_rgb.shape[:2]
        im = Image.fromarray((np.clip(arr_rgb, 0, 1) * 255).astype(np.uint8))
        if alpha >= 0.999:
            self.img.paste(im, (int(x), int(y)))
        else:
            base = self.img.crop((int(x), int(y), int(x) + w, int(y) + h))
            self.img.paste(Image.blend(base, im, alpha), (int(x), int(y)))


# ------------------------------------------------------------------ text
def text_sprite(text, family='cairo', weight=800, size=64, color='#ffffff', outline='#20140c', outline_px=5.0, rtl=True, max_w=None):
    """Return (float32 RGBA premultiplied sprite, meta)."""
    sp, meta = TX.text_block(text, family, weight, float(size), max_width=max_w, line_height=1.3, align='center',
                             fill=color, outline=(outline if outline_px and outline_px > 0.01 else None),
                             outline_px=float(outline_px), rtl=rtl)
    return sp, meta


def paste_sprite(canvas, sp, cx, cy, alpha=1.0):
    """Composite an RGBA premultiplied sprite centred at (cx, cy) onto the PIL canvas (via numpy)."""
    h, w = sp.shape[:2]
    x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    x1 = x0 + w; y1 = y0 + h
    X0 = max(0, x0); Y0 = max(0, y0); X1 = min(W, x1); Y1 = min(H, y1)
    if X1 <= X0 or Y1 <= Y0: return
    sx0 = X0 - x0; sy0 = Y0 - y0
    sub = sp[sy0:sy0 + (Y1 - Y0), sx0:sx0 + (X1 - X0)]
    base = np.asarray(canvas.img.crop((X0, Y0, X1, Y1)), np.float32) / 255.0
    a = sub[..., 3:4] * alpha
    rgb = sub[..., :3]
    # sprite is premultiplied
    out = rgb * alpha + base * (1.0 - a)
    canvas.img.paste(Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)), (X0, Y0))


# ------------------------------------------------------------------ mini characters
# each draws into Canvas at (x, y) = feet centre, height h
INK = hexrgb('#241a14')

def char_salem(cv, x, y, h=260, pose='stand', face=0, arm=0.0, cone='#cfc6b8', patch_cols=('#b5563f', '#4f7fa8', '#d7a13c'), flap=0.0, t=0.0):
    """Old keeper: stooped, flat cap, grey patched sweater, long coat."""
    u = h / 100.0
    ink = INK
    sway = math.sin(t * 1.1) * 1.5
    x += sway
    # legs
    for sx in (-9, 9):
        cv.rect(x + (sx - 5) * u, y - 32 * u, x + (sx + 5) * u, y, hexrgb('#3a3226'), outline=ink, width=max(2, 2.2 * u))
        cv.ellipse(x + (sx + 2) * u, y - 1.5 * u, 8 * u, 3.4 * u, hexrgb('#20180f'), outline=ink, width=max(2, 2 * u))
    # coat body (stooped trapezoid)
    body_top = y - 74 * u
    pts = [(x - 22 * u, y - 30 * u), (x - 20 * u + face * 2 * u, body_top + 6 * u), (x - 12 * u + face * 4 * u, body_top - 8 * u),
           (x + 14 * u + face * 4 * u, body_top - 8 * u), (x + 21 * u + face * 2 * u, body_top + 8 * u), (x + 24 * u, y - 30 * u)]
    cv.poly(pts, hexrgb('#6e6252'), outline=ink, width=max(2, 2.6 * u))
    # sweater front band (grey) + patches
    cv.poly([(x - 13 * u + face * 3 * u, body_top - 6 * u), (x + 15 * u + face * 3 * u, body_top - 6 * u), (x + 17 * u, y - 34 * u), (x - 15 * u, y - 34 * u)], hexrgb(cone), outline=ink, width=max(2, 2 * u))
    for i, pc in enumerate(patch_cols):
        px = x + (-8 + i * 9 + face * 2) * u; py = body_top + (14 + (i % 2) * 17) * u
        cv.rect(px - 3 * u, py - 3 * u, px + 4 * u, py + 3.5 * u, hexrgb(pc), outline=ink, width=max(1, 1.3 * u))
    # arms: one holding a stick/hat; arm param raises the right arm
    sh_y = body_top + 6 * u
    cv.line([(x - 19 * u, sh_y), (x - 26 * u, sh_y + 22 * u), (x - 24 * u, sh_y + 38 * u)], hexrgb('#6e6252'), width=7 * u)
    cv.line([(x + 20 * u, sh_y), (x + 27 * u, sh_y + 20 * u), (x + (24 + arm * 14) * u, sh_y + (36 - arm * 18) * u)], hexrgb('#6e6252'), width=7 * u)
    cv.ellipse(x - 24 * u, sh_y + 40 * u, 4.4 * u, 4.4 * u, hexrgb('#d9b28c'), outline=ink, width=max(1, 1.4 * u))
    cv.ellipse(x + (24 + arm * 14) * u, sh_y + (38 - arm * 18) * u, 4.4 * u, 4.4 * u, hexrgb('#d9b28c'), outline=ink, width=max(1, 1.4 * u))
    # head
    hx = x + face * 5 * u; hy = body_top - 16 * u
    cv.ellipse(hx, hy, 11.5 * u, 12.5 * u, hexrgb('#e6c29a'), outline=ink, width=max(2, 2.4 * u))
    # white moustache
    cv.ellipse(hx - 4 * u + face * 2 * u, hy + 5 * u, 4.5 * u, 2.2 * u, hexrgb('#f2ede4'), outline=ink, width=max(1, 1.2 * u))
    cv.ellipse(hx + 4 * u + face * 2 * u, hy + 5 * u, 4.5 * u, 2.2 * u, hexrgb('#f2ede4'), outline=ink, width=max(1, 1.2 * u))
    # eyes: blind — soft closed lines
    cv.arc(hx - 4.5 * u + face * 2 * u, hy - 1 * u, 2.6 * u, 1.8 * u, 200, 340, ink, width=max(1.5, 1.6 * u))
    cv.arc(hx + 4.5 * u + face * 2 * u, hy - 1 * u, 2.6 * u, 1.8 * u, 200, 340, ink, width=max(1.5, 1.6 * u))
    # flat cap
    cv.poly([(hx - 14 * u, hy - 8 * u), (hx - 8 * u, hy - 17 * u), (hx + 9 * u, hy - 17 * u), (hx + 15 * u, hy - 8 * u)], hexrgb('#4b4438'), outline=ink, width=max(2, 2.2 * u))
    cv.poly([(hx - 2 * u + face * 6 * u, hy - 9 * u), (hx + 15 * u + face * 6 * u, hy - 7 * u), (hx + 14 * u + face * 6 * u, hy - 4 * u), (hx - 2 * u + face * 6 * u, hy - 5 * u)], hexrgb('#3a3429'), outline=ink, width=max(1, 1.4 * u))
    cv.line([(hx - 9 * u, hy - 17 * u), (hx + 9 * u, hy - 17 * u)], hexrgb('#2f2a21'), width=max(1.5, 1.6 * u))


def char_rushdi(cv, x, y, h=268, pose='stand', face=0, arm=0.0, briefcase=True, glasses_glint=0.0, t=0.0, lean=0.0):
    """Young inspector: thin, heavy dark suit, shiny shoes, glasses, leather case."""
    u = h / 100.0
    ink = INK
    wob = math.sin(t * 7.0) * 0.8 + math.sin(t * 1.3) * 1.0
    x += wob + lean * 6 * u
    # legs: thin
    for sx in (-7, 7):
        cv.rect(x + (sx - 3.4) * u, y - 36 * u, x + (sx + 3.4) * u, y - 3 * u, hexrgb('#23262e'), outline=ink, width=max(2, 2 * u))
        cv.ellipse(x + sx * u + 1.5 * u, y - 2.2 * u, 6.4 * u, 2.8 * u, hexrgb('#14161c'), outline=ink, width=max(1.5, 1.8 * u))
        cv.ellipse(x + sx * u - 1 * u, y - 3.6 * u, 2.2 * u, 0.9 * u, hexrgb('#c9d4e6'))  # shoe shine
    # suit body: narrow rectangle-ish with shoulders
    top = y - 78 * u
    cv.poly([(x - 15 * u, y - 30 * u), (x - 16 * u, top + 8 * u), (x - 10 * u, top), (x + 10 * u, top), (x + 16 * u, top + 8 * u), (x + 15 * u, y - 30 * u)], hexrgb('#2c3140'), outline=ink, width=max(2, 2.6 * u))
    # white shirt collar + tie
    cv.poly([(x - 5 * u, top), (x + 5 * u, top), (x, top + 13 * u)], hexrgb('#e9e4d8'), outline=ink, width=max(1, 1.4 * u))
    cv.poly([(x - 1.6 * u, top + 6 * u), (x + 1.6 * u, top + 6 * u), (x + 2.2 * u, top + 26 * u), (x, top + 30 * u), (x - 2.2 * u, top + 26 * u)], hexrgb('#7c2530'), outline=ink, width=max(1, 1.2 * u))
    # buttons
    for k in range(3):
        cv.ellipse(x, top + (36 + k * 11) * u, 1.1 * u, 1.1 * u, hexrgb('#aeb6c8'))
    # arms: left hand holds the case strap; right arm may point
    sh = top + 8 * u
    cv.line([(x - 15 * u, sh), (x - 21 * u, sh + 22 * u), (x - 15 * u, sh + 36 * u)], hexrgb('#2c3140'), width=6.4 * u)
    cv.line([(x + 15 * u, sh), (x + 22 * u, sh + 20 * u), (x + (20 + arm * 16) * u, sh + (34 - arm * 24) * u)], hexrgb('#2c3140'), width=6.4 * u)
    cv.ellipse(x - 15 * u, sh + 37 * u, 3.8 * u, 3.8 * u, hexrgb('#e0b98f'), outline=ink, width=max(1, 1.2 * u))
    cv.ellipse(x + (20 + arm * 16) * u, sh + (35 - arm * 24) * u, 3.8 * u, 3.8 * u, hexrgb('#e0b98f'), outline=ink, width=max(1, 1.2 * u))
    if briefcase:
        bx = x - 25 * u; by = sh + 46 * u
        cv.rect(bx - 12 * u, by, bx + 12 * u, by + 16 * u, hexrgb('#5a3420'), outline=ink, width=max(2, 2 * u))
        cv.line([(bx - 5 * u, by), (bx - 5 * u, by - 5 * u), (bx + 5 * u, by - 5 * u), (bx + 5 * u, by)], ink, width=max(1.5, 1.8 * u))
        cv.rect(bx - 2 * u, by + 6 * u, bx + 2 * u, by + 9 * u, hexrgb('#c9a24a'))
    # head: thin, pale, big glasses
    hx = x + face * 4 * u; hy = top - 16 * u
    cv.ellipse(hx, hy, 10 * u, 11.5 * u, hexrgb('#eac7a2'), outline=ink, width=max(2, 2.4 * u))
    # hair (combed, dark)
    cv.poly([(hx - 10 * u, hy - 4 * u), (hx - 8 * u, hy - 13 * u), (hx + 8 * u, hy - 13 * u), (hx + 10 * u, hy - 4 * u), (hx + 6 * u, hy - 7 * u), (hx - 6 * u, hy - 7 * u)], hexrgb('#1d1a1c'), outline=ink, width=max(1.5, 1.8 * u))
    # glasses (two rings + bridge)
    gx = 4.2 * u; gy = hy + 1.2 * u
    cv.ellipse(hx - gx + face * 1.6 * u, gy, 3.8 * u, 3.6 * u, hexrgb('#cfe3ee'), outline=ink, width=max(1.5, 1.7 * u))
    cv.ellipse(hx + gx + face * 1.6 * u, gy, 3.8 * u, 3.6 * u, hexrgb('#cfe3ee'), outline=ink, width=max(1.5, 1.7 * u))
    cv.line([(hx - gx + 3.6 * u, gy), (hx + gx - 3.6 * u, gy)], ink, width=max(1.2, 1.3 * u))
    cv.ellipse(hx + face * 1.6 * u, gy + 0.4 * u, 1.0 * u, 1.0 * u, ink)
    if glasses_glint > 0.01:
        cv.line([(hx - gx + 1.5 * u, gy - 2.5 * u), (hx - gx - 1 * u, gy + 2.5 * u)], hexrgb('#ffffff'), width=max(1, 1.2 * u))
    # small worried mouth
    cv.line([(hx - 2.6 * u, hy + 6.4 * u), (hx + 2.6 * u, hy + 6.4 * u)], ink, width=max(1.3, 1.4 * u))


def char_fathy(cv, x, y, h=300, face=0, arm=0.0, t=0.0, cap=True, wet=0.0):
    """Huge fisherman-captain: wide shoulders, dark blue coat, cap, low steady stance."""
    u = h / 100.0
    ink = INK
    bob = math.sin(t * 0.9) * 1.4
    x += bob * 0.4
    # legs thick
    for sx in (-13, 13):
        cv.rect(x + (sx - 7.5) * u, y - 30 * u, x + (sx + 7.5) * u, y - 3 * u, hexrgb('#1f2a33'), outline=ink, width=max(2, 2.4 * u))
        cv.ellipse(x + sx * u + 2 * u, y - 2 * u, 11 * u, 4.2 * u, hexrgb('#12171c'), outline=ink, width=max(2, 2 * u))
    # coat: broad barrel
    top = y - 76 * u
    cv.poly([(x - 34 * u, y - 26 * u), (x - 36 * u, top + 14 * u), (x - 22 * u, top - 2 * u), (x + 22 * u, top - 2 * u), (x + 36 * u, top + 14 * u), (x + 34 * u, y - 26 * u)], hexrgb('#253746'), outline=ink, width=max(2, 3 * u))
    # coat lapels (yellow oilskin)
    cv.poly([(x - 12 * u, top - 2 * u), (x + 12 * u, top - 2 * u), (x + 9 * u, top + 26 * u), (x, top + 34 * u), (x - 9 * u, top + 26 * u)], hexrgb('#c99a2e'), outline=ink, width=max(2, 2 * u))
    for k in range(3):
        cv.ellipse(x, top + (14 + k * 11) * u, 1.6 * u, 1.6 * u, hexrgb('#3f2c14'))
    # arms thick
    sh = top + 10 * u
    cv.line([(x - 34 * u, sh), (x - 44 * u, sh + 26 * u), (x - 36 * u, sh + 44 * u)], hexrgb('#253746'), width=12 * u)
    cv.line([(x + 34 * u, sh), (x + 44 * u, sh + 24 * u), (x + (40 + arm * 12) * u, sh + (42 - arm * 22) * u)], hexrgb('#253746'), width=12 * u)
    cv.ellipse(x - 36 * u, sh + 46 * u, 6.4 * u, 6.4 * u, hexrgb('#cf9f77'), outline=ink, width=max(1, 1.6 * u))
    cv.ellipse(x + (40 + arm * 12) * u, sh + (44 - arm * 22) * u, 6.4 * u, 6.4 * u, hexrgb('#cf9f77'), outline=ink, width=max(1, 1.6 * u))
    # head: broad, square jaw
    hx = x + face * 5 * u; hy = top - 18 * u
    cv.ellipse(hx, hy, 13.5 * u, 13.5 * u, hexrgb('#c58f66'), outline=ink, width=max(2, 2.8 * u))
    # beard stubble + thick brows + eyes
    cv.ellipse(hx, hy + 6.5 * u, 9.5 * u, 5.2 * u, hexrgb('#5c4130'), outline=None)
    cv.line([(hx - 8.5 * u, hy - 3.4 * u), (hx - 2.2 * u, hy - 4.6 * u)], ink, width=max(2, 2.4 * u))
    cv.line([(hx + 2.2 * u, hy - 4.6 * u), (hx + 8.5 * u, hy - 3.4 * u)], ink, width=max(2, 2.4 * u))
    cv.ellipse(hx - 5 * u + face * 1.6 * u, hy + 0.4 * u, 1.4 * u, 1.6 * u, ink)
    cv.ellipse(hx + 5 * u + face * 1.6 * u, hy + 0.4 * u, 1.4 * u, 1.6 * u, ink)
    cv.line([(hx - 4 * u, hy + 7.2 * u), (hx + 4 * u, hy + 7.2 * u)], ink, width=max(1.6, 1.8 * u))
    if cap:
        cv.poly([(hx - 15 * u, hy - 9 * u), (hx - 10 * u, hy - 19 * u), (hx + 10 * u, hy - 19 * u), (hx + 15 * u, hy - 9 * u)], hexrgb('#1c2d3b'), outline=ink, width=max(2, 2.4 * u))
        cv.poly([(hx - 2 * u + face * 7 * u, hy - 10 * u), (hx + 17 * u + face * 7 * u, hy - 8 * u), (hx + 16 * u + face * 7 * u, hy - 4.4 * u), (hx - 2 * u + face * 7 * u, hy - 6 * u)], hexrgb('#16242f'), outline=ink, width=max(1, 1.6 * u))
        cv.ellipse(hx, hy - 11.2 * u, 1.6 * u, 1.6 * u, hexrgb('#d8b04a'))
    if wet > 0.01:
        for k in range(5):
            cv.line([(hx - 10 * u + k * 5 * u, hy + 10.6 * u), (hx - 10 * u + k * 5 * u, hy + (14 + wet * 4) * u)], hexrgb('#9fc3d6'), width=max(1, 1.2 * u))


def char_fisher(cv, x, y, h=250, face=0, variant=0, t=0.0, crate=False):
    """Fisherman silhouette: rough coat, knit cap; variant picks a palette."""
    pal_cols = [('#4b5a3a', '#2e3a25'), ('#6a4a3a', '#463024'), ('#3f4a5e', '#2a3242'), ('#6b5a2a', '#463a1c'), ('#5a3f4e', '#3a2833'), ('#3e5b55', '#2a3d39')]
    coat, dark = pal_cols[variant % len(pal_cols)]
    u = h / 100.0
    ink = INK
    x += math.sin(t * 0.8 + variant) * 1.2
    for sx in (-9, 9):
        cv.rect(x + (sx - 5) * u, y - 30 * u, x + (sx + 5) * u, y - 2 * u, hexrgb(dark), outline=ink, width=max(2, 2 * u))
        cv.ellipse(x + sx * u + 1.5 * u, y - 1.6 * u, 7 * u, 3 * u, hexrgb('#17130f'), outline=ink, width=max(1.5, 1.8 * u))
    top = y - 74 * u
    cv.poly([(x - 24 * u, y - 26 * u), (x - 24 * u, top + 8 * u), (x - 14 * u, top), (x + 14 * u, top), (x + 24 * u, top + 8 * u), (x + 24 * u, y - 26 * u)], hexrgb(coat), outline=ink, width=max(2, 2.4 * u))
    cv.line([(x - 16 * u, top + 8 * u), (x - 20 * u, top + 36 * u)], hexrgb(dark), width=7 * u)
    cv.line([(x + 16 * u, top + 8 * u), (x + 21 * u, top + 34 * u)], hexrgb(dark), width=7 * u)
    hx = x + face * 4 * u; hy = top - 15 * u
    cv.ellipse(hx, hy, 11.5 * u, 12.5 * u, hexrgb('#c99067'), outline=ink, width=max(2, 2.4 * u))
    cv.ellipse(hx, hy + 5.5 * u, 8 * u, 4.5 * u, hexrgb('#5a4132'))
    cv.ellipse(hx - 4 * u, hy + 0.2 * u, 1.3 * u, 1.4 * u, ink); cv.ellipse(hx + 4 * u, hy + 0.2 * u, 1.3 * u, 1.4 * u, ink)
    cv.arc(hx - 5 * u, hy - 3 * u, 2.4 * u, 1.2 * u, 200, 340, ink, width=max(1.5, 1.6 * u))
    cv.arc(hx + 5 * u, hy - 3 * u, 2.4 * u, 1.2 * u, 200, 340, ink, width=max(1.5, 1.6 * u))
    cv.ellipse(hx, hy - 11 * u, 11.5 * u, 6.4 * u, hexrgb('#8f3d2e' if variant % 2 else '#2f4f6a'), outline=ink, width=max(2, 2 * u))
    cv.rect(hx - 10.5 * u, hy - 8.6 * u, hx + 10.5 * u, hy - 5.8 * u, hexrgb('#c9c2b2'), outline=ink, width=max(1, 1.2 * u))
    if crate:
        cv.rect(x + 20 * u, y - 40 * u, x + 44 * u, y - 22 * u, hexrgb('#8a6a44'), outline=ink, width=max(2, 2 * u))
        cv.line([(x + 23 * u, y - 31 * u), (x + 41 * u, y - 31 * u)], ink, width=max(1, 1.2 * u))


CHARS = {'salem': char_salem, 'rushdi': char_rushdi, 'fathy': char_fathy}


def draw_char(cv, key, x, y, h, **kw):
    CHARS[key](cv, x, y, h, **kw)


# ------------------------------------------------------------------ decorative
def palm_grass(cv, x, y, s=1.0, col='#31432e'):
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.22
        cv.line([(x, y), (x + math.cos(a) * 26 * s, y + math.sin(a) * 30 * s)], hexrgb(col), width=3.2 * s)


def gulls(cv, pts, col='#2c2a28', s=1.0):
    for (x, y) in pts:
        cv.arc(x - 9 * s, y, 9 * s, 6 * s, 200, 340, hexrgb(col), width=2.6 * s)
        cv.arc(x + 9 * s, y, 9 * s, 6 * s, 200, 340, hexrgb(col), width=2.6 * s)


def lamp_glow(cv, cx, cy, r, col, alpha=0.22):
    # radial-ish glow using nested translucent circles (cheap, no blur)
    for k in range(7):
        rr = r * (1.0 - k / 8.0)
        cv.blend_rect(int(cx - rr), int(cy - rr), int(min(W, cx + rr)), int(min(H, cy + rr)), col, alpha * 0.16)


def chapter_card(cv, scene, t_local, dur=4.0):
    """Wes-Anderson chapter title: centred, small caps-ish, thin rule + roman numeral."""
    if t_local > dur + 0.5: return
    a = min(1.0, max(0.0, t_local / 0.5)) * min(1.0, max(0.0, (dur + 0.4 - t_local) / 0.5))
    if a <= 0.01: return
    p = pal(scene)
    ink = p['ink']
    sp, meta = text_sprite(f"المشهد {['الأول','الثاني','الثالث','الرابع','الخامس','السادس','السابع'][scene['id']-1]}", 'cairo', 800, 30, '#f6ecd8', '#120c08', 3.6, True)
    dark = hexrgb('#1a120c')
    band_h = 150
    cv.blend_rect(0, H // 2 - band_h // 2, W, H // 2 + band_h // 2, dark, 0.0)  # placeholder (no band)
    # thin rules
    y0 = H // 2 - 46; y1 = H // 2 + 52
    cv.blend_rect(W // 2 - 300, y0 - 1, W // 2 + 300, y0 + 1, hexrgb('#f6ecd8'), a * 0.8)
    cv.blend_rect(W // 2 - 300, y1 - 1, W // 2 + 300, y1 + 1, hexrgb('#f6ecd8'), a * 0.8)
    paste_sprite(cv, sp, W // 2, H // 2 + 10, a)
    sp2, _ = text_sprite(scene['en'].upper(), 'montserrat', 700, 19, '#f6ecd8', '#120c08', 2.6, False)
    paste_sprite(cv, sp2, W // 2, y1 + 28, a * 0.9)
