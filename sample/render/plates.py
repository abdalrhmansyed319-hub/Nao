"""plates.py — re-render the three 2560×1440 room plates (wide / mid / mug) from rt.py.

Usage: python3 sample/render/plates.py [--out sample/build/plates] [--w 2560 --h 1440]
(Also copies the results to sample/assets/plates so they survive build/ being cleaned.)
"""
from __future__ import annotations
import argparse
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from khayal import rt  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(HERE.parent / 'build' / 'plates'))
    ap.add_argument('--w', type=int, default=2560)
    ap.add_argument('--h', type=int, default=1440)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    keep = Path(HERE.parent / 'assets' / 'plates')
    keep.mkdir(parents=True, exist_ok=True)
    for name, view in rt.VIEWS.items():
        t0 = time.time()
        pos, tgt, fov = view[0], view[1], view[2]
        expo = view[3] if len(view) > 3 else None
        img = rt.render_plate(rt.build_room(with_mug=(name != 'mug')), pos, tgt, fov, a.w, a.h, expo)
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / f'room_{name}.png')
        shutil.copy2(out / f'room_{name}.png', keep / f'room_{name}.png')
        print(f'room_{name}.png {a.w}x{a.h} in {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
