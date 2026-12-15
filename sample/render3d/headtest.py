"""headtest.py — quick head-only views to tune hair/face (not part of the film)."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from tracer import Scene3D, render
from character import Character3D

def head_views(expr='neutral', turns=(0, 38, 82), out='/tmp/head_sheet.jpg', size=380, mouth=0.0, pose='stand'):
    tiles = []
    for tv in turns:
        sc = Scene3D()
        sc.amb = (1.0, 0.93, 0.86, 0.58)
        sc.bg = (0.13, 0.10, 0.09)
        sc.fogcol = (0.13, 0.10, 0.09); sc.fog_near = 50; sc.fog_far = 80
        sc.light((-1.6, 3.4, 3.0), (1.0, 0.94, 0.86), 1.5, 9.0)
        sc.light((2.4, 2.6, 2.6), (0.75, 0.8, 1.0), 0.5, 9.0)
        ch = Character3D(sc, pose=pose, position=(0.0, 0.0, 0.0), facing=(0.0,))
        info = ch.build(expression=expr, mouth=mouth, head_turn=float(tv))
        hc = info['head']
        R = info['head_r']
        ang = np.radians(tv * 0.0 + 0)  # camera fixed; head turns
        dist = R * 3.6
        cy = hc[1] + R * 0.42
        img, obj, dep, face = render(sc, (2.3, cy + 0.25, dist), (0.0, cy, 0.0), fov=26.0, W=size, H=size, expo=1.15,
                                     face_tex=info['face_tex'], face_frame=info['face_frame'], outline=True, outline_rad=2, outline_strength=0.92)
        tiles.append(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)))
    sheet = Image.new('RGB', (size * len(tiles), size))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * size, 0))
    sheet.save(out, quality=92)
    return out

if __name__ == '__main__':
    t0 = time.time()
    expr = sys.argv[1] if len(sys.argv) > 1 else 'neutral'
    print(head_views(expr, out=f'/tmp/head_{expr}.jpg'), round(time.time() - t0, 1), 's')
