# Phase 1 — Forensic report of the reference video

> **How this was produced (be honest about the method).**
> File analysed: `2a035d0b4bf6a423b578f42b9c6a7cd7.mp4` (TikTok export, downloaded from the Drive link).
> Tools: ffprobe/ffmpeg stream inspection, scene-change detection at the full 30 fps (thresholds 0.25 and 0.10),
> **1 frame/second contact sheets covering all 114 s (115 frames)**, 3 full-resolution frames, and audio statistics (RMS every 1 s, silence detection).
> **Not done:** 4–6 fps sampling (I sampled 1 fps + scene-change timestamps), listening to the audio, transcription by speech
> recognition (words below were read from the burned-in captions), true easing-curve measurement (needs frame stepping).
> Everything labelled **(OBS)** was seen/measured. **(EST)** = estimated from stills. **(UNC)** = uncertain, with a hypothesis and how to verify.

## 1. Technical specs

| Item | Value |
|---|---|
| Container / codec | MP4, H.264 High, yuv420p (bt470bg tags), AAC-LC 44.1 kHz stereo 128 kbps (OBS) |
| Resolution | **576 × 1024, 9:16** (OBS). Low-res re-encode: real master was probably 1080×1920 (UNC) |
| Frame rate | **30 fps constant** (OBS) |
| Total duration | **114.57 s** (OBS) — over your 90 s guideline; still fully analysable at 1 fps |
| Story body | 0 → ~107.8 s |
| Series title card | ~108.0 → 110.5 s ("FABLE 9 / EPISODE 1", OBS) |
| Platform end card | 110.5 → 114.57 s (TikTok logo + search bar). **Not part of the style — ignore.** The TikTok watermark + handle overlay on every frame is also platform-added — **never reproduce** |
| Hard cuts (scene score > 0.25) | only **41.03 s** (OBS) |
| Soft/any cuts (score > 0.10) | 14.9, 25.57, 41.03, 45.03, 54.3, 65.0, 68.37, 98.3, 110.57 (OBS) |
| Visual changes | the picture changes at **every 1-second sample** (OBS) → camera is almost never still; ≈ 6–9 distinct framings per 10 s (EST) |
| Avg shot length | ≈ 1.5–2.5 s (EST) — most "cuts" are camera moves/dissolves, not hard cuts |
| Pacing curve | Constant fast. Slightly slower on UI "reading" beats (list, dial: 3–4 s), fastest in the crimson climax (72–107 s) where every word gets a new framing (EST) |
| Speech rate | ≈ 2.6–3.0 words/s ≈ 160–180 wpm (EST from caption changes) |

## 2. Visual DNA

**Art style (OBS): "3D diorama + flat 2D face".** A fully 3D-rendered, warmly lit, painterly miniature room (Blender/Unity-like look)
with a **cartoon character whose face is flat 2D** (thick brush eyebrows, ring-outlined eyes with a highlight dot, tiny dark mouth)
painted on a big cream sphere head. Interleaved with **full-screen flat UI screens** (cream + coral soft cards) reached by diving into the monitor.

Palette (EST from frames; verify with an eyedropper on the master): see `style-guide.md` for the full table.
Dominant: amber walls `#C98B55`, deep wood `#8A4B24`, cream head `#F7EFE4`, aubergine outline `#2B1B2B`, sweater green `#4F7A2E`,
red mug `#B3171E`; UI cream `#FBF9F0` + coral `#F0987A`; **crimson grade** (walls → `#A63F22`, head → pink `#F0A59B`) when time is distorted.

Background treatment (OBS): mottled painterly wall texture, soft vignette, slight film grain, floating dust motes, shallow depth-of-field blur on far objects,
warm window light from upper-left, bounce light from the monitor.

Character (OBS): head = sphere ≈ 55 % of body height, dark aubergine outline ring ≈ 5 % of head radius; hair = chunky faceted low-poly shards (brown, 3–5 spikes);
body = egg/avocado shaped knitted sweater with zig-zag chevron texture and orange/peach collar; limbs = thin dark tubes without elbows;
**hands = glossy black spheres with 2 small amber highlights**; legs thin tubes. A second character (red-haired woman, orange sweater, blush cheeks, long lashes) appears once (≈ 98 s).

Props (OBS): red mug, plastic glass of water, green dev-board, wires, wooden drawers, books, window with floating "rocks" outside (surreal).

Layout (OBS, 9:16): captions always centred at **70 % from top**; subject (face/object) centred horizontally, upper 60 % of frame;
the UI screens leave a dark monitor bezel strip at the bottom ≈ 22 % with three small grey key-lights.

## 3. Typography (OBS unless noted)

- **Captions:** extra-bold geometric sans (closest: Montserrat ExtraBold/Black; alternatives Poppins ExtraBold, Outfit 800), white `#FFFFFF`, thick **black outline ≈ 0.09–0.1 em outside**, slight drop shadow.
- Size: cap-height ≈ 2.4 % of frame height → font-size ≈ **3.3 % of frame height** (≈ 64 px @1920) (EST).
- Sentence case, no letter-spacing, line-height 1.1, **1–3 words per chunk**, one line, chunk changes on spoken words (word-triggered), pop-in (UNC exact curve).
- UI text: soft humanist sans, light weight, warm grey `#A89E94`; the "Thinking" timer and list use ≈ 3.4–4.4 % of height.
- Title card: Montserrat Black-like, ALL CAPS, `#F5EDE4`, thin red rule under it, "EPISODE 1" tracked-out small caps.

## 4. Motion language (what was *seen*; numbers are EST unless OBS)

| Move | Evidence | Estimated parameters |
|---|---|---|
| Continuous virtual camera | every second differs | push-ins 8–25 % scale over 1.5–3 s; slow orbits; handheld micro-noise in crisis scenes |
| Extreme face close-ups | frames 36–40, 78–83 | face fills 90 % of frame, camera creeps in |
| **Monitor dive** | 1–2 s, 8–11 s, 28–31 s, 44–47 s, 48–52 s… | camera pushes into screen; UI cross-dissolves over the 3D room for 0.4–0.7 s (ghosted overlap visible at 8.5 s, 31 s, 54 s, 57 s) |
| UI list pop | 12–14 s | 3 white cards slide up one after another ≈ 0.2–0.4 s apart |
| UI cursor | picker, Start, Exclude, Add credits | cursor glides 0.6–1.2 s, button dims on click |
| Slow-motion object | 60–65 s mug falling | time-dilation shot: object moves ~5–10× slower, dust motes hang |
| Crimson grade shift | 36 s onward, again 72–107 s | whole image tinted red-orange; head turns pink; returns to amber at 42 s and 48–60 s |
| Dutch/inverted camera | 72–95 s | rolled 15–180°, upside-down room, floating hero |
| Procedural crack growth | 84–95 s, 100 s | dark vein lines draw outward from impact over ≈ 1 s; debris chips fly |
| Title card | 108 s | background fades from the last 3D shot, crack line runs down centre |

Easing / springs / exact durations: **(UNC)**. Hypothesis: standard ease-in-out for camera, overshoot-spring for UI pops.
To verify: step the master at 30 fps over a UI pop (e.g. 12.0–13.5 s) and read per-frame scale/position, fit `cubic-bezier`.

## 5. Timing & sync

Word-triggered: a new caption chunk appears on essentially every spoken word group (1 per second in samples → 0.3–0.6 s per chunk, EST).
Most picture changes coincide with a caption change (OBS in samples). Hold before a new framing ≈ 1–2.5 s; UI "reading" beats hold 3–4 s.

## 6. Audio (statistical only — I could not listen)

- Mean loudness **−14.4 dBFS**, peak 0 dBFS (clipping/limiting likely), RMS stays within **−12.2 … −14.4 dB** across the entire piece → heavily compressed, very consistent voice-led mix (OBS).
- No silence gap > 0.4 s below −45 dB until 111.75 s → continuous voice and/or continuous bed/room tone (OBS).
- Whether music / SFX exist, BPM, SFX timing: **(UNC)**. Hypothesis: a dry, close narrator; light ambient bed; few or no SFX. Verify by listening 12–20 s (UI list) and 60–65 s (slow-mo mug).

## 7. Story structure (OBS)

Second-person present-tense narration ("You type…"), a tech-comedy premise that escalates into a body-horror/disaster:
1. **Hook (0–7 s):** a real-world-feeling action + impossible wish → "I want to stop time."
2. **Setup (8–35 s):** AI replies with a mundane shopping list → comic deadpan reaction faces.
3. **Point of no return (28–36 s):** "Start" button, hesitation, sparks in water.
4. **Escalation 1 (36–47 s):** crimson grade, "everything stops at once" → UI error "Out of credits" (comic reversal).
5. **Escalation 2 (48–71 s):** "Time control" dial, "Exclude user" checkbox, slow-motion mug (proof of concept).
6. **Escalation 3 (72–107 s):** fly frozen, hero floats, chair cracks, house cracks, Megan frozen mid-hot-dog, ceiling breaks.
7. **Button (108 s):** series title card "FABLE 9 – EPISODE 1" (cliffhanger / branding after the story).
Retention tricks: constant framing change, tonal grade shift as progress cue, a joke every 15–25 s, a concrete rule broken each beat, ends mid-action.

## 8. Scene-by-scene breakdown (1-second precision; times are seconds in the master)

| # | Time | On screen | Template | Transition in | Caption chunks (read from video) |
|---|---|---|---|---|---|
| 1 | 0–1 | Wide room, hero at desk hand on face, monitor glow | Establishing Push | start | "Fable" |
| 2 | 1–2 | Full-screen model picker (two rows, "New" badge, ✓), cursor | Screen Dive | dive/dissolve | "came" |
| 3 | 2–4 | Hero 3/4 close, smirk → push-in | Close Reaction | dissolve | "decide", "You type," |
| 4 | 4–7 | Empty chat → typed prompt "i want to stop time." with caret | Prompt Typing | dive | "I want", "time." |
| 5 | 7–8 | Composer bar over monitor bezel | Screen Dive | cut | "It thinks" |
| 6 | 8–11 | Hero ghost fades to "Thinking 12:02 → 16:44" counter | Thinking Counter | dissolve | "20", "Then", "list." |
| 7 | 11–14 | "You will need:" + 3 cards (board, wires, glass of water) | List Pop | UI scroll | "An Arduino," "wires," "of tap" |
| 8 | 14–17 | Code block scrolls in; hero skeptical close | Code Reveal / Reaction | dissolve | "It writes", "you.", "understand", "of it." |
| 9 | 17–22 | Code scrolls; bubble "Should I make it?" | Code Reveal | cut | "any", "but it's", "so sure." |
| 10 | 22–28 | Drawer opens, black hand grabs board, glass, wires on desk | Prop Insert ×4 | whip/cut | "an old", "drawer,", "it.", "minutes." |
| 11 | 28–32 | "Ready when you are." + Start button, cursor click (button dims) | Button Press | dive | "a Start", "appears.", "right.", "it.", "hesitation." |
| 12 | 32–35 | Wires in glass spark; water boils; hero shock dissolve | Prop Insert / Reaction | dissolve | "in the", "boils.", "You turn" |
| 13 | 35–41 | Slow turn, heavy-lidded hero; **crimson grade starts**; extreme face close-ups | Crisis Close-ups | continuous | "glass.", "heavy.", "move.", "turns", "and very", "you notice", "are", "down." |
| 14 | 41–44 | Hard cut; wide amber room, hero frozen at desk | Establishing (reset) | **hard cut @41.03** | "might", "Everything", "at once." |
| 15 | 44–48 | UI "Command stopped. **Out of credits.**" + Add credits button + cursor | Status + CTA | dive | "stopped.", "of credits.", "God.", "You should", "You ask" |
| 16 | 48–52 | "Credits added", "I need more control", dial + **Exclude user** checkbox ticks | Dial UI | UI cut | "control.", "dial.", "checkbox.", "Exclude" |
| 17 | 52–56 | Dial turned slightly; hero slowly turns | Dial UI → Reaction | dissolve | "You turn", "a little.", "Slowly.", "a shade" |
| 18 | 56–60 | Hero at desk; macro on mug; hero 3/4 with mug | Prop Insert / Reaction | cut | "That's", "your mug.", "heavier", "before." |
| 19 | 60–65 | Mug slips, falls in slow motion; hero mouths "wow" | Slow-Mo Object | camera cut | "over", "let", "It falls", "slowly,", "sinking" |
| 20 | 65–68 | Hero surprised + mug still on floor, dust motes | Reaction + Insert | cut @65.0 | "is crazy!", "is crazy!", "It really" |
| 21 | 68–72 | Dial UI dissolves over mug; dial moves further; room darkens | Dial UI | dissolve | "works!", "the dial", "more.", "darker" |
| 22 | 72–84 | **Crimson**: fly frozen mid-air, hero floats, dutch angles | Crisis Insert / Float | whip | "And silent.", "A fly", "your desk.", "Its wings", "moving.", "up." ×3, "no", "you,", "rolling", "It should" |
| 23 | 84–96 | Chair cracks (vein lines), hero pushes off, ceiling shot | Crack Growth | cut | "by now.", "across", "Into", "And the", "to break,", "hit", "You pushed", "you stood", "To you,", "push.", "room,", "kilometers" |
| 24 | 96–108 | Kitchen cracks, **Megan** frozen with hot dog, ceiling breaks, close on mouse | Reveal / Crack Growth | cut @98.3 | "the cracks,", "the kitchen.", "And Megan.", "standing", "going.", "You realize", "time", "You push", "the ceiling.", "It breaks", "your legs.", "the mouse." |
| 25 | 108–110.5 | Title card **FABLE 9 / EPISODE 1**, dark-red glow, crack line | Title Card | dip/dissolve | — |
| — | 110.5–114.6 | Platform end card | *(ignore)* | — | — |

## 9. Template classification (summary — full specs in `scene-templates.md`)

T1 Establishing Push · T2 Monitor Dive · T3 Prompt Typing · T4 Thinking Counter · T5 List Pop · T6 Code Reveal · T7 Close Reaction ·
T8 Prop Insert · T9 Slow-Mo Object · T10 Dial/Control UI · T11 Status + CTA Button · T12 Crisis Float (dutch/inverted) ·
T13 Crack Growth · T14 Reveal Cameo · T15 Title Card · + episode additions: T16 Dialogue Two-Shot, T17 Dialogue Reverse/Reaction, T18 Cold Open Montage.

## 10. What to re-upload for a tighter clone

1. The original **1080×1920** master (this one is 576×1024) — palette/texture accuracy.
2. Frame-step clips of **12.0–14.5 s** (UI list pop), **28–32 s** (button press), **60–65 s** (slow-mo) and **84–96 s** (crack growth) at original fps — to fit easing curves and crack timing.
3. The **audio-only** file — to determine music/SFX (I could only analyse levels).
