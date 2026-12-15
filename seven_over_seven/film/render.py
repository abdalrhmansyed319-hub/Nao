# -*- coding: utf-8 -*-
"""render.py — assemble «سبعةٌ على سبعة»: frames (flat scenes) + captions + title card → MP4 with the mix.

Usage:
  python3 render.py --stills 12,50 --out /tmp/stills
  python3 render.py --video ../build/seven_over_seven.mp4 --audio ../build/mix.wav
"""
from __future__ import annotations
import argparse
import csv
import math
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import lib as L  # noqa
import scenes as S  # noqa
import timeline as TL  # noqa

W, H, FPS = 1920, 1080, 30
DURATION = TL.DURATION


def load_texts():
    texts = {}
    p = ROOT / 'VO_lines.csv'
    if p.exists():
        for r in csv.DictReader(open(p, encoding='utf-8-sig')):
            texts[r['id']] = r['text']
    return texts


TEXTS = load_texts()
# build caption cues: (start, end, text) for main cues only (skip optional laughs)
CAPTION_CUES = []
import av  # noqa
for (lid, t) in TL.VO_CUES:
    fp = ROOT / 'fish' / 'final' / f'{lid}.mp3'
    if not fp.exists():
        continue
    c = av.open(str(fp)); d = float(c.duration or 0) / 1e6; c.close()
    if lid in TEXTS:
        CAPTION_CUES.append((t - 0.05, t + d + 0.15, lid, TEXTS[lid]))


@lru_cache(maxsize=96)
def cap_sprite(text):
    sp, meta = L.text_sprite(text, 'cairo', 900, 46, '#ffffff', '#000000', 4.6, True, max_w=0.78 * W)
    return sp


def draw_captions(img, t):
    act = None
    for (a, b, lid, txt) in CAPTION_CUES:
        if a <= t < b:
            act = (a, b, txt); break
    if not act:
        return
    a, b, txt = act
    sp = cap_sprite(txt)
    if sp is None:
        return
    arr = np.asarray(img, np.float32) / 255.0
    h, w = sp.shape[:2]
    x0 = int((W - w) / 2); y0 = int(0.885 * H - h / 2)
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + w), min(H, y0 + h)
    sub = sp[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    op = min(1.0, max(0.0, (t - a) / 0.08)) * min(1.0, max(0.0, (b - t) / 0.12))
    base = arr[Y0:Y1, X0:X1]
    arr[Y0:Y1, X0:X1] = sub[..., :3] * op + base * (1.0 - sub[..., 3:4] * op)
    img.paste(Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)))


@lru_cache(maxsize=8)
def title_sprite(kind='open'):
    if kind == 'open':
        main, sub = 'سبعةٌ على سبعة', 'Seven Over Seven'
    else:
        main, sub = 'خيال', ''
    return None


def draw_opening_title(cv_scene_done, t, t0=0.0, dur=3.4):
    """Opening card over scene 1's first seconds: big centred title."""
    pass


def _slow_camera(img, tl, dur, scene_id=1):
    """Wes-Anderson tableau camera: a very slow centred push-in (~3.5 %) + tiny lateral drift."""
    p = min(1.0, max(0.0, tl / max(dur, 1e-6)))
    e = p * p * (3 - 2 * p)
    z = 1.0 + 0.035 * e
    drift = 14.0 * math.sin(p * math.pi) * (1 if scene_id % 2 else -1)
    cw, chh = W / z, H / z
    cx = W / 2 + drift; cy = H / 2
    x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - chh / 2, 0), H - chh)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + chh))).resize((W, H), Image.LANCZOS)


def frame_at(t):
    sc = TL.scene_at(t)
    tl = t - sc['t0']
    fr = S.draw_frame(sc, t, tl)
    arr = np.clip(fr, 0, 1)
    in_black = TL.BLACKOUT[0] <= t <= TL.BLACKOUT[1]
    # opening title card (first 3.6 s): title over a dark plate
    if t < 3.6:
        a = min(1.0, t / 0.6) * min(1.0, max(0.0, (3.6 - t) / 0.5))
        plate = np.array([0.05, 0.035, 0.025], np.float32)
        arr = arr * (1 - 0.92 * min(1.0, t / 0.4)) + plate * (0.92 * min(1.0, t / 0.4))
        sp, _ = L.text_sprite('سبعةٌ على سبعة', 'cairo', 900, 150, '#f2d9a8', '#120c08', 8.0, True)
        h, w = sp.shape[:2]
        x0 = int((W - w) / 2); y0 = int(H * 0.44 - h / 2)
        X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + w), min(H, y0 + h)
        sub = sp[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        base = arr[Y0:Y1, X0:X1]
        arr[Y0:Y1, X0:X1] = sub[..., :3] * a + base * (1.0 - sub[..., 3:4] * a)
        sp2, _ = L.text_sprite('SEVEN OVER SEVEN', 'montserrat', 700, 34, '#e8c9a0', '#120c08', 3.0, False)
        h2, w2 = sp2.shape[:2]
        x2 = int((W - w2) / 2); y2 = int(H * 0.44 + 110 - h2 / 2)
        X0, Y0 = max(0, x2), max(0, y2); X1, Y1 = min(W, x2 + w2), min(H, y2 + h2)
        sub2 = sp2[Y0 - y2:Y1 - y2, X0 - x2:X1 - x2]
        base = arr[Y0:Y1, X0:X1]
        arr[Y0:Y1, X0:X1] = sub2[..., :3] * a + base * (1.0 - sub2[..., 3:4] * a)
    img = Image.fromarray((arr * 255).astype(np.uint8))
    # tableau camera (a slow centred push-in) — skipped during the 8 s blackout
    if not in_black:
        img = _slow_camera(img, tl, sc['t1'] - sc['t0'], sc['id'])
    # captions (not during blackout / title card)
    if t >= 3.6 and not in_black:
        draw_captions(img, t)
    # end: cut to black on the echo of the seventh horn (script: «قطعٌ إلى الأسود على صدى البوق السابع»)
    FADE0, FADE1 = 345.9, 347.2
    if t > FADE0:
        k = 1.0 - min(1.0, (t - FADE0) / (FADE1 - FADE0))
        k = k * k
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
        if (i - f0) % 150 == 0 or i == f1 - 1:
            el = time.time() - ts; done = i - f0 + 1
            print(f'[{sc["id"]}] frame {i} {done}/{total}  {done / max(el, 1e-3):.1f} fps  eta {(total - done) / max(done / max(el, 1e-3), 1e-3):.0f}s', flush=True)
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
            p = out / f'sos_{t:06.2f}_s{sc["id"]}.jpg'
            img.save(p, quality=92)
            print(t, sc['id'], round(time.time() - t0, 2), 's ->', p)
    if a.video:
        encode(a.video, a.audio, a.t0, a.t1, a.vs, a.crf, a.preset)


if __name__ == '__main__':
    main()
