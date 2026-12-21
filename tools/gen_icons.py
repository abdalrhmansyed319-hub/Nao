"""Generate fish icons, item icons and HUD icons (all ~24px)."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc, mix, shade  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
EYE = hexc("#141018")


def fish_base(c, body_col, tail_col, cx=11, cy=12, rx=8, ry=5):
    # tail (left, forked)
    c.poly([(cx - rx + 1, cy), (cx - rx - 5, cy - 5), (cx - rx - 3, cy),
            (cx - rx - 5, cy + 5)], tail_col)
    # body
    c.ellipse(cx - rx, cy - ry, rx * 2, ry * 2 + 1, body_col)
    # belly highlight
    c.ellipse(cx - rx + 2, cy - ry + 1, rx * 2 - 5, ry - 1, shade(body_col, 0.22))
    # top shade
    for x in range(cx - rx + 1, cx + rx):
        c.px(x, cy - ry + 1, shade(body_col, -0.2))
    # fins
    c.poly([(cx - 1, cy - ry), (cx + 2, cy - ry - 4), (cx + 4, cy - ry)], shade(body_col, -0.15))
    c.poly([(cx - 1, cy + ry - 1), (cx + 2, cy + ry + 3), (cx + 4, cy + ry - 1)], shade(tail_col, -0.1))
    # eye
    c.px(cx + rx - 3, cy - 1, (255, 255, 255, 255))
    c.px(cx + rx - 3, cy - 1, EYE) if False else None
    c.px(cx + rx - 2, cy - 1, EYE)
    # mouth
    c.px(cx + rx, cy + 1, shade(body_col, -0.4))


def fi_round(body, tail):
    c = Canvas(24, 24)
    fish_base(c, body, tail, rx=8, ry=6)
    return c


def fi_long(body, tail):
    c = Canvas(24, 24)
    fish_base(c, body, tail, cx=12, cy=12, rx=9, ry=4)
    # stripes
    for x in (7, 11, 15):
        c.line(x, 8, x - 1, 16, shade(body, -0.3))
    return c


def fi_bill(body, tail):
    c = Canvas(24, 24)
    fish_base(c, body, tail, cx=10, cy=13, rx=8, ry=5)
    # bill
    c.line(18, 13, 23, 11, shade(body, -0.2), 2)
    # big dorsal sail
    c.poly([(5, 8), (9, 2), (15, 7)], shade(body, 0.15))
    c.poly([(5, 8), (9, 3), (9, 8)], shade(body, -0.1))
    return c


def fi_eel(body, tail):
    c = Canvas(24, 24)
    import math
    for i in range(18):
        x = 3 + i
        y = 12 + int(math.sin(i * 0.55) * 5)
        c.rect(x, y - 2, 2, 5, body)
        c.px(x, y - 2, shade(body, 0.25))
    # head
    c.ellipse(17, 8, 6, 6, body)
    c.px(21, 10, (255, 255, 255, 255))
    c.px(22, 10, EYE)
    c.poly([(3, 12), (0, 8), (1, 14)], tail)
    return c


def fi_flat(body, tail):
    c = Canvas(24, 24)
    # ray / flatfish diamond
    c.poly([(2, 12), (11, 4), (21, 11), (12, 20)], body)
    c.poly([(4, 12), (11, 6), (18, 11), (12, 17)], shade(body, 0.2))
    c.line(12, 20, 20, 23, shade(body, -0.2), 2)  # tail
    c.px(9, 10, (255, 255, 255, 255))
    c.px(9, 10, EYE) if False else None
    c.px(10, 10, EYE)
    c.px(14, 10, EYE)
    # spots
    for x, y in ((8, 14), (13, 13), (16, 9)):
        c.px(x, y, shade(body, -0.35))
    return c


def fi_squid(body, tail):
    c = Canvas(24, 24)
    # mantle
    c.poly([(6, 3), (16, 3), (19, 12), (11, 17), (3, 12)], body)
    c.poly([(8, 4), (14, 4), (16, 10), (11, 14), (6, 10)], shade(body, 0.22))
    # tentacles
    import math
    for k in range(5):
        x0 = 5 + k * 3
        for i in range(7):
            x = x0 + int(math.sin(i * 0.7 + k) * 2)
            y = 15 + i
            c.px(x, y, body if i % 2 else shade(body, -0.2))
    c.px(9, 7, (255, 255, 255, 255))
    c.px(9, 7, EYE)
    c.px(13, 7, EYE)
    return c


def fi_puffer(body, tail):
    c = Canvas(24, 24)
    # spikes
    import math
    for a in range(12):
        ang = a * math.pi / 6
        x = 12 + math.cos(ang) * 10
        y = 12 + math.sin(ang) * 9
        c.line(12 + math.cos(ang) * 7, 12 + math.sin(ang) * 6, x, y, shade(body, -0.3))
    c.ellipse(4, 5, 16, 14, body)
    c.ellipse(6, 7, 11, 8, shade(body, 0.2))
    c.poly([(4, 12), (0, 9), (1, 15)], tail)
    c.px(16, 10, (255, 255, 255, 255))
    c.px(17, 10, EYE)
    c.px(19, 13, shade(body, -0.4))
    return c


def fi_crab(body, tail):
    c = Canvas(24, 24)
    # legs
    for sx in (-1, 1):
        for k in range(3):
            x = 12 + sx * (7 + k)
            y = 12 + k * 3 - 3
            c.line(12 + sx * 6, 12, x + sx * 3, y + 3, body, 2)
    # claws
    c.ellipse(2, 4, 7, 6, body)
    c.ellipse(16, 4, 7, 6, body)
    c.rect(4, 3, 3, 2, shade(body, 0.3))
    c.rect(18, 3, 3, 2, shade(body, 0.3))
    # shell
    c.ellipse(5, 8, 15, 12, body)
    c.ellipse(7, 10, 11, 7, shade(body, 0.22))
    c.px(9, 11, EYE)
    c.px(15, 11, EYE)
    return c


def fi_clam(body, tail):
    c = Canvas(24, 24)
    c.ellipse(3, 6, 18, 13, body)
    for i in range(6):
        ang = -1.2 + i * 0.45
        c.line(12, 18, 12 + int(math_cos(ang) * 9), 18 + int(math_sin(ang) * 8), shade(body, -0.25))
    c.rect(3, 15, 18, 4, shade(body, -0.35))
    c.ellipse(6, 8, 12, 6, shade(body, 0.25))
    return c


def math_cos(a):
    import math
    return math.cos(a)


def math_sin(a):
    import math
    return math.sin(a)


def fi_shark(body, tail):
    c = Canvas(24, 24)
    c.poly([(2, 13), (8, 9), (18, 9), (23, 12), (18, 15), (8, 15)], body)
    c.poly([(3, 13), (8, 11), (18, 11), (22, 12), (18, 13), (8, 13)], shade(body, 0.3))  # belly
    c.poly([(9, 9), (12, 3), (15, 9)], shade(body, -0.15))  # dorsal
    c.poly([(2, 13), (-1, 8), (0, 14)], tail)  # caudal — clipped; use left tail
    c.poly([(3, 12), (0, 7), (1, 13)], tail)
    c.poly([(3, 14), (0, 18), (1, 14)], tail)
    c.poly([(12, 15), (15, 19), (17, 15)], shade(body, -0.1))  # pectoral
    c.px(19, 11, (255, 255, 255, 255))
    c.px(20, 11, EYE)
    # gills
    for x in (15, 16, 17):
        c.px(x, 13, shade(body, -0.4))
    return c


def fi_flying(body, tail):
    c = Canvas(24, 24)
    fish_base(c, body, tail, cx=12, cy=14, rx=8, ry=4)
    # wings
    c.poly([(8, 12), (3, 4), (13, 10)], shade(body, 0.35))
    c.poly([(8, 12), (4, 6), (12, 11)], shade(body, 0.15))
    return c


def fi_angler(body, tail):
    c = Canvas(24, 24)
    c.ellipse(4, 9, 16, 13, body)
    c.ellipse(6, 13, 11, 7, shade(body, 0.18))
    # jaw + teeth
    c.rect(6, 19, 13, 3, shade(body, -0.4))
    for x in range(7, 18, 3):
        c.poly([(x, 19), (x + 1, 21), (x + 2, 19)], (235, 232, 220, 255))
    # lure
    c.line(12, 9, 16, 2, shade(body, -0.2))
    c.ellipse(15, 0, 6, 6, hexc("#ffe9a3"))
    c.px(17, 2, (255, 255, 255, 255))
    c.px(9, 14, (255, 255, 255, 255))
    c.px(10, 14, EYE)
    c.poly([(4, 14), (0, 11), (1, 17)], tail)
    return c


FISH_SHAPE = {
    # id: (fn, body, tail)
    "bluegill": (fi_round, hexc("#5a8ad8"), hexc("#3a5fa8")),
    "sandy_snapper": (fi_round, hexc("#d8944f"), hexc("#b3702f")),
    "ribbon_eel": (fi_eel, hexc("#4a5ad8"), hexc("#2f3aa8")),
    "parrot_wrasse": (fi_round, hexc("#3db88a"), hexc("#e8a04f")),
    "butterfly_perch": (fi_round, hexc("#e88a4f"), hexc("#5a7ad8")),
    "coral_trout": (fi_round, hexc("#d8575f"), hexc("#a83a44")),
    "lionfish": (fi_puffer, hexc("#d87a4f"), hexc("#b34a3a")),
    "mackerel": (fi_long, hexc("#7fa8c9"), hexc("#4f7a9a")),
    "yellowfin": (fi_long, hexc("#4f7ac9"), hexc("#e8c84a")),
    "barracuda": (fi_long, hexc("#9aa8b3"), hexc("#6b7a86")),
    "mahi": (fi_round, hexc("#3db8a0"), hexc("#4f7ad8")),
    "tarpon": (fi_long, hexc("#b8c4cc"), hexc("#8a98a2")),
    "grouper": (fi_round, hexc("#7a6a4f"), hexc("#5a4c38")),
    "albacore": (fi_long, hexc("#5a7ab8"), hexc("#3a548a")),
    "flying_fish": (fi_flying, hexc("#7fb5d8"), hexc("#4f83ab")),
    "storm_herring": (fi_long, hexc("#8a94a8"), hexc("#5a6478")),
    "wolf_fish": (fi_round, hexc("#6b5a7a"), hexc("#4a3f5a")),
    "arctic_char": (fi_round, hexc("#c9a8b8"), hexc("#8a6a7a")),
    "polar_cod": (fi_long, hexc("#a8bcc9"), hexc("#7a90a0")),
    "halibut": (fi_flat, hexc("#8a7a62"), hexc("#6b5d4a")),
    "emberfin": (fi_round, hexc("#e86a3a"), hexc("#b34a2a")),
    "ash_smelt": (fi_long, hexc("#8a857c"), hexc("#6b665f")),
    "marlin": (fi_bill, hexc("#3a5a9a"), hexc("#2a4070")),
    "swordfish": (fi_bill, hexc("#4a5a70"), hexc("#2f3a4a")),
    "lanternfish": (fi_long, hexc("#3a4a6b"), hexc("#26304a")),
    "anglerfish": (fi_angler, hexc("#4a3a5a"), hexc("#332840")),
    "void_eel": (fi_eel, hexc("#2a2a3f"), hexc("#1a1a2a")),
    "abyss_ray": (fi_flat, hexc("#5a4a6b"), hexc("#3f3350")),
    "ghostfish": (fi_round, hexc("#b8d8d0"), hexc("#8ab8b0")),
    "crown_marlin": (fi_bill, hexc("#c9a03a"), hexc("#8a6a20")),
    "gilded_koi": (fi_round, hexc("#e8b93c"), hexc("#e8e2d4")),
    "frostjaw": (fi_shark, hexc("#8ab8c9"), hexc("#5a8a9a")),
    "serpent_spawn": (fi_eel, hexc("#4a8a6b"), hexc("#2f5a46")),
    "sugar_carp": (fi_round, hexc("#d8c14a"), hexc("#a8952f")),
    "needle_gar": (fi_long, hexc("#6b8a5a"), hexc("#4a6340")),
    "puffer": (fi_puffer, hexc("#d8b84a"), hexc("#a88f2f")),
    "night_squid": (fi_squid, hexc("#5a4a8a"), hexc("#3f3360")),
    "king_crab": (fi_crab, hexc("#c95a3a"), hexc("#9a3f2a")),
    "sunfish": (fi_puffer, hexc("#7ab8d8"), hexc("#4f8aa8")),
    "razor_clam": (fi_clam, hexc("#c9b89a"), hexc("#9a8a70")),
    "pearl_oyster": (fi_clam, hexc("#8a7a9a"), hexc("#6b5f7a")),
    "red_snapper": (fi_round, hexc("#d8575f"), hexc("#a83a44")),
    "stone_bass": (fi_round, hexc("#7a756e"), hexc("#5a5650")),
    "ice_lantern": (fi_round, hexc("#9ad8e8"), hexc("#5aa8c9")),
}


def fish_icon(fid):
    fn, body, tail = FISH_SHAPE[fid]
    c = fn(body, tail)
    c.outline(hexc("#1c1a24"))
    return c


# ------------------------------------------------------------------ items

def it_sack(col):
    c = Canvas(24, 24)
    c.poly([(6, 8), (18, 8), (21, 21), (3, 21)], col)
    c.poly([(9, 4), (15, 4), (17, 9), (7, 9)], shade(col, -0.25))
    c.line(8, 5, 16, 5, shade(col, -0.4))
    c.rect(6, 13, 12, 2, shade(col, -0.3))
    c.px(9, 16, shade(col, 0.3))
    c.outline(hexc("#241a18"))
    return c


def it_crate(col=hexc("#a8763f")):
    c = Canvas(24, 24)
    c.rect(2, 4, 20, 17, col)
    c.rect(2, 4, 20, 3, shade(col, 0.2))
    c.line(2, 5, 21, 20, shade(col, -0.35))
    c.line(21, 5, 2, 20, shade(col, -0.35))
    c.rect(2, 11, 20, 2, shade(col, -0.15))
    c.outline(hexc("#241a18"))
    return c


def it_bottle(col=hexc("#7a4a2f")):
    c = Canvas(24, 24)
    c.rrect(6, 8, 13, 14, 4, col)
    c.rect(10, 3, 5, 7, col)
    c.rect(9, 1, 7, 3, hexc("#c1b083"))
    c.rect(8, 12, 9, 6, hexc("#e8dcc4"))  # label
    c.px(10, 14, hexc("#8a4a3a"))
    c.px(13, 15, hexc("#8a4a3a"))
    c.px(8, 10, shade(col, 0.3))
    c.outline(hexc("#1e1a20"))
    return c


def it_ingot(col=hexc("#9aa2aa")):
    c = Canvas(24, 24)
    c.poly([(3, 14), (21, 14), (18, 21), (6, 21)], col)
    c.poly([(5, 12), (19, 12), (21, 14), (3, 14)], shade(col, 0.3))
    c.poly([(7, 13), (17, 13), (15, 16), (9, 16)], shade(col, 0.45))
    c.outline(hexc("#20242a"))
    return c


def it_rock(col=hexc("#33302e")):
    c = Canvas(24, 24)
    c.poly([(4, 18), (2, 10), (8, 4), (16, 3), (22, 9), (20, 18), (12, 21)], col)
    c.poly([(6, 14), (9, 7), (15, 6), (17, 11)], shade(col, 0.25))
    for x, y in ((7, 16), (13, 17), (17, 14)):
        c.px(x, y, shade(col, -0.4))
    c.outline(hexc("#17141a"))
    return c


def it_coin(gold=True):
    c = Canvas(24, 24)
    col = hexc("#e8b93c") if gold else hexc("#b8c0c8")
    c.ellipse(4, 5, 16, 16, shade(col, -0.25))
    c.ellipse(5, 5, 15, 15, col)
    c.ellipse(8, 8, 9, 9, shade(col, 0.3))
    c.ellipse(10, 10, 5, 5, shade(col, -0.15))
    c.px(8, 8, (255, 255, 240, 255))
    c.outline(hexc("#241f14"))
    return c


def it_scroll(col=hexc("#e8dcc0")):
    c = Canvas(24, 24)
    c.rect(4, 5, 16, 15, col)
    c.rect(4, 5, 16, 3, shade(col, -0.2))
    c.rect(4, 17, 16, 3, shade(col, -0.2))
    for y in (9, 12, 15):
        c.line(7, y, 17, y, hexc("#8a7a5e"))
    # torn corner
    c.poly([(16, 5), (20, 5), (20, 9)], (0, 0, 0, 0))
    c.outline(hexc("#33281c"))
    return c


def it_book(col=hexc("#6b3a2e")):
    c = Canvas(24, 24)
    c.rect(4, 4, 16, 17, col)
    c.rect(4, 4, 4, 17, shade(col, -0.3))
    c.rect(8, 4, 12, 17, shade(col, 0.12))
    c.rect(10, 8, 8, 2, hexc("#e8c86a"))
    c.rect(10, 12, 6, 1, hexc("#e8c86a"))
    c.line(4, 4, 20, 4, shade(col, -0.4))
    c.outline(hexc("#1e1418"))
    return c


def it_rod():
    c = Canvas(24, 24)
    # rod diagonal
    c.line(4, 21, 19, 4, hexc("#8a5a30"), 2)
    c.line(5, 20, 19, 4, hexc("#a8763f"), 1)
    # reel
    c.ellipse(6, 16, 6, 6, hexc("#4a4a52"))
    c.px(8, 18, hexc("#8a8a92"))
    # line + hook
    c.line(19, 4, 22, 12, hexc("#d8d8d8"))
    c.line(22, 12, 20, 15, hexc("#d8d8d8"))
    c.d.arc([18, 13, 23, 19], 300, 180, fill=hexc("#b8c0c8") + (255,), width=2)
    c.outline(hexc("#1e1a20"))
    return c


def it_harpoon():
    c = Canvas(24, 24)
    c.line(4, 21, 17, 6, hexc("#7a5230"), 3)
    c.line(16, 7, 21, 2, hexc("#9aa2aa"), 3)
    c.poly([(17, 5), (23, 1), (20, 7)], hexc("#b8c0c8"))
    c.poly([(15, 8), (19, 9), (16, 12)], hexc("#9aa2aa"))
    # coil rope
    c.d.ellipse([2, 16, 10, 23], outline=hexc("#c1b083") + (255,), width=2)
    c.outline(hexc("#1e1a20"))
    return c


def it_helmet():
    c = Canvas(24, 24)
    col = hexc("#b8863a")
    c.ellipse(4, 4, 16, 16, col)
    c.ellipse(7, 7, 10, 10, hexc("#7fb5c9"))
    c.ellipse(9, 9, 5, 5, hexc("#bfe0ec"))
    c.rect(9, 18, 6, 4, shade(col, -0.3))
    c.rect(3, 12, 18, 3, shade(col, -0.2))
    for x in (5, 18):
        c.px(x, 8, shade(col, 0.4))
    c.outline(hexc("#241a14"))
    return c


def it_telescope():
    c = Canvas(24, 24)
    c.line(3, 19, 18, 5, hexc("#b8863a"), 4)
    c.line(4, 18, 17, 6, hexc("#d8a84f"), 2)
    c.line(17, 6, 22, 2, hexc("#8a6530"), 5)
    c.line(2, 20, 6, 16, hexc("#8a6530"), 5)
    c.outline(hexc("#241a14"))
    return c


def it_compass():
    c = Canvas(24, 24)
    c.ellipse(3, 3, 18, 18, hexc("#b8863a"))
    c.ellipse(5, 5, 14, 14, hexc("#e8e2d4"))
    c.line(12, 7, 12, 17, hexc("#b8b0a0"))
    c.line(7, 12, 17, 12, hexc("#b8b0a0"))
    c.poly([(12, 6), (14, 12), (12, 11), (10, 12)], hexc("#c94a4a"))
    c.poly([(12, 18), (14, 12), (12, 13), (10, 12)], hexc("#3a3a42"))
    c.px(11, 11, (255, 255, 255, 255))
    c.outline(hexc("#241a14"))
    return c


def it_cutlass():
    c = Canvas(24, 24)
    # curved blade
    for i in range(14):
        x = 6 + i
        y = 17 - i - (i * i) // 14
        c.px(x, y, hexc("#c8d0d8"))
        c.px(x, y + 1, hexc("#8a98a2"))
    c.line(4, 19, 7, 16, hexc("#6b4a2c"), 3)
    c.rect(3, 18, 4, 3, hexc("#d8b34a"))
    c.outline(hexc("#1e1a20"))
    return c


def it_pistol():
    c = Canvas(24, 24)
    c.rect(4, 8, 15, 4, hexc("#4a4a52"))
    c.rect(16, 7, 5, 6, hexc("#6b6b74"))
    c.poly([(6, 12), (11, 12), (9, 20), (4, 20)], hexc("#7a5230"))
    c.line(8, 13, 7, 18, hexc("#5a3f28"))
    c.rect(10, 11, 3, 3, hexc("#3a3a42"))
    c.outline(hexc("#1e1a20"))
    return c


def it_lantern():
    c = Canvas(24, 24)
    c.rect(8, 2, 8, 3, hexc("#4a4a52"))
    c.line(12, 2, 12, 5, hexc("#6b6b74"))
    c.rect(6, 6, 12, 14, hexc("#3a3a42"))
    c.rect(8, 8, 8, 10, hexc("#ffd97a"))
    c.px(10, 10, hexc("#fff3c4"))
    c.rect(6, 19, 12, 3, hexc("#4a4a52"))
    c.rect(5, 6, 14, 2, hexc("#4a4a52"))
    c.outline(hexc("#1e1a20"))
    return c


def it_keg(col=hexc("#6b4a2c"), fuse=True):
    c = Canvas(24, 24)
    c.rrect(5, 6, 14, 16, 4, col)
    c.rect(5, 9, 14, 2, hexc("#4a4a52"))
    c.rect(5, 17, 14, 2, hexc("#4a4a52"))
    c.rect(8, 7, 3, 14, shade(col, 0.2))
    if fuse:
        c.line(12, 6, 16, 2, hexc("#c1b083"))
        c.px(16, 1, hexc("#f2a03c"))
    c.outline(hexc("#1e1a20"))
    return c


def it_ball():
    c = Canvas(24, 24)
    c.ellipse(5, 6, 14, 14, hexc("#33333b"))
    c.ellipse(7, 8, 8, 8, hexc("#4a4a55"))
    c.px(9, 10, hexc("#7a7a85"))
    c.ellipse(9, 16, 8, 5, hexc("#241a14"))
    c.outline(hexc("#14141a"))
    return c


def it_map():
    c = Canvas(24, 24)
    c.poly([(2, 6), (9, 3), (16, 6), (22, 3), (22, 18), (15, 21), (9, 18), (2, 21)], hexc("#e0d3ae"))
    # coastline
    c.line(5, 9, 9, 12, hexc("#6b8a9a"))
    c.line(9, 12, 8, 16, hexc("#6b8a9a"))
    c.line(14, 8, 18, 11, hexc("#6b8a9a"))
    # X
    c.line(14, 14, 18, 18, hexc("#b3402a"), 2)
    c.line(18, 14, 14, 18, hexc("#b3402a"), 2)
    c.line(9, 6, 14, 6, hexc("#a89570"))
    c.outline(hexc("#33281c"))
    return c


def it_idol():
    c = Canvas(24, 24)
    col = hexc("#d8cdb8")
    c.rect(7, 3, 10, 6, col)          # head
    c.rect(9, 5, 2, 2, EYE)
    c.rect(13, 5, 2, 2, EYE)
    c.poly([(6, 9), (18, 9), (16, 20), (8, 20)], shade(col, -0.1))
    c.rect(9, 11, 6, 2, shade(col, -0.35))
    c.rect(10, 15, 4, 2, shade(col, -0.35))
    c.outline(hexc("#2a241c"))
    return c


def it_crown(broken=False):
    c = Canvas(24, 24)
    col = hexc("#e8b93c")
    c.poly([(4, 18), (4, 8), (9, 13), (12, 5), (15, 13), (20, 8), (20, 18)], col)
    c.rect(4, 16, 17, 4, shade(col, -0.2))
    for x in (5, 11, 19):
        c.px(x, 7, hexc("#e86a8a") if x != 11 else hexc("#5a7ad8"))
    if broken:
        c.poly([(12, 5), (15, 13), (12, 13)], (0, 0, 0, 0))
        c.line(12, 5, 14, 11, EYE)
    c.outline(hexc("#241f14"))
    return c


def it_shard(void=True):
    c = Canvas(24, 24)
    col = hexc("#2a2a45") if void else hexc("#8a5a9a")
    lite = hexc("#5a5a8a") if void else hexc("#c89ad8")
    c.poly([(12, 2), (19, 10), (15, 22), (8, 21), (5, 11)], col)
    c.poly([(12, 4), (16, 11), (13, 19), (10, 12)], lite)
    c.px(11, 8, (255, 255, 255, 255))
    if void:
        c.px(9, 14, hexc("#7fd8c8"))
        c.px(14, 12, hexc("#7fd8c8"))
    c.outline(hexc("#14141e"))
    return c


def it_pearl():
    c = Canvas(24, 24)
    c.ellipse(4, 12, 16, 9, hexc("#8a7a9a"))  # shell bottom
    c.ellipse(5, 6, 14, 9, hexc("#a898b8"))
    c.ellipse(8, 6, 9, 8, hexc("#e8e2f0"))
    c.ellipse(10, 8, 4, 3, (255, 255, 255, 255))
    c.outline(hexc("#2a2433"))
    return c


def it_coral():
    c = Canvas(24, 24)
    col = hexc("#e06c7a")
    def br(x, y, dx, d):
        if d == 0:
            return
        c.line(x, y, x + dx, y - 5, col, max(1, d))
        br(x + dx, y - 5, dx - 2, d - 1)
        br(x + dx, y - 5, dx + 2, d - 1)
    br(12, 22, -1, 3)
    br(8, 22, 1, 3)
    c.outline(hexc("#3a2330"))
    return c


def it_bone():
    c = Canvas(24, 24)
    col = hexc("#ddd6c2")
    c.line(6, 18, 17, 7, col, 4)
    c.ellipse(3, 16, 7, 7, col)
    c.ellipse(14, 3, 7, 7, col)
    c.ellipse(5, 18, 3, 3, shade(col, -0.2))
    c.outline(hexc("#2a2620"))
    return c


def it_oil():
    c = Canvas(24, 24)
    c.rrect(7, 6, 10, 15, 3, hexc("#7fb5c9"))
    c.rect(10, 2, 5, 5, hexc("#8a653a"))
    c.rect(8, 12, 8, 8, hexc("#c9a03a"))
    c.px(9, 8, (255, 255, 255, 200))
    c.outline(hexc("#1e2a30"))
    return c


def it_biscuit():
    c = Canvas(24, 24)
    c.ellipse(4, 5, 16, 15, hexc("#d8b87a"))
    c.ellipse(6, 7, 12, 11, hexc("#e8cc96"))
    for x, y in ((9, 10), (14, 11), (11, 15), (16, 15)):
        c.px(x, y, hexc("#a8873f"))
    c.outline(hexc("#33261a"))
    return c


def it_fruit():
    c = Canvas(24, 24)
    c.ellipse(5, 7, 15, 14, hexc("#d84a4a"))
    c.ellipse(7, 9, 6, 5, hexc("#e87a6a"))
    c.rect(11, 3, 3, 5, hexc("#6b4a2c"))
    c.ellipse(13, 3, 6, 4, hexc("#3d8346"))
    c.outline(hexc("#2a1418"))
    return c


def it_fish_plate():
    c = Canvas(24, 24)
    c.ellipse(2, 9, 20, 11, hexc("#d8d2c4"))
    c.ellipse(4, 11, 16, 7, hexc("#e8e4d8"))
    c.ellipse(7, 12, 11, 6, hexc("#c98a4a"))
    c.poly([(7, 15), (3, 13), (4, 17)], hexc("#a86f3a"))
    c.px(15, 13, EYE)
    c.outline(hexc("#2a2620"))
    return c


def it_jar(col=hexc("#b3652f")):
    c = Canvas(24, 24)
    c.rrect(6, 7, 13, 14, 3, hexc("#8ec4d8"))
    c.rect(8, 3, 9, 5, col)
    c.rect(7, 10, 11, 8, shade(col, 0.15))
    for x, y in ((10, 12), (14, 14), (11, 16)):
        c.px(x, y, shade(col, -0.3))
    c.outline(hexc("#1e2a30"))
    return c


def it_pouch(col=hexc("#7a5230")):
    c = Canvas(24, 24)
    c.poly([(7, 8), (17, 8), (20, 20), (4, 20)], col)
    c.poly([(10, 4), (14, 4), (16, 9), (8, 9)], shade(col, -0.3))
    c.line(9, 5, 15, 5, hexc("#c1b083"))
    c.rect(8, 13, 8, 2, shade(col, -0.25))
    c.outline(hexc("#241a18"))
    return c


def it_cloth(col=hexc("#3a5a86")):
    c = Canvas(24, 24)
    c.poly([(4, 8), (20, 6), (20, 18), (4, 20)], col)
    for y in (10, 13, 16):
        c.line(5, y, 19, y - 1, shade(col, 0.2))
    c.poly([(4, 8), (12, 6), (20, 6), (12, 10)], shade(col, 0.3))
    c.outline(hexc("#1c2433"))
    return c


def it_planks():
    c = Canvas(24, 24)
    for i in range(4):
        y = 5 + i * 4
        col = hexc("#a8763f") if i % 2 == 0 else hexc("#8f6a3e")
        c.rect(3, y, 18, 3, col)
        c.line(3, y + 2, 20, y + 2, shade(col, -0.35))
    c.outline(hexc("#241a18"))
    return c


def it_cross_pouch():
    c = it_pouch(hexc("#d8d2c4"))
    c.rect(9, 12, 6, 2, hexc("#c94a4a"))
    c.rect(11, 10, 2, 6, hexc("#c94a4a"))
    return c


ITEM_ICONS = {
    "salt": lambda: it_sack(hexc("#e8e2d4")),
    "sugar": lambda: it_sack(hexc("#f4efe2")),
    "spices": lambda: it_jar(hexc("#c9573a")),
    "tea": lambda: it_crate(hexc("#4f7a4a")),
    "tobacco": lambda: it_pouch(hexc("#8a6a3a")),
    "rum": lambda: it_bottle(hexc("#7a4a2f")),
    "medicine": it_cross_pouch,
    "timber": it_planks,
    "cloth": lambda: it_cloth(hexc("#3a5a86")),
    "rope": lambda: (lambda c: (c.d.ellipse([3, 6, 21, 21], outline=hexc("#c1b083") + (255,), width=4),
                                c.d.ellipse([7, 10, 17, 17], outline=hexc("#a89366") + (255,), width=3),
                                c.outline(hexc("#2a2418")), c)[3])(Canvas(24, 24)),
    "iron": lambda: it_ingot(hexc("#9aa2aa")),
    "coal": lambda: it_rock(hexc("#2a2729")),
    "gunpowder": it_keg,
    "shot": it_ball,
    "pearl": it_pearl,
    "coral_pink": it_coral,
    "ambergris": lambda: it_rock(hexc("#c9a86a")),
    "whalebone": it_bone,
    "fish_oil": it_oil,
    "hardtack": it_biscuit,
    "fruit": it_fruit,
    "cooked_fish": it_fish_plate,
    "coin_silver": lambda: it_coin(False),
    "coin_gold": lambda: it_coin(True),
    "relic_shard": lambda: it_shard(False),
    "idol_bone": it_idol,
    "crown_broken": lambda: it_crown(True),
    "void_shard": lambda: it_shard(True),
    "captains_log": it_book,
    "old_chart": it_map,
    "message_bottle": lambda: it_bottle(hexc("#7fb5c9")),
    # equipment
    "rod_spruce": it_rod,
    "rod_reed": it_rod,
    "rod_blackwood": it_rod,
    "rod_abyssal": it_rod,
    "harpoon": it_harpoon,
    "harpoon_heavy": it_harpoon,
    "diving_bell": it_helmet,
    "diving_deep": it_helmet,
    "telescope": it_telescope,
    "compass_fine": it_compass,
    "cutlass": it_cutlass,
    "pistol": it_pistol,
    "map_basic": it_map,
    "map_master": it_map,
    "lantern_oil": it_lantern,
    # maps
    "map_shallows_cache": it_map,
    "map_reef_hoard": it_map,
    "map_volcano_vault": it_map,
    "map_frost_trove": it_map,
    "map_grey_mutiny": it_map,
}


def item_icon(iid):
    fn = ITEM_ICONS.get(iid)
    if fn is None:
        # generic crate fallback
        return it_crate()
    return fn()


# ------------------------------------------------------------------ HUD

def hud_coin():
    c = it_coin(True)
    return c


def hud_clock():
    c = Canvas(24, 24)
    c.ellipse(3, 3, 18, 18, hexc("#e8dcc4"))
    c.ellipse(5, 5, 14, 14, hexc("#3a3a44"))
    for x, y in ((12, 5), (12, 18), (5, 12), (18, 12)):
        c.px(x, y, hexc("#e8dcc4"))
    c.line(12, 12, 12, 7, hexc("#e8dcc4"), 2)
    c.line(12, 12, 16, 14, hexc("#c9573a"), 2)
    c.px(12, 12, hexc("#e8b93c"))
    c.outline(hexc("#1e1a22"))
    return c


def hud_wind():
    c = Canvas(24, 24)
    col = hexc("#bfe0ec")
    # arrow up
    c.poly([(12, 2), (19, 11), (14, 11), (14, 21), (10, 21), (10, 11), (5, 11)], col)
    c.outline(hexc("#1e2a33"))
    return c


def hud_weather(kind):
    c = Canvas(24, 24)
    if kind == "clear":
        c.ellipse(7, 7, 10, 10, hexc("#ffd97a"))
        for dx, dy in ((0, -6), (0, 6), (-6, 0), (6, 0), (-4, -4), (4, -4), (-4, 4), (4, 4)):
            c.line(12 + dx * 0.6, 12 + dy * 0.6, 12 + dx, 12 + dy, hexc("#ffd97a"), 2)
    elif kind == "cloudy":
        c.ellipse(4, 10, 13, 9, hexc("#b8c4cc"))
        c.ellipse(9, 7, 11, 11, hexc("#cdd6dc"))
        c.ellipse(4, 13, 16, 7, hexc("#cdd6dc"))
    elif kind == "rain":
        c.ellipse(5, 7, 14, 9, hexc("#8a94a8"))
        c.ellipse(9, 5, 10, 9, hexc("#a8b0bc"))
        for x in (7, 12, 17):
            c.line(x, 16, x - 1, 21, hexc("#5a8ad8"))
    elif kind == "storm":
        c.ellipse(4, 6, 16, 9, hexc("#5a5f6e"))
        c.poly([(13, 13), (9, 19), (13, 19), (10, 24), (17, 17), (13, 17)], hexc("#ffd97a"))
    elif kind == "fog":
        for y in (8, 13, 18):
            c.rect(3, y, 18, 3, hexc("#b8c4cc"))
            c.rect(6 + (y % 4), y, 12, 3, hexc("#d8dfe4"))
    c.outline(hexc("#1e222a"))
    return c


def hud_generic(kind):
    c = Canvas(24, 24)
    col = hexc("#e8dcc4")
    if kind == "hull":
        c.poly([(12, 2), (21, 6), (21, 14), (12, 22), (3, 14), (3, 6)], col)
        c.poly([(12, 4), (19, 7), (19, 13), (12, 19), (5, 13), (5, 7)], hexc("#b3402a"))
        c.line(12, 5, 12, 18, shade(hexc("#b3402a"), -0.3))
    elif kind == "morale":
        # mug
        c.rrect(5, 8, 11, 12, 2, hexc("#a8763f"))
        c.rect(16, 10, 5, 7, hexc("#a8763f"))
        c.rect(7, 6, 7, 3, hexc("#e8c86a"))
        c.rect(6, 10, 9, 2, shade(hexc("#a8763f"), -0.3))
    elif kind == "oxygen":
        c.ellipse(5, 5, 14, 14, hexc("#7fb5c9"))
        c.ellipse(8, 8, 6, 6, hexc("#bfe0ec"))
        c.px(10, 10, (255, 255, 255, 255))
        c.ellipse(14, 15, 5, 5, hexc("#5a93ab"))
    elif kind == "anchor":
        c.line(12, 5, 12, 20, col, 2)
        c.line(7, 9, 17, 9, col, 2)
        c.ellipse(10, 2, 5, 5, col)
        c.ellipse(10, 2, 2, 2, (0, 0, 0, 0))
        c.d.arc([4, 10, 20, 24], 200, 340, fill=col + (255,), width=2)
    elif kind == "fish":
        c.ellipse(6, 9, 13, 8, col)
        c.poly([(6, 13), (1, 9), (2, 17)], col)
        c.px(16, 12, EYE)
    elif kind == "crew":
        c.ellipse(8, 3, 8, 8, col)
        c.rrect(5, 12, 14, 10, 4, col)
    elif kind == "flag":
        c.line(6, 2, 6, 22, hexc("#8a653a"), 2)
        c.poly([(7, 3), (20, 6), (7, 12)], hexc("#b3402a"))
    elif kind == "map":
        return it_map()
    elif kind == "book":
        return it_book()
    elif kind == "gear":
        c.ellipse(6, 6, 12, 12, col)
        c.ellipse(10, 10, 4, 4, (0, 0, 0, 0))
        for a in range(8):
            import math
            x = 12 + math.cos(a * math.pi / 4) * 9
            y = 12 + math.sin(a * math.pi / 4) * 9
            c.rect(x - 1, y - 1, 3, 3, col)
    elif kind == "sword":
        return it_cutlass()
    elif kind == "star":
        import math
        pts = []
        for i in range(10):
            r = 10 if i % 2 == 0 else 4.5
            ang = -math.pi / 2 + i * math.pi / 5
            pts.append((12 + math.cos(ang) * r, 12 + math.sin(ang) * r))
        c.poly(pts, hexc("#e8b93c"))
        c.poly([(12, 7), (13, 11), (12, 10), (11, 11)], hexc("#f4e07a"))
    elif kind == "sun":
        return hud_weather("clear")
    elif kind == "moon":
        c.ellipse(5, 4, 15, 15, hexc("#e8e2d4"))
        c.ellipse(9, 2, 13, 13, (0, 0, 0, 0))
        c.ellipse(13, 8, 2, 2, hexc("#c8c2b0"))
    elif kind == "weight":
        c.poly([(7, 8), (17, 8), (20, 20), (4, 20)], hexc("#8a8a92"))
        c.rect(9, 4, 6, 5, hexc("#6b6b74"))
        c.line(8, 12, 16, 12, hexc("#6b6b74"))
    elif kind == "cannon":
        c.rect(4, 10, 13, 7, hexc("#4a4a52"))
        c.rect(15, 9, 5, 9, hexc("#5f5f6a"))
        c.ellipse(6, 15, 7, 7, hexc("#3a2c1c"))
        c.ellipse(13, 15, 7, 7, hexc("#3a2c1c"))
    elif kind == "sail":
        c.poly([(12, 2), (20, 18), (12, 16)], hexc("#e8dfc8"))
        c.poly([(10, 16), (10, 4), (4, 18)], hexc("#d8cfb4"))
        c.line(12, 2, 12, 21, hexc("#8a653a"), 2)
    elif kind == "coin":
        return it_coin(True)
    c.outline(hexc("#1e1a22"))
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for fid in FISH_SHAPE:
        fish_icon(fid).save(os.path.join(OUT, f"fish_{fid}.png"))
        n += 1
    for iid in ITEM_ICONS:
        item_icon(iid).save(os.path.join(OUT, f"item_{iid}.png"))
        n += 1
    for k in ("coin", "clock", "wind"):
        {"coin": hud_coin, "clock": hud_clock, "wind": hud_wind}[k]().save(os.path.join(OUT, f"hud_{k}.png"))
        n += 1
    for w in ("clear", "cloudy", "rain", "storm", "fog"):
        hud_weather(w).save(os.path.join(OUT, f"weather_{w}.png"))
        n += 1
    for k in ("hull", "morale", "oxygen", "anchor", "fish", "crew", "flag", "map", "book",
              "gear", "sword", "star", "sun", "moon", "weight", "cannon", "sail"):
        hud_generic(k).save(os.path.join(OUT, f"hud_{k}.png"))
        n += 1
    print(f"icons: {n} written")


if __name__ == "__main__":
    main()
