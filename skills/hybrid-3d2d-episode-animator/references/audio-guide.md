# Audio guide

## What is known vs unknown about the reference
- **OBS (statistics only):** mean −14.4 dBFS, peak 0 dBFS, 1-s RMS stays between −12.2 and −14.4 dB for the whole 108 s; no gap > 0.4 s below −45 dB until the end card. → loud, heavily compressed, voice-forward, continuous.
- **UNC:** presence/genre of music, BPM, SFX types and timings. I could not listen. Hypothesis: dry close-mic narration over a thin ambient bed, SFX minimal.
  Verify: listen at 12–20 s (list pops: any "pop/tick"?), 28–32 s (button click?), 60–65 s (slow-mo: low-pass/pitch drop?), 72–95 s (drones/cracks?).
- Because of this the music/SFX rules below are **designed defaults** for slower 16:9 episodes (ADAPT), not measurements.

## Targets (episode)
| Stem | Level | Notes |
|---|---|---|
| Voice | **−16 LUFS integrated**, peaks ≤ −3 dBFS, true peak ≤ −1.5 dBTP | high-pass 70 Hz, comp 3:1 thr −20 dB, de-ess if sibilant |
| Music bed | **−28 dB LUFS-ish under voice** (≈ −24 dB gain on a −14 LUFS track) | ducks a further **−10 dB** while voice active (sidechain: ratio 8, attack 20 ms, release 400 ms) |
| Room tone / ambience | −34 dB | warm room hum, clock tick optional; crisis = low drone swell |
| SFX | −10…−6 dB peak relative to voice peak | never louder than voice |
| Final | −16 LUFS ±1.5, TP ≤ −1 dBTP | `alimiter` 0.89 |
Voice-vs-music ratio: music ≥ **12 dB** below voice during speech, ≥ 6 dB below in pauses.
Short/9:16 variant: voice −14 LUFS (louder, like the reference), same ducking.

## Music
Genre: sparse, curious "lo-fi chamber" (felt piano / pizzicato / soft synth pad), 80–96 BPM, minor-leaning, no vocals. Crisis acts: add low drone + slow heartbeat pulse (60 BPM), remove melody, high-pass the room tone. Cold open: no music for the first line, bring in at 0.8 s after hook.
Use only royalty-free / generated music. Never reuse the reference's audio. Loop with 4-bar crossfade; end with a 1.2 s tail on the title card.

## SFX map (trigger → sound → timing relative to visual)
| Event | SFX | Timing | Level |
|---|---|---|---|
| Monitor dive in/out | soft "whoomp" + UI hum swell | starts 0.1 s before dive, 0.7 s | −12 dB |
| UI card appear (each) | tiny pop/tick | at card `at`, pitch +1 st per item | −16 dB |
| Typing | 6–10 soft key clicks/s while text types | with A5 | −20 dB |
| Cursor click / button | click + soft thud | at `pressAt` | −10 dB |
| Thinking counter | gentle ticking, tempo ↑ | whole counter | −22 dB |
| Prop insert / hand grabs | wood scrape, plastic tap, glass clink | on contact frame | −10 dB |
| Water spark / boil | electric crackle + bubbling | during insert | −14 dB |
| Whip pan | whoosh 0.3 s | starts at cut −0.1 s | −8 dB |
| Slow-motion | ambience low-pass 800 Hz, pitch −2 st, heartbeat | across shot | −18 dB |
| Crack growth | wood creak → crack snap at 0.3 s, debris tinkles at 1.0 s | with A20 | −8 dB |
| Grade → crimson | sub-bass riser 2 s | with A18 | −14 dB |
| Title card | single low hit + reverb tail | at card start | −10 dB |

## Sync rules
1. Visual changes trigger on **word onsets** (episode: 0.25 s *before* the onset so the picture "arrives" with the word).
2. SFX hit on the **frame** the visual event happens (±1 frame); risers end exactly on it.
3. Dialogue: 0.6 s breath between narration lines; 1.2 s between character turns; reaction hold 0.8 s after a punchline.
4. Never put a loud SFX over the first/last word of a sentence.
5. Silence is a tool: 0.8–1.5 s of near-silence (room tone only) before the crimson shift or a reveal.

## Voice
- Narrator: dry, close-mic, deadpan, 160–175 wpm for shorts, **130–150 wpm for episodes**; second-person present tense.
- Characters: distinct timbre/pitch per speaker; separate stems if possible (pan ±8 % to match screen side).
- Arabic: record in the requested dialect; avoid MSA/dialect mixing; numbers spoken as the script writes them.
- TTS allowed if the user has no voice (state it); pick a voice with natural prosody and add 0.15 s pauses after commas.

## Commands
```bash
bash scripts/tools/mix_audio.sh voice.wav music.mp3 public/audio/mix.wav ambience.wav sfx_list.txt
ffmpeg -i out.mp4 -af loudnorm=I=-16:TP=-1.5:LRA=7:print_format=summary -f null -   # verify
```
