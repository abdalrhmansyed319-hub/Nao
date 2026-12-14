---
name: hybrid-3d2d-episode-animator
description: >-
  Produces slow-burn, dialogue-driven ANIMATED EPISODES (16:9 by default, 9:16 optional) in a "3D diorama + flat 2D face" style:
  a warm painterly 3D room, a big-cream-head cartoon character with a hand-painted flat face, cinematic camera pushes,
  full-screen cream/coral UI "monitor dives", red-crimson danger grade, heavy white-with-black-outline captions.
  Use when the user wants an animated story / episode / series / explainer-with-characters / "second-person" tech-comedy-thriller,
  or says "make it in the same style", "3D mixed with 2D", "episode", "حلقة", "انيميشن ثري دي وتو دي".
  Accepts (a) just an idea, (b) a written script, or (c) a voice-over audio file — in Arabic (RTL, correct shaping, dialects) or English.
  Outputs: approved script → scene plan table → timeline.json → asset list → Remotion project → MP4 (1920×1080, 30 fps, H.264) + QA report.
---

# Hybrid 3D/2D Episode Animator

## Purpose
Re-create a specific, recognisable motion-graphic look — reverse-engineered from a 114 s vertical TikTok story — and **stretch it into
16:9 episodes** with slower pacing, real dialogue scenes and longer holds, for **any** topic, script or voice-over.

**Visual signature (one sentence):**
*A warm, dusty, painterly 3D miniature room where a big-cream-headed cartoon with a flat hand-drawn face acts out the story, while a constantly
moving virtual camera dives in and out of a cream-and-coral screen UI, and the whole world bleeds crimson whenever reality breaks.*

Read the references **before** building (progressive disclosure — load only what the step needs):

| File | Load when |
|---|---|
| `references/style-guide.md` | always (palette, fonts, layout numbers) |
| `references/motion-spec.md` | building the timeline / writing code |
| `references/scene-templates.md` | splitting a script into scenes |
| `references/storytelling.md` | writing or adapting a script, setting pacing |
| `references/audio-guide.md` | voice-over, music, SFX, mixing |
| `references/arabic-rtl.md` | **any Arabic output** |
| `references/forensic-report.md` | only if the user asks "why" / wants to re-verify the analysis |
| `assets/ASSETS.md` | generating/choosing assets |
| `scripts/` | rendering (Remotion + react-three-fiber code, tools) |

## Why this tech (decision record)
**Remotion (React) + react-three-fiber + DOM overlays** was chosen because the style is *literally* three layers:
(1) a lit 3D scene with a moving camera, (2) flat 2D UI/faces/captions, (3) screen-space grading. R3F gives real 3D lighting/camera paths;
DOM/CSS gives pixel-perfect typography **including correct Arabic shaping via Chromium**; Remotion makes both frame-deterministic and renders MP4.
MoviePy/FFmpeg can't do 3D or Arabic shaping reliably; pure GSAP/CSS can't do the 3D camera. Everything is a pure function of `(timeline, t)`.

## INPUT HANDLING

Ask **only** what is missing, in ONE short message (max 3 questions, with defaults):
1. Language/dialect → default **Arabic MSA** if the user writes Arabic, else English. (Egyptian / Gulf / Levantine only if requested.)
2. Target length → default **episode = 5–8 min**; "short/test" = 30–90 s. (Episodes > 4 min are built act-by-act.)
3. Voice file? → default: *none yet* (agent writes the script and, if no audio, uses estimated timing at 2.2 words/s EN, 2.0 words/s AR, flagged "re-sync after VO").
Never ask about colours, fonts, camera, etc. — they are fixed by this skill.

**a) Idea only →** write the script first using `references/storytelling.md` (cold open → title card → 3 acts → cliffhanger), in the user's language,
as a two-column table (Scene · Narration/Dialogue). Show it and **ask for approval** (one line: "Approve / edit?"). Don't build before approval.

**b) Script given →** do not rewrite it. Split into scenes (≈ 1 scene per 4–8 s of speech in episode mode), map each to a template
(`scene-templates.md`), output the **Scene Plan table**, then proceed (no approval needed unless > 15 % of lines must change).

**c) Voice-over audio given →**
1. `python3 scripts/tools/transcribe.py voice.wav --lang ar|en --out words.json` (word-level timestamps; large-v3; for Arabic refine with stable-ts if drift > 150 ms).
2. Show the transcript only if the user asked, otherwise silently proofread it (names, numbers).
3. Write `plan.json` (scenes ↔ first words) and run `build_timeline.py` → every shot boundary lands on a word start (−0.25 s lead-in in episode mode).
4. Captions come from the **same** word timings → perfect sync.

**d) Arabic (mandatory behaviours)** — see `references/arabic-rtl.md`: `dir="rtl" lang="ar"`, Cairo/Tajawal fonts, **zero letter-spacing**,
never split words into letters, outline by text-shadow ring, UI mirrored with logical CSS, code/numbers in `dir="ltr"`/`<bdi>`, Western digits by default.
Dialogue speaker tags in Arabic, coloured per character. Latin brand names inside Arabic stay LTR.

## STEP-BY-STEP PIPELINE

1. **Script** (approved or supplied) → `script.md`.
2. **Scene plan table**: `# | time | template | slots (text/props/ui) | camera | grade | transition | line`. Enforce pacing rules (below).
3. **Asset list**: from `assets/ASSETS.md` choose needed props; the code ships procedural fallbacks (room, character, mug, glass, board) so *no asset is blocking*.
   Generate only hero props/textures the user wants upgraded.
4. **Timeline build**: write `timeline.json` (schema `scripts/src/timeline.ts`). Use `scripts/examples/*.json` as the starting skeleton.
5. **Audio**: record/receive VO → `mix_audio.sh` (ducked music, ambience, SFX per `audio-guide.md`) → `public/audio/mix.wav`.
6. **Preview**: `npm run studio` (Remotion Studio) — scrub 5 random frames per template; fix before rendering.
7. **Render**: `bash tools/render.sh timeline.json out/ep01.mp4` (chunk long episodes ≤ 90 s; concat with ffmpeg `-c copy`).
8. **QA**: `python3 tools/qa.py out/ep01.mp4 --orientation 16:9 --timeline timeline.json` + manual checklist below. Fix → re-render the failing chunk only.
9. **Deliver**: MP4 + `timeline.json` + `script.md` + `qa_report.txt`.

Setup once: `cd scripts && npm install` (Node 18+, ffmpeg on PATH; Python 3.10+ with `faster-whisper` for transcription).

## OUTPUT SPEC
- **Default: 1920×1080 (16:9), 30 fps**, H.264 High, `yuv420p`, CRF 16, AAC 192 kbps / 48 kHz, −16 LUFS integrated, true-peak ≤ −1.5 dBTP.
- 9:16 variant: 1080×1920, same codec/fps (set `meta.orientation:"9:16"`; captions move to 70 % height, 1–3 word chunks).
- Max duration per file: 12 min for an episode; render chunks ≤ 90 s.
- Naming: `{series-slug}_ep{NN}_{lang}_{1920x1080}_v{N}.mp4` e.g. `fable9_ep01_ar_1920x1080_v1.mp4`; chunks `…_part{NN}.mp4`.
- Never burn in platform logos, usernames or watermarks.

## PACING RULES (episode mode — differs deliberately from the fast 9:16 source)
- Average shot **5.5 s** (range 2–12 s). The reference short averaged ~2 s — do **not** copy that speed in episodes.
- Speech ≈ 2.2 words/s (EN) / 2.0 (AR) with **0.6 s** breathing pause between lines and **1.2–2.0 s** between dialogue turns.
- A *visual change* (camera re-frame, new shot, UI element, expression change) at least every **3 s**; a *new shot* at least every **12 s**.
- Captions: phrase-level (≤ 8 words, ≤ 2 lines), min on-screen 1.2 s, ≤ 17 chars/s (EN) / ≤ 14 chars/s (AR).
- Camera moves slow: 6–10 % push-in over the shot with `inOut` ease; whip/dive only at act or location changes.
- Every scene ends with **0.4–0.8 s of hold** after the last word.

## HARD RULES (non-negotiable — they ARE the look)
1. **Hybrid rule:** characters/world are 3D-lit, but **faces are flat 2D painted** (brows, ring-eyes, tiny mouth). Never put 3D-modelled eyes/noses on the character.
2. Head = giant cream sphere with a **dark aubergine outline ring**; hands = **glossy black spheres with two amber glints**; limbs = thin dark tubes.
3. Palette is warm: amber room → **crimson** only for danger/time-distortion/climax. No blue/purple/neon in the world (only inside the cream UI icons).
4. Screens are **cream `#FBF9F0` + coral `#F0987A`**, soft white cards, rounded 18–24 px, light-weight warm-grey text. Reach them by a **camera dive**, never a flat cut.
5. Captions: **white fill, thick black outline, heavy geometric sans** (Cairo 900 for Arabic). Never coloured fills, never boxes, never karaoke-highlight unless in dialogue speaker tags.
6. The camera is **never static** (≥ 4 % push/drift per shot; crisis shots add handheld ≤ 0.012 units).
7. Grade (amber↔crimson) is the progress/emotion cue — change it only on story beats, ramp over ≥ 1.2 s.
8. Grain + vignette on every 3D shot; none on title card.
9. Second-person ("you") narration or in-world dialogue; deadpan comic reactions between escalations.
10. Arabic text: RTL, no letter-spacing, no per-letter animation, no stroke via `-webkit-text-stroke`.

## COMMON MISTAKES
- Copying the short's speed into 16:9 episodes (feels like Shorts, not an episode).
- Using `-webkit-text-stroke` on Arabic (jagged joins) or letter-spacing (breaks connection).
- Cutting straight to UI screens (lose the dive) or leaving UI static (no 6 % push-in).
- Giving the character 3D-modelled eyes, or realistic proportions / skin tones.
- Turning the whole film crimson from the start — crimson must be earned (first ≥ 35 % into the episode).
- Captions on the character's face in 16:9 (use lower third at 88 %).
- Hard-coding times instead of reading word timestamps; forgetting `−0.25 s` lead-in so visuals arrive *with* the word, not after.
- Reproducing the TikTok watermark, real product names/logos (use original app name e.g. "Fable"), or any real music.
- Rendering one 10-minute file in a single pass (crashes lose everything).

## QA CHECKLIST (run all; fix before delivering)
- [ ] **Palette**: sample 3 frames — walls within ΔE < 12 of `#C98B55` (amber) or `#A63F22` (crimson shots); UI bg `#FBF9F0`; outline `#2B1B2B`.
- [ ] **Font**: captions render in Montserrat 800 (EN) / Cairo 900 (AR); outline ≈ 0.1 em, no inner artefacts.
- [ ] **Faces flat**: zoom 200 % on a close-up; face has no shading, ring-eyes, thick brows.
- [ ] **Easing**: UI pops overshoot ~5–12 % then settle; camera moves are `inOut` (no linear drifts, no abrupt stop).
- [ ] **Safe margins**: nothing important within 5 % of edges; 16:9 captions centred y = 88 % (±1 %), ≤ 78 % width.
- [ ] **Sync**: 5 random cuts land within ±3 frames of the word start (episode lead-in −0.25 s allowed); captions ≡ speech.
- [ ] **Pacing**: avg shot 3.5–8 s (16:9); no static > 3 s; every scene has hold ≥ 0.4 s.
- [ ] **Audio**: −16 LUFS ±1.5, TP ≤ −1 dBTP, music ≥ 12 dB below voice, ducking audible, no clipping, no silence > 2 s unless intentional.
- [ ] **Arabic** (if ar): RTL order correct, letters connected, punctuation on correct side, Latin/digits not reversed, tashkeel clean.
- [ ] **No watermark/IP**: no TikTok UI, no real logos, no copyrighted music.
- [ ] `qa.py` exit code 0.

## MINIMUM QUESTIONS TEMPLATE
> "To start I only need: (1) Arabic (MSA/Egyptian/Gulf…) or English? (2) Episode length (default 6 min)? (3) Do you have a voice-over file, or should I write the script first?"
