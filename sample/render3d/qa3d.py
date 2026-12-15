"""qa3d.py — technical QA for the 3D sample: container/stream facts, loudness, contact sheet."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


def probe(path):
    import av
    c = av.open(str(path))
    v = c.streams.video[0]
    a = c.streams.audio[0] if c.streams.audio else None
    info = dict(width=v.width, height=v.height, fps=float(v.average_rate), frames=int(v.frames or 0),
                duration=float((c.duration or 0) / 1e6) if c.duration else None,
                vcodec=v.codec_context.name, pixfmt=str(v.codec_context.pix_fmt),
                acodec=a.codec_context.name if a else None, arate=a.rate if a else None)
    c.close()
    return info


def loudness(path):
    """Decode audio through ffmpeg (reliable AAC decode) and measure integrated loudness."""
    import subprocess, tempfile, os
    import imageio_ffmpeg
    import soundfile as sf
    import pyloudnorm as pyln
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = tempfile.mktemp(suffix='.wav')
    try:
        subprocess.run([ff, '-y', '-v', 'error', '-i', str(path), '-vn', '-ac', '2', '-ar', '48000', tmp], check=True)
        x, sr = sf.read(tmp)
        meter = pyln.Meter(sr)
        lufs = meter.integrated_loudness(x)
        peak = float(np.max(np.abs(x)))
        return dict(lufs=round(float(lufs), 2), true_peak_db=round(float(20 * np.log10(peak + 1e-12)), 2))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def contact_sheet(path, out, times, cols=4, tile=(480, 270)):
    import av
    from PIL import Image
    c = av.open(str(path))
    v = c.streams.video[0]
    fps = float(v.average_rate)
    want = {int(round(t * fps)): t for t in times}
    got = {}
    for i, fr in enumerate(c.decode(v)):
        if i in want:
            im = fr.to_image().resize(tile, Image.LANCZOS)
            got[i] = (want[i], im)
        if i > max(want):
            break
    c.close()
    n = len(got)
    rows = (n + cols - 1) // cols
    sheet = Image.new('RGB', (tile[0] * cols, tile[1] * rows), (16, 16, 16))
    for j, k in enumerate(sorted(got)):
        sheet.paste(got[k][1], ((j % cols) * tile[0], (j // cols) * tile[1]))
    sheet.save(out, quality=90)
    return out


if __name__ == '__main__':
    p = sys.argv[1]
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('/tmp')
    info = probe(p)
    info.update(loudness(p))
    print(json.dumps(info, indent=1))
    times = [1.0, 3.5, 8.0, 10.5, 13.0, 16.5, 18.5, 20.0, 22.5, 24.5, 28.0, 33.0, 35.5, 37.5, 40.5, 44.0]
    print(contact_sheet(p, out_dir / 'khayal3d_contact_sheet.jpg', times))
