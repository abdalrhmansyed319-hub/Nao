"""pixkit — tiny deterministic pixel-art toolkit used by the asset generators."""
from __future__ import annotations

import math
import os
import random

from PIL import Image, ImageDraw


def hexc(s: str) -> tuple:
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def mix(a, b, t: float):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def shade(c, amt: float):
    """amt>0 lighten toward white, amt<0 darken toward black."""
    if amt >= 0:
        return mix(c, (255, 255, 255), amt)
    return mix(c, (0, 0, 0), -amt)


class Canvas:
    def __init__(self, w: int, h: int, bg=None):
        self.w, self.h = w, h
        if bg is None:
            self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        elif isinstance(bg, str):
            self.img = Image.new("RGBA", (w, h), hexc(bg) + (255,))
        else:
            bg = tuple(bg)
            if len(bg) == 3:
                bg = bg + (255,)
            self.img = Image.new("RGBA", (w, h), bg)
        self.d = ImageDraw.Draw(self.img)

    # ---------- primitives ----------
    @staticmethod
    def _a(c):
        c = tuple(c)
        return c if len(c) == 4 else c + (255,)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.d.point((int(x), int(y)), fill=self._a(c))

    def rect(self, x, y, w, h, c):
        self.d.rectangle([int(x), int(y), int(x + w - 1), int(y + h - 1)], fill=self._a(c))

    def rrect(self, x, y, w, h, r, c):
        self.d.rounded_rectangle([int(x), int(y), int(x + w - 1), int(y + h - 1)], radius=int(r),
                                 fill=self._a(c))

    def ellipse(self, x, y, w, h, c):
        self.d.ellipse([int(x), int(y), int(x + w - 1), int(y + h - 1)], fill=self._a(c))

    def line(self, x0, y0, x1, y1, c, width=1):
        self.d.line([int(x0), int(y0), int(x1), int(y1)], fill=self._a(c), width=int(width))

    def poly(self, pts, c):
        self.d.polygon([(int(x), int(y)) for x, y in pts], fill=self._a(c))

    def blit(self, other: "Canvas", x: int, y: int):
        self.img.alpha_composite(other.img, (int(x), int(y)))

    # ---------- style passes ----------
    def outline(self, color=(24, 20, 28), alpha: int = 255, keep: int = 0):
        """Add a 1px outline around non-transparent pixels (4-neighbour)."""
        src = self.img.load()
        out = Image.new("RGBA", self.size(), (0, 0, 0, 0))
        dst = out.load()
        col = tuple(color[:3]) + (alpha,)
        for y in range(self.h):
            for x in range(self.w):
                p = src[x, y]
                if p[3] == 0:
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if 0 <= nx < self.w and 0 <= ny < self.h and src[nx, ny][3] > keep:
                            dst[x, y] = col
                            break
        # paste outline UNDER the sprite
        base = self.img.copy()
        out.alpha_composite(base)
        self.img = out
        self.d = ImageDraw.Draw(self.img)

    def size(self):
        return (self.w, self.h)

    def save(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.img.save(path)


def grid_noise(c: Canvas, rect, colors, density=0.5, seed=0):
    x0, y0, w, h = rect
    rng = random.Random(seed)
    for y in range(int(y0), int(y0 + h)):
        for x in range(int(x0), int(x0 + w)):
            if rng.random() < density:
                c.px(x, y, rng.choice(colors))


def dither_v(c: Canvas, x, y, w, h, c1, c2, steps=4):
    """Vertical dithered gradient between two colors."""
    for i in range(int(h)):
        t = i / max(1, h - 1)
        col = mix(c1, c2, t)
        if i % 2 == 0 or t > 0.7:
            c.rect(x, y + i, w, 1, col)


def vgrad(c: Canvas, x, y, w, h, c1, c2):
    for i in range(int(h)):
        t = i / max(1, h - 1)
        c.rect(x, y + i, w, 1, mix(c1, c2, t))


def sprite_sheet(frames, path, cols=None):
    """frames: list of Canvas with equal size -> horizontal sheet."""
    if not frames:
        return
    fw, fh = frames[0].size()
    cols = cols or len(frames)
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGBA", (fw * cols, fh * rows), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f.img, ((i % cols) * fw, (i // cols) * fh))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)


def palettize(img: Image.Image, palette_hex) -> Image.Image:
    """Force image onto a fixed palette (nearest), keeping alpha."""
    pal = [hexc(h) for h in palette_hex]
    img = img.convert("RGBA")
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            best = min(pal, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2)
            px[x, y] = best + (a,)
    return img
