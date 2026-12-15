import sys, time, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from tracer import Scene3D, render
from room import build_room
from character import Character3D

def snap(name, sc, info, cam, tgt, fov, W=640, H=360, expo=1.0, roll=0.0):
    t0 = time.time()
    img, obj, dep, face = render(sc, cam, tgt, fov=fov, W=W, H=H, expo=expo, roll=roll,
                                 face_tex=info['face_tex'], face_frame=info['face_frame'], outline=True,
                                 outline_rad=max(1, W // 640))
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(f'/tmp/t3d_{name}.png')
    print(name, round(time.time() - t0, 2), 's  range', round(float(img.min()), 3), round(float(img.max()), 3))

sc = Scene3D()
build_room(sc)
ch = Character3D(sc, pose='sit', position=(-2.85, 1.05, 0.95), facing=(-90.0,))
info = ch.build(expression='smug', head_turn=128.0)
print('prims', len(sc.pt))
snap('wide', sc, info, (0.35, 1.95, 3.9), (-1.65, 1.35, 0.2), 50.0)
snap('mid', sc, info, (-0.95, 1.72, 2.10), (-2.78, 1.78, 0.95), 36.0)
snap('close', sc, info, (-1.30, 1.95, 1.85), (-2.74, 2.02, 0.92), 30.0)
