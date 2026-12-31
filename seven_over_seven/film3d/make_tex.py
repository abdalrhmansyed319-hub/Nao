# -*- coding: utf-8 -*-
"""make_tex.py — regenerate text-bearing textures for the 3D cut (board, form77) + night window."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / 'sample' / 'render'))
sys.path.insert(0, str(HERE.parent / 'film'))
from khayal import text as TX  # noqa

TEX = HERE / 'textures'


def _to_rgb_with_bg(sp, bg):
    h, w = sp.shape[:2]
    out = np.ones((h, w, 3), np.float32) * np.array(bg, np.float32)
    a = sp[..., 3:4]
    out = sp[..., :3] + out * (1 - a)
    return out


def board():
    Wp, Hp = 1024, 256
    base = np.ones((Hp, Wp, 3), np.float32) * np.array([0.86, 0.64, 0.36], np.float32)
    # wood grain streaks
    r = np.random.default_rng(5)
    g = r.standard_normal((Hp // 8, Wp // 32)).astype(np.float32)
    g = np.array(Image.fromarray(((g - g.min()) / (g.max() - g.min()) * 255).astype(np.uint8)).resize((Wp, Hp), Image.BICUBIC), np.float32) / 255 - 0.5
    base *= (1.0 + 0.10 * g[..., None])
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, Wp - 1, Hp - 1], outline=(74, 46, 22), width=14)
    d.rectangle([20, 20, Wp - 21, Hp - 21], outline=(120, 80, 42), width=4)
    arr = np.asarray(img, np.float32) / 255.0
    # auto-fit the text size so it stays on one line inside the board
    for sz in (96, 88, 80, 72, 64):
        sp, meta = TX.text_block('خرج سبعة — عاد سبعة', 'cairo', 900, sz, max_width=Wp - 90, fill='#3a2414', rtl=True)
        if meta.get('lines', 1) == 1 and sp.shape[1] <= Wp - 60:
            break
    h, w = sp.shape[:2]
    x0 = (Wp - w) // 2; y0 = (Hp - h) // 2 + 4
    a = sp[..., 3:4]
    arr[y0:y0 + h, x0:x0 + w] = sp[..., :3] + arr[y0:y0 + h, x0:x0 + w] * (1 - a)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(TEX / 'board.png')
    print('board ok')


def form77():
    Wp, Hp = 512, 384
    base = np.ones((Hp, Wp, 3), np.float32) * np.array([0.955, 0.925, 0.85], np.float32)
    img = Image.fromarray((base * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, Wp - 1, Hp - 1], outline=(14, 40, 56), width=10)
    d.rectangle([18, 18, Wp - 19, 74], fill=(206, 226, 238), outline=(14, 40, 56), width=4)
    sp, meta = TX.text_block('حدّة بصر الحارس', 'cairo', 800, 34, max_width=Wp - 80, fill='#0a2434', rtl=True)
    arr = np.asarray(img, np.float32) / 255.0
    h, w = sp.shape[:2]
    x0 = (Wp - w) // 2; y0 = 22
    a = sp[..., 3:4]
    arr[y0:y0 + h, x0:x0 + w] = sp[..., :3] + arr[y0:y0 + h, x0:x0 + w] * (1 - a)
    # digits: draw '٧' twice via Cairo + a hand-drawn slash (bidi-safe)
    sp7, _ = TX.text_block('٧', 'cairo', 900, 170, fill='#0a2434', rtl=True)
    h7, w7 = sp7.shape[:2]
    cyf = 222
    for cx7 in (Wp // 2 - 96, Wp // 2 + 96):
        x0 = cx7 - w7 // 2; y0 = cyf - h7 // 2
        a = sp7[..., 3:4]
        arr[y0:y0 + h7, x0:x0 + w7] = sp7[..., :3] + arr[y0:y0 + h7, x0:x0 + w7] * (1 - a)
    im2 = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    d2 = ImageDraw.Draw(im2)
    d2.line([(Wp // 2 + 28, 84 + 40), (Wp // 2 - 28, 384 - 60)], fill=(14, 40, 56), width=18)
    im2.save(TEX / 'form77.png')
    print('form77 ok')


def night(w=512, h=384):
    """Round window night: deep blue sky, stars, horizon + sea glint."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = yy / h
    sky = np.stack([0.020 + 0.02 * v, 0.045 + 0.05 * v, 0.10 + 0.10 * v], -1)
    sea = np.stack([0.02 + 0.0 * v, 0.07 + 0.05 * v, 0.13 + 0.08 * v], -1)
    m = (v > 0.62)[..., None]
    arr = np.where(m, sea, sky)
    r = np.random.default_rng(9)
    for _ in range(70):
        sx, sy = r.integers(4, w - 4), r.integers(4, int(h * 0.58))
        b = r.uniform(0.5, 1.0)
        arr[sy:sy + 2, sx:sx + 2] = np.clip(arr[sy:sy + 2, sx:sx + 2] + b, 0, 1)
    # moon glow spot
    mx, my = int(w * 0.68), int(h * 0.22)
    for rad, a in ((46, 0.06), (30, 0.10), (14, 0.35)):
        d = ((xx - mx) ** 2 + (yy - my) ** 2) < rad * rad
        arr[d] = arr[d] * (1 - a) + np.array([0.95, 0.95, 0.85], np.float32) * a
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(TEX / 'night.png')
    print('night ok')


if __name__ == '__main__':
    board(); form77(); night()
