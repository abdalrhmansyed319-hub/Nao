# Nao

## Style Forensics

`scripts/style_probe.py` measures an animation reference clip numerically
(hold/frame cadence, HEX palette with coverage, stroke width, grain) so a
Style Bible is built from measurements rather than adjectives.

```bash
python3 -m venv .venv && .venv/bin/pip install pillow numpy imageio-ffmpeg
.venv/bin/python scripts/style_probe.py refs/clip.mp4 --out out/clip --frames 2
```
