"""UI textures: 9-patch panels, buttons, bars, parchment map."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc, mix, shade  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
WOOD = hexc("#6b4a2c")
WOOD_D = hexc("#4a3320")
WOOD_L = hexc("#8f6a3e")


def panel_wood(size=64, border=14, inner=hexc("#2e2433")):
    c = Canvas(size, size, inner)
    # plank border
    for i in range(border):
        col = WOOD_L if i % 5 == 0 else (WOOD if i % 2 == 0 else WOOD_D)
        c.rect(i, i, size - 2 * i, 1, col)
        c.rect(i, size - i - 1, size - 2 * i, 1, col)
        c.rect(i, i, 1, size - 2 * i, col)
        c.rect(size - i - 1, i, 1, size - 2 * i, col)
    # corner nails
    for cx, cy in ((border - 4, border - 4), (size - border + 3, border - 4),
                   (border - 4, size - border + 3), (size - border + 3, size - border + 3)):
        c.ellipse(cx - 2, cy - 2, 5, 5, hexc("#2a2420"))
        c.px(cx - 1, cy - 1, hexc("#8a857c"))
    # inner shadow
    for i in range(3):
        c.rect(border + i, border + i, size - 2 * (border + i), 1, (0, 0, 0, 60 + i * 30))
    # subtle plank lines on border
    for y in range(0, size, 8):
        c.line(0, y, border, y, shade(WOOD_D, -0.2))
        c.line(size - border, y, size, y, shade(WOOD_D, -0.2))
    return c


def panel_parchment(size=64, border=12):
    base = hexc("#d8c9a3")
    c = Canvas(size, size, base)
    rng = random.Random(3)
    # stains
    for _ in range(14):
        x, y = rng.randint(0, size - 1), rng.randint(0, size - 1)
        r = rng.randint(3, 9)
        col = shade(base, rng.uniform(-0.14, -0.05))
        c.ellipse(x - r, y - r, r * 2, r * 2, col + (70,))
    # border
    for i in range(3):
        c.rect(i, i, size - 2 * i, 1, shade(base, -0.35))
        c.rect(i, size - i - 1, size - 2 * i, 1, shade(base, -0.35))
        c.rect(i, i, 1, size - 2 * i, shade(base, -0.35))
        c.rect(size - i - 1, i, 1, size - 2 * i, shade(base, -0.35))
    # double rule
    c.rect(border, border, size - 2 * border, 1, hexc("#6b5a3e"))
    c.rect(border, size - border, size - 2 * border, 1, hexc("#6b5a3e"))
    return c


def panel_dark(size=64, border=10):
    inner = hexc("#1a2029")
    c = Canvas(size, size, inner)
    for i in range(border):
        col = hexc("#3a4a5a") if i % 4 else hexc("#4a5f72")
        c.rect(i, i, size - 2 * i, 1, col)
        c.rect(i, size - i - 1, size - 2 * i, 1, col)
        c.rect(i, i, 1, size - 2 * i, col)
        c.rect(size - i - 1, i, 1, size - 2 * i, col)
    for i in range(2):
        c.rect(border + i, border + i, size - 2 * (border + i), 1, (0, 0, 0, 70))
    return c


def button(state="normal"):
    w, h = 56, 34
    if state == "normal":
        base = hexc("#6b4a2c")
        edge = hexc("#8f6a3e")
        txt_area = hexc("#5a3f25")
    elif state == "hover":
        base = hexc("#7f5a35")
        edge = hexc("#a8813f")
        txt_area = hexc("#6b4a2c")
    else:
        base = hexc("#4a3320")
        edge = hexc("#5a3f25")
        txt_area = hexc("#3d2a1a")
    c = Canvas(w, h, txt_area)
    # bevel
    c.rect(0, 0, w, 2, edge)
    c.rect(0, 0, 2, h, edge)
    c.rect(0, h - 2, w, 2, shade(base, -0.5))
    c.rect(w - 2, 0, 2, h, shade(base, -0.5))
    # frame line
    c.rect(3, 3, w - 6, 1, shade(base, 0.25))
    c.rect(3, h - 4, w - 6, 1, shade(base, -0.35))
    # corner accents
    for cx, cy in ((5, 5), (w - 8, 5), (5, h - 8), (w - 8, h - 8)):
        c.ellipse(cx, cy, 4, 4, edge if state != "pressed" else shade(base, -0.3))
    return c


def slot(selected=False):
    s = 36
    c = Canvas(s, s, hexc("#241f2b"))
    # inset bevel
    c.rect(0, 0, s, 2, (0, 0, 0, 120))
    c.rect(0, 0, 2, s, (0, 0, 0, 120))
    c.rect(0, s - 2, s, 2, hexc("#3a3444"))
    c.rect(s - 2, 0, 2, s, hexc("#3a3444"))
    if selected:
        for i in range(2):
            c.rect(i, i, s - 2 * i, 1, hexc("#e8b93c"))
            c.rect(i, s - i - 1, s - 2 * i, 1, hexc("#e8b93c"))
            c.rect(i, i, 1, s - 2 * i, hexc("#e8b93c"))
            c.rect(s - i - 1, i, 1, s - 2 * i, hexc("#e8b93c"))
    return c


def bar_frame(w=140, h=18):
    c = Canvas(w, h, (0, 0, 0, 0))
    # wooden frame with inset
    c.rect(0, 0, w, h, WOOD_D)
    c.rect(1, 1, w - 2, 2, WOOD_L)
    c.rect(1, h - 3, w - 2, 2, shade(WOOD_D, -0.3))
    c.rect(3, 3, w - 6, h - 6, (10, 8, 12, 235))
    for cx in (4, w - 8):
        c.ellipse(cx, h // 2 - 2, 5, 5, hexc("#2a2420"))
    return c


def bar_fill(color, w=120, h=10):
    c = Canvas(w, h, color)
    c.rect(0, 0, w, 2, shade(color, 0.35))
    c.rect(0, h - 2, w, 2, shade(color, -0.3))
    # ticks
    for x in range(0, w, 10):
        c.rect(x, 0, 1, h, shade(color, -0.18))
    return c


def dialog_frame(size=64, border=14):
    c = panel_wood(size, border, inner=hexc("#20242e"))
    return c


def parchment_map(w=520, h=360):
    base = hexc("#d3c39c")
    c = Canvas(w, h, base)
    rng = random.Random(11)
    # age stains
    for _ in range(60):
        x, y = rng.randint(0, w - 1), rng.randint(0, h - 1)
        r = rng.randint(6, 30)
        c.ellipse(x - r, y - r, r * 2, r * 2, shade(base, rng.uniform(-0.16, -0.04)) + (60,))
    # burnt/torn edges: nibble corners transparent
    for _ in range(260):
        side = rng.randint(0, 3)
        if side == 0:
            x, y = rng.randint(0, w - 1), rng.randint(0, rng.randint(0, 14))
        elif side == 1:
            x, y = rng.randint(0, w - 1), h - 1 - rng.randint(0, rng.randint(0, 14))
        elif side == 2:
            x, y = rng.randint(0, rng.randint(0, 14)), rng.randint(0, h - 1)
        else:
            x, y = w - 1 - rng.randint(0, rng.randint(0, 14)), rng.randint(0, h - 1)
        r = rng.randint(2, 6)
        c.ellipse(x - r, y - r, r * 2, r * 2, (0, 0, 0, 0))
    # border rule
    c.rect(16, 16, w - 32, 2, hexc("#6b5a3e"))
    c.rect(16, h - 18, w - 32, 2, hexc("#6b5a3e"))
    c.rect(16, 16, 2, h - 32, hexc("#6b5a3e"))
    c.rect(w - 18, 16, 2, h - 32, hexc("#6b5a3e"))
    # compass rose bottom-right
    cx0, cy0, R = w - 70, h - 66, 34
    col = hexc("#6b4a2c")
    for a in range(8):
        ang = a * math.pi / 4
        x1 = cx0 + math.cos(ang) * R
        y1 = cy0 + math.sin(ang) * R
        wdt = 5 if a % 2 == 0 else 3
        c.poly([(cx0, cy0),
                (cx0 + math.cos(ang - 0.12) * R, cy0 + math.sin(ang - 0.12) * R),
                (cx0 + math.cos(ang + 0.12) * R, cy0 + math.sin(ang + 0.12) * R)], col) if a % 2 == 0 else None
        c.line(cx0, cy0, x1, y1, col, 2)
    c.d.ellipse([cx0 - R, cy0 - R, cx0 + R, cy0 + R], outline=col + (255,), width=2)
    c.d.ellipse([cx0 - R + 6, cy0 - R + 6, cx0 + R - 6, cy0 + R - 6], outline=col + (160,), width=1)
    c.poly([(cx0, cy0 - R), (cx0 + 5, cy0), (cx0, cy0 + 5), (cx0 - 5, cy0)], hexc("#b3402a"))
    # N marker
    c.rect(cx0 - 3, cy0 - R - 14, 7, 10, col)
    # decorative wave scribbles
    for wy in range(40, h - 40, 46):
        for seg in range(0, w - 120, 26):
            x = 30 + seg
            if rng.random() < 0.24:
                c.d.arc([x, wy, x + 22, wy + 10], 200, 340, fill=hexc("#8a7a5e") + (180,), width=2)
    return c


def divider():
    c = Canvas(240, 14, (0, 0, 0, 0))
    col = hexc("#c1a86a")
    c.line(0, 7, 240, 7, shade(col, -0.3), 1)
    # diamond center
    c.poly([(120, 1), (127, 7), (120, 13), (113, 7)], col)
    c.poly([(96, 5), (104, 7), (96, 9)], col)
    c.poly([(144, 5), (136, 7), (144, 9)], col)
    c.px(80, 7, col)
    c.px(160, 7, col)
    return c


def logo(w=760, h=140):
    # decorative banner for the title (text drawn in-engine over it)
    c = Canvas(w, h, (0, 0, 0, 0))
    col = hexc("#6b4a2c")
    # rope-like top/bottom rules
    for x in range(0, w, 8):
        c.d.arc([x, 8, x + 8, 16], 0, 180, fill=col + (255,), width=3)
        c.d.arc([x, h - 16, x + 8, h - 8], 180, 360, fill=col + (255,), width=3)
    # side anchors
    for sx in (26, w - 42):
        c.rect(sx + 8, 40, 5, 44, col)
        c.rect(sx + 2, 46, 17, 5, col)
        c.d.arc([sx, 66, sx + 21, 92], 200, 340, fill=col + (255,), width=4)
        c.ellipse(sx + 6, 32, 13, 13, col)
        c.ellipse(sx + 9, 35, 7, 7, (0, 0, 0, 0))
    # center ornament
    c.poly([(w // 2, 18), (w // 2 + 12, 30), (w // 2, 42), (w // 2 - 12, 30)], hexc("#8f6a3e"))
    c.poly([(w // 2, 98), (w // 2 + 12, 110), (w // 2, 122), (w // 2 - 12, 110)], hexc("#8f6a3e"))
    return c


def tooltip_frame(size=48, border=8):
    c = Canvas(size, size, hexc("#241f2b"))
    for i in range(border):
        col = hexc("#c1a86a") if i < 2 else hexc("#6b5a3e")
        c.rect(i, i, size - 2 * i, 1, col)
        c.rect(i, size - i - 1, size - 2 * i, 1, col)
        c.rect(i, i, 1, size - 2 * i, col)
        c.rect(size - i - 1, i, 1, size - 2 * i, col)
    return c


TEXTURES = {
    "ui_panel_wood": panel_wood,
    "ui_panel_parchment": panel_parchment,
    "ui_panel_dark": panel_dark,
    "ui_dialog": dialog_frame,
    "ui_btn_normal": lambda: button("normal"),
    "ui_btn_hover": lambda: button("hover"),
    "ui_btn_pressed": lambda: button("pressed"),
    "ui_slot": slot,
    "ui_slot_sel": lambda: slot(True),
    "ui_bar_frame": bar_frame,
    "ui_tooltip": tooltip_frame,
    "ui_divider": divider,
    "ui_logo": logo,
    "ui_map_bg": parchment_map,
    "ui_fill_red": lambda: bar_fill(hexc("#b3402a")),
    "ui_fill_green": lambda: bar_fill(hexc("#4f9a58")),
    "ui_fill_blue": lambda: bar_fill(hexc("#4f83c9")),
    "ui_fill_gold": lambda: bar_fill(hexc("#e8b93c")),
    "ui_fill_cyan": lambda: bar_fill(hexc("#5ac8d8")),
    "ui_fill_white": lambda: bar_fill(hexc("#d8d2c4")),
    "ui_fill_purple": lambda: bar_fill(hexc("#8a5ad8")),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in TEXTURES.items():
        fn().save(os.path.join(OUT, f"{name}.png"))
    print(f"ui: {len(TEXTURES)} textures written")


if __name__ == "__main__":
    main()
