"""render.py — render the KHAYAL sample to MP4 (H.264 + AAC) via bundled ffmpeg.

Usage:
  python3 render.py --stills 0.9,3.2,7.5 --out build/stills
  python3 render.py --out out/khayal_sample.mp4 [--audio build/audio/mix.wav] [--t0 0 --t1 47.5] [--scale 1]
"""
from __future__ import annotations
import argparse
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from khayal.timeline import W, H, FPS, DURATION, SHOTS  # noqa: E402
from khayal.engine import Renderer  # noqa: E402
from khayal.gfx import to_pil  # noqa: E402
import imageio_ffmpeg  # noqa: E402

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def render_stills(times, out_dir, scale=1.0):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rnd = Renderer()
    last_i = None
    want = sorted(times)
    wi = 0
    total_frames = int(round(DURATION * FPS))
    # render every frame in order up to the last requested time so transitions are correct
    t_end = max(want)
    for i in range(total_frames):
        t = i / FPS
        if t > t_end + 1e-6:
            break
        fr, (si, shot) = rnd.render(t)
        if last_i is None:
            last_i = si
        elif si != last_i:
            # boundary: previous frame was the end of the previous shot
            rnd.on_shot_boundary(last_i, prev_fr)
            if last_i == 0:
                # do not regenerate: engine stores snapshot via on_shot_boundary; current frame needs the snapshot
                pass
            last_i = si
        while wi < len(want) and t >= want[wi] - 1e-6:
            img = to_pil(fr)
            if scale != 1.0:
                img = img.resize((int(W * scale), int(H * scale)))
            img.save(out_dir / f'frame_{want[wi]:05.2f}.png')
            print(f'still {want[wi]:.2f}s saved ({shot["id"]})', flush=True)
            wi += 1
            if wi >= len(want):
                return
        prev_fr = fr

    # note: for the dive snapshot, the boundary handler stores it when the loop crosses 5.6 s


def render_video(out_path, audio=None, t0=0.0, t1=DURATION, scale=1.0, crf=16, preset='slow', lo=None, hi=None):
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
    cmd += ['-vf', f'scale={ow}:{oh}:flags=lanczos']
    if scale != 1.0:
        # subsampled previews only
        cmd += ['-c:v', 'libx264', '-preset', 'fast', '-crf', '18']
    else:
        cmd += ['-c:v', 'libx264', '-preset', preset, '-crf', str(crf), '-pix_fmt', 'yuv420p',
                '-profile:v', 'high', '-level', '4.2', '-g', str(FPS * 2), '-bf', '2',
                '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest']
    cmd += ['-movflags', '+faststart', str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rnd = Renderer()
    last_i = None
    prev_fr = None
    t_start = time.time()
    # fast-forward state: we must simulate the shot-boundary snapshots up to f0
    for i in range(0, f1):
        t = i / FPS
        fr, (si, shot) = rnd.render(t)
        if last_i is None:
            last_i = si
        elif si != last_i:
            rnd.on_shot_boundary(last_i, prev_fr)
            # if this frame needs a dissolve from the previous shot, re-render with the snapshot
            if shot.get('trans') and shot['trans'][0] in ('dissolve',) and (t - shot['t0']) < shot['trans'][1]:
                fr, _ = rnd.render(t)
            last_i = si
        prev_fr = fr
        if i < f0:
            continue
        img = (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
        proc.stdin.write(img.tobytes())
        if (i - f0) % 30 == 0:
            el = time.time() - t_start
            done = i - f0 + 1
            rate = done / max(el, 1e-3)
            eta = (total - done) / max(rate, 1e-3)
            print(f'frame {i} ({done}/{total}) {rate:.1f} fps  eta {eta:.0f}s', flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f'ffmpeg failed with code {rc}')
    print(f'rendered {out_path} in {time.time() - t_start:.1f}s', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', default=None)
    ap.add_argument('--still-scale', type=float, default=0.5)
    ap.add_argument('--still-out', default=str(HERE.parent / 'build' / 'stills'))
    ap.add_argument('--out', default=None)
    ap.add_argument('--audio', default=None)
    ap.add_argument('--t0', type=float, default=0.0)
    ap.add_argument('--t1', type=float, default=DURATION)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--crf', type=int, default=16)
    ap.add_argument('--preset', default='slow')
    a = ap.parse_args()
    if a.stills:
        ts = [float(x) for x in a.stills.split(',')]
        render_stills(ts, a.still_out, a.still_scale)
    if a.out:
        render_video(a.out, a.audio, a.t0, a.t1, a.scale, a.crf, a.preset)


if __name__ == '__main__':
    main()
