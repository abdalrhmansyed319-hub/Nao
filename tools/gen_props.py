"""Generate nature props, buildings, docks and port clutter."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc, mix, shade, grid_noise  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")

# ---------------------------------------------------------------- nature

def palm(h=44, tone=0, nuts=False):
    import math
    c = Canvas(44, h + 14)
    cx = 22
    # trunk: gentle S curve, tapered
    for i in range(h):
        t = i / h
        x = cx + int(5 * (t - 0.45) ** 2 * 4) - 3
        y = h + 6 - i
        wdt = 4 if t > 0.2 else 3
        col = mix(hexc("#6b4a2c"), hexc("#8f6a3e"), (i % 4) / 4)
        c.rect(x, y, wdt, 1, col)
        c.px(x, y, shade(col, -0.35))
        if i % 5 == 0:
            c.line(x, y, x + wdt - 1, y, shade(col, -0.3))
    top = (cx + int(5 * (0.55) ** 2 * 4) - 3, 8)
    greens = [hexc("#2e7d3a"), hexc("#3d9448"), hexc("#54b25e")]
    g = greens[tone % 3]
    g_d = shade(g, -0.3)
    # fronds as tapered leaf polygons
    for k in range(9):
        ang = -math.pi * 1.05 + k * (math.pi * 1.25 / 8)
        L = 15 + (k % 3) * 4
        # leaf spine points
        pts_a, pts_b = [], []
        n = 7
        for s2 in range(n + 1):
            f = s2 / n
            # curved droop
            r = L * f
            px = top[0] + math.cos(ang) * r
            py = top[1] + math.sin(ang) * r * 0.8 + (f * f) * 5
            wid = 3.2 * (1 - f) + 0.4
            # perpendicular
            nx, ny = -math.sin(ang), math.cos(ang) * 0.8
            pts_a.append((px + nx * wid, py + ny * wid))
            pts_b.append((px - nx * wid, py - ny * wid))
        leaf = pts_a + pts_b[::-1]
        c.poly(leaf, g)
        # spine highlight
        for s2 in range(n):
            f = s2 / n
            r = L * f
            px = top[0] + math.cos(ang) * r
            py = top[1] + math.sin(ang) * r * 0.8 + (f * f) * 5
            if s2 % 2 == 0:
                c.px(px, py, shade(g, 0.25))
        # underside shading on lower fronds
        if math.sin(ang) > 0.2:
            for s2 in (4, 5, 6):
                f = s2 / n
                r = L * f
                px = top[0] + math.cos(ang) * r
                py = top[1] + math.sin(ang) * r * 0.8 + (f * f) * 5
                c.px(px, py + 1, g_d)
    if nuts:
        for dx, dy in ((-4, 5), (0, 6), (4, 4)):
            c.ellipse(top[0] + dx - 2, top[1] + dy - 2, 5, 5, hexc("#7a5230"))
            c.px(top[0] + dx - 1, top[1] + dy - 2, hexc("#9a7a4e"))
    c.outline(hexc("#1e2a1c"))
    return c


def jungle_tree(size=64, tone=0):
    c = Canvas(size, size + 10)
    cx = size // 2
    base = size + 8
    # trunk
    c.rect(cx - 4, base - 26, 8, 26, hexc("#5a3f28"))
    c.rect(cx - 4, base - 26, 2, 26, hexc("#74522f"))
    # canopy: layered blobs
    greens = [hexc("#1f5c2c"), hexc("#2b7338"), (hexc("#37914a")), hexc("#47a85a")]
    g0 = greens[tone % 4]
    blobs = [(cx, 26, size * 0.46), (cx - size * 0.22, 32, size * 0.30),
             (cx + size * 0.22, 32, size * 0.30), (cx, 16, size * 0.30),
             (cx - size * 0.14, 20, size * 0.24), (cx + size * 0.16, 22, size * 0.24)]
    for bx, by, br in blobs:
        c.ellipse(bx - br, by - br, br * 2, br * 2, g0)
    # dithered light top-left
    for by in range(6, 44):
        for bx in range(4, size - 4):
            p = c.img.getpixel((bx, by))
            if p[3] > 0 and (bx + by) % 5 == 0 and bx < cx:
                c.px(bx, by, shade(g0, 0.22))
            if p[3] > 0 and (bx + by * 2) % 7 == 0 and by > 38:
                c.px(bx, by, shade(g0, -0.25))
    # hanging vines
    for vx in (cx - 14, cx + 12, cx + 2):
        c.line(vx, 44, vx + 1, 54, hexc("#2b7338"))
    c.outline(hexc("#13251a"))
    return c


def pine(h=46, snow=False):
    c = Canvas(28, h + 6)
    cx = 14
    c.rect(cx - 2, h - 6, 5, 8, hexc("#4a3320"))
    dark = hexc("#24513a") if not snow else hexc("#2c4a44")
    lite = hexc("#33704d") if not snow else hexc("#3d6055")
    tiers = 4
    for t in range(tiers):
        ty = 4 + t * (h - 10) // tiers
        tw = 6 + t * 5
        th = (h - 8) // tiers + 4
        c.poly([(cx, ty), (cx + tw, ty + th), (cx - tw, ty + th)], dark)
        c.poly([(cx, ty), (cx + tw * 0.5, ty + th), (cx - tw * 0.5, ty + th)], lite)
        if snow:
            c.poly([(cx, ty), (cx + tw * 0.6, ty + th * 0.4), (cx - tw * 0.6, ty + th * 0.4)], hexc("#e8eef2"))
    if snow:
        c.rect(cx - 9, h - 2, 19, 3, hexc("#dfe8ee"))
    c.outline(hexc("#15251d"))
    return c


def dead_tree(h=40, charred=False):
    c = Canvas(34, h + 4)
    cx = 17
    base = h
    col = hexc("#2a211f") if charred else hexc("#6b5a44")
    c.rect(cx - 2, base - 14, 5, 16, col)
    # branches
    import random
    rng = random.Random(7 if not charred else 13)
    def br(x, y, dx, dy, depth):
        if depth <= 0 or y < 2:
            return
        nx, ny = x + dx, y + dy
        c.line(x, y, nx, ny, col, max(1, depth - 1))
        br(nx, ny, dx - rng.randint(1, 3), dy - rng.randint(3, 6), depth - 1)
        if rng.random() < 0.8:
            br(nx, ny, dx + rng.randint(1, 3), dy - rng.randint(3, 6), depth - 1)
    br(cx, base - 14, -2, -8, 4)
    br(cx + 2, base - 14, 3, -8, 4)
    if charred:
        for _ in range(8):
            c.px(rng.randint(4, 30), rng.randint(4, base), hexc("#141014"))
    c.outline(hexc("#191418"))
    return c


def rock(w=26, h=16, tone=None):
    tone = tone or (hexc("#6f6a66"), hexc("#8b8682"), hexc("#57524f"))
    dark, lite, mid = tone
    c = Canvas(w, h + 3)
    pts = [(2, h), (1, h - h * 0.4), (w * 0.2, h * 0.15), (w * 0.5, 0),
           (w * 0.8, h * 0.2), (w - 1, h * 0.55), (w - 3, h)]
    c.poly(pts, mid)
    c.poly([(p[0] * 0.9 + 1, p[1] * 0.85) for p in pts[:4]], lite)
    for x in range(2, w - 2, 3):
        c.px(x, h - 2, dark)
    c.outline(hexc("#2b2726"))
    return c


def bush(tone=0, flowers=None):
    greens = [hexc("#2e6b35"), hexc("#3d8346"), hexc("#4f9a58")]
    g = greens[tone % 3]
    c = Canvas(24, 18)
    for bx, by, br in ((8, 11, 7), (15, 10, 6), (11, 7, 6), (18, 13, 5), (5, 14, 5)):
        c.ellipse(bx - br, by - br, br * 2, br * 2, g)
    for x, y in ((7, 6), (13, 5), (17, 9), (9, 12)):
        c.px(x, y, shade(g, 0.25))
    if flowers:
        for fx, fy in ((6, 9), (14, 8), (18, 13), (10, 14), (12, 11)):
            c.px(fx, fy, flowers)
            c.px(fx + 1, fy, shade(flowers, 0.2))
    c.outline(hexc("#17251a"))
    return c


def grass_tuft(tone=0):
    g = [hexc("#4f9a58"), hexc("#67a86b"), hexc("#7fb57f")][tone % 3]
    c = Canvas(16, 12)
    import random
    rng = random.Random(31 + tone)
    for i in range(7):
        x = 2 + i * 2
        h = rng.randint(5, 10)
        c.line(x, 11, x + rng.randint(-2, 2), 11 - h, g)
        c.line(x, 11, x, 11 - h + 2, shade(g, -0.2))
    c.outline(hexc("#1c2b1e"))
    return c


def flower(color):
    c = Canvas(12, 14)
    c.line(6, 13, 6, 6, hexc("#3d8346"))
    c.px(4, 9, hexc("#3d8346"))
    c.px(8, 8, hexc("#3d8346"))
    for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0)):
        c.ellipse(6 + dx - 1, 6 + dy - 1, 3, 3, color)
    c.px(6, 6, hexc("#f4e07a"))
    c.outline(hexc("#1e2a1e"))
    return c


def ice_chunk(w=30):
    c = Canvas(w, int(w * 0.6) + 4)
    h = int(w * 0.6)
    c.poly([(2, h), (0, h * 0.5), (w * 0.25, 1), (w * 0.6, 0), (w - 2, h * 0.4), (w - 4, h)], hexc("#bcd8e6"))
    c.poly([(w * 0.25, h * 0.5), (w * 0.35, 4), (w * 0.6, 3), (w * 0.7, h * 0.5)], hexc("#e4f2f8"))
    c.rect(3, h - 3, w - 8, 3, hexc("#8fb6cc"))
    c.outline(hexc("#4d7386"))
    return c


def coral(kind=0):
    cols = [hexc("#e06c7a"), hexc("#e89a4f"), hexc("#9a6cd8")]
    c = Canvas(28, 26)
    col = cols[kind % 3]
    if kind % 3 == 2:  # brain coral
        c.ellipse(2, 6, 24, 18, col)
        import math
        for i in range(20):
            x = 4 + (i * 5) % 20
            y = 8 + (i * 7) % 13
            c.px(x, y, shade(col, -0.3))
    else:
        # branching
        import random
        rng = random.Random(kind * 9 + 1)
        def branch(x, y, dx, depth):
            if depth == 0:
                return
            nx, ny = x + dx, y - rng.randint(4, 7)
            c.line(x, y, nx, ny, col, max(1, depth - 1))
            branch(nx, ny, dx - rng.randint(1, 3), depth - 1)
            branch(nx, ny, dx + rng.randint(1, 3), depth - 1)
        branch(14, 25, -1, 3)
        branch(9, 25, 1, 3)
    c.outline(hexc("#3a2330"))
    return c


def seaweed(h=34, tone=0):
    c = Canvas(18, h)
    g = [hexc("#2b7338"), hexc("#1f5c2c"), hexc("#3d8346")][tone % 3]
    import math
    for s in range(3):
        x0 = 4 + s * 5
        for i in range(h):
            x = x0 + int(math.sin(i * 0.35 + s) * 3)
            c.px(x, h - 1 - i, g)
            c.px(x + 1, h - 1 - i, shade(g, -0.2 if i % 2 else 0.15))
    c.outline(hexc("#12241a"))
    return c


def bamboo():
    c = Canvas(26, 44)
    for x in (4, 11, 18):
        h = 40 - (x % 5)
        for i in range(h):
            col = hexc("#7fae4e") if i % 6 < 5 else hexc("#5f8a38")
            c.rect(x, 43 - i, 3, 1, col)
        c.rect(x, 43 - h + 4, 3, 1, hexc("#4f7530"))
    c.outline(hexc("#1d2c17"))
    return c


def giant_mushroom():
    c = Canvas(30, 30)
    c.rrect(11, 14, 8, 14, 3, hexc("#d8cdb8"))
    c.ellipse(2, 4, 26, 16, hexc("#b3402a"))
    c.ellipse(4, 6, 22, 12, hexc("#c9573a"))
    for x, y in ((8, 9), (15, 7), (21, 11), (12, 14), (19, 15)):
        c.ellipse(x, y, 3, 3, hexc("#efe3d0"))
    c.outline(hexc("#2a1a1c"))
    return c


def bone_pile():
    c = Canvas(30, 18)
    c.ellipse(3, 8, 10, 8, hexc("#ddd6c2"))
    c.px(5, 10, hexc("#241a1a"))
    c.px(10, 10, hexc("#241a1a"))
    c.line(14, 14, 27, 8, hexc("#e8e2d0"), 2)
    c.line(15, 10, 26, 15, hexc("#cfc8b4"), 2)
    for x in range(16, 26, 3):
        c.px(x, 12, hexc("#b8b0a0"))
    c.outline(hexc("#26221f"))
    return c


def lava_rock():
    c = Canvas(28, 20)
    c.poly([(2, 18), (0, 9), (6, 2), (16, 0), (26, 5), (27, 14), (20, 19)], hexc("#332c2e"))
    for x, y in ((8, 8), (16, 5), (20, 12), (11, 14)):
        c.line(x, y, x + 4, y + 2, hexc("#d8542a"))
        c.px(x + 1, y + 1, hexc("#f2a03c"))
    c.outline(hexc("#171416"))
    return c


def vent():
    c = Canvas(26, 24)
    c.ellipse(2, 12, 22, 11, hexc("#3a3234"))
    c.ellipse(7, 15, 12, 6, hexc("#1e1a1c"))
    c.line(9, 16, 13, 16, hexc("#d8542a"))
    for i, (x, y) in enumerate(((10, 8), (13, 5), (11, 2))):
        c.ellipse(x, y, 5 - i, 4 - i, (150, 150, 160, 90 + i * 40))
    c.outline(hexc("#171416"))
    return c


def shell(color=hexc("#e8d5c0")):
    c = Canvas(14, 12)
    c.ellipse(1, 2, 12, 9, color)
    for i in range(4):
        c.line(3 + i * 2, 3, 3 + i * 2, 10, shade(color, -0.25))
    c.outline(hexc("#4a3a34"))
    return c


# ---------------------------------------------------------------- buildings

def hut(wall=hexc("#c9a86a"), roof=hexc("#a8842f")):
    c = Canvas(56, 52)
    # walls
    c.rect(8, 26, 40, 22, wall)
    c.rect(8, 26, 40, 3, shade(wall, -0.2))
    # straw roof: overlapping strokes
    c.poly([(4, 28), (28, 6), (52, 28)], roof)
    for i in range(6):
        y = 10 + i * 4
        x0 = max(4, 28 - (28 - 4) * (y - 6) / 22 - 2)
        c.line(28 - (28 - 4) * (y - 6) / 22, y, 28 + (52 - 28) * (y - 6) / 22, y, shade(roof, -0.22 if i % 2 else 0.1))
    c.line(4, 28, 52, 28, shade(roof, -0.35))
    # door + window
    c.rect(24, 34, 10, 14, hexc("#5a3f28"))
    c.px(32, 41, hexc("#e8c86a"))
    c.rect(12, 32, 8, 7, hexc("#7fb5c9"))
    c.line(16, 32, 16, 38, hexc("#4a6a7a"))
    c.line(12, 35, 19, 35, hexc("#4a6a7a"))
    # palm-fridge accents
    for x in range(6, 50, 6):
        c.px(x, 27, shade(roof, 0.2))
    c.outline(hexc("#2c2018"))
    return c


def house(wall=hexc("#d8cbb2"), roof=hexc("#8a4a3a"), shutters=hexc("#3a5a86"), floors=2):
    w = 64
    h = 40 + (floors - 1) * 16
    c = Canvas(w, h + 16)
    base = h + 14
    # body
    c.rect(6, base - h + 6, w - 12, h - 6, wall)
    c.rect(6, base - h + 6, w - 12, 3, shade(wall, -0.15))
    # roof
    c.poly([(2, base - h + 8), (w // 2, base - h - 12), (w - 2, base - h + 8)], roof)
    c.line(2, base - h + 8, w - 2, base - h + 8, shade(roof, -0.3))
    for i in range(4):
        c.line(w // 2, base - h - 10 + i * 4, 6 + i * 4, base - h + 6, shade(roof, -0.18))
        c.line(w // 2, base - h - 10 + i * 4, w - 6 - i * 4, base - h + 6, shade(roof, 0.1))
    # windows
    for fy in range(floors):
        wy = base - h + 12 + fy * 16
        for wx in (14, w - 26):
            c.rect(wx, wy, 12, 11, hexc("#efe6d2"))
            c.rect(wx, wy, 12, 11, hexc("#8ec4d8"))
            c.rect(wx + 1, wy + 1, 10, 9, hexc("#bfe0ec"))
            c.rect(wx - 2, wy, 2, 11, shutters)
            c.rect(wx + 12, wy, 2, 11, shutters)
            c.line(wx + 6, wy + 1, wx + 6, wy + 9, shutters)
    # door
    c.rect(w // 2 - 6, base - 14, 13, 14, hexc("#6b4a2c"))
    c.rect(w // 2 - 6, base - 14, 13, 2, hexc("#4a3320"))
    c.px(w // 2 + 4, base - 7, hexc("#e8c86a"))
    # stoop
    c.rect(w // 2 - 9, base, 19, 3, hexc("#b0a691"))
    c.outline(hexc("#2c2418"))
    return c


def warehouse(wall=hexc("#9a8a6e"), roof=hexc("#5f5a52")):
    w, h = 84, 56
    c = Canvas(w, h + 10)
    base = h + 8
    c.rect(4, base - h + 10, w - 8, h - 10, wall)
    # big roof
    c.poly([(0, base - h + 12), (w // 2, base - h - 6), (w - 1, base - h + 12)], roof)
    c.line(0, base - h + 12, w - 1, base - h + 12, shade(roof, -0.3))
    # plank lines
    for y in range(base - h + 14, base - 6, 5):
        c.line(5, y, w - 6, y, shade(wall, -0.18))
    # loading door
    c.rect(w // 2 - 13, base - 26, 27, 26, hexc("#4a3a28"))
    c.line(w // 2, base - 26, w // 2, base, hexc("#33261a"))
    for y in range(base - 24, base, 5):
        c.line(w // 2 - 12, y, w // 2 + 12, y, hexc("#5f4c33"))
    # windows
    for wx in (12, w - 26):
        c.rect(wx, base - h + 18, 14, 10, hexc("#8ec4d8"))
        c.line(wx + 7, base - h + 18, wx + 7, base - h + 27, hexc("#4a6a7a"))
    # crates outside
    for i, (cx2, cy) in enumerate(((8, base - 10), (w - 24, base - 9))):
        c.rect(cx2, cy, 14, 10, hexc("#8a653a"))
        c.line(cx2, cy, cx2 + 13, cy + 9, hexc("#6b4a2c"))
        c.line(cx2 + 13, cy, cx2, cy + 9, hexc("#6b4a2c"))
    c.outline(hexc("#26221c"))
    return c


def tavern(wall=hexc("#c8b088"), roof=hexc("#6b3a2e")):
    c = house(wall, roof, shutters=hexc("#4a6b3a"), floors=2)
    # hanging sign
    c.line(10, 30, 10, 44, hexc("#3a2c1c"))
    c.rect(2, 44, 18, 12, hexc("#6b4a2c"))
    c.rect(4, 46, 14, 8, hexc("#e8d5a8"))
    c.ellipse(8, 48, 6, 5, hexc("#8a4a3a"))
    # lantern
    c.rect(c.w - 16, 46, 8, 10, hexc("#3a2c1c"))
    c.rect(c.w - 15, 48, 6, 7, hexc("#ffd97a"))
    # barrels by door
    for bx in (c.w // 2 + 12, c.w // 2 + 20):
        c.rrect(bx, c.h - 14, 8, 12, 2, hexc("#7a5230"))
        c.line(bx, c.h - 10, bx + 7, c.h - 10, hexc("#4a3320"))
    c.outline(hexc("#2c2418"))
    return c


def stall(awning1=hexc("#b3402a"), awning2=hexc("#e8dcc4"), goods=hexc("#e8a04f")):
    c = Canvas(64, 52)
    base = 50
    # counter
    c.rect(6, base - 14, 52, 14, hexc("#8a653a"))
    c.rect(6, base - 14, 52, 3, hexc("#a8763f"))
    for x in range(8, 56, 6):
        c.line(x, base - 10, x, base - 1, hexc("#6b4a2c"))
    # posts + awning
    c.rect(8, 14, 4, base - 26, hexc("#6b4a2c"))
    c.rect(52, 14, 4, base - 26, hexc("#6b4a2c"))
    for i in range(8):
        col = awning1 if i % 2 == 0 else awning2
        c.rect(4 + i * 7, 8, 7, 10, col)
        c.rect(4 + i * 7, 17, 7, 3, shade(col, -0.25))
    c.line(4, 8, 60, 8, hexc("#4a3320"), 2)
    # goods on counter
    for i, gx in enumerate((12, 24, 36, 48)):
        col = [goods, hexc("#c9573a"), hexc("#7fae4e"), hexc("#d8c14a")][i]
        if i % 2 == 0:
            c.ellipse(gx, base - 20, 9, 7, col)
        else:
            c.rect(gx, base - 19, 9, 6, col)
            c.line(gx, base - 16, gx + 8, base - 16, shade(col, -0.3))
    c.outline(hexc("#2c2018"))
    return c


def lighthouse():
    c = Canvas(52, 110)
    base = 108
    # tower taper
    for y in range(0, 90):
        t = y / 90
        half = int(16 - t * 7)
        col = hexc("#e8e2d4") if (y // 12) % 2 == 0 else hexc("#c9573a")
        c.rect(26 - half, base - 90 + y, half * 2, 1, col)
        c.px(26 - half, base - 90 + y, shade(col, -0.25))
        c.px(26 + half - 1, base - 90 + y, shade(col, 0.15))
    # gallery
    c.rect(8, base - 96, 36, 6, hexc("#4a4a52"))
    # lamp room
    c.rect(14, base - 112, 24, 16, hexc("#3a3a44"))
    c.rect(17, base - 110, 18, 12, hexc("#ffd97a"))
    c.px(20, base - 107, hexc("#fff3c4"))
    c.px(28, base - 104, hexc("#fff3c4"))
    # cap
    c.poly([(10, base - 112), (26, base - 122), (42, base - 112)], hexc("#8a3a2a"))
    # door
    c.rect(21, base - 12, 11, 12, hexc("#4a3320"))
    c.outline(hexc("#241a20"))
    return c


def shipyard():
    c = Canvas(110, 78)
    base = 74
    # hull under construction (side-ish 3/4)
    c.poly([(14, base), (20, base - 26), (70, base - 34), (96, base - 20), (92, base), (30, base + 2)], hexc("#7a5230"))
    c.poly([(20, base - 22), (68, base - 30), (90, base - 18), (86, base - 6), (28, base - 4)], hexc("#a8763f"))
    for x in range(26, 90, 9):
        c.line(x, base - 26, x + 2, base - 4, hexc("#6b4a2c"))
    # scaffold
    for sx in (16, 52, 92):
        c.rect(sx, base - 44, 4, 46, hexc("#8a653a"))
        c.line(sx, base - 40, sx + 34 if sx < 60 else sx - 30, base - 44, hexc("#8a653a"))
    c.rect(14, base - 44, 84, 4, hexc("#a8763f"))
    # crane
    c.rect(96, base - 66, 5, 68, hexc("#6b4a2c"))
    c.line(98, base - 64, 60, base - 56, hexc("#6b4a2c"), 3)
    c.line(62, base - 56, 62, base - 40, hexc("#4a4a52"))
    c.rect(57, base - 40, 11, 9, hexc("#8a653a"))
    # sawdust ground
    for x in range(6, 104, 7):
        c.px(x, base + 2, hexc("#c19a63"))
    c.outline(hexc("#26201a"))
    return c


def fort():
    c = Canvas(96, 92)
    base = 88
    stone = hexc("#8a857c")
    # main block
    c.rect(14, base - 52, 68, 52, stone)
    for y in range(base - 50, base, 7):
        c.line(14, y, 81, y, shade(stone, -0.25))
        off = 0 if ((y - base) // 7) % 2 == 0 else 8
        for x in range(14 + off, 81, 16):
            c.line(x, y - 6, x, y, shade(stone, -0.18))
    # battlements
    for x in range(12, 84, 14):
        c.rect(x, base - 60, 9, 9, stone)
    # tower
    c.rect(60, base - 78, 30, 30, shade(stone, -0.08))
    for x in range(60, 90, 10):
        c.rect(x, base - 84, 6, 7, stone)
    # gate
    c.rect(36, base - 26, 22, 26, hexc("#4a3a28"))
    c.poly([(36, base - 26), (47, base - 36), (58, base - 26)], hexc("#4a3a28"))
    c.rect(41, base - 24, 12, 24, hexc("#33261a"))
    # flag
    c.line(75, base - 84, 75, base - 100, hexc("#3a2c1c"))
    c.poly([(75, base - 100), (92, base - 96), (75, base - 91)], hexc("#1d3b6e"))
    # window
    c.rect(68, base - 70, 8, 10, hexc("#241a20"))
    c.outline(hexc("#26221c"))
    return c


def ruins():
    c = Canvas(86, 70)
    base = 66
    stone = hexc("#9a948a")
    # broken columns
    for cx, ch in ((16, 44), (40, 58), (64, 34)):
        c.rect(cx - 6, base - ch, 13, ch, stone)
        c.rect(cx - 6, base - ch, 13, 3, shade(stone, 0.2))
        for y in range(base - ch + 6, base, 8):
            c.line(cx - 6, y, cx + 6, y, shade(stone, -0.22))
        # broken top
        c.poly([(cx - 6, base - ch), (cx - 1, base - ch - 5), (cx + 7, base - ch)], shade(stone, -0.1))
    # arch lintel fragment
    c.rect(34, base - 64, 34, 8, stone)
    c.line(34, base - 56, 67, base - 56, shade(stone, -0.25))
    # rubble
    import random
    rng = random.Random(5)
    for _ in range(10):
        x, y = rng.randint(4, 78), rng.randint(base - 8, base)
        c.rect(x, y, rng.randint(3, 6), rng.randint(2, 4), shade(stone, rng.uniform(-0.3, 0.1)))
    # moss
    for x, y in ((12, base - 10), (44, base - 20), (66, base - 8)):
        c.ellipse(x, y, 7, 4, hexc("#4f9a58"))
    c.outline(hexc("#2a2824"))
    return c


def obelisk():
    c = Canvas(44, 96)
    base = 92
    stone = hexc("#7a746e")
    c.poly([(14, base), (12, base - 76), (32, base - 76), (30, base)], stone)
    c.poly([(14, base), (12, base - 76), (22, base - 76), (22, base)], shade(stone, 0.15))
    c.poly([(16, base - 76), (22, base - 90), (28, base - 76)], shade(stone, -0.1))
    # glyphs
    for i, y in enumerate(range(base - 66, base - 14, 10)):
        c.rect(17, y, 11, 6, hexc("#3d3a3f"))
        c.px(19 + (i % 3), y + 2, hexc("#7fd8c8"))
        c.px(23 + (i % 2), y + 3, hexc("#7fd8c8"))
    c.outline(hexc("#24222a"))
    return c


def forge():
    c = Canvas(70, 66)
    base = 62
    stone = hexc("#7d7570")
    c.rect(8, base - 34, 54, 34, stone)
    for y in range(base - 32, base, 7):
        c.line(8, y, 61, y, shade(stone, -0.22))
    # chimney
    c.rect(44, base - 56, 14, 24, shade(stone, -0.1))
    for y in range(base - 56, base - 32, 6):
        c.line(44, y, 57, y, shade(stone, -0.3))
    # glow door
    c.rect(16, base - 22, 18, 22, hexc("#33261a"))
    c.rect(19, base - 12, 12, 12, hexc("#f2a03c"))
    c.rect(21, base - 9, 8, 9, hexc("#ffd97a"))
    # roof
    c.poly([(4, base - 32), (35, base - 46), (66, base - 32)], hexc("#5f4a3a"))
    c.outline(hexc("#241f1c"))
    return c


def mine_entrance():
    c = Canvas(76, 60)
    base = 56
    # hill
    c.poly([(0, base), (6, base - 30), (24, base - 46), (52, base - 44), (72, base - 26), (76, base)], hexc("#6b5a44"))
    # timber frame
    c.rect(24, base - 34, 6, 36, hexc("#8a653a"))
    c.rect(48, base - 34, 6, 36, hexc("#8a653a"))
    c.rect(20, base - 40, 38, 8, hexc("#a8763f"))
    c.line(20, base - 32, 57, base - 32, hexc("#6b4a2c"))
    # dark mouth
    c.rect(30, base - 30, 18, 30, hexc("#141018"))
    c.rect(30, base - 30, 18, 6, hexc("#1e1820"))
    # rails
    c.line(33, base, 34, base - 26, hexc("#4a4a52"))
    c.line(45, base, 44, base - 26, hexc("#4a4a52"))
    # cart
    c.rect(52, base - 12, 16, 10, hexc("#7a5230"))
    c.ellipse(54, base - 4, 6, 6, hexc("#3a3a42"))
    c.ellipse(63, base - 4, 6, 6, hexc("#3a3a42"))
    c.outline(hexc("#241f1a"))
    return c


def lookout():
    c = Canvas(52, 84)
    base = 80
    wood = hexc("#8a653a")
    # legs
    c.line(10, base, 18, base - 46, wood, 3)
    c.line(42, base, 34, base - 46, wood, 3)
    c.line(14, base - 22, 38, base - 22, wood, 2)
    c.line(12, base - 36, 40, base - 36, wood, 2)
    # platform
    c.rect(8, base - 54, 36, 10, hexc("#a8763f"))
    for x in range(10, 42, 5):
        c.line(x, base - 54, x, base - 45, hexc("#6b4a2c"))
    # hut
    c.rect(12, base - 74, 28, 20, hexc("#c9a86a"))
    c.poly([(8, base - 72), (26, base - 84), (44, base - 72)], hexc("#8a4a3a"))
    c.rect(20, base - 68, 12, 9, hexc("#8ec4d8"))
    c.outline(hexc("#26201a"))
    return c


def bank():
    c = Canvas(92, 84)
    base = 80
    wall = hexc("#cfc8b8")
    c.rect(8, base - 58, 76, 58, wall)
    # pediment
    c.poly([(4, base - 56), (46, base - 78), (88, base - 56)], shade(wall, -0.1))
    c.line(4, base - 56, 88, base - 56, shade(wall, -0.3))
    # columns
    for x in (16, 34, 54, 72):
        c.rect(x, base - 52, 9, 52, hexc("#e4ddcc"))
        c.rect(x, base - 52, 3, 52, hexc("#f4efe2"))
        c.rect(x - 2, base - 54, 13, 4, hexc("#d8d0be"))
    # door
    c.rect(40, base - 30, 14, 30, hexc("#4a3a28"))
    c.rect(43, base - 26, 8, 26, hexc("#6b5a44"))
    # coin emblem
    c.ellipse(40, base - 74, 13, 13, hexc("#d8b34a"))
    c.ellipse(43, base - 71, 7, 7, hexc("#f4d87a"))
    c.outline(hexc("#2a2620"))
    return c


# ---------------------------------------------------------------- docks

def dock_straight():
    c = Canvas(36, 72)
    plank = hexc("#9a7548")
    dark = hexc("#7a5a36")
    # deck boards (horizontal across the walkway)
    for y in range(0, 72, 6):
        c.rect(4, y, 28, 5, plank if (y // 6) % 2 == 0 else shade(plank, -0.08))
        c.rect(4, y + 4, 28, 1, dark)
    # side rails
    c.rect(0, 0, 4, 72, hexc("#6b4a2c"))
    c.rect(32, 0, 4, 72, hexc("#6b4a2c"))
    # pilings
    for y in (4, 34, 64):
        c.rect(-2, y, 6, 12, hexc("#5a3f28"))
        c.rect(32, y, 6, 12, hexc("#5a3f28"))
        c.rect(-2, y, 6, 3, hexc("#74522f"))
        c.rect(32, y, 6, 3, hexc("#74522f"))
    # rope wraps
    for y in (8, 38, 68):
        c.rect(0, y, 4, 3, hexc("#c1b083"))
        c.rect(32, y, 4, 3, hexc("#c1b083"))
    c.outline(hexc("#2a2018"))
    return c


def dock_end():
    c = Canvas(56, 56)
    plank = hexc("#9a7548")
    # T shape end
    for y in range(0, 56, 6):
        c.rect(14, y, 28, 5, plank if (y // 6) % 2 == 0 else shade(plank, -0.08))
        c.rect(14, y + 4, 28, 1, hexc("#7a5a36"))
    for y in range(0, 30, 6):
        c.rect(2, y, 52, 5, shade(plank, 0.05) if (y // 6) % 2 == 0 else plank)
        c.rect(2, y + 4, 52, 1, hexc("#7a5a36"))
    c.rect(0, 0, 4, 30, hexc("#6b4a2c"))
    c.rect(52, 0, 4, 30, hexc("#6b4a2c"))
    c.rect(12, 30, 5, 26, hexc("#6b4a2c"))
    c.rect(39, 30, 5, 26, hexc("#6b4a2c"))
    for x, y in ((0, 24), (50, 24), (12, 50), (40, 50)):
        c.rect(x, y, 6, 6, hexc("#5a3f28"))
    # bollards
    c.rect(6, 6, 6, 9, hexc("#4a4a52"))
    c.rect(44, 6, 6, 9, hexc("#4a4a52"))
    c.rect(5, 5, 8, 3, hexc("#6b6b74"))
    c.rect(43, 5, 8, 3, hexc("#6b6b74"))
    c.outline(hexc("#2a2018"))
    return c


# ---------------------------------------------------------------- props

def barrel():
    c = Canvas(18, 24)
    c.rrect(2, 3, 14, 19, 4, hexc("#7a5230"))
    c.rect(2, 7, 14, 2, hexc("#4a4a52"))
    c.rect(2, 16, 14, 2, hexc("#4a4a52"))
    c.rect(4, 4, 3, 18, hexc("#8f6a3e"))
    c.rect(11, 4, 3, 18, hexc("#6b4a2c"))
    c.outline(hexc("#241a14"))
    return c


def crate():
    c = Canvas(22, 20)
    c.rect(1, 2, 20, 17, hexc("#a8763f"))
    c.rect(1, 2, 20, 3, hexc("#c19a63"))
    c.line(1, 3, 20, 18, hexc("#6b4a2c"))
    c.line(20, 3, 1, 18, hexc("#6b4a2c"))
    c.rect(1, 9, 20, 2, hexc("#8a653a"))
    c.outline(hexc("#241a14"))
    return c


def crate_fish():
    c = crate()
    c.rect(3, 4, 16, 9, hexc("#3d4a55"))
    for i, x in enumerate((4, 9, 14)):
        c.ellipse(x, 5 + (i % 2) * 2, 6, 4, hexc("#9fc4d8"))
        c.px(x + 5, 6 + (i % 2) * 2, hexc("#6b93ab"))
    c.outline(hexc("#241a14"))
    return c


def rope_coil():
    c = Canvas(22, 16)
    import math
    for r in range(9, 2, -2):
        c.d.ellipse([11 - r, 8 - r * 0.7, 11 + r, 8 + r * 0.7], outline=hexc("#c1b083") + (255,), width=2)
    c.ellipse(6, 4, 10, 8, hexc("#a89366"))
    c.ellipse(8, 6, 6, 4, hexc("#8a7550"))
    c.outline(hexc("#2a2418"))
    return c


def anchor_prop():
    c = Canvas(24, 30)
    col = hexc("#4a4a52")
    c.rect(10, 4, 4, 22, col)
    c.rect(5, 4, 14, 4, col)
    c.ellipse(8, 0, 8, 8, col)
    c.ellipse(10, 2, 4, 4, (0, 0, 0, 0))
    c.poly([(2, 22), (6, 26), (12, 20), (18, 26), (22, 22), (20, 30), (12, 26), (4, 30)], col)
    c.outline(hexc("#1e1e26"))
    return c


def net_rack():
    c = Canvas(40, 36)
    c.line(4, 34, 4, 6, hexc("#6b4a2c"), 3)
    c.line(36, 34, 36, 6, hexc("#6b4a2c"), 3)
    c.line(4, 8, 36, 8, hexc("#6b4a2c"), 3)
    # net mesh
    for x in range(6, 35, 4):
        c.line(x, 9, x + 2, 32, hexc("#c1b083"))
    for y in range(11, 33, 4):
        c.line(6, y, 34, y - 1, hexc("#c1b083"))
    # floats
    for x in (8, 20, 32):
        c.ellipse(x, 6, 5, 5, hexc("#c9573a"))
    c.outline(hexc("#2a2418"))
    return c


def lamp_post(night_glow=True):
    c = Canvas(20, 54)
    c.rect(8, 12, 4, 40, hexc("#3a3a42"))
    c.rect(6, 48, 8, 4, hexc("#4a4a52"))
    c.line(10, 14, 10, 6, hexc("#3a3a42"), 3)
    c.rect(5, 2, 11, 12, hexc("#2e2e36"))
    c.rect(7, 4, 7, 8, hexc("#ffd97a" if night_glow else "#c8c2a8"))
    c.px(9, 6, hexc("#fff3c4"))
    c.poly([(4, 2), (10, -2), (17, 2)], hexc("#2e2e36"))
    c.outline(hexc("#1c1c22"))
    return c


def signpost():
    c = Canvas(40, 40)
    c.rect(18, 8, 5, 30, hexc("#6b4a2c"))
    # two arrows
    c.poly([(6, 10), (30, 10), (35, 15), (30, 20), (6, 20)], hexc("#a8763f"))
    c.poly([(34, 22), (10, 22), (5, 27), (10, 32), (34, 32)], hexc("#8f6a3e"))
    for y in (14, 26):
        c.line(10, y, 28, y, hexc("#6b4a2c"))
    c.outline(hexc("#241a14"))
    return c


def well():
    c = Canvas(40, 40)
    stone = hexc("#8a857c")
    c.ellipse(4, 18, 32, 18, stone)
    c.ellipse(9, 21, 22, 12, hexc("#243038"))
    for y in range(20, 36, 5):
        c.line(5, y, 34, y, shade(stone, -0.25))
    # roof posts
    c.rect(8, 4, 4, 18, hexc("#6b4a2c"))
    c.rect(28, 4, 4, 18, hexc("#6b4a2c"))
    c.poly([(4, 8), (20, 0), (36, 8)], hexc("#8a4a3a"))
    c.line(20, 8, 20, 18, hexc("#4a4a52"))
    c.rect(16, 16, 9, 7, hexc("#7a5230"))
    c.outline(hexc("#24201c"))
    return c


def cart():
    c = Canvas(46, 34)
    c.rect(4, 8, 36, 14, hexc("#8a653a"))
    c.rect(4, 8, 36, 3, hexc("#a8763f"))
    c.line(4, 15, 39, 15, hexc("#6b4a2c"))
    c.line(40, 12, 45, 4, hexc("#6b4a2c"), 3)
    c.ellipse(8, 20, 12, 12, hexc("#4a3a28"))
    c.ellipse(11, 23, 6, 6, hexc("#8a857c"))
    c.ellipse(28, 20, 12, 12, hexc("#4a3a28"))
    c.ellipse(31, 23, 6, 6, hexc("#8a857c"))
    # load
    c.rect(8, 2, 12, 8, hexc("#7fae4e"))
    c.rect(22, 4, 10, 6, hexc("#c9573a"))
    c.outline(hexc("#241a14"))
    return c


def fish_rack():
    c = Canvas(46, 40)
    c.line(4, 38, 4, 8, hexc("#6b4a2c"), 3)
    c.line(42, 38, 42, 8, hexc("#6b4a2c"), 3)
    c.line(4, 10, 42, 10, hexc("#6b4a2c"), 3)
    for x in (9, 20, 31):
        c.line(x, 11, x, 14, hexc("#c1b083"))
        c.ellipse(x - 4, 13, 9, 14, hexc("#9fc4d8"))
        c.px(x + 3, 16, hexc("#6b93ab"))
        c.px(x - 3, 15, hexc("#241a20"))
    c.outline(hexc("#2a2418"))
    return c


def banner(color=hexc("#b3402a")):
    c = Canvas(26, 50)
    c.rect(11, 2, 4, 46, hexc("#6b4a2c"))
    c.poly([(15, 6), (26, 8), (26, 36), (15, 32)], color)
    c.poly([(15, 6), (26, 8), (26, 14), (15, 13)], shade(color, 0.18))
    # emblem
    c.ellipse(18, 15, 6, 6, hexc("#e8dfc8"))
    c.outline(hexc("#1e1a20"))
    return c


def bench():
    c = Canvas(34, 22)
    c.rect(2, 8, 30, 5, hexc("#a8763f"))
    c.rect(2, 14, 30, 4, hexc("#8a653a"))
    c.rect(4, 17, 4, 5, hexc("#4a4a52"))
    c.rect(26, 17, 4, 5, hexc("#4a4a52"))
    c.line(3, 9, 31, 9, hexc("#6b4a2c"))
    c.outline(hexc("#241a14"))
    return c


def bollard():
    c = Canvas(14, 18)
    c.rect(4, 4, 7, 12, hexc("#4a4a52"))
    c.rrect(2, 2, 11, 6, 2, hexc("#6b6b74"))
    c.outline(hexc("#1e1e26"))
    return c


def pot_plant():
    c = Canvas(20, 22)
    c.poly([(5, 12), (15, 12), (13, 21), (7, 21)], hexc("#b3652f"))
    c.rect(4, 10, 13, 4, hexc("#c97a3a"))
    for x, y in ((8, 4), (12, 3), (10, 7), (6, 7), (14, 7)):
        c.ellipse(x, y, 5, 5, hexc("#3d8346"))
    c.outline(hexc("#241a18"))
    return c


def treasure_chest(open_=False):
    c = Canvas(30, 26)
    body = hexc("#8a5a30")
    c.rect(2, 10, 26, 14, body)
    c.rect(2, 10, 26, 3, shade(body, -0.2))
    if open_:
        c.poly([(2, 12), (6, 0), (26, 0), (28, 12)], shade(body, -0.15))
        c.rect(4, 4, 22, 6, hexc("#3a2c1c"))
        # gold inside
        c.ellipse(6, 6, 18, 8, hexc("#e8b93c"))
        c.px(10, 8, hexc("#f4d87a"))
        c.px(17, 9, hexc("#f4d87a"))
    else:
        c.rrect(2, 4, 26, 10, 4, shade(body, 0.1))
        c.line(3, 9, 27, 9, shade(body, -0.3))
    # bands + lock
    c.rect(8, 4, 3, 20, hexc("#4a4a52"))
    c.rect(20, 4, 3, 20, hexc("#4a4a52"))
    c.rect(13, 12, 5, 6, hexc("#d8b34a"))
    c.px(15, 14, hexc("#3a2c1c"))
    c.outline(hexc("#241a14"))
    return c


def buoy():
    c = Canvas(18, 26)
    c.rect(7, 4, 5, 16, hexc("#c9573a"))
    c.ellipse(3, 14, 13, 11, hexc("#c9573a"))
    c.rect(7, 4, 5, 4, hexc("#e8dfc8"))
    c.ellipse(6, 2, 7, 7, hexc("#e8dfc8"))
    c.px(9, 4, hexc("#241a20"))
    c.outline(hexc("#241a20"))
    return c


def message_bottle_prop():
    c = Canvas(26, 14)
    c.rrect(4, 4, 18, 8, 4, hexc("#7fb5c9"))
    c.rect(20, 5, 5, 5, hexc("#6b93ab"))
    c.rect(22, 5, 3, 3, hexc("#c1b083"))
    c.rect(7, 6, 10, 4, hexc("#efe6c8"))
    c.line(9, 7, 15, 7, hexc("#8a7a5e"))
    c.outline(hexc("#1e2a30"))
    return c


ALL = {}


def reg(name, fn):
    ALL[name] = fn


def build_all():
    reg("palm_s", lambda: palm(34, 0))
    reg("palm_m", lambda: palm(44, 1, nuts=True))
    reg("palm_l", lambda: palm(56, 2, nuts=True))
    reg("jungle_tree", lambda: jungle_tree(64, 0))
    reg("jungle_tree2", lambda: jungle_tree(56, 2))
    reg("pine", lambda: pine(46))
    reg("pine_snow", lambda: pine(50, snow=True))
    reg("dead_tree", lambda: dead_tree(40))
    reg("charred_tree", lambda: dead_tree(44, charred=True))
    reg("rock_s", lambda: rock(20, 12))
    reg("rock_m", lambda: rock(30, 18))
    reg("rock_l", lambda: rock(42, 24))
    reg("rock_black", lambda: rock(30, 18, (hexc("#332c2e"), hexc("#4a4246"), hexc("#282224"))))
    reg("rock_snow", lambda: rock(30, 18, (hexc("#9fb4c0"), hexc("#dfe8ee"), hexc("#8aa0ae"))))
    reg("rock_coral", lambda: rock(26, 15, (hexc("#c9a89a"), hexc("#e8cfc4"), hexc("#b08f82"))))
    reg("bush", lambda: bush(0))
    reg("bush_flower", lambda: bush(1, flowers=hexc("#e86a8a")))
    reg("grass", lambda: grass_tuft(0))
    reg("grass2", lambda: grass_tuft(1))
    reg("flower_red", lambda: flower(hexc("#d84a4a")))
    reg("flower_yellow", lambda: flower(hexc("#e8c84a")))
    reg("flower_blue", lambda: flower(hexc("#5a7ad8")))
    reg("ice_chunk", lambda: ice_chunk(30))
    reg("ice_floe", lambda: ice_chunk(52))
    reg("coral_a", lambda: coral(0))
    reg("coral_b", lambda: coral(1))
    reg("coral_c", lambda: coral(2))
    reg("seaweed", lambda: seaweed(34, 0))
    reg("seaweed2", lambda: seaweed(40, 1))
    reg("bamboo", bamboo)
    reg("mushroom", giant_mushroom)
    reg("bone_pile", bone_pile)
    reg("lava_rock", lava_rock)
    reg("vent", vent)
    reg("shell_a", lambda: shell(hexc("#e8d5c0")))
    reg("shell_b", lambda: shell(hexc("#e8b8c4")))
    reg("hut", hut)
    reg("house", house)
    reg("house_blue", lambda: house(hexc("#c8d4d8"), hexc("#4a6a86"), hexc("#8a4a3a")))
    reg("house_red", lambda: house(hexc("#d8c8b0"), hexc("#8a3a3a"), hexc("#3a5a46")))
    reg("warehouse", warehouse)
    reg("tavern", tavern)
    reg("stall", stall)
    reg("stall_blue", lambda: stall(hexc("#2e6fb7"), hexc("#e8dcc4"), hexc("#7fae4e")))
    reg("lighthouse", lighthouse)
    reg("shipyard", shipyard)
    reg("fort", fort)
    reg("ruins", ruins)
    reg("obelisk", obelisk)
    reg("forge", forge)
    reg("mine", mine_entrance)
    reg("lookout", lookout)
    reg("bank", bank)
    reg("dock", dock_straight)
    reg("dock_end", dock_end)
    reg("barrel", barrel)
    reg("crate", crate)
    reg("crate_fish", crate_fish)
    reg("rope_coil", rope_coil)
    reg("anchor_prop", anchor_prop)
    reg("net_rack", net_rack)
    reg("lamp_post", lamp_post)
    reg("signpost", signpost)
    reg("well", well)
    reg("cart", cart)
    reg("fish_rack", fish_rack)
    reg("banner_red", lambda: banner(hexc("#b3402a")))
    reg("banner_blue", lambda: banner(hexc("#2e6fb7")))
    reg("bench", bench)
    reg("bollard", bollard)
    reg("pot_plant", pot_plant)
    reg("chest", lambda: treasure_chest(False))
    reg("chest_open", lambda: treasure_chest(True))
    reg("buoy", buoy)
    reg("bottle_prop", message_bottle_prop)


def main():
    build_all()
    os.makedirs(OUT, exist_ok=True)
    for name, fn in ALL.items():
        fn().save(os.path.join(OUT, f"{name}.png"))
    print(f"props: {len(ALL)} sprites written")


if __name__ == "__main__":
    main()
