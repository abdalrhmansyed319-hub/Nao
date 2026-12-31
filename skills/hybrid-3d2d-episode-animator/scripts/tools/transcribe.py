#!/usr/bin/env python3
"""
transcribe.py — voice-over → word-level timestamps (English or Arabic).

  pip install faster-whisper
  python3 tools/transcribe.py voice.wav --lang ar --out words.json

Output: {"lang":"ar","duration":123.4,"words":[{"w":"مرحبا","s":0.52,"e":0.91}, ...]}

Notes
- Arabic: use model large-v3 (default here). Whisper drops diacritics -> good for captions.
- If timings look sloppy for Arabic, refine with forced alignment:  pip install stable-ts
  (stable_whisper.load_faster_whisper(...).transcribe(..., word_timestamps=True)) — drop-in same JSON.
- Always keep punctuation attached to the word (needed for caption chunk breaks).
"""
import argparse, json, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--lang", default=None, help="en | ar (auto-detect if omitted)")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--out", default="words.json")
    a = ap.parse_args()

    from faster_whisper import WhisperModel

    model = WhisperModel(a.model, device="auto", compute_type="auto")
    segments, info = model.transcribe(
        a.audio, language=a.lang, word_timestamps=True, vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=250),
    )
    words, sentences = [], []
    for seg in segments:
        sentences.append({"text": seg.text.strip(), "s": round(seg.start, 3), "e": round(seg.end, 3)})
        for w in seg.words or []:
            words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)})
    json.dump(
        {"lang": info.language, "duration": round(info.duration, 3), "words": words, "sentences": sentences},
        open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1,
    )
    print(f"{len(words)} words, {info.duration:.1f}s -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
