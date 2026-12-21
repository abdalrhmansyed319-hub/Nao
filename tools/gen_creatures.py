"""Sea creatures, monsters and VFX sprites."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc, mix, shade  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")


def whale(kind="blue"):
    # top-down, swimming up (north)
    if kind == "blue":
        W, L = 90, 230
        body = hexc("#3f5f8a")
        belly = hexc("#5f7faa")
        throat = hexc("#8fa8c4")
    elif kind == "sperm":
        W, L = 74, 190
        body = hexc("#4a4f5c")
        belly = hexc("#6a7080")
        throat = hexc("#8a90a0")
    else:  # right
        W, L = 80, 200
        body = hexc("#3a3f4a")
        belly = hexc("#5a6070")
        throat = hexc("#7a8090")
    c = Canvas(W, L)
    cx = W // 2
    # body: blunt head top, tapering to tail stock
    pts = []
    for i in range(0, L - 40):
        t = i / (L - 40)
        # width profile
        if kind == "sperm":
            w = (W * 0.5) * (1 - abs(t - 0.15) * 0.9) if t < 0.15 else (W * 0.5) * (1 - (t - 0.15) * 1.15)
        else:
            w = (W * 0.5) * math.sin(min(1.0, t * 1.35 + 0.15) * math.pi * 0.92) ** 0.7
        w = max(3, w)
        pts.append((cx - w, i))
    for i in range(L - 40, L - 34):
        pts.append((cx - 6, i))
    tail_stock = len(pts)
    for i in range(L - 34, L - 30):
        pts.append((cx + 6, i))
    for i in range(len(pts) - 1, -1, -1):
        x, y = pts[i]
        pts.append((cx + (cx - x), y))
    c.poly(pts, body)
    # belly stripe (rorquals)
    if kind != "sperm":
        for y in range(10, L - 50, 4):
            t = y / L
            w = 6 + int(14 * math.sin(t * math.pi))
            c.rect(cx - w, y, w * 2, 2, throat)
    else:
        # square head shading
        c.rect(cx - W // 2 + 4, 4, W - 8, 30, shade(body, -0.2))
        c.rect(cx - 10, 8, 20, 4, throat)  # lower jaw paleness
    # dorsal ridge
    for y in range(14, L - 46, 6):
        c.px(cx, y, shade(body, 0.25))
        c.px(cx - 1, y + 3, shade(body, -0.2))
    # pectoral fins
    finl = 34 if kind == "blue" else 22
    c.poly([(cx - 8, 44), (cx - finl, 76), (cx - 10, 66)], shade(body, -0.15))
    c.poly([(cx + 8, 44), (cx + finl, 76), (cx + 10, 66)], shade(body, -0.15))
    # tail stock -> flukes
    c.rect(cx - 5, L - 34, 10, 18, shade(body, -0.1))
    fluke_y = L - 18
    c.poly([(cx, fluke_y), (cx - 34, fluke_y - 6), (cx - 30, fluke_y + 12), (cx - 6, fluke_y + 10)], body)
    c.poly([(cx, fluke_y), (cx + 34, fluke_y - 6), (cx + 30, fluke_y + 12), (cx + 6, fluke_y + 10)], body)
    c.poly([(cx - 30, fluke_y - 2), (cx - 12, fluke_y + 3), (cx - 8, fluke_y + 8)], shade(body, 0.2))
    c.poly([(cx + 30, fluke_y - 2), (cx + 12, fluke_y + 3), (cx + 8, fluke_y + 8)], shade(body, 0.2))
    # eyes
    if kind == "sperm":
        c.px(cx - W // 2 + 8, 40, (20, 20, 26, 255))
        c.px(cx + W // 2 - 8, 40, (20, 20, 26, 255))
    # blowhole
    c.rect(cx - 3, 8, 6, 3, shade(body, -0.4))
    # barnacles for right whale
    if kind == "right":
        for x, y in ((cx - 14, 30), (cx + 12, 36), (cx - 8, 52), (cx + 16, 60)):
            c.ellipse(x, y, 5, 4, hexc("#c8c2b0"))
    c.outline(hexc("#141c28"))
    return c


def shark():
    W, L = 44, 120
    c = Canvas(W, L)
    cx = W // 2
    body = hexc("#5f7080")
    belly = hexc("#9aa8b3")
    pts = []
    for i in range(0, L - 26):
        t = i / (L - 26)
        w = (W * 0.5) * math.sin(min(1.0, t * 1.5 + 0.1) * math.pi * 0.9) ** 0.8
        w = max(3, w)
        pts.append((cx - w, i))
    pts += [(cx - 4, L - 26), (cx - 4, L - 20)]
    n0 = len(pts)
    pts += [(cx + 4, L - 20), (cx + 4, L - 26)]
    for i in range(len(pts) - 1, -1, -1):
        x, y = pts[i]
        pts.append((cx + (cx - x), y))
    c.poly(pts, body)
    # belly
    for y in range(16, L - 30, 5):
        t = y / L
        w = max(2, int(9 * math.sin(t * math.pi)))
        c.rect(cx - w, y, w * 2, 2, belly)
    # dorsal
    c.poly([(cx - 3, 40), (cx, 20), (cx + 4, 44)], shade(body, -0.1))
    # pectorals
    c.poly([(cx - 6, 56), (cx - 26, 80), (cx - 7, 74)], shade(body, -0.12))
    c.poly([(cx + 6, 56), (cx + 26, 80), (cx + 7, 74)], shade(body, -0.12))
    # caudal
    c.poly([(cx, L - 24), (cx - 16, L - 6), (cx - 2, L - 14)], body)
    c.poly([(cx, L - 24), (cx + 12, L - 10), (cx + 3, L - 16)], shade(body, -0.1))
    # gills + eyes
    for x in (cx - 8, cx - 6, cx - 4):
        c.line(x, 34, x, 42, shade(body, -0.4))
    c.px(cx - 10, 22, (240, 240, 240, 255))
    c.px(cx - 10, 22, (16, 16, 20, 255)) if False else None
    c.px(cx + 10, 22, (240, 240, 240, 255))
    c.px(cx + 9, 22, (16, 16, 20, 255))
    c.outline(hexc("#141a20"))
    return c


def dolphin():
    W, L = 34, 92
    c = Canvas(W, L)
    cx = W // 2
    body = hexc("#5f7f9a")
    belly = hexc("#a8c0d0")
    pts = []
    for i in range(0, L - 20):
        t = i / (L - 20)
        w = (W * 0.5) * math.sin(min(1.0, t * 1.4 + 0.12) * math.pi * 0.92) ** 0.75
        w = max(2, w)
        pts.append((cx - w, i))
    pts += [(cx - 3, L - 20), (cx - 3, L - 16)]
    pts += [(cx + 3, L - 16), (cx + 3, L - 20)]
    for i in range(len(pts) - 1, -1, -1):
        x, y = pts[i]
        pts.append((cx + (cx - x), y))
    c.poly(pts, body)
    # beak
    c.rect(cx - 2, 0, 5, 12, shade(body, -0.1))
    # belly patch
    for y in range(14, L - 26, 4):
        t = y / L
        w = max(1, int(6 * math.sin(t * math.pi)))
        c.rect(cx - w, y, w * 2, 2, belly)
    # dorsal (curved)
    c.poly([(cx - 2, 38), (cx + 1, 24), (cx + 4, 42)], shade(body, -0.12))
    # pectorals
    c.poly([(cx - 5, 48), (cx - 18, 66), (cx - 5, 62)], shade(body, -0.14))
    c.poly([(cx + 5, 48), (cx + 18, 66), (cx + 5, 62)], shade(body, -0.14))
    # flukes
    c.poly([(cx, L - 18), (cx - 14, L - 6), (cx - 4, L - 8)], body)
    c.poly([(cx, L - 18), (cx + 14, L - 6), (cx + 4, L - 8)], body)
    c.px(cx - 6, 14, (16, 16, 20, 255))
    c.px(cx + 6, 14, (16, 16, 20, 255))
    c.outline(hexc("#141c26"))
    return c


def turtle():
    W, L = 64, 74
    c = Canvas(W, L)
    cx = W // 2
    shell = hexc("#4a7a4a")
    shell2 = hexc("#5f9a5a")
    skin = hexc("#7a9a6a")
    # flippers
    c.poly([(cx - 16, 24), (cx - 30, 10), (cx - 20, 34)], skin)
    c.poly([(cx + 16, 24), (cx + 30, 10), (cx + 20, 34)], skin)
    c.poly([(cx - 14, 52), (cx - 26, 66), (cx - 16, 60)], skin)
    c.poly([(cx + 14, 52), (cx + 26, 66), (cx + 16, 60)], skin)
    # head
    c.ellipse(cx - 8, 2, 16, 14, skin)
    c.px(cx - 4, 8, (16, 16, 20, 255))
    c.px(cx + 4, 8, (16, 16, 20, 255))
    # shell
    c.ellipse(cx - 22, 14, 44, 48, shell)
    c.ellipse(cx - 17, 18, 34, 40, shell2)
    # scutes
    c.ellipse(cx - 9, 26, 18, 20, shell)
    c.line(cx - 17, 38, cx + 17, 38, shade(shell, -0.3))
    c.line(cx - 15, 26, cx + 15, 26, shade(shell, -0.3))
    c.line(cx, 18, cx, 58, shade(shell, -0.3))
    for x, y in ((-8, 24), (8, 24), (-8, 44), (8, 44)):
        c.px(cx + x, y + 16, shade(shell2, 0.3))
    c.outline(hexc("#15221a"))
    return c


def squid_giant():
    W, L = 70, 130
    c = Canvas(W, L)
    cx = W // 2
    body = hexc("#8a4a5f")
    lite = hexc("#b86a80")
    # mantle (top)
    c.poly([(cx, 4), (cx + 22, 46), (cx + 14, 74), (cx - 14, 74), (cx - 22, 46)], body)
    c.poly([(cx - 4, 10), (cx + 10, 44), (cx + 4, 64), (cx - 8, 60)], lite)
    # fins
    c.poly([(cx - 20, 40), (cx - 34, 20), (cx - 18, 56)], shade(body, -0.12))
    c.poly([(cx + 20, 40), (cx + 34, 20), (cx + 18, 56)], shade(body, -0.12))
    # head + eyes
    c.ellipse(cx - 16, 70, 32, 20, shade(body, -0.1))
    c.ellipse(cx - 12, 74, 9, 9, hexc("#e8d57a"))
    c.ellipse(cx + 3, 74, 9, 9, hexc("#e8d57a"))
    c.px(cx - 9, 77, (16, 16, 20, 255))
    c.px(cx + 6, 77, (16, 16, 20, 255))
    # arms + tentacles
    for k in range(8):
        ang = -0.9 + k * 0.26
        x0 = cx + math.sin(ang) * 14
        length = 40 if k in (0, 7) else 32
        for i in range(length):
            t = i / length
            x = x0 + math.sin(ang) * i * 0.9 + math.sin(i * 0.4 + k) * 3
            y = 86 + i
            if y < L - 2:
                c.px(x, y, body if i % 3 else shade(body, -0.2))
    # two long tentacles with clubs
    for sx in (-1, 1):
        for i in range(44):
            x = cx + sx * (18 + math.sin(i * 0.25) * 5)
            y = 84 + i
            if y < L:
                c.px(x, y, shade(body, -0.1))
        c.ellipse(cx + sx * (18 + math.sin(43 * 0.25) * 5) - 3, L - 8, 7, 7, lite)
    c.outline(hexc("#2a141c"))
    return c


def jellyfish():
    W = 48
    c = Canvas(W, 60)
    col = hexc("#9a7fd8")
    c.ellipse(6, 6, 36, 26, col)
    c.ellipse(10, 9, 28, 16, shade(col, 0.3))
    c.ellipse(16, 12, 8, 6, (255, 255, 255, 160))
    for x in range(10, 40, 6):
        for i in range(26):
            xx = x + math.sin(i * 0.5 + x) * 3
            y = 30 + i
            if y < 58:
                c.px(xx, y, col if i % 2 else shade(col, -0.25))
    c.outline(hexc("#241a3a"))
    return c


def fish_school():
    c = Canvas(72, 48)
    for i in range(7):
        ox = (i * 11) % 60 + 4
        oy = (i * 17) % 34 + 6
        col = hexc("#9fc4d8") if i % 2 else hexc("#7fa8c9")
        # tiny fish facing right
        c.ellipse(ox, oy, 10, 6, col)
        c.poly([(ox, oy + 3), (ox - 4, oy), (ox - 4, oy + 6)], shade(col, -0.2))
        c.px(ox + 8, oy + 2, (20, 20, 26, 255))
    c.outline(hexc("#1c2833"))
    return c


def seabird(frame=0):
    c = Canvas(26, 20)
    col = hexc("#e8e4da")
    # top-down flying: wings spread
    if frame == 0:
        c.ellipse(9, 6, 8, 9, col)          # body
        c.poly([(9, 9), (0, 3 + 2), (2, 11)], col)   # left wing up
        c.poly([(17, 9), (25, 5), (24, 12)], col)
        c.poly([(10, 6), (13, 2), (14, 7)], shade(col, -0.2))
        c.rect(11, 14, 4, 5, shade(col, -0.15))  # tail
        c.px(12, 7, (20, 20, 26, 255))
    else:
        c.ellipse(9, 6, 8, 9, col)
        c.poly([(9, 9), (1, 13), (3, 5)], col)
        c.poly([(17, 9), (24, 14), (22, 6)], col)
        c.rect(11, 14, 4, 5, shade(col, -0.15))
        c.px(12, 7, (20, 20, 26, 255))
    c.outline(hexc("#2a2a33"))
    return c


def serpent(kind="head"):
    if kind == "head":
        W, L = 70, 90
        c = Canvas(W, L)
        cx = W // 2
        body = hexc("#3f7a6b")
        lite = hexc("#54a08c")
        # hooded head rising
        c.ellipse(cx - 24, 8, 48, 44, body)
        c.ellipse(cx - 16, 14, 32, 30, lite)
        # snout
        c.ellipse(cx - 12, 40, 24, 26, body)
        c.rect(cx - 8, 58, 16, 8, shade(body, -0.2))
        # eyes
        c.ellipse(cx - 14, 24, 9, 9, hexc("#e8d57a"))
        c.ellipse(cx + 5, 24, 9, 9, hexc("#e8d57a"))
        c.rect(cx - 11, 26, 4, 5, (16, 16, 20, 255))
        c.rect(cx + 7, 26, 4, 5, (16, 16, 20, 255))
        # fangs
        c.poly([(cx - 6, 66), (cx - 4, 74), (cx - 2, 66)], (240, 240, 230, 255))
        c.poly([(cx + 2, 66), (cx + 4, 74), (cx + 6, 66)], (240, 240, 230, 255))
        # neck scales
        for i in range(6):
            c.ellipse(cx - 10 + (i % 2) * 8, 66 + i * 4, 12, 5, shade(body, -0.15 if i % 2 else 0.1))
        c.outline(hexc("#12241f"))
        return c
    else:  # body segment
        W, L = 56, 64
        c = Canvas(W, L)
        cx = W // 2
        body = hexc("#3f7a6b")
        lite = hexc("#54a08c")
        for i in range(L):
            t = i / L
            w = 22 + int(4 * math.sin(t * math.pi * 2))
            c.rect(cx - w, i, w * 2, 1, body)
        for i in range(0, L, 8):
            c.ellipse(cx - 16, i, 32, 8, lite)
            c.ellipse(cx - 10, i + 2, 20, 4, shade(lite, 0.2))
        # dorsal fin
        for i in range(0, L, 12):
            c.poly([(cx - 4, i), (cx, i - 8), (cx + 4, i)], shade(body, -0.25))
        c.outline(hexc("#12241f"))
        return c


def kraken_maw():
    W = 160
    c = Canvas(W, W)
    cx = W // 2
    body = hexc("#6b3a4f")
    lite = hexc("#8a4f66")
    # ring of tentacles around central maw
    c.ellipse(cx - 50, cx - 50, 100, 100, shade(body, -0.3))
    c.ellipse(cx - 34, cx - 34, 68, 68, hexc("#1a0f16"))
    # teeth ring
    for a in range(12):
        ang = a * math.pi / 6
        x = cx + math.cos(ang) * 33
        y = cx + math.sin(ang) * 33
        c.poly([(x, y),
                (x + math.cos(ang + 0.25) * 16, y + math.sin(ang + 0.25) * 16),
                (x + math.cos(ang - 0.25) * 16, y + math.sin(ang - 0.25) * 16)],
               (235, 232, 220, 255))
    # tentacles radiating
    for a in range(9):
        ang = a * math.pi * 2 / 9 + 0.3
        for i in range(40):
            t = i / 40
            r = 46 + i * 1.6
            wob = math.sin(i * 0.3 + a) * 8 * t
            x = cx + math.cos(ang) * r + math.cos(ang + math.pi / 2) * wob
            y = cx + math.sin(ang) * r + math.sin(ang + math.pi / 2) * wob
            w = max(2, int(9 * (1 - t) + 2))
            if 0 <= x < W and 0 <= y < W:
                c.ellipse(x - w, y - w, w * 2, w * 2, body if i % 4 else lite)
            # suckers
            if i % 5 == 0 and 0 <= x < W and 0 <= y < W:
                c.px(x, y, shade(lite, 0.35))
    c.outline(hexc("#160a10"))
    return c


def crab_giant():
    W, L = 120, 96
    c = Canvas(W, L)
    cx = W // 2
    body = hexc("#a8442f")
    lite = hexc("#c95a3a")
    # legs
    for sx in (-1, 1):
        for k in range(4):
            y0 = 40 + k * 9
            x0 = cx + sx * 34
            for i in range(22):
                t = i / 22
                x = x0 + sx * (i * 1.1)
                y = y0 + int(math.sin(t * 2.4) * (18 + k * 2)) - 8
                if 0 <= x < W and 0 <= y < L:
                    c.px(x, y, body)
                    c.px(x, y + 1, shade(body, -0.3))
    # claws
    for sx in (-1, 1):
        ax = cx + sx * 44
        c.ellipse(ax - 14, 6, 26, 22, body)
        c.poly([(ax - 10 if sx < 0 else ax + 10, 10),
                (ax + sx * 22, 0), (ax + sx * 18, 14)], lite)
        c.rect(ax - 8, 4, 16, 6, shade(body, -0.25))
    # shell
    c.ellipse(cx - 42, 24, 84, 62, body)
    c.ellipse(cx - 34, 30, 68, 48, lite)
    c.ellipse(cx - 24, 38, 48, 32, shade(lite, 0.18))
    # spikes
    for x in range(cx - 36, cx + 37, 12):
        c.poly([(x, 26), (x + 4, 18), (x + 8, 26)], shade(body, -0.2))
    # eyes on stalks
    for sx in (-1, 1):
        c.rect(cx + sx * 14 - 1, 16, 3, 12, body)
        c.ellipse(cx + sx * 14 - 4, 10, 9, 9, hexc("#e8d57a"))
        c.px(cx + sx * 14 - 1, 13, (16, 16, 20, 255))
    c.outline(hexc("#2a1210"))
    return c


# ------------------------------------------------------------------ VFX

def fx_splash(frame=0):
    c = Canvas(36, 30)
    col = (235, 245, 250, 255)
    if frame == 0:
        c.ellipse(8, 18, 20, 8, col)
        for x, y in ((10, 14), (24, 13), (17, 10)):
            c.px(x, y, col)
    elif frame == 1:
        c.ellipse(4, 14, 28, 12, col)
        for x, y in ((6, 8), (28, 7), (17, 4), (10, 5), (24, 10)):
            c.px(x, y, col)
        c.ellipse(10, 17, 16, 6, (200, 225, 235, 255))
    else:
        for x, y in ((4, 12), (12, 6), (20, 4), (28, 9), (32, 16), (8, 20), (24, 19), (16, 14)):
            c.px(x, y, col)
            c.px(x + 1, y, (200, 225, 235, 255))
    return c


def fx_smoke(frame=0):
    c = Canvas(30, 30)
    base = (120, 118, 124, 190)
    r = 7 + frame * 3
    c.ellipse(15 - r, 15 - r, r * 2, r * 2, base)
    c.ellipse(15 - r + 3, 15 - r + 2, r, r, (150, 148, 154, 170))
    c.ellipse(6, 6, 8, 8, (90, 88, 96, 160))
    return c


def fx_sparkle():
    c = Canvas(20, 20)
    col = (255, 240, 170, 255)
    c.line(10, 1, 10, 19, col, 2)
    c.line(1, 10, 19, 10, col, 2)
    c.line(4, 4, 16, 16, (255, 255, 255, 200))
    c.line(16, 4, 4, 16, (255, 255, 255, 200))
    c.px(10, 10, (255, 255, 255, 255))
    return c


def fx_bubble():
    c = Canvas(12, 12)
    c.ellipse(1, 1, 10, 10, (180, 220, 240, 110))
    c.ellipse(2, 2, 8, 8, (210, 240, 255, 150))
    c.px(4, 4, (255, 255, 255, 255))
    c.px(3, 5, (255, 255, 255, 220))
    return c


def fx_cannonball():
    c = Canvas(14, 14)
    c.ellipse(1, 1, 12, 12, (28, 26, 32, 255))
    c.ellipse(3, 3, 7, 7, (58, 56, 64, 255))
    c.px(4, 4, (90, 88, 98, 255))
    return c


def fx_exclaim():
    c = Canvas(14, 24)
    col = (255, 230, 90, 255)
    c.rrect(4, 2, 6, 14, 3, col)
    c.rect(4, 18, 6, 5, col)
    c.outline((30, 24, 10, 255))
    return c


def fx_wake():
    c = Canvas(40, 26)
    for i in range(10):
        t = i / 10
        x = 4 + i * 3
        y = 13 + int(math.sin(i) * 3 * (1 - t))
        r = int(9 * (1 - t) + 2)
        c.ellipse(x - r // 2, y - r // 3, r, int(r * 0.7), (235, 245, 250, int(200 * (1 - t))))
    return c


def fx_ripples():
    c = Canvas(64, 40)
    for r, a in ((28, 90), (20, 140), (12, 190)):
        c.d.ellipse([32 - r, 20 - r * 0.55, 32 + r, 20 + r * 0.55],
                    outline=(235, 245, 250, a) , width=2)
    return c


def fx_dive_marker():
    c = Canvas(32, 44)
    col = hexc("#7fd8c8")
    c.d.ellipse([4, 4, 28, 28], outline=col + (255,), width=3)
    c.poly([(16, 12), (23, 22), (16, 19), (9, 22)], col)
    c.rect(14, 30, 4, 10, col)
    c.outline(hexc("#0f2a26"))
    return c


def fx_treasure_marker():
    c = Canvas(36, 36)
    c.line(4, 4, 32, 32, hexc("#b3402a"), 4)
    c.line(32, 4, 4, 32, hexc("#b3402a"), 4)
    c.line(4, 4, 32, 32, hexc("#e87a6a"), 2)
    c.outline(hexc("#3a1410"))
    return c


CREATURES = {
    "whale_blue": lambda: whale("blue"),
    "whale_sperm": lambda: whale("sperm"),
    "whale_right": lambda: whale("right"),
    "shark": shark,
    "dolphin": dolphin,
    "turtle": turtle,
    "squid_giant": squid_giant,
    "jellyfish": jellyfish,
    "fish_school": fish_school,
    "seabird": lambda: seabird(0),
    "seabird_fly": lambda: seabird(1),
    "serpent_head": lambda: serpent("head"),
    "serpent_seg": lambda: serpent("seg"),
    "kraken_maw": kraken_maw,
    "crab_giant": crab_giant,
}

FX = {
    "splash0": lambda: fx_splash(0),
    "splash1": lambda: fx_splash(1),
    "splash2": lambda: fx_splash(2),
    "smoke0": lambda: fx_smoke(0),
    "smoke1": lambda: fx_smoke(1),
    "smoke2": lambda: fx_smoke(2),
    "sparkle": fx_sparkle,
    "bubble": fx_bubble,
    "cannonball": fx_cannonball,
    "exclaim": fx_exclaim,
    "wake": fx_wake,
    "ripples": fx_ripples,
    "dive_marker": fx_dive_marker,
    "treasure_marker": fx_treasure_marker,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for name, fn in CREATURES.items():
        fn().save(os.path.join(OUT, f"{name}.png"))
        n += 1
    for name, fn in FX.items():
        fn().save(os.path.join(OUT, f"fx_{name}.png"))
        n += 1
    print(f"creatures+fx: {n} written")


if __name__ == "__main__":
    main()
