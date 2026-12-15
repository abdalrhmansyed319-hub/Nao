"""stills.py — render contact-sheet stills at arbitrary times, correctly simulating transitions."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from khayal.timeline import W, H, FPS, DURATION
from khayal.engine import Renderer
from khayal.gfx import to_pil

def main():
    times = sorted(float(x) for x in sys.argv[1].split(','))
    outdir = Path(sys.argv[2] if len(sys.argv) > 2 else 'sample/build/stills')
    scale = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    outdir.mkdir(parents=True, exist_ok=True)
    rnd = Renderer()
    total_frames = int(round(DURATION * FPS))
    t_end = max(times)
    wi = 0
    last_i = None
    prev_fr = None
    t0 = time.time()
    for i in range(total_frames):
        t = i / FPS
        if t > t_end + 1e-6:
            break
        fr, (si, shot) = rnd.render(t)
        if last_i is None:
            last_i = si
        elif si != last_i:
            rnd.on_shot_boundary(last_i, prev_fr)
            if shot.get('trans') and shot['trans'][0] == 'dissolve' and (t - shot['t0']) < shot['trans'][1]:
                fr, _ = rnd.render(t)
            last_i = si
        prev_fr = fr
        while wi < len(times) and t >= times[wi] - 1e-6:
            img = to_pil(fr)
            if scale != 1.0:
                img = img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
            fn = outdir / f'st_{times[wi]:05.2f}_{shot["id"]}.png'
            img.save(fn)
            print(f'{times[wi]:.2f}s -> {fn.name} ({time.time()-t0:.1f}s)', flush=True)
            wi += 1
            if wi >= len(times):
                return

if __name__ == '__main__':
    main()
