"""engine.py — frame composition for the KHAYAL sample.

render_frame(t, prev_frame) returns a float32 RGB frame (1080p). Deterministic: pure
function of t (plus the previous shot's frozen frame for dissolve transitions).
"""
from __future__ import annotations
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from . import characters as CH
from . import ui as UI
from . import title as TITLE
from . import fx as FX
from . import captions as CAP
from .gfx import (new_frame, from_pil, to_pil, over, over_centered, scale_sprite, rotate_sprite,
                  grade_crimson, apply_vignette, vignette_mask, blur_frame, hex_rgb, solid_sprite)
from .easing import prog, clamp01, lerp, noise1, keyframes
from .timeline import SHOTS, CUES, MUG_KEYS, W, H, FPS, DURATION

BUILD = Path(__file__).resolve().parents[2] / 'build'
PLATES = BUILD / 'plates'

CHAR_SCALE = 0.42  # sprite pixel scale (px per world unit = 360 * 0.42 = 151 px/unit)


# ------------------------------------------------------------------ caches
@lru_cache(maxsize=8)
def _plate(name: str) -> Image.Image:
    for d in (PLATES, BUILD.parent / 'assets' / 'plates'):
        f = d / f'room_{name}.png'
        if f.exists():
            return Image.open(f).convert('RGB')
    raise FileNotFoundError(f'room_{name}.png not found — run sample/render/plates.py first')


@lru_cache(maxsize=1)
def _vignette():
    return vignette_mask(W, H, 0.30, 2.4)


@lru_cache(maxsize=8)
def _grain_fields():
    rng = np.random.default_rng(1234)
    out = []
    for i in range(8):
        g = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
        g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)
        out.append(g)
    return out


@lru_cache(maxsize=96)
def _char_sprite(style, pose, expr, blink, yaw_q, talk_q, look_q, crisis_q, seed):
    return CH.render_character(style=style, pose=pose, expression=expr, mouth=talk_q,
                               blink=blink, yaw_deg=yaw_q, look=(look_q, 0.05), crisis=crisis_q,
                               sprite_scale=CHAR_SCALE, noise_seed=seed)


def _room_plate_frame(plate_name, cam, t_local, dur, shot, t_abs):
    plate = _plate(plate_name)
    pw, ph = plate.size
    p = prog(t_local, 0.0, dur, 'inOut')
    cx = lerp(cam['x0'], cam['x1'], p)
    cy = lerp(cam['y0'], cam['y1'], p)
    s = lerp(cam['s0'], cam['s1'], p)
    # handheld
    shake = shot.get('shake', 0.0)
    if shake > 0:
        cx += noise1(t_abs * 0.9, 11) * shake * 0.5
        cy += noise1(t_abs * 0.8, 23) * shake * 0.5
        s *= 1.0 + noise1(t_abs * 0.6, 5) * shake * 0.25
    # crop window in plate pixels: s=1 shows the full plate (which is 16:9)
    s = max(s, 1.002)
    cw = pw / s
    ch = cw * H / W
    if ch > ph:
        ch = ph
        cw = ch * W / H
    x0 = cx * pw - cw / 2
    y0 = cy * ph - ch / 2
    x0 = min(max(x0, 0.0), pw - cw)
    y0 = min(max(y0, 0.0), ph - ch)
    box = (x0, y0, x0 + cw, y0 + ch)
    img = plate.resize((W, H), Image.LANCZOS, box=box)
    fr = from_pil(img)
    # depth of field: slight blur, stronger on close-up plates
    fr = blur_frame(fr, 0.8)
    return fr


def _composite_chars(fr, shot, t_local, t_abs):
    for c in shot.get('chars', []):
        style = c.get('style', 'hero')
        pose = c.get('pose', 'sit')
        expr = c.get('expr', 'neutral')
        # blinking every ~4.2 s (0.14 s), offset per char
        off = (sum(ord(ch) for ch in c['id']) % 40) * 0.1
        bt = (t_abs + off + 1.7) % 4.2
        blink = bt < 0.14
        talk = c.get('talk', False)
        mouth = 0.0
        if talk:
            mouth = 0.5 + 0.5 * math.sin(t_abs * math.tau * 3.5)
            mouth = round(mouth * 3) / 3.0
        yaw_q = round(c.get('yaw_deg', 0) / 4.0) * 4.0
        look = c.get('look', (0.0, 0.0))
        look_q = round(look[0] * 2) / 2.0
        crisis_q = round(shot.get('_crisis_now', 0.0) * 4) / 4.0
        spr = _char_sprite(style, pose, expr, blink, yaw_q, float(mouth), look_q, crisis_q, 3)
        sp = spr['sprite']
        anchor = spr['anchor']
        target_scale = c.get('scale', 0.4) / CHAR_SCALE  # relative to sprite scale
        if abs(target_scale - 1.0) > 1e-2:
            sp = scale_sprite(sp, target_scale)
            ax, ay = anchor[0] * target_scale, anchor[1] * target_scale
        else:
            ax, ay = anchor
        # idle breathing bob
        bob = math.sin(t_abs * math.tau / 4.0 + (sum(ord(ch) for ch in c['id']) % 7)) * 0.006 * H / 1080 * 6
        # float (crisis)
        fy = 0.0
        if c.get('float'):
            fy = -c['float'] * H * (0.55 + 0.25 * math.sin(t_abs * 0.8))
        x = c['x'] * W - ax
        y = c['y'] * H - ay + bob + fy
        # soft ground shadow for sit pose (on chair/desk) and stand
        if pose == 'sit' and not c.get('float'):
            sh = CH.soft_shadow_sprite(int(220 * c.get('scale', 0.4) / 0.36), int(34 * c.get('scale', 0.4) / 0.36), 0.35)
            over(fr, sh, int(c['x'] * W - sh.shape[1] / 2), int(c['y'] * H - sh.shape[0] * 0.42))
        over(fr, sp, int(x), int(y))


def _room_frame(shot, t_abs, dur):
    tl = t_abs - shot['t0']
    p = prog(tl, 0.0, max(dur, 0.01), 'inOut')
    g0, g1 = shot.get('grade', (0.0, 0.0))
    crisis = lerp(g0, g1, p)
    shot = dict(shot)
    shot['_crisis_now'] = crisis
    fr = _room_plate_frame(shot['plate'], shot['cam'], tl, dur, shot, t_abs)
    # dust motes (more visible in crisis)
    FX.draw_dust(fr, seed=7 + (sum(ord(ch) for ch in shot['id']) % 13), t=t_abs, count=int(18 + 14 * crisis), intensity=0.8 + 0.5 * crisis)
    # characters
    _composite_chars(fr, shot, tl, t_abs)
    # falling mug (slow-mo)
    if shot.get('mug'):
        FX.composite_mug(fr, t_abs, MUG_KEYS)
    # cracks (in screen space, on top of the graded frame)
    if shot.get('cracks'):
        for c in shot['cracks']:
            FX.Crack(c['x'], c['y'], c['at'], c.get('branches', 11), c.get('seed', 7)).draw(fr, tl)
    # camera roll (dutch)
    if shot.get('roll'):
        r0, r1 = shot['roll']
        roll = lerp(r0, r1, p)
        if abs(roll) > 1e-4:
            fr = _rotate_frame(fr, math.degrees(roll))
    # grade (amber -> crimson)
    grade_crimson(fr, crisis)
    # vignette + grain (12 fps reseed)
    fr *= _vignette()
    gi = (int(round(t_abs * 12)) % len(_grain_fields()))
    fr += _grain_fields()[gi][..., None] * (0.016 + 0.010 * crisis)
    return np.clip(fr, 0, 1)


def _rotate_frame(fr: np.ndarray, deg: float) -> np.ndarray:
    """Rotate the frame around its centre (bicubic), cropping back to canvas."""
    img = to_pil(fr).rotate(-deg, resample=Image.BICUBIC, expand=False)
    return from_pil(img)


def _ui_frame(shot, t_abs):
    dur = shot['t1'] - shot['t0']
    ui_spec = dict(shot['ui'])
    ui_spec['t0'] = 0.0
    ui_spec['t1'] = dur
    tl = t_abs - shot['t0']
    fr = UI.draw_ui_frame(W, H, ui_spec, tl, lang='ar')
    # gentle grain/vignette to keep it screen-like (lighter than 3D)
    fr *= (1.0 - (1.0 - _vignette()) * 0.45)
    gi = (int(round(t_abs * 12)) % len(_grain_fields()))
    fr += _grain_fields()[gi][..., None] * 0.006
    return np.clip(fr, 0, 1)


def _find_shot(t):
    for i, s in enumerate(SHOTS):
        if s['t0'] <= t < s['t1']:
            return i, s
    return len(SHOTS) - 1, SHOTS[-1]


def _dive_frame(t, prev_snapshot):
    """Monitor dive 5.6 → 6.4 s: zoom into the monitor, UI dissolves up."""
    s01 = SHOTS[0]
    ui_shot = SHOTS[2]
    dur = 0.8
    tl = t - s01['t1']
    p = prog(tl, 0.0, dur, 'inOutStrong')
    # zoom room frame toward the monitor screen (around 7.2% x, 40% y in the wide frame)
    fr = prev_snapshot.copy() if prev_snapshot is not None else _room_frame(s01, s01['t1'] - 1 / FPS, s01['t1'] - s01['t0'])
    z = 1.0 + 2.6 * p * p
    # crop around target point
    tx, ty = 0.085, 0.40
    cw, chh = W / z, H / z
    cx = tx * W + (W / 2 - tx * W) * p * 0.5 + (0.5 - tx) * (W - cw) * 0.9 * p
    cy = ty * H + (H / 2 - ty * H) * p * 0.5 + (0.5 - ty) * (H - chh) * 0.9 * p
    x0 = min(max(cx - cw / 2, 0), W - cw)
    y0 = min(max(cy - chh / 2, 0), H - chh)
    img = to_pil(fr).crop((int(x0), int(y0), int(x0 + cw), int(y0 + chh))).resize((W, H), Image.BICUBIC)
    fr = from_pil(img)
    fr = blur_frame(fr, 5.0 * (1 - p) * p * 4)
    # UI appears during the dive (starts at 5.85)
    ui_a = prog(t, 5.85, 0.55, 'inOut')
    if ui_a > 0:
        ufr = _ui_frame(ui_shot, min(max(t, ui_shot['t0']), ui_shot['t1'] - 1e-3))
        fr = fr * (1 - ui_a) + ufr * ui_a
    # white flash peak at p≈0.75
    fl = max(0.0, 1 - abs(p - 0.72) * 5.0) * 0.16
    if fl > 0:
        fr = fr + (1 - fr) * fl
    return np.clip(fr, 0, 1)


def _title_frame(shot, t_abs, dur):
    tl = t_abs - shot['t0']
    fr = TITLE.draw_title(tl, 0.0, shot['title']['main'], shot['title']['sub'], W, H)
    # end fade to black (last 0.45 s)
    rem = dur - tl
    if rem < 0.45:
        fr *= clamp01(rem / 0.45)
    gi = (int(round(t_abs * 12)) % len(_grain_fields()))
    fr += _grain_fields()[gi][..., None] * 0.007 * (1 - clamp01((rem - 0.45) / 0.4) if rem > 0.45 else 0)
    return np.clip(fr, 0, 1)


class Renderer:
    def __init__(self):
        self.prev_end_frame = None   # frozen frame at the end of the previous shot (for dissolves)
        self.frames = {}             # shot index -> frozen first frame etc.

    def render(self, t: float):
        i, shot = _find_shot(t)
        kind = shot['kind']
        dur = shot['t1'] - shot['t0']
        fr = None
        if kind == 'room':
            fr = _room_frame(shot, t, dur)
        elif kind == 'ui':
            fr = _ui_frame(shot, t)
        elif kind == 'dive':
            snap = self.frames.get(('room_end', 0))
            fr = _dive_frame(t, snap)
        elif kind == 'title':
            fr = _title_frame(shot, t, dur)
        # transitions
        tr = shot.get('trans')
        if tr:
            ttype, tdur = tr
            age = t - shot['t0']
            if ttype == 'dip-black' and age < tdur:
                k = prog(age, 0.0, tdur, 'outCubic')
                fr = fr * k
            elif ttype == 'dissolve' and age < tdur and self.prev_end_frame is not None:
                k = prog(age, 0.0, tdur, 'inOut')
                fr = self.prev_end_frame * (1 - k) + fr * k
        # captions on top of 3D/UI (not on the title card)
        if kind in ('room',):
            CAP.draw_captions(fr, t, CUES)
        elif kind == 'ui':
            # captions also on UI shots (reference shows them on everything)
            CAP.draw_captions(fr, t, CUES, y=CAP.CAP_Y_UI)
        # global fade to black at the very end
        if t > DURATION - 0.35:
            fr = fr * clamp01((DURATION - t) / 0.35)
        return fr, (i, shot)

    def on_shot_boundary(self, i_prev: int, frame_prev: np.ndarray):
        """Called by the render loop when moving to a new shot — stores the frozen end frame."""
        self.prev_end_frame = frame_prev.copy()
        if i_prev == 0:
            self.frames[('room_end', 0)] = frame_prev.copy()
