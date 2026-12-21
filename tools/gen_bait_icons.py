"""Bait icons: worm, grub, shiny, blood, squid — 24x24 to match the icon set."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
S = 24


def worm(c: Canvas):
    pts = [(4, 16), (8, 11), (13, 14), (17, 9), (20, 12)]
    for i in range(len(pts) - 1):
        c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], hexc("#c76a5c"), 3)
    for i in range(len(pts) - 1):
        c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], hexc("#e08a7a"), 1)
    c.px(20, 11, hexc("#f0b0a4"))
    for x, y in [(5, 20), (10, 21), (16, 20)]:
        c.px(x, y, hexc("#6b5b3a"))


def grub(c: Canvas):
    # C-shaped pale grub
    for t in range(0, 300, 5):
        a = math.radians(t)
        x = 12 + int(6.5 * math.cos(a))
        y = 12 + int(5.5 * math.sin(a))
        c.px(x, y, hexc("#efe6c4"))
        c.px(x, y + 1, hexc("#d8c99a"))
    c.px(17, 8, hexc("#3a3128"))   # head
    c.px(18, 7, hexc("#5a4c3a"))
    c.px(16, 9, hexc("#8a7a5a"))


def shiny(c: Canvas):
    # glittering lure: silver hook + sparkle
    c.line(9, 18, 9, 8, hexc("#c9d4dc"), 2)
    c.line(9, 8, 13, 6, hexc("#c9d4dc"), 2)
    c.line(13, 6, 14, 10, hexc("#9fb0bc"), 2)
    cx, cy = 15, 15
    c.line(cx - 4, cy, cx + 4, cy, hexc("#fff2a8"), 1)
    c.line(cx, cy - 4, cx, cy + 4, hexc("#fff2a8"), 1)
    c.line(cx - 2, cy - 2, cx + 2, cy + 2, hexc("#ffe066"), 1)
    c.px(cx, cy, (255, 255, 255))


def blood(c: Canvas):
    c.poly([(12, 4), (17, 12), (15, 18), (9, 18), (7, 12)], hexc("#b0202a"))
    c.poly([(12, 6), (15, 12), (13, 16), (10, 16)], hexc("#d63a3a"))
    c.px(11, 10, hexc("#f08a8a"))
    c.px(18, 20, hexc("#7c141c"))


def squid(c: Canvas):
    c.poly([(12, 3), (16, 9), (15, 14), (9, 14), (8, 9)], hexc("#c98fae"))
    c.poly([(12, 5), (14, 9), (13, 12), (10, 12)], hexc("#e0aecb"))
    c.px(10, 9, hexc("#2e2418"))
    c.px(14, 9, hexc("#2e2418"))
    for x in range(9, 16, 2):
        c.line(x, 14, x - 1, 19, hexc("#b0749a"), 1)
    c.px(7, 6, hexc("#a86a92"))
    c.px(17, 6, hexc("#a86a92"))


def main():
    made = 0
    for name, fn in [("worm", worm), ("grub", grub), ("shiny", shiny), ("blood", blood), ("squid", squid)]:
        c = Canvas(S, S, (0, 0, 0, 0))
        fn(c)
        c.outline((30, 24, 32), 200)
        c.save(os.path.join(OUT, f"item_{name}.png"))
        made += 1
    print(f"bait icons: {made} written")


if __name__ == "__main__":
    main()
