"""Generate character sprite sheets: 4 directions x 4 frames (16x22 cells)."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixkit import Canvas, hexc, shade  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
FW, FH = 16, 22

SKIN = hexc("#e0b088")
SKIN_D = hexc("#c08f66")


def draw_body(coat, coat_d, pants, hair, hat=None, apron=None, bandana=None, frame=0, facing="down"):
    c = Canvas(FW, FH)
    cx = FW // 2
    # leg cycle: 0 neutral, 1 left fwd, 2 neutral, 3 right fwd
    leg_l, leg_r = 0, 0
    if frame == 1:
        leg_l, leg_r = -2, 1
    elif frame == 3:
        leg_l, leg_r = 1, -2
    bob = 0 if frame in (0, 2) else 1

    top = 3 + bob  # head top
    # --- legs ---
    ly = top + 14
    if facing in ("down", "up"):
        c.rect(cx - 4, ly + leg_l, 3, 6 - abs(leg_l) // 2, pants)
        c.rect(cx + 1, ly + leg_r, 3, 6 - abs(leg_r) // 2, pants)
        # boots
        c.rect(cx - 4, ly + 4 + leg_l, 3, 2, hexc("#2c2028"))
        c.rect(cx + 1, ly + 4 + leg_r, 3, 2, hexc("#2c2028"))
    else:  # profile: legs overlap
        c.rect(cx - 3 + (leg_l // 2), ly, 3, 5, pants)
        c.rect(cx + (leg_r // 2), ly + 1, 3, 5, pants)
        c.rect(cx - 3 + (leg_l // 2), ly + 4, 3, 2, hexc("#2c2028"))
        c.rect(cx + (leg_r // 2), ly + 5, 3, 2, hexc("#2c2028"))

    # --- torso ---
    ty = top + 6
    if facing in ("down", "up"):
        c.rrect(cx - 4, ty, 9, 9, 2, coat)
        c.rect(cx - 4, ty + 5, 9, 2, shade(coat, -0.25))  # belt line
        if apron:
            c.rect(cx - 3, ty + 2, 7, 7, apron)
        # arms
        arm_swing = (1 if frame == 1 else -1 if frame == 3 else 0)
        c.rect(cx - 6, ty + 1 + arm_swing, 2, 6, coat_d)
        c.rect(cx + 5, ty + 1 - arm_swing, 2, 6, coat_d)
        c.px(cx - 6, ty + 7 + arm_swing, SKIN)
        c.px(cx + 6, ty + 7 - arm_swing, SKIN)
    else:
        # profile body slightly narrower, face to side
        c.rrect(cx - 3, ty, 7, 9, 2, coat)
        c.rect(cx - 3, ty + 5, 7, 2, shade(coat, -0.25))
        if apron:
            c.rect(cx - 2, ty + 2, 5, 7, apron)
        arm_swing = (1 if frame in (1, 2) else -1)
        if facing == "right":
            c.rect(cx + 3, ty + 1 + arm_swing, 2, 6, coat_d)
            c.px(cx + 4, ty + 7 + arm_swing, SKIN)
        else:
            c.rect(cx - 5, ty + 1 + arm_swing, 2, 6, coat_d)
            c.px(cx - 5, ty + 7 + arm_swing, SKIN)

    # --- head ---
    hy = top
    if facing == "down":
        c.rrect(cx - 3, hy, 7, 7, 2, SKIN)
        c.px(cx - 2, hy + 3, hexc("#241a20"))
        c.px(cx + 2, hy + 3, hexc("#241a20"))
        c.rect(cx - 3, hy - 1, 7, 2, hair)
        if hat == "tricorn":
            c.rect(cx - 5, hy - 3, 11, 3, hexc("#241a26"))
            c.rect(cx - 4, hy - 4, 9, 1, hexc("#33262e"))
        elif hat == "bandana" or bandana:
            c.rect(cx - 4, hy - 1, 9, 3, bandana or hexc("#b3402a"))
        elif hat == "cap":
            c.rect(cx - 4, hy - 1, 9, 3, hair)
    elif facing == "up":
        c.rrect(cx - 3, hy, 7, 7, 2, SKIN_D)  # back of head
        c.rect(cx - 3, hy - 1, 7, 3, hair)
        if hat == "tricorn":
            c.rect(cx - 5, hy - 3, 11, 3, hexc("#241a26"))
            c.rect(cx - 4, hy - 4, 9, 1, hexc("#33262e"))
        elif bandana:
            c.rect(cx - 4, hy - 1, 9, 3, bandana)
    else:
        # profile head
        fx = 1 if facing == "right" else -1
        c.rrect(cx - 3 + fx, hy, 6, 7, 2, SKIN if facing == "right" else SKIN_D)
        c.px(cx + 1 * fx, hy + 3, hexc("#241a20"))
        c.rect(cx - 3, hy - 1, 7, 3, hair)
        if hat == "tricorn":
            c.rect(cx - 4, hy - 3, 9, 3, hexc("#241a26"))
        elif bandana:
            c.rect(cx - 4, hy - 1, 9, 3, bandana)
    return c


def sheet(coat, coat_d, pants, hair, hat=None, apron=None, bandana=None):
    faces = ["down", "up", "right", "left"]
    frames_all = []
    for facing in faces:
        for frame in range(4):
            frames_all.append(draw_body(coat, coat_d, pants, hair, hat, apron, bandana, frame, facing))
    # pack rows: dir0 row0 cols0-3 ...
    from PIL import Image
    sheet_img = Image.new("RGBA", (FW * 4, FH * 4), (0, 0, 0, 0))
    for i, f in enumerate(frames_all):
        sheet_img.alpha_composite(f.img, ((i % 4) * FW, (i // 4) * FH))
    return sheet_img


CHARS = {
    # player captain
    "captain":   dict(coat=hexc("#8a2f2f"), coat_d=hexc("#6d2525"), pants=hexc("#2f3a55"), hair=hexc("#3a2a20"), hat="tricorn"),
    "npc_a":     dict(coat=hexc("#35604a"), coat_d=hexc("#294b3a"), pants=hexc("#4a4034"), hair=hexc("#241a14"), hat="bandana", bandana=hexc("#b3402a")),
    "npc_b":     dict(coat=hexc("#5a4a86"), coat_d=hexc("#46396b"), pants=hexc("#33313d"), hair=hexc("#6b4a28"), hat="cap"),
    "npc_c":     dict(coat=hexc("#866a3a"), coat_d=hexc("#6b5430"), pants=hexc("#3d4a3a"), hair=hexc("#1f1a1a"), apron=hexc("#d8ccb4")),
    "npc_d":     dict(coat=hexc("#3a5a86"), coat_d=hexc("#2f486b"), pants=hexc("#2b2b33"), hair=hexc("#8a8378"), hat="tricorn"),
    "npc_e":     dict(coat=hexc("#7d1f1f"), coat_d=hexc("#641818"), pants=hexc("#24242c"), hair=hexc("#141018"), hat="bandana", bandana=hexc("#141018")),
    "npc_f":     dict(coat=hexc("#c8c0aa"), coat_d=hexc("#a89f8a"), pants=hexc("#5a5348"), hair=hexc("#d8d2c4"), apron=hexc("#8a7a5e")),
    "navy_off":  dict(coat=hexc("#1d3b6e"), coat_d=hexc("#162d55"), pants=hexc("#1d3b6e"), hair=hexc("#3a2a20"), hat="tricorn"),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, kw in CHARS.items():
        img = sheet(**kw)
        img.save(os.path.join(OUT, f"{name}.png"))
    print(f"characters: {len(CHARS)} sheets written")


if __name__ == "__main__":
    main()
