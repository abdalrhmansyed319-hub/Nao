#!/usr/bin/env bash
# render.sh — render one episode (or one scene range) to H.264.
#
#   bash tools/render.sh <timeline.json> <out.mp4> [startSec endSec]
#
# Output spec: 1920x1080 (16:9) or 1080x1920 (9:16) @30 fps, H.264 High, yuv420p, CRF 16, AAC 192k 48 kHz.
# Long episodes: render in ≤ 90 s chunks (--frames) and concat, so a crash never costs the whole job.
set -euo pipefail
TL="${1:?timeline.json}"; OUT="${2:?out.mp4}"
cd "$(dirname "$0")/.."
mkdir -p public && cp "$TL" public/timeline.json

FPS=$(python3 -c "import json;print(json.load(open('public/timeline.json'))['meta']['fps'])")
DUR=$(python3 -c "import json;print(json.load(open('public/timeline.json'))['meta']['duration'])")
S="${3:-0}"; E="${4:-$DUR}"
F0=$(python3 -c "print(int($S*$FPS))"); F1=$(python3 -c "print(int($E*$FPS)-1)")

npx remotion render remotion/index.ts Episode "$OUT" \
  --codec=h264 --crf=16 --pixel-format=yuv420p --audio-codec=aac --audio-bitrate=192k \
  --frames="${F0}-${F1}" --concurrency=50% --gl=angle --enable-multiprocess-on-linux
echo "rendered $OUT"
