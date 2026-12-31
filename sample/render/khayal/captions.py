"""captions.py — heavy white Arabic captions with thick black ring outline."""
from __future__ import annotations
from functools import lru_cache

import numpy as np

from . import text as T
from .gfx import over_centered, scale_sprite
from .easing import prog, EASE

CAP_SIZE = 56.0          # 5.2 % of 1080
CAP_OUTLINE = 5.32       # 0.095 em
CAP_MAXW = 0.78 * 1920
CAP_Y = 0.88 * 1080
CAP_Y_UI = 0.905 * 1080
LINE_H = 1.45


@lru_cache(maxsize=64)
def _sprite(text: str):
    sp, meta = T.text_block(text, 'cairo', 900, CAP_SIZE, max_width=CAP_MAXW, line_height=LINE_H,
                            align='center', outline='#000000', outline_px=CAP_OUTLINE,
                            rtl=True, shadow_px=0.0)
    return sp


def draw_captions(frame: np.ndarray, t: float, cues, y=None):
    """Composite the active caption chunk with the 0.14 s pop-in (outBack)."""
    active = None
    for c in cues:
        if c['start'] - 0.02 <= t < c['end'] + 0.12:
            active = c
            break
    if active is None:
        return
    sp = _sprite(active['text'])
    if sp is None:
        return
    age = t - active['start']
    if age < 0:
        opacity = 1.0 + age / 0.02 if age > -0.02 else 0.0
        pop = 0.0
        scale = 0.82
    else:
        pop = prog(age, 0.0, 0.14, EASE['outBack'])
        scale = 0.82 + 0.18 * pop
        opacity = min(1.0, age / 0.06)
    cy = CAP_Y if y is None else y
    x0 = int(round(cy - sp.shape[0] / 2))
    if abs(scale - 1.0) > 1e-3:
        sp = scale_sprite(sp, scale)
    # anchor: centred horizontally, centred vertically at CAP_Y
    over_centered(frame, sp, 1920 / 2, cy, opacity)
