"""film3d.py — KHAYAL 3D episode frame engine + timeline (21.5 s, 1080p30).

Shot list (all room shots are true 3D ray-traced frames):
  a1-wide   room establishing (hero at desk, turns head to camera)
  a2-mid    medium close on hero: asks -> thinks -> answers "تمّ" -> smug
  a3-mug    slow-mo: red mug lifts off the desk and floats in frozen time
  a4-crisis whole room turns crimson, hero floats, shock
  t1-ui     flat 2D insert: chat app "خيال" — request "أرجعني عشر ثوانٍ إلى الوراء" (Claude-style screen)
  a5-crisis crimson room, hero shock, cracked frame + shake
  a6-title  series title card
Usage:
  python3 film3d.py --stills 2.0,7.5 --scale 0.5 --out /tmp
  python3 film3d.py --video out/khayal_sample3d.mp4 --t0 0 --t1 21.5 --audio ../build/audio/mix.wav
"""
from __future__ import annotations
import argparse
import math
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'render'))

from tracer import Scene3D, render as rt_render  # noqa: E402
from room import build_room, rot_xyz  # noqa: E402
from character import Character3D  # noqa: E402
import motion as MOT  # noqa: E402

from khayal import captions as CAP, title as TITLE, ui as UI  # noqa: E402
from khayal import fx as FX  # noqa: E402
from khayal.timeline import CUES  # noqa: E402  (same VO timing as the 2.5D cut -> reuse mix.wav)
from khayal.gfx import grade_crimson, vignette_mask, to_pil, from_pil  # noqa: E402
from khayal.easing import prog, clamp01, lerp, noise1  # noqa: E402

W, H, FPS = 1920, 1080, 30
DURATION = 47.5
HERO_POS = (-2.85, 1.05, 0.95)

# ---------------------------------------------------------------- shot list
SHOTS = [
    # ---- 1. establishing: hero at the desk, narration line 1 --------------------------------
    dict(id='a1-wide', kind='room', t0=0.0, t1=5.6, trans=('dip-black', 0.8),
         cam=[(0.0, (-1.25, 2.30, 5.85), (-2.15, 1.55, 0.55), 44.0), (5.6, (-1.75, 2.12, 5.15), (-2.50, 1.55, 0.70), 42.0)],
         char=dict(expr='neutral', turn_keys=[(0.0, 8.0), (1.5, 8.0), (2.5, 52.0), (5.6, 46.0)],
                   look=(0.25, 0.0), typing=True),
         grade=(0.0, 0.0), shake=0.003),
    # ---- 2. flat UI insert: chat app, request typed and sent (VO line 2) ----------------------
    dict(id='t1-ui-picker', kind='ui', t0=5.6, t1=12.4, trans=('dissolve', 0.35),
         ui=dict(kind='picker', typed='أرجعني عشر ثوانٍ إلى الوراء', type_start=2.75, cps=13.0, send_at=6.25)),
    dict(id='t2-ui-typing', kind='ui', t0=12.4, t1=14.0,
         ui=dict(kind='typing', typed='أرجعني عشر ثوانٍ إلى الوراء', type_start=0.15, bubble_at=0.35)),
    dict(id='t3-ui-thinking', kind='ui', t0=14.0, t1=19.0,
         ui=dict(kind='thinking', typed='أرجعني عشر ثوانٍ إلى الوراء', thinking_at=0.35,
                 **{'from': 0, 'to': 180, 'think_dur': 3.1}, done_at=3.55, answer='تمّ.')),
    # ---- 3. hero: smug "تمّ" -------------------------------------------------------------------
    dict(id='a2-mid', kind='room', t0=19.0, t1=21.0,
         cam=[(0.0, (-1.62, 2.12, 4.25), (-2.58, 1.94, 0.88), 38.0), (2.0, (-1.38, 2.06, 3.88), (-2.56, 1.96, 0.88), 36.0)],
         char=dict(expr='smug', turn_keys=[(0.0, 112.0), (2.0, 122.0)], look=(0.0, 0.0), nod=-2.0, typing=False),
         grade=(0.0, 0.0), shake=0.004),
    # ---- 4. UI error ------------------------------------------------------------------------
    dict(id='t4-ui-error', kind='ui', t0=21.0, t1=23.8,
         ui=dict(kind='error', press_at=1.55, paid_at=2.05)),
    # ---- 5. hero deadpan ------------------------------------------------------------------------
    dict(id='a3-deadpan', kind='room', t0=23.8, t1=25.4,
         cam=[(0.0, (-1.45, 2.06, 3.95), (-2.57, 1.98, 0.88), 36.0), (1.6, (-1.38, 2.04, 3.80), (-2.57, 1.98, 0.88), 35.0)],
         char=dict(expr='sleepy', turn_keys=[(0.0, 122.0), (1.6, 118.0)], look=(0.0, 0.1), nod=3.0, typing=False),
         grade=(0.0, 0.0), shake=0.003),
    # ---- 6. UI control panel ----------------------------------------------------------------
    dict(id='t5-ui-control', kind='ui', t0=25.4, t1=31.0,
         ui=dict(kind='control', dial_at=1.15, dial_dur=2.75, **{'from': 0.05, 'to': 0.35},
                 cursor_at=4.15, check_at=4.90, warn_at=5.15)),
    # ---- 7. room darkens (warning) ------------------------------------------------------------
    dict(id='a4-sneak', kind='room', t0=31.0, t1=32.4, trans=('dissolve', 0.45),
         cam=[(0.0, (-1.60, 2.18, 5.30), (-2.40, 1.55, 0.65), 42.0), (1.4, (-1.72, 2.24, 5.15), (-2.45, 1.57, 0.65), 42.0)],
         char=dict(expr='worried', turn_keys=[(0.0, 30.0), (1.4, 22.0)], look=(0.0, 0.0), typing=True),
         grade=(0.08, 0.38), shake=0.004),
    # ---- 8. slow-mo: the red mug lifts off the desk -------------------------------------------
    dict(id='a5-mug', kind='room', t0=32.4, t1=36.4,
         cam=[(0.0, (-2.98, 1.80, 2.85), (-3.78, 1.26, 1.20), 35.0), (4.0, (-2.78, 1.72, 2.45), (-3.76, 1.36, 1.18), 32.0)],
         char=None, mug=True, grade=(0.38, 0.74), shake=0.006),
    # ---- 9. crisis: crimson room, hero floats -------------------------------------------------
    dict(id='a6-crisis', kind='room', t0=36.4, t1=38.4,
         cam=[(0.0, (-1.05, 2.45, 5.40), (-2.20, 1.72, 0.45), 45.0), (2.0, (-1.18, 2.58, 5.05), (-2.24, 1.78, 0.45), 43.5)],
         char=dict(expr='shock', turn_keys=[(0.0, 44.0), (2.0, 30.0)], look=(0.0, -0.2), float=0.05, typing=False),
         grade=(0.0, 0.0), crisis=True, expo=1.45, shake=0.012, roll=(-0.03, 0.06)),
    # ---- 10. the room breaks ----------------------------------------------------------------
    dict(id='a7-crack', kind='room', t0=38.4, t1=41.0,
         cam=[(0.0, (-0.90, 2.48, 4.95), (-2.15, 1.68, 0.50), 43.0), (2.6, (-1.25, 2.62, 4.45), (-2.22, 1.74, 0.50), 41.0)],
         char=dict(expr='shock', turn_keys=[(0.0, 84.0), (2.6, 70.0)], look=(0.0, -0.2), float=0.09, typing=False),
         grade=(0.0, 0.0), crisis=True, expo=1.45, shake=0.018, roll=(0.06, -0.07),
         cracks=[dict(x=0.44, y=0.16, at=0.15, branches=13, seed=3),
                 dict(x=0.30, y=0.42, at=0.85, branches=8, seed=11)]),
    # ---- 11. title ----------------------------------------------------------------------------
    dict(id='a8-title', kind='title', t0=41.0, t1=DURATION, trans=('dip-black', 0.5),
         title=dict(main='خيال', sub='الحلقة الأولى · ثانيتان')),
]

MUG_KEYS = [  # t, x, y, z, rot_deg (tumble: floats up off the desk in frozen time)
    (32.4, -3.78, 1.13, 1.22, 0.0),
    (32.9, -3.78, 1.13, 1.22, 0.0),
    (34.0, -3.76, 1.22, 1.21, 16.0),
    (35.2, -3.73, 1.34, 1.19, 38.0),
    (36.4, -3.70, 1.47, 1.17, 56.0),
]


def _cam_at(keys, t, dur):
    p = prog(t, 0.0, dur, 'inOut')
    pos = np.array([lerp(keys[0][1][i], keys[-1][1][i], p) for i in range(3)])
    tgt = np.array([lerp(keys[0][2][i], keys[-1][2][i], p) for i in range(3)])
    fov = lerp(keys[0][3], keys[-1][3], p)
    return pos, tgt, fov


def _key_lerp(keys, tl):
    if tl <= keys[0][0]:
        return keys[0][1]
    if tl >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= tl <= keys[i + 1][0]:
            p = prog(tl, keys[i][0], keys[i + 1][0], 'inOut')
            return lerp(keys[i][1], keys[i + 1][1], p)
    return keys[-1][1]


def _set_char(ch, shot, t_local, dur, t_abs):
    """Evaluate the fluid motion state for this shot/time and push it into the character."""
    st = MOT.motion(shot['id'], t_local, dur, t_abs)
    fp = {}
    if 'brow_lift' in st:
        fp['brow_lift'] = st['brow_lift']
    if st.get('expr_squint'):
        fp['eye_squint'] = st['expr_squint']
    return ch.build(expression=st['expr'], mouth=0.0, blink=st['blink'], look=st['look'], arm_pose='type',
                    head_turn=st['turn'], head_nod=st['nod'], head_tilt=(st['tilt'], 0.0),
                    bob=0.0, float_y=st.get('float_y', 0.0),
                    viseme=st.get('viseme', 'rest'), mouth_open=st.get('mouth_open', 0.0),
                    expr2=st.get('expr2'), expr_w=st.get('expr_w', 0.0), face_params=fp or None,
                    sway=st.get('sway', (0.0, 0.0)), breath=st.get('breath', 0.5), twist=st.get('twist', 0.0),
                    typing=st.get('typing'), arms=st.get('arms'), arm_spread=min(1.0, st.get('float_y', 0.0) / 0.05) if st.get('arms') == 'float' else 0.0)


@lru_cache(maxsize=1)
def _heavier_field():
    rng = np.random.default_rng(77)
    g = np.zeros((H, W), np.float32)
    for k in range(3):
        n = rng.standard_normal((H // (8 * (k + 1)), W // (8 * (k + 1)))).astype(np.float32)
        n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255.0 - 0.5
        g += n * (0.9 ** k)
    return g


def _add_mug(sc, x, y, z, rot_deg):
    """Red mug: body + coffee + handle. rot_deg spins the handle around the mug axis (tumble cue)."""
    m_mug = sc.mat((0.66, 0.08, 0.09), spec=0.6, emit=(0.05, 0.005, 0.005))
    m_cof = sc.mat((0.12, 0.05, 0.03), spec=0.4)
    sc.cyl(x, z, y, y + 0.30, 0.15, 0.158, m_mug, occ=0)
    sc.cyl(x, z, y + 0.275, y + 0.30, 0.135, 0.135, m_cof, occ=0)
    a = math.radians(rot_deg)
    ca, sa = math.cos(a), math.sin(a)
    # local handle points (dx, dy, dz) relative to mug base centre; handle on +x side by default
    pts = [(0.14, 0.22, 0.0), (0.24, 0.22, 0.0), (0.24, 0.08, 0.0), (0.14, 0.08, 0.0)]
    wp = [(x + dx * ca + dz * sa, y + dy, z - dx * sa + dz * ca) for (dx, dy, dz) in pts]
    for i in range(3):
        sc.caps(wp[i], wp[i + 1], 0.032, m_mug, occ=0)


@lru_cache(maxsize=1)
def _vignette():
    return vignette_mask(W, H, 0.30, 2.4)


@lru_cache(maxsize=4)
def _bloom_kernels():
    from PIL import ImageFilter
    return None


def _bloom(fr, thresh=0.80, strength=0.34):
    """Soft highlight bloom: blur the bright pass and add it back (cheap PIL Gaussian)."""
    lum = fr[..., 0] * 0.3 + fr[..., 1] * 0.55 + fr[..., 2] * 0.15
    mask = np.clip((lum - thresh) / (1.0 - thresh), 0.0, 1.0) ** 1.4
    if mask.max() <= 0.0:
        return fr
    bright = fr * mask[..., None]
    small = Image.fromarray((np.clip(bright, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    from PIL import ImageFilter as _IF
    small = small.filter(_IF.GaussianBlur(6))
    big = np.asarray(small.resize((W, H), Image.BILINEAR), np.float32) / 255.0
    return np.clip(fr + big * strength, 0, 1)


@lru_cache(maxsize=8)
def _grain_fields():
    rng = np.random.default_rng(1234)
    out = []
    for i in range(8):
        g = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
        g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)
        out.append(g + np.zeros((H, W), np.float32))
    return out


class Film3D:
    def __init__(self):
        self._room_cache = None   # (shot_id, base_scene_without_char)

    # ------------------------------------------------------------ room shots
    def _base_scene(self, shot):
        sc = Scene3D()
        build_room(sc, wood_mug=not shot.get('mug'), crisis=bool(shot.get('crisis', False)))
        return sc

    def room_frame(self, shot, t, W_=W, H_=H):
        dur = shot['t1'] - shot['t0']
        tl = t - shot['t0']
        g0, g1 = shot.get('grade', (0.0, 0.0))
        crisis = lerp(g0, g1, prog(tl, 0.0, dur, 'inOut')) if shot.get('grade') else 0.0
        is_crisis_room = bool(shot.get('crisis', False))
        expo = float(shot.get('expo', 1.25))
        pos, tgt, fov = _cam_at(shot['cam'], tl, dur)
        if shot.get('shake', 0) > 0:
            pos = pos + np.array([noise1(t * 0.9, 11), noise1(t * 0.8, 23), 0.0]) * shot['shake']
            tgt = tgt + np.array([noise1(t * 0.7, 31), noise1(t * 0.6, 37), 0.0]) * shot['shake'] * 0.5
        roll = 0.0
        if shot.get('roll'):
            roll = lerp(shot['roll'][0], shot['roll'][1], prog(tl, 0.0, dur, 'inOut'))
        sc = self._base_scene(shot)
        info = None
        if shot.get('char'):
            ch = Character3D(sc, pose='sit', position=HERO_POS, facing=(-90.0,))
            info = _set_char(ch, shot, tl, dur, t)
        if shot.get('mug'):
            kt = tl + shot['t0']
            kk = MUG_KEYS
            if kt <= kk[0][0]:
                mx, my, mz, mr = kk[0][1:]
            elif kt >= kk[-1][0]:
                mx, my, mz, mr = kk[-1][1:]
            else:
                mx = kk[-1][1]
                for i in range(len(kk) - 1):
                    if kk[i][0] <= kt <= kk[i + 1][0]:
                        p = (kt - kk[i][0]) / (kk[i + 1][0] - kk[i][0])
                        pe = p * p * (1.6 - 0.6 * p)
                        mx = lerp(kk[i][1], kk[i + 1][1], pe); my = lerp(kk[i][2], kk[i + 1][2], pe)
                        mz = lerp(kk[i][3], kk[i + 1][3], pe); mr = lerp(kk[i][4], kk[i + 1][4], pe)
                        break
            _add_mug(sc, mx, my, mz, mr)
        img, obj, dep, face = rt_render(
            sc, pos, tgt, fov=fov, W=W_, H=H_, roll=roll, expo=expo,
            face_tex=info['face_tex'] if info else None,
            face_frame=info['face_frame'] if info else None,
            outline=True, outline_rad=2, outline_strength=0.9)
        fr = img.astype(np.float32)
        fr = np.clip(fr, 0, 1)
        # gentle contrast curve + warm lift
        fr = np.clip((fr - 0.5) * 1.06 + 0.5 + 0.012, 0, 1)
        # soft highlight bloom (window, bulbs, specular glints)
        fr = _bloom(fr, thresh=0.78, strength=0.30)
        eff_crisis = max(crisis, 0.32 if is_crisis_room else 0.0)
        if eff_crisis > 0.001:
            grade_crimson(fr, eff_crisis)
        # filmic texture: soft large-scale mottling for the "painted" 3D look
        fr *= (1.0 + 0.045 * _heavier_field()[..., None])
        fr = np.clip(fr, 0, 1)
        # dust motes
        FX.draw_dust(fr, seed=7 + (sum(ord(c) for c in shot['id']) % 13), t=t, count=int(18 + 14 * crisis), intensity=0.8 + 0.5 * crisis)
        # cracks
        if shot.get('cracks') and t >= shot['t0']:
            for c in shot['cracks']:
                FX.Crack(c['x'], c['y'], c['at'], c.get('branches', 11), c.get('seed', 7)).draw(fr, tl)
        # camera roll (dutch) applied as a 2D rotate of the finished frame
        if abs(roll) > 1e-4:
            img = to_pil(np.clip(fr, 0, 1)).rotate(-math.degrees(roll), resample=Image.BICUBIC, expand=False)
            fr = from_pil(img).astype(np.float32)
        fr *= _vignette()
        gi = int(round(t * 12)) % len(_grain_fields())
        fr += _grain_fields()[gi][..., None] * (0.014 + 0.008 * eff_crisis)
        return np.clip(fr, 0, 1)

    # ------------------------------------------------------------ flat inserts
    def ui_frame(self, shot, t):
        dur = shot['t1'] - shot['t0']
        tl = t - shot['t0']
        ui_spec = dict(shot['ui'])
        ui_spec['t0'] = 0.0
        ui_spec['t1'] = dur
        fr = UI.draw_ui_frame(W, H, ui_spec, tl, lang='ar')
        fr *= (1.0 - (1.0 - _vignette()) * 0.45)
        gi = int(round(t * 12)) % len(_grain_fields())
        fr += _grain_fields()[gi][..., None] * 0.006
        return np.clip(fr, 0, 1)

    def title_frame(self, shot, t):
        dur = shot['t1'] - shot['t0']
        tl = t - shot['t0']
        fr = TITLE.draw_title(tl, 0.0, shot['title']['main'], shot['title']['sub'], W, H)
        rem = dur - tl
        if rem < 0.45:
            fr = fr * clamp01(rem / 0.45)
        gi = int(round(t * 12)) % len(_grain_fields())
        fr = fr + _grain_fields()[gi][..., None] * 0.007
        return np.clip(fr, 0, 1)

    # ------------------------------------------------------------ dispatcher
    def shot_at(self, t):
        for i, s in enumerate(SHOTS):
            if s['t0'] <= t < s['t1']:
                return (len(SHOTS) - 1, SHOTS[-1]) if False else (i, s)
        return len(SHOTS) - 1, SHOTS[-1]

    def render(self, t, prev_end=None):
        i, shot = self.shot_at(t)
        kind = shot['kind']
        if kind == 'title':
            fr = self.title_frame(shot, t)
        elif kind == 'ui':
            fr = self.ui_frame(shot, t)
        else:
            fr = self.room_frame(shot, t)
        tr = shot.get('trans')
        if tr:
            ttype, tdur = tr
            age = t - shot['t0']
            if ttype == 'dip-black' and age < tdur:
                fr = fr * prog(age, 0.0, tdur, 'outCubic')
            elif ttype == 'dissolve' and age < tdur and prev_end is not None:
                k = prog(age, 0.0, tdur, 'inOut')
                fr = prev_end * (1.0 - k) + fr * k
        if kind != 'title':
            CAP.draw_captions(fr, t, CUES, y=(CAP.CAP_Y_UI if kind == 'ui' else None))
        if t > DURATION - 0.35:
            fr = fr * clamp01((DURATION - t) / 0.35)
        return np.clip(fr, 0, 1), (i, shot)


# ================================================================ CLI
def _encode_video(out_path, audio, t0, t1, scale, crf, preset):
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    f0 = int(round(t0 * FPS))
    f1 = int(round(t1 * FPS))
    total = f1 - f0
    ow, oh = int(W * scale), int(H * scale)
    cmd = [FFMPEG, '-y', '-hide_banner', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if audio:
        cmd += ['-ss', f'{t0:.3f}', '-t', f'{(t1 - t0):.3f}', '-i', audio]
    if scale != 1.0:
        cmd += ['-vf', f'scale={ow}:{oh}:flags=lanczos', '-c:v', 'libx264', '-preset', 'fast', '-crf', '18']
    else:
        cmd += ['-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-pix_fmt', 'yuv420p',
                '-profile:v', 'high', '-level', '4.2', '-g', str(FPS * 2), '-bf', '2',
                '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
    cmd += ['-movflags', '+faststart', str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    film = Film3D()
    last_i = None
    prev_fr = None
    t_start = time.time()
    for i in range(0, f1):
        t = i / FPS
        fr, (si, shot) = film.render(t)
        if last_i is None:
            last_i = si
        elif si != last_i:
            prev_snap = prev_fr
            if shot.get('trans') and shot['trans'][0] == 'dissolve' and (t - shot['t0']) < shot['trans'][1]:
                fr, _ = film.render(t, prev_end=prev_snap)
            last_i = si
            prev_fr = fr
        prev_fr = fr
        if i < f0:
            continue
        img = (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
        proc.stdin.write(img.tobytes())
        if (i - f0) % 30 == 0 or i == f1 - 1:
            el = time.time() - t_start
            done = i - f0 + 1
            rate = done / max(el, 1e-3)
            eta = (total - done) / max(rate, 1e-3)
            print(f'[{shot["id"]}] frame {i} ({done}/{total}) {rate:.1f} fps  eta {eta:.0f}s', flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f'ffmpeg failed with code {rc}')
    print(f'rendered {out_path} in {time.time() - t_start:.1f}s', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', default=None, help='comma-separated times (s)')
    ap.add_argument('--scale', type=float, default=0.5)
    ap.add_argument('--out', default='/tmp')
    ap.add_argument('--video', default=None)
    ap.add_argument('--audio', default=None)
    ap.add_argument('--t0', type=float, default=0.0)
    ap.add_argument('--t1', type=float, default=DURATION)
    ap.add_argument('--vscale', type=float, default=1.0)
    ap.add_argument('--crf', type=int, default=16)
    ap.add_argument('--preset', default='slow')
    a = ap.parse_args()
    if a.stills:
        out = Path(a.out)
        film = Film3D()
        for ts in a.stills.split(','):
            t = float(ts)
            t0 = time.time()
            fr, (i, shot) = film.render(t)
            im = Image.fromarray((np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8))
            if a.scale != 1:
                im = im.resize((int(W * a.scale), int(H * a.scale)), Image.LANCZOS)
            p = out / f'f3d_{t:05.2f}_{shot["id"]}.png'
            im.save(p)
            print(f'{t} {shot["id"]} {time.time() - t0:.1f}s -> {p}', flush=True)
    if a.video:
        _encode_video(a.video, a.audio, a.t0, a.t1, a.vscale, a.crf, a.preset)


if __name__ == '__main__':
    main()
