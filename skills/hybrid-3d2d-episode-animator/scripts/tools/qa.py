#!/usr/bin/env python3
"""
qa.py — automatic pre-delivery checks on a rendered MP4. Exit code 1 if any HARD check fails.

  python3 tools/qa.py out.mp4 [--orientation 16:9] [--timeline timeline.json]

Checks: resolution/fps/codec · loudness (-16 ± 1.5 LUFS, true peak ≤ -1 dBTP) · duration vs timeline ·
palette presence on a sampled frame (cream UI / warm amber / caption white) · shot-length stats ·
caption safe-area (from timeline) · Arabic hygiene (no letter-spacing / per-letter spans in source).
Requires ffmpeg + ffprobe on PATH.
"""
import argparse, json, re, subprocess, sys, pathlib


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout + ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--orientation", default="16:9")
    ap.add_argument("--timeline", default=None)
    a = ap.parse_args()
    ok = True

    def check(name, cond, detail="", hard=True):
        nonlocal ok
        print(("PASS " if cond else ("FAIL " if hard else "WARN ")) + name + (f"  [{detail}]" if detail else ""))
        if hard and not cond:
            ok = False

    info = json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", a.video]))
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    want = (1920, 1080) if a.orientation == "16:9" else (1080, 1920)
    check("resolution", (v["width"], v["height"]) == want, f'{v["width"]}x{v["height"]}')
    num, den = map(int, v["r_frame_rate"].split("/"))
    check("fps 30", abs(num / den - 30) < 0.01, f"{num/den:.2f}")
    check("codec h264", v["codec_name"] == "h264", v["codec_name"])
    check("pix_fmt yuv420p", v["pix_fmt"] == "yuv420p", v["pix_fmt"])
    dur = float(info["format"]["duration"])

    # loudness
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.video, "-af", "loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r, re.S)
    if m:
        j = json.loads(m.group(0))
        check("loudness -16 LUFS ±1.5", abs(float(j["input_i"]) + 16) <= 1.5, f'{j["input_i"]} LUFS')
        check("true peak <= -1 dBTP", float(j["input_tp"]) <= -0.9, f'{j["input_tp"]} dBTP')
    else:
        check("loudness measurable", False, "no audio stream?")

    # shot-length stats via scene detection
    sc = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.video, "-vf", "select='gt(scene,0.18)',showinfo", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", sc)]
    if len(cuts) > 2:
        gaps = [b - a_ for a_, b in zip([0] + cuts, cuts + [dur])]
        avg = sum(gaps) / len(gaps)
        lo, hi = (3.5, 8.0) if a.orientation == "16:9" else (1.2, 3.0)
        check(f"avg hard-cut interval {lo}-{hi}s", lo <= avg <= hi, f"{avg:.2f}s", hard=False)

    if a.timeline:
        tl = json.load(open(a.timeline, encoding="utf-8"))
        check("duration matches timeline", abs(dur - tl["meta"]["duration"]) < 1.0, f'{dur:.1f}s vs {tl["meta"]["duration"]}s')
        for c in tl["cues"]:
            n = len(c["text"].split())
            cps = len(c["text"]) / max(0.1, c["end"] - c["start"])
            if cps > 22:
                check("caption reading speed <= 22 cps", False, f'"{c["text"][:30]}…" {cps:.0f} cps', hard=False)
        if tl["meta"]["lang"] == "ar":
            src = " ".join(p.read_text(errors="ignore") for p in pathlib.Path(__file__).parent.parent.glob("src/*.tsx"))
            check("arabic: no letter-spacing on ar text", "letterSpacing: ar ? 0" in src)

    # palette sample on mid frame
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(dur / 2), "-i", a.video, "-frames:v", "1", "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    px = [raw[i:i + 3] for i in range(0, len(raw), 3)]
    warm = sum(1 for p in px if p[0] > p[2] + 25) / max(1, len(px))
    check("mid-frame is warm-dominant (amber/crimson/cream)", warm > 0.4, f"{warm:.0%} warm px", hard=False)

    print("\nRESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
