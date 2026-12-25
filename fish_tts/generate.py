#!/usr/bin/env python3
"""Generate the 'I Have No Mouth, and I Must Scream' narration via Fish Audio TTS.

Reads fish_tts/script.txt, splits it into coherent chunks (paragraph/sentence
boundaries) sized for one API call each, synthesizes every chunk with the same
voice model and identical settings, then stitches all parts into a single MP3
with a short natural pause between paragraph groups.

Environment:
  FISH_API_KEY     Fish Audio API key (required)
  REFERENCE_ID     voice model id
  TTS_MODEL        Fish Audio model header (default: s3-pro)
  MAX_CHUNK_CHARS  max characters per API call (default: 2000)
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

API_URL = "https://api.fish.audio/v1/tts"
HERE = Path(__file__).resolve().parent
SCRIPT_PATH = HERE / "script.txt"
PARTS_DIR = HERE / "parts"
OUTPUT_PATH = HERE.parent / os.environ.get(
    "OUTPUT_NAME", "I_Have_No_Mouth_and_I_Must_Scream.mp3"
)

REFERENCE_ID = os.environ.get("REFERENCE_ID", "a2346273eb314b6cb82ba83dbc9d9fee")
TTS_MODEL = os.environ.get("TTS_MODEL", "s3-pro")
MAX_CHUNK_CHARS = int(os.environ.get("MAX_CHUNK_CHARS", "2000"))

MP3_BITRATE = 192
SAMPLE_RATE = 44100
PAUSE_BETWEEN_PARTS = 0.45  # seconds of silence between paragraph groups

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def split_long_paragraph(paragraph: str, limit: int):
    """Split an oversized paragraph into sentence packs, each <= limit chars."""
    packs, cur = [], ""
    for sentence in SENTENCE_SPLIT.split(paragraph.strip()):
        sentence = sentence.strip()
        if not sentence:
            continue
        if cur and len(cur) + 1 + len(sentence) > limit:
            packs.append(cur)
            cur = sentence
        else:
            cur = (cur + " " + sentence).strip()
    if cur:
        packs.append(cur)
    return packs


def build_chunks(text: str, limit: int):
    """Pack whole paragraphs into chunks <= limit chars, never mid-paragraph."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, cur = [], ""
    for para in paragraphs:
        if len(para) > limit:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.extend(split_long_paragraph(para, limit))
            continue
        if cur and len(cur) + 2 + len(para) > limit:
            chunks.append(cur)
            cur = para
        else:
            cur = (cur + "\n\n" + para).strip()
    if cur:
        chunks.append(cur)
    return chunks


def tts_request(session: requests.Session, text: str, api_key: str, out_path: Path) -> int:
    """POST one chunk to Fish Audio, save MP3 bytes to out_path, return size."""
    payload = {
        "text": text,
        "reference_id": REFERENCE_ID,
        "format": "mp3",
        "mp3_bitrate": MP3_BITRATE,
        "sample_rate": SAMPLE_RATE,
        "normalize": True,
        "language": "en",
        "chunk_length": 300,
        "latency": "normal",
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "model": TTS_MODEL,
    }
    tmp = out_path.with_suffix(".partial")
    attempts = 5
    for attempt in range(1, attempts + 1):
        try:
            r = session.post(API_URL, headers=headers, json=payload, timeout=(30, 900))
            if r.status_code == 200:
                audio = r.content
                size = len(audio)
                if size < 2000:
                    raise RuntimeError(f"audio suspiciously small ({size} bytes)")
                tmp.write_bytes(audio)
                tmp.replace(out_path)
                return size
            body = ""
            try:
                body = r.content[:500].decode("utf-8", "replace")
            except Exception:
                pass
            if r.status_code in (400, 401, 402, 403):
                raise SystemExit(
                    f"::error::Fish Audio returned HTTP {r.status_code}: {(body or r.reason)[:400]}"
                )
            raise RuntimeError(f"HTTP {r.status_code}: {body or r.reason}")
        except SystemExit:
            raise
        except Exception as exc:  # retry on network / 5xx / 429 issues
            if attempt == attempts:
                raise
            wait = min(90, 8 * attempt)
            print(f"  attempt {attempt} failed ({exc}); retrying in {wait}s", flush=True)
            time.sleep(wait)
        finally:
            if tmp.exists() and not out_path.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
    raise RuntimeError("unreachable")


def duration_of(path: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def main() -> int:
    api_key = os.environ.get("FISH_API_KEY", "").strip()
    if not api_key:
        print("FISH_API_KEY is not set - nothing to do (expected on trigger-only runs).")
        return 0

    text = SCRIPT_PATH.read_text(encoding="utf-8")
    chunks = build_chunks(text, MAX_CHUNK_CHARS)
    print(f"Script: {len(text)} chars / {len(chunks)} chunks (max {MAX_CHUNK_CHARS}/call)", flush=True)
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    (PARTS_DIR / "chunks.json").write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    session = requests.Session()

    print("Validating API key and voice model ...", flush=True)
    probe = tts_request(session, "This is a quick audio check.", api_key, PARTS_DIR / "probe.mp3")
    print(f"  voice + key OK (probe {probe} bytes)", flush=True)
    time.sleep(2)

    for i, chunk in enumerate(chunks, 1):
        part_path = PARTS_DIR / f"part_{i:02d}.mp3"
        if part_path.exists() and part_path.stat().st_size > 2000:
            print(f"[{i}/{len(chunks)}] cached ({part_path.stat().st_size} bytes), skipping", flush=True)
            continue
        preview = " ".join(chunk[:64].split())
        print(f"[{i}/{len(chunks)}] {len(chunk)} chars | {preview} ...", flush=True)
        t0 = time.time()
        size = tts_request(session, chunk, api_key, part_path)
        print(f"    -> {size} bytes in {time.time() - t0:.1f}s", flush=True)
        time.sleep(2)

    silence = PARTS_DIR / "pause.mp3"
    if not silence.exists():
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                "-t", str(PAUSE_BETWEEN_PARTS),
                "-c:a", "libmp3lame", "-b:a", f"{MP3_BITRATE}k", "-ar", str(SAMPLE_RATE),
                str(silence),
            ],
            check=True, capture_output=True,
        )

    list_file = PARTS_DIR / "list.txt"
    entries = []
    for i in range(1, len(chunks) + 1):
        entries.append(f"file 'part_{i:02d}.mp3'")
        if i < len(chunks):
            entries.append("file 'pause.mp3'")
    list_file.write_text("\n".join(entries) + "\n", encoding="utf-8")

    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
            "-c:a", "libmp3lame", "-b:a", f"{MP3_BITRATE}k", "-ar", str(SAMPLE_RATE),
            str(OUTPUT_PATH),
        ],
        check=True, capture_output=True,
    )

    total = duration_of(OUTPUT_PATH)
    print(f"\nPart durations:", flush=True)
    for i in range(1, len(chunks) + 1):
        print(f"  part {i}: {duration_of(PARTS_DIR / f'part_{i:02d}.mp3'):8.2f}s", flush=True)
    print(
        f"\nOUTPUT: {OUTPUT_PATH.name} "
        f"({OUTPUT_PATH.stat().st_size} bytes, {total / 60:.2f} min @ {MP3_BITRATE}kbps)",
        flush=True,
    )
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
