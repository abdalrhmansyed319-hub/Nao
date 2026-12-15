#!/usr/bin/env bash
# mix_audio.sh — voice + music bed + room tone + SFX -> one loudness-normalised track.
#
#   bash tools/mix_audio.sh voice.wav music.mp3 mix.wav [ambience.wav] [sfx_list.txt]
#
# sfx_list.txt lines:  <seconds> <file> <gain_dB>      e.g.   12.40 sfx/whoosh.wav -8
#
# Levels (see references/audio-guide.md):  voice -16 LUFS integrated | music bed -28 dB under voice
# (ducks a further -10 dB while the voice is active) | ambience -34 dB | SFX -10…-6 dB peak under voice.
set -euo pipefail
VOICE="$1"; MUSIC="$2"; OUT="$3"; AMB="${4:-}"; SFX="${5:-}"

INPUTS=(-i "$VOICE" -i "$MUSIC")
FILTER="[0:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5:LRA=7[v];"
FILTER+="[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-24dB,aloop=loop=-1:size=2e9[m0];"
FILTER+="[m0][v]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400:makeup=1[md];"   # ducking
LABELS="[v][md]"; N=2; IDX=2

if [[ -n "$AMB" ]]; then
  INPUTS+=(-i "$AMB")
  FILTER+="[${IDX}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-34dB,aloop=loop=-1:size=2e9[amb];"
  LABELS+="[amb]"; N=$((N+1)); IDX=$((IDX+1))
fi

if [[ -n "$SFX" && -f "$SFX" ]]; then
  while read -r T F G; do
    [[ -z "${T:-}" ]] && continue
    INPUTS+=(-i "$F")
    MS=$(python3 -c "print(int(float('$T')*1000))")
    FILTER+="[${IDX}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=${G:--8}dB,adelay=${MS}|${MS}[s${IDX}];"
    LABELS+="[s${IDX}]"; N=$((N+1)); IDX=$((IDX+1))
  done < "$SFX"
fi

FILTER+="${LABELS}amix=inputs=${N}:duration=first:normalize=0,alimiter=limit=0.89[out]"
ffmpeg -y "${INPUTS[@]}" -filter_complex "$FILTER" -map "[out]" -ar 48000 -c:a pcm_s16le "$OUT"
echo "mixed -> $OUT"
