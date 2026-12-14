#!/usr/bin/env python3
"""Numeric style probe for animation reference clips.

Everything the Style Bible needs a *measurement* for, this emits:

  probe      fps, frame count, duration, resolution
  cadence    frame-diff series -> how many frames each drawing is held
             (tells us on-1s / on-2s / on-3s and where the smears are)
  palette    HEX palette with % coverage, global + per-region
  linework   edge density / line thickness estimate
  texture    flat-area noise (film grain vs clean vector)

Usage:
  python scripts/style_probe.py clip.mp4 --out out/clipA
  python scripts/style_probe.py clip.mp4 --frames 2      # export 2 stills/sec
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections import Counter

import numpy as np
from PIL import Image
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def probe(path: str) -> dict:
    out = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True).stderr
    info = {"path": path, "bytes": os.path.getsize(path)}
    for line in out.splitlines():
        pass
    import re

    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    if m:
        h, mi, s = m.groups()
        info["duration_s"] = round(int(h) * 3600 + int(mi) * 60 + float(s), 3)
    m = re.search(r"(\d{2,5})x(\d{2,5})", out)
    if m:
        info["width"], info["height"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"([\d.]+) fps", out)
    if m:
        info["fps"] = float(m.group(1))
    return info


def read_gray(path: str, width: int = 192) -> np.ndarray:
    """Decode the whole clip as small grayscale frames (fast, for motion math)."""
    cmd = [
        FFMPEG, "-v", "error", "-i", path,
        "-vf", f"scale={width}:-1", "-pix_fmt", "gray",
        "-f", "rawvideo", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True).stdout
    h = int(round(width * probe(path)["height"] / probe(path)["width"]))
    n = len(raw) // (width * h)
    return np.frombuffer(raw[: n * width * h], dtype=np.uint8).reshape(n, h, width)


def cadence(frames: np.ndarray, flat_thresh: float = 1.2) -> dict:
    """Frame-to-frame difference -> hold lengths.

    A 'hold' run of k frames means one drawing was exposed for k frames,
    i.e. the shot is animated on k's. flat_thresh is mean-abs-diff under
    which two frames are considered the same drawing.
    """
    f = frames.astype(np.int16)
    diffs = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
    still = diffs < flat_thresh
    runs, cur = [], 1
    for s in still:
        if s:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    runs.append(cur)
    hist = Counter(runs)
    motion = diffs[~still]
    return {
        "n_frames": int(len(frames)),
        "still_fraction": round(float(still.mean()), 3),
        "hold_length_histogram": dict(sorted(hist.items())),
        "median_hold": float(np.median(runs)),
        "diff_mean": round(float(diffs.mean()), 3),
        "diff_p95": round(float(np.percentile(diffs, 95)), 3),
        "spike_frames": [int(i) for i in np.where(diffs > np.percentile(diffs, 99.5))[0][:40]],
        "motion_mean_when_moving": round(float(motion.mean()), 3) if len(motion) else 0.0,
    }


def _hex(c) -> str:
    return "#%02X%02X%02X" % tuple(int(v) for v in c)


def palette(img: Image.Image, k: int = 8) -> list[dict]:
    """Dominant colours with coverage, via adaptive quantization."""
    q = img.convert("RGB").quantize(colors=k, method=Image.MEDIANCUT)
    pal = q.getpalette()
    counts = Counter(q.get_flattened_data() if hasattr(q, "get_flattened_data") else q.getdata())
    total = sum(counts.values())
    out = []
    for idx, cnt in counts.most_common():
        rgb = pal[idx * 3: idx * 3 + 3]
        out.append({"hex": _hex(rgb), "pct": round(100 * cnt / total, 1)})
    return out


def regions(img: Image.Image) -> dict[str, list[dict]]:
    w, h = img.size
    boxes = {
        "top_third": (0, 0, w, h // 3),
        "center": (w // 4, h // 3, 3 * w // 4, 2 * h // 3),
        "bottom_third": (0, 2 * h // 3, w, h),
    }
    return {name: palette(img.crop(box), 6) for name, box in boxes.items()}


def linework(img: Image.Image) -> dict:
    g = np.asarray(img.convert("L"), dtype=np.float32)
    gx = np.abs(np.diff(g, axis=1))
    gy = np.abs(np.diff(g, axis=0))
    edge = np.maximum(gx[:-1, :], gy[:, :-1])
    mask = edge > 40
    # crude stroke width: edge pixels / (rows they cross)
    return {
        "edge_density_pct": round(100 * float(mask.mean()), 2),
        "edge_strength_mean": round(float(edge[mask].mean()), 1) if mask.any() else 0.0,
        "stroke_width_px_est": round(float(mask.sum()) / max(1.0, float((mask.any(axis=1)).sum() * 2)), 2),
    }


def grain(img: Image.Image) -> dict:
    """Noise level in the flattest 10% of the frame: ~0 = clean vector."""
    g = np.asarray(img.convert("L"), dtype=np.float32)
    lap = np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    flat = lap <= np.percentile(lap, 10)
    if not flat.any():
        return {"flat_noise_mean": 0.0, "texture_present": False}
    val = float(lap[flat].mean())
    return {"flat_noise_mean": round(val, 3), "texture_present": bool(val > 0.8)}


def export_stills(path: str, outdir: str, fps: float) -> list[str]:
    os.makedirs(outdir, exist_ok=True)
    subprocess.run(
        [FFMPEG, "-v", "error", "-y", "-i", path, "-vf", f"fps={fps}",
         os.path.join(outdir, "f_%04d.png")],
        check=True, capture_output=True,
    )
    return sorted(f for f in os.listdir(outdir) if f.endswith(".png"))


def contact_sheet(paths: list[str], outfile: str, cols: int = 6, thumb: int = 180) -> str:
    ims = [Image.open(p) for p in paths]
    if not ims:
        return ""
    tw = thumb
    th = int(round(tw * ims[0].size[1] / ims[0].size[0]))
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 18))
    for i, im in enumerate(ims):
        sheet.paste(im.convert("RGB").resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    sheet.save(outfile)
    return outfile


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default="out/probe")
    ap.add_argument("--frames", type=float, default=2.0, help="stills per second")
    ap.add_argument("--cols", type=int, default=6)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    info = probe(args.video)
    frames = read_gray(args.video)

    stills_dir = os.path.join(args.out, "stills")
    stills = export_stills(args.video, stills_dir, args.frames)
    stills = [os.path.join(stills_dir, s) for s in stills]

    mid = Image.open(stills[len(stills) // 2]) if stills else None
    report = {
        "probe": info,
        "cadence": cadence(frames),
        "palette_global": palette(mid, 10) if mid else [],
        "palette_regions": regions(mid) if mid else {},
        "linework": linework(mid) if mid else {},
        "grain": grain(mid) if mid else {},
        "n_stills": len(stills),
        "contact_sheet": contact_sheet(
            stills, os.path.join(args.out, "contact_sheet.png"), args.cols
        ),
    }
    with open(os.path.join(args.out, "report.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
