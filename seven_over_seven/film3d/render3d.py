# -*- coding: utf-8 -*-
"""render3d.py — Seven Over Seven, 3D/2D hybrid cut.

Frames: ray-traced 3D scenes (7 scenes) + flat 2D captions (HarfBuzz) + paper grain / bloom / vignette.
Usage:  python3 render3d.py --stills 12,60 --out /tmp/stills
        python3 render3d.py --video ../build/seven_over_seven_3d.mp4 --audio ../build/mix.wav
"""
from __future__ import annotations
import argparse, math, subprocess, sys, time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'film'))
sys.path.insert(0, str(HERE.parent.parent / 'sample' / 'render'))
from tracer import render as rt_render  # noqa
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('s3d_scenes', str(HERE / 'scenes.py'))
S3D = _ilu.module_from_spec(_spec); _spec.loader.exec_module(S3D)
import timeline as TL  # noqa
from khayal import captions as CAP  # noqa
# 2D captions helpers from the flat cut (load film/render.py explicitly — 'render' collides with sample/render/render.py)
_spec2 = _ilu.spec_from_file_location('sos_render2d', str(HERE.parent / 'film' / 'render.py'))
R2D = _ilu.module_from_spec(_spec2); _spec2.loader.exec_module(R2D)

W, H, FPS = 1920, 1080, 30
DURATION = TL.DURATION
RW, RH = 960, 540   # ray-traced at 540p then upscaled x2 with lanczos + paper/ink overlay (painterly look, ≈3x faster)
TEX = HERE / 'textures'


@lru_cache(maxsize=1)
def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2); dy = (yy - H / 2) / (H / 2)
    d = np.sqrt(dx * dx + dy * dy) / 1.42
    return (1.0 - 0.36 * np.clip(d, 0, 1) ** 2.2)[..., None]


@lru_cache(maxsize=8)
def _grain(seed=1):
    r = np.random.default_rng(seed)
    n = r.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (n.max() - n.min()) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255.0 - 0.5
    return n[..., None]


def _bloom(fr, thresh=0.80, strength=0.30):
    lum = fr[..., 0] * 0.3 + fr[..., 1] * 0.55 + fr[..., 2] * 0.15
    mask = np.clip((lum - thresh) / (1.0 - thresh), 0.0, 1.0) ** 1.4
    if mask.max() <= 0.0: return fr
    bright = fr * mask[..., None]
    small = Image.fromarray((np.clip(bright, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    from PIL import ImageFilter
    small = small.filter(ImageFilter.GaussianBlur(6))
    big = np.asarray(small.resize((W, H), Image.BILINEAR), np.float32) / 255.0
    return np.clip(fr + big * strength, 0, 1)


def room_frame(t):
    scn = TL.scene_at(t)
    tl = t - scn['t0']
    out = S3D.SCENES[scn['id']](tl, scn['t1'] - scn['t0'], t)
    if out.get('black'):
        return np.zeros((H, W, 3), np.float32), scn
    cam_pos, cam_tgt, fov = out['cam']
    img, obj, dep, face = rt_render(out['sc'], cam_pos, cam_tgt, fov=fov, W=RW, H=RH, expo=out.get('expo', 1.3),
                                    faces=out['faces'], outline=True, outline_rad=1, outline_strength=0.92)
    fr = np.clip(img.astype(np.float32), 0, 1)
    # crisp-upscale: unsharp mask after upscale restores the ink edge after 540p→1080p
    im = Image.fromarray((fr * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    from PIL import ImageFilter
    im = im.filter(ImageFilter.UnsharpMask(radius=2.0, percent=90, threshold=2))
    fr = np.asarray(im, np.float32) / 255.0
    fr = np.clip((fr - 0.5) * 1.06 + 0.5 + 0.01, 0, 1)
    fr = _bloom(fr, 0.80, 0.26)
    # painterly 2D texture layer over the 3D: watercolour paper mottle + soft ink multiply
    import importlib.util as _ilu2
    spec2 = _ilu2.spec_from_file_location('sos2d_lib', str(HERE.parent / 'film' / 'lib.py'))
    # (cheap: reuse cached grain field as paper mottle — multiplied softly so it reads as painted paper)
    g2 = _grain(scn['id'] + 10)
    fr = fr * (1.0 + 0.07 * g2) + 0.012 * g2
    # warm/cool grade per scene palette
    fr = fr * _vignette()
    fr = fr + _grain(scn['id'])[..., :] * 0.018
    # slow push-in already in camera; add a tiny weight shift
    return np.clip(fr, 0, 1), scn


def frame_at(t):
    sc = TL.scene_at(t)
    tl = t - sc['t0']
    fr, _ = room_frame(t)
    img = Image.fromarray((np.clip(fr, 0, 1) * 255).astype(np.uint8))
    # captions (same CUES as the 2D cut) — not during blackout/title card
    in_black = TL.BLACKOUT[0] <= t <= TL.BLACKOUT[1]
    if t >= 3.6 and not in_black:
        R2D.draw_captions(img, t)
    # chapter card (first 3.6s of each scene) as a flat 2D overlay
    if 0.4 < tl < 3.6 and not in_black:
        a = min(1.0, (tl - 0.4) / 0.5) * min(1.0, max(0.0, (3.6 - tl) / 0.5))
        arr = np.asarray(img, np.float32) / 255.0
        import lib as L2
        sc_ = dict(id=sc['id'], t0=sc['t0'], t1=sc['t1'], ar='', en=['The Keeper’s Room', 'The Pier', 'One Hundred and Thirty-Two Steps', 'The Black Room', 'Fog and Storm', 'The Pier at Dawn', 'Noon — Seven Over Seven'][sc['id'] - 1], look='', pal=sc['pal'])
        cv = L2.Canvas((0, 0, 0)); cv.img = img
        L2.chapter_card(cv, sc_, tl - 0.4, dur=3.2)
        img = cv.img
    # end: cut to black on the echo of the seventh horn
    FADE0, FADE1 = 345.9, 347.2
    if t > FADE0:
        k = 1.0 - min(1.0, (t - FADE0) / (FADE1 - FADE0)); k = k * k
        img = Image.fromarray((np.asarray(img, np.float32) * k).astype(np.uint8))
    return img, sc


def encode(out_path, audio=None, t0=0.0, t1=DURATION, vs=1.0, crf=18, preset='medium'):
    import imageio_ffmpeg
    FF = imageio_ffmpeg.get_ffmpeg_exe()
    out_path = Path(out_path); out_path.parent.mkdir(parents=True, exist_ok=True)
    f0 = int(round(t0 * FPS)); f1 = int(round(t1 * FPS)); total = f1 - f0
    ow, oh = int(W * vs), int(H * vs)
    cmd = [FF, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if audio:
        cmd += ['-ss', f'{t0:.3f}', '-t', f'{(t1 - t0):.3f}', '-i', str(audio)]
    if vs != 1.0:
        cmd += ['-vf', f'scale={ow}:{oh}:flags=lanczos', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20']
    else:
        cmd += ['-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                '-level', '4.2', '-g', str(FPS * 2), '-bf', '2', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
    cmd += ['-movflags', '+faststart', str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    ts = time.time()
    for i in range(f0, f1):
        t = i / FPS
        img, sc = frame_at(t)
        proc.stdin.write(img.tobytes())
        if (i - f0) % 30 == 0 or i == f1 - 1:
            el = time.time() - ts; done = i - f0 + 1
            print(f'[{sc["id"]}] frame {i} {done}/{total}  {done / max(el, 1e-3):.2f} fps  eta {(total - done) / max(done / max(el, 1e-3), 1e-3):.0f}s', flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f'ffmpeg failed {rc}')
    print('rendered', out_path, round(time.time() - ts, 1), 's')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', default=None)
    ap.add_argument('--out', default='/tmp')
    ap.add_argument('--video', default=None)
    ap.add_argument('--audio', default=None)
    ap.add_argument('--t0', type=float, default=0.0)
    ap.add_argument('--t1', type=float, default=DURATION)
    ap.add_argument('--vs', type=float, default=1.0)
    ap.add_argument('--crf', type=int, default=18)
    ap.add_argument('--preset', default='medium')
    a = ap.parse_args()
    if a.stills:
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        for ts in a.stills.split(','):
            t = float(ts)
            t0 = time.time()
            img, sc = frame_at(t)
            p = out / f'sos3d_{t:06.2f}_s{sc["id"]}.jpg'
            img.save(p, quality=92)
            print(t, sc['id'], round(time.time() - t0, 2), 's ->', p)
    if a.video:
        encode(a.video, a.audio, a.t0, a.t1, a.vs, a.crf, a.preset)


if __name__ == '__main__':
    main()
