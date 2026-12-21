"""Generate top-down ship sprites + sail sprites for every class/faction."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc, mix, shade, sprite_sheet  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")

# id: (length, width_factor, masts, armed, stern_castle, bow_castle)
SPECS = {
    "skiff":            (46, 0.40, 1, 0, 0, 0),
    "sloop":            (60, 0.36, 1, 2, 0, 0),
    "fishing_smack":    (58, 0.40, 1, 0, 0, 0),
    "cutter":           (64, 0.34, 1, 3, 0, 1),
    "schooner":         (72, 0.35, 2, 4, 0, 1),
    "fluyt":            (80, 0.44, 2, 3, 1, 0),
    "brigantine":       (78, 0.37, 2, 6, 1, 1),
    "whaling_barque":   (82, 0.40, 2, 4, 1, 1),
    "frigate":          (92, 0.40, 3, 10, 1, 1),
    "galleon":          (104, 0.48, 3, 12, 1, 1),
    "dreadwake":        (88, 0.36, 3, 10, 1, 1),
}

FACTIONS = {
    #   stripe,      flag,      hull,       deck,      sail
    "player":   dict(stripe=hexc("#b3402a"), flag=hexc("#141018"), sail=hexc("#e8dfc8")),
    "merchant": dict(stripe=hexc("#2e6fb7"), flag=hexc("#2e6fb7"), sail=hexc("#e8dfc8")),
    "pirate":   dict(stripe=hexc("#7d1f1f"), flag=hexc("#141018"), sail=hexc("#cfc4ad")),
    "navy":     dict(stripe=hexc("#1d3b6e"), flag=hexc("#e8dfc8"), sail=hexc("#efe7d2")),
    "fishing":  dict(stripe=hexc("#3d7d3a"), flag=hexc("#3d7d3a"), sail=hexc("#ded3b8")),
}

WOOD_DARK = hexc("#4a2f1d")
WOOD_MID = hexc("#7a5230")
WOOD_LIGHT = hexc("#a8763f")
DECK = hexc("#c19a63")
DECK_DARK = hexc("#a37f4e")
PLANK = hexc("#8a653a")
BLACK = hexc("#191419")


def hull_polygon(w, l):
    cx = w / 2.0
    return [
        (cx, 0),
        (cx + w * 0.20, l * 0.05),
        (w - 1, l * 0.26),
        (w - 1, l * 0.76),
        (cx + w * 0.44, l - 1),
        (cx - w * 0.44, l - 1),
        (0, l * 0.76),
        (0, l * 0.26),
        (cx - w * 0.20, l * 0.05),
    ]


def inset(poly, dx):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    out = []
    for x, y in poly:
        vx, vy = x - cx, y - cy
        d = max((vx * vx + vy * vy) ** 0.5, 0.001)
        out.append((x - vx / d * dx, y - vy / d * dx))
    return out


def draw_ship(cls: str, faction: str) -> Canvas:
    L, wf, masts, armed, stern_c, bow_c = SPECS[cls]
    W = max(16, int(L * wf))
    f = FACTIONS[faction]
    c = Canvas(W, L)
    cx = W // 2

    hull = hull_polygon(W, L)
    c.poly(hull, WOOD_DARK)

    # deck
    deck = inset(hull, 3)
    c.poly(deck, DECK)
    # plank lines
    for y in range(int(L * 0.10), int(L * 0.94), 4):
        c.line(3, y, W - 4, y, PLANK)
    # centre walkway
    c.rect(cx - 1, int(L * 0.08), 2, int(L * 0.84), DECK_DARK)

    # accent stripe along the sheer (sides)
    stripe = f["stripe"]
    for y in range(int(L * 0.16), int(L * 0.80)):
        # left/right edge of deck at this y: approximate from hull width
        t = y / L
        if t < 0.26:
            edge = (cx - (cx - 1) * (t / 0.26)) if t < 0.05 else 0
        else:
            edge = 0
        c.px(2, y, stripe)
        c.px(3, y, stripe)
        c.px(W - 3, y, stripe)
        c.px(W - 4, y, stripe)
    # stern stripe
    c.rect(4, L - 5, W - 8, 3, stripe)

    # gunports
    if armed:
        n = max(2, armed)
        span0, span1 = int(L * 0.28), int(L * 0.72)
        step = max(4, (span1 - span0) // max(1, n - 1)) if n > 1 else 0
        ys = [span0 + i * step for i in range(n)] if n > 1 else [(span0 + span1) // 2]
        for y in ys:
            if y < L - 8:
                c.rect(2, y, 3, 3, BLACK)
                c.rect(W - 5, y, 3, 3, BLACK)
                c.px(2, y + 3, shade(stripe, -0.3))
                c.px(W - 3, y + 3, shade(stripe, -0.3))

    # bow sprit
    c.line(cx, 2, cx, -4 + 6, WOOD_MID)
    for i in range(5):
        c.px(cx, -3 + i, WOOD_MID) if False else None
    c.rect(cx - 1, 0, 2, 4, WOOD_MID)

    # stern castle
    if stern_c:
        h = max(8, int(L * 0.14))
        c.rrect(3, L - h - 2, W - 6, h, 2, WOOD_MID)
        c.rect(5, L - h, W - 10, h - 4, DECK_DARK)
        for x in range(4, W - 4, 3):
            c.px(x, L - h - 1, WOOD_LIGHT)
        # wheel
        c.ellipse(cx - 2, L - h + 1, 5, 5, WOOD_LIGHT)
        c.px(cx, L - h + 3, BLACK)
    if bow_c:
        c.rrect(4, int(L * 0.06), W - 8, max(6, int(L * 0.10)), 2, WOOD_MID)
        c.rect(6, int(L * 0.06) + 2, W - 12, max(3, int(L * 0.10) - 3), DECK_DARK)

    # masts
    mast_ys = []
    if masts == 1:
        mast_ys = [int(L * 0.45)]
    elif masts == 2:
        mast_ys = [int(L * 0.33), int(L * 0.62)]
    else:
        mast_ys = [int(L * 0.26), int(L * 0.50), int(L * 0.72)]
    for my in mast_ys:
        r = 3 if L > 70 else 2
        c.ellipse(cx - r, my - r, r * 2 + 1, r * 2 + 1, WOOD_MID)
        c.ellipse(cx - r + 1, my - r + 1, r * 2 - 1, r * 2 - 1, WOOD_LIGHT)
        c.px(cx, my, WOOD_DARK)
        # yard arms (furled spar)
        c.rect(cx - int(W * 0.30), my - 1, int(W * 0.60), 2, WOOD_MID)

    # hatch grating mid-deck
    if L > 56:
        hy = int(L * 0.50)
        c.rect(cx - 4, hy, 9, 6, WOOD_DARK)
        for i in range(3):
            c.line(cx - 4, hy + 1 + i * 2, cx + 4, hy + 1 + i * 2, DECK_DARK)

    # lanterns at stern (navy/merchant flavor)
    if faction == "navy" or cls in ("galleon", "fluyt"):
        c.px(5, L - 7, hexc("#ffd97a"))
        c.px(W - 6, L - 7, hexc("#ffd97a"))

    c.outline(hexc("#241610"))
    return c


def draw_sail(cls: str, faction: str) -> Canvas:
    L, wf, masts, armed, stern_c, bow_c = SPECS[cls]
    W = max(16, int(L * wf))
    f = FACTIONS[faction]
    cloth = f["sail"]
    sw = W + max(6, int(W * 0.30))  # wider than hull
    sh = L
    c = Canvas(sw, sh)
    cx = sw // 2

    # main cloth run: a soft-edged rectangle across the middle of the ship
    cloth_h = int(L * (0.52 if masts <= 2 else 0.62))
    y0 = (sh - cloth_h) // 2 - int(L * 0.04)
    # billow: rounded shape
    c.rrect(cx - sw // 2 + 2, y0, sw - 4, cloth_h, max(4, cloth_h // 5), cloth)
    # shading: darker leeward side, light windward
    dark = shade(cloth, -0.18)
    light = shade(cloth, 0.16)
    for i in range(cloth_h):
        t = i / max(1, cloth_h - 1)
        col = mix(light, dark, t)
        c.rect(cx - sw // 2 + 2, y0 + i, sw - 4, 1, col)
    # vertical seam lines
    for sx in range(cx - sw // 2 + 6, cx + sw // 2 - 4, 6):
        c.line(sx, y0 + 2, sx, y0 + cloth_h - 3, shade(cloth, -0.10))
    # horizontal reef bands
    for by in (y0 + cloth_h // 3, y0 + 2 * cloth_h // 3):
        c.line(cx - sw // 2 + 3, by, cx + sw // 2 - 4, by, shade(cloth, -0.24))
    # bottom edge scallops (wind fill)
    for x in range(cx - sw // 2 + 2, cx + sw // 2 - 2, 4):
        c.ellipse(x, y0 + cloth_h - 3, 4, 5, shade(cloth, -0.12))
    # emblem stripe for faction
    em = f["stripe"]
    c.rect(cx - sw // 2 + 4, y0 + cloth_h // 2 - 2, sw - 8, 4, em)
    if faction == "pirate":
        # skull-ish mark
        c.ellipse(cx - 3, y0 + cloth_h // 2 - 4, 7, 7, hexc("#e8dfc8"))
        c.px(cx - 1, y0 + cloth_h // 2 - 2, BLACK)
        c.px(cx + 1, y0 + cloth_h // 2 - 2, BLACK)
        c.rect(cx - 1, y0 + cloth_h // 2 + 1, 3, 1, BLACK)
    c.outline(hexc("#2a2118"))
    return c


def draw_flag(faction) -> Canvas:
    f = FACTIONS[faction]
    c = Canvas(14, 10)
    # pennant
    c.poly([(0, 0), (13, 4), (0, 9)], f["flag"])
    if faction == "pirate":
        c.ellipse(3, 2, 5, 5, hexc("#e8dfc8"))
    elif faction == "navy":
        c.rect(1, 1, 4, 7, hexc("#1d3b6e"))
    elif faction == "merchant":
        c.line(1, 4, 11, 4, hexc("#e8dfc8"))
    c.outline(hexc("#1a141c"))
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for cls in SPECS:
        for fac in FACTIONS:
            draw_ship(cls, fac).save(os.path.join(OUT, f"ship_{cls}_{fac}.png"))
            draw_sail(cls, fac).save(os.path.join(OUT, f"sail_{cls}_{fac}.png"))
            n += 2
        # default sail for generic uses
    for fac in FACTIONS:
        draw_flag(fac).save(os.path.join(OUT, f"flag_{fac}.png"))
        n += 1

    # small boats / wrecks
    def rowboat(col=WOOD_MID):
        c = Canvas(20, 40)
        c.poly([(10, 0), (17, 8), (18, 30), (14, 39), (6, 39), (2, 30), (3, 8)], WOOD_DARK)
        c.poly([(10, 3), (15, 9), (16, 30), (13, 36), (7, 36), (4, 30), (5, 9)], col)
        for y in (12, 20, 28):
            c.rect(4, y, 12, 2, DECK_DARK)
        c.outline(hexc("#241610"))
        return c

    rowboat().save(os.path.join(OUT, "boat_rowboat.png"))
    rowboat(hexc("#6d4a63")).save(os.path.join(OUT, "boat_canoe.png"))
    n += 2

    # sunken wreck (for dive sites, half-buried)
    c = Canvas(120, 80)
    c.poly([(8, 60), (30, 30), (70, 22), (110, 40), (114, 58), (90, 70), (40, 72)], hexc("#3d2c1e"))
    c.poly([(20, 56), (38, 36), (74, 30), (102, 44), (100, 54), (78, 62), (44, 64)], WOOD_MID)
    for i in range(6):
        c.line(30 + i * 12, 34 + (i % 2), 34 + i * 12, 60, hexc("#5a3f27"))
    # broken mast
    c.line(66, 30, 96, 6, WOOD_DARK, 3)
    c.line(96, 6, 112, 14, WOOD_MID, 2)
    # barnacles
    for x, y in ((26, 58), (60, 66), (96, 52), (44, 40)):
        c.ellipse(x, y, 5, 4, hexc("#c9c2b4"))
    c.outline(hexc("#1c1a22"))
    c.save(os.path.join(OUT, "wreck_hull.png"))
    n += 1

    print(f"ships: {n} sprites written to {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
