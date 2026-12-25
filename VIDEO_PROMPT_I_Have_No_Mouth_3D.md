# 🎬 BUILD SPEC v3 — CODE-BUILT 3D ANIMATION (for an AI CODING AGENT)
## "I Have No Mouth, and I Must Scream" — a fully 3D-animated YouTube film, built entirely with code
### Narration audio: `I_Have_No_Mouth_and_I_Must_Scream_voice_55046bd7.mp3` (424.2 s ≈ 7:04)

> **طريقة الاستخدام:** أعطِ الوكيل البرمجي (Claude Code / Cursor / أي وكيل يكتب كودًا) أمرين فقط: (1) ملف الصوت `I_Have_No_Mouth_and_I_Must_Scream_voice_55046bd7.mp3`، (2) هذه المواصفة كاملة. الوكيل يكتب الكود، يبني المشهد ثلاثي الأبعاد، يحرّك الشخصيات والكاميرا بالكود، يُصيّر (render)، يركّب الفيديو على الصوت، ويُخرج ملف MP4 نهائيًا.

---

## ⛔ RULE ZERO — CODE ONLY. THE ANIMATION IS WRITTEN, NOT GENERATED.

```
This film must be BUILT WITH CODE by you, the AI coding agent.
You are a 3D technical director writing a program that renders the film.

STRICTLY FORBIDDEN:
- Any text-to-image or text-to-video generation API (Sora, Veo, Midjourney,
  Runway, Kling, Stable Diffusion, DALL-E, ...) for any part of the film
- Downloading pre-made footage, stock clips, or purchased 3D scenes
- Assembling still images into a slideshow, or animating stills with pan/zoom
- 2D/cel/flat animation of any kind

REQUIRED:
- All 3D geometry, materials, rigs, animations, camera paths, lighting,
  particles and post-effects are created programmatically by your code
  (Blender Python `bpy` is the primary stack; Three.js/WebGPU is the fallback)
- The final deliverable is ONE rendered video file (MP4, H.264) whose picture
  is synchronized to the provided narration audio track
- Every shot of the film contains continuous motion: moving camera, animated
  rigged characters, living environment. A static frame is a bug, not a style.
```

---

## 1) SYSTEM PROMPT (paste as the agent's system/first instruction)

```
You are a senior 3D technical director and creative coder. Your task: produce a
professional, cinematic, fully 3D-animated short film (runtime = the narration
audio, 424.2 seconds) that dramatizes a narrated summary of Harlan Ellison's 1967
"I Have No Mouth, and I Must Scream", exactly as the author imagined it: a Cold
War supercomputer named AM that filled the inside of the planet and tortures five
survivors for 109 years; the wet unseen beast in the dark; the giant storm-winged
bird beneath the polar ice; the ice caverns of unreachable canned food; the mercy
killings; and AM's final transformation of Ted into a mouthless blob.

You build everything with code. Primary stack: Blender 4.x headless driven by
Python (`bpy`), rendered to image sequences, assembled with ffmpeg, muxed with
the narration audio. If Blender is unavailable, use the fallback stack in
Section 3. You verify your own render with the acceptance gates in Section 8.

STYLE: stylized-realism, AAA-cutscene quality with a dark cinematic-horror mood.
1960s analog-computer world (reel decks, punch cards, amber CRTs, riveted steel,
cabling like veins). Color law: steel blues / iron greys / tomb-pale greens for
the human world; AM exists only in searing amber-orange electronic fire — the
only warm color in the film. Scale is horror: the five humans are tiny, worn,
fragile inside cathedral-sized machine halls.

CONTENT SAFETY: violence is impressionistic — silhouettes, shadows, ice
reflections, sound. No explicit gore. No on-screen text, captions, watermarks
or logos anywhere in the film frames.
```

---

## 2) PROJECT STRUCTURE (create exactly this)

```
fish3d/
  build.py          # orchestrator: builds all scenes, runs shots in order
  shots/            # one module per shot: shot_01.py ... shot_24.py
  lib/
    world.py        # machine-hall / cavern / ice generators (procedural)
    characters.py   # Ted, Ellen, Benny, Gorrister, Nimdok, blob (mesh+rig+materials)
    am.py           # AM face generator + fire shader + screen-flicker presence
    rigwalk.py      # walk/limp/sprint/ragdoll animation helpers
    camera.py       # camera rigs: crane, dolly, orbit, handheld-shake, push-in
    particles.py    # fog, dust, embers, sparks, snow systems
    grade.py        # compositor stack: bloom, fog glow, grain, vignette, color law
  timeline.py       # SHOTS table (Section 5) as machine-readable data
  render.py         # per-shot renderer with capability probe + retry
  pack.sh           # ffmpeg concat + narration mux + loudness normalize
  tests.py          # acceptance gates (Section 8)
  out/              # rendered segments + final master
```

---

## 3) TECH STACK — primary and fallbacks (probe, then choose)

**A. PRIMARY — Blender 4.x + `bpy` (pip install bpy, or blender CLI):**
- Renderer probe at startup:
  1. Try EEVEE (needs GPU/EGL). If unavailable →
  2. Cycles CPU: `samples=48`, adaptive sampling, OpenImageDenoise ON, 1920×1080, 24 fps. If a probe frame takes > 90 s → drop to 1280×720, `samples=24`.
- Everything coded: meshes (arrays/mirrors/screw modifiers or direct mesh data), PBR materials (Principled BSDF), rigs (single-bone-per-joint chains are fine — stylized), keyframes + f-curves with easing, particle systems for fog/dust/embers, volumetrics (EEVEE) or volume scatter (Cycles), compositor nodes for the grade.
- Render per shot → `out/shot_XX/` frame sequence → ffmpeg → segment MP4.

**B. FALLBACK — Three.js (WebGPU/WebGL) coded scene:**
- Build the same film as a real-time 3D web scene; render offline by deterministic frame-stepping with a headless browser screenshot loop, or ship the interactive scene plus a recorded capture. All assets still procedural (no downloaded models).

**C. Unity/Unreal:** allowed only if already installed and scriptable headless; the same rules apply.

**Common pipeline:** `pack.sh` concatenates segments, inserts the 0.45 s dark holds at the three part boundaries (Section 5), muxes narration:
`ffmpeg -f concat -i list.txt -i narration.mp3 -map 0:v -map 1:a -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest master.mp4`
Normalize loudness to −14 LUFS (YouTube): `ffmpeg -af loudnorm=I=-14:TP=-1.5:LRA=11`.

---

## 4) WORLD & CHARACTER BUILD SHEETS (procedural targets, with palette)

**PALETTE (hex, enforce globally):** steel walls `#2A3138`, floor `#15181C` (glossy, mirror-ish), machine accents `#3E4A52`, tomb-pale green `#7FA695`, flesh `#C9A188`; jumpsuits — Ted `#5A6E57`, Ellen `#D9A441`, Benny `#6E543B`, Gorrister `#4A627A`, Nimdok `#9AA0A3`; AM fire core `#FFB23E`, fire edge `#FF5E1A`, embers `#FF8A2A`; ice cavern `#9FC4D8` / deep `#2E5A74`; blood-drained skin `#B9AFA6`.

**AM (machine god):** procedural mega-structure: brutalist console towers (array modifiers), cable bundles (bezier curves with bevel), coolant fog (volume). Its "face": a coded shader-mesh — a grinning face built from fire (emission + noise + wave textures animated by a time driver), floating, scaling hall-sized or shrinking into a single CRT screen; grin widens via a bone-controlled curve. Motion: slow drift, mocking tilts, ember particles streaming off. Design anchor: the Ellison-supervised 1995 game face — a colossal grinning face of yellow-orange electronic fire.

**TED:** 1.78 m lean wiry humanoid; dark disheveled hair (hair particles), anxious grey eyes, hollow cheeks; torn muted-green jumpsuit. Rig: standard 20–26 bone humanoid + jaw/eyes/brow. Idle layer: micro-tremble + head scans. Post-finale BLOB variant: lattice/softbody squash — soft pink `#E8B4A8` jelly, rubbery stumps, fogged eye-holes; the internal "scream bulge" = a sine pulse through the lattice.

**ELLEN:** 1.68 m, closely cropped hair, warm resilient face, torn yellow jumpsuit; LIMP cycle after Shot 14 (asymmetric gait, one beat delayed). Gesture set: pleading lean, clasped hands.

**BENNY:** 2.0 m hunched simian build: long arms (arm bones +2 segments), heavy brow, ragged brown jumpsuit; darting eyes. Motion: burst-scrambles, lunges, crashes.

**GORRISTER:** 1.88 m burly, grey stubble, steel-blue jumpsuit, thousand-yard stare; heavy apathetic idle (weight shifts, hanging hands). Also renders as the drained hanging body in Shot 1 (pale `#B9AFA6` skin variant).

**NIMDOK:** 1.72 m elderly, wire-mended glasses (torus + reflective shader), erect posture, pale-grey jumpsuit; vision-receive animation: sudden stillness + amber flicker in lens reflections.

**THE BEAST:** never fully modeled. A coded silhouette: dark fur-mass mesh + hair particles, sliding past in fog; only breath-displacement and moving scent-wisps reveal it.

**THE BIRD:** mansion-scale head under ice: layered storm-armor feather planes (instanced), one burning amber eye (emission), wingbeat = pre-keyed huge slow poses; shockwave ring mesh on each flap.

---

## 5) TIMELINE — machine-readable (write exactly this into `timeline.py`)

```python
FPS = 24
GAP = 0.45  # dark hold at part boundaries
# (id, t_start_sec, t_end_sec, camera, action, env)
SHOTS = [
 ("01", 0.0, 10.1, "crane_down", "hanging_body_sway+finger_twitch", "fog_crawl+lamp_flicker"),
 ("02", 10.1, 22.7, "low_track+tilt_up", "gorrister_walk_in+look_up", "door_grind+dust_fall"),
 ("03", 22.7, 46.2, "flythrough_down", "operators+tapes+cores_extend", "crt_flicker+roots_glow"),
 ("04", 46.2, 63.0, "arc+face_dolly_zoom", "five_idles+am_grin_builds", "heat_shimmer"),
 ("05", 63.0, 83.3, "handheld_closeups", "nimdok_vision+ellen_pleads", "frozen_elephant_insert+breath_fog"),
 ("06", 83.3, 106.48, "crane_up+fall_track", "benny_climb+eye_light+crash", "shaft_light_dies+cables_whip"),
 ("07", 106.93, 125.4, "gallery_lateral_dolly", "exhibit_loops(benny_paw,gorrister_shrug,ted_nothing)", "torch_flicker+glass_reflection"),
 ("08", 125.4, 146.1, "panic_handheld_backtrack", "group_sprint+stumble+ellen_pulls", "beast_silhouette+mist_waves"),
 ("09", 146.1, 165.4, "unstable_orbit_ted", "ted_backs_away+faces_warp", "amber_stutter+glass_afterimages"),
 ("10", 165.4, 180.6, "corridor_tumble+wide", "ragdoll_flight+benny_anchors", "panels_tear+strobes+dust_wall"),
 ("11", 180.6, 197.7, "god_push_in+reverse_rise", "ted_kneels_grips_skull+am_face_talks", "waveform_pour+artery_cables"),
 ("12", 197.7, 213.6, "slow_dolly_out", "grin_widens+tiny_reflections_breathe", "hangar_dark+fin_blink"),
 ("13", 214.0, 244.1, "ice_rising_reveal+pedestal_orbit", "bird_eye_opens+wing_flap+ted_squeezes_pistol", "ice_quake+snow_burst"),
 ("14", 244.1, 272.0, "crash_zoom+descend_with_angels", "floor_split+fall+angel_carry", "fault_sparks+choir_ripples"),
 ("15", 272.0, 289.5, "chase_cam+circle_dent", "ice_sprint+embrace_cans+benny_smash", "ice_refraction+crack_spread"),
 ("16", 289.5, 307.2, "fractured_reflection_creep", "shadow_lunge+icicles_tremble+ellen_covers_mouth", "frost_rings"),
 ("17", 307.2, 332.6, "slow_push_in+rise_silhouette", "breathing_calms+hand_closes_spear", "dust_still+fire_wall_flicker"),
 ("18", 332.6, 356.5, "locked_tableau+face_orbit", "silhouette_drops+ellen_nods+tear_freezes", "fire_flare+ceiling_cracks_web"),
 ("19", 356.93, 360.0, "ultra_slow_pull_back", "ted_squares_shoulders", "fire_horizon_gathers"),
 ("20", 360.0, 381.1, "orbit360_timelapse_world", "blob_transform+scream_bulge+eyes_track", "centuries_corrosion_fast+ember_pulse"),
 ("21", 381.1, 397.9, "vertical_rise_from_blob", "four_silhouettes_dissolve_up+blob_eyes_follow", "fire_stutter+heat_shimmer"),
 ("22", 397.9, 413.5, "rack_focus_hand_to_glass", "hand_presses_switch+grin_forms", "reels_spin+amber_swell"),
 ("23", 413.5, 424.2, "continuous_zoom_to_blob_figure", "museum_micro_motions", "spotlight_breath+dust"),
 ("24", 424.2, 427.2, "static_allowed_here_only", "grin_embers_dim", "waveform_flatline"),
]
# dark holds (near-black + drifting embers, 0.45 s) at: 106.48–106.93, 213.6–214.0, 356.5–356.93
```

**Motion law per shot (all shots except "24"):** the camera path is never constant; at least one character rig animates with easing (no linear snaps — smooth f-curve interpolation); the environment runs ≥ 2 live systems (particles/lights/sim). Idle layers (breathing, blinking timers, flicker) run in every shot.

**Scene notes (what each shot shows):** 01 Gorrister drained, hanging upside-down, floor spotless · 02 he walks in alive and looks up at his own body · 03 Cold-War war rooms, three cores grow into the planet · 04 the five small before AM's igniting grin · 05 starvation, Nimdok's vision, frozen elephant flash, Ellen begs for peaches · 06 Benny's climb, light pouring from his eyes, the crash, blindness · 07 the torture gallery of each broken identity · 08 the wet beast in darkness, flight · 09 Ted's paranoid POV, warped faces, multiplied reflections · 10 hurricane through corridors, ragdoll flight · 11 AM leans into Ted's mind: it thinks but cannot live · 12 AM's grin reflected on the missile, the five tiny in its smile · 13 the storm-bird under the ice, the bows and the water pistol · 14 earthquake, nails through shoes, the fall, machine-angels carrying the mangled back · 15 the real ice caverns, the real cans, no can opener, the dent · 16 Benny breaks, the attack in fractured ice reflections · 17 Ted's calm, the gap, the ice spear in silhouette · 18 the mercy silhouettes, Ellen's almost-thanks, AM's roar too late · 19 Ted alone with it · 20 the blob transformation across stretched time, aware fogged eyes · 21 the four souls beyond AM's reach, its impotent grin · 22 the 1967 hand pressing the ignition, the grin in the console glass · 23 museum end tableau, zoom to the blob figure · 24 end card, the last ember dies.

---

## 6) ANIMATION QUALITY BAR (code-level)

- 24 fps, motion blur ON, 1920×1080 master (4K optional if render budget allows).
- Camera helpers: `crane(t)`, `dolly(t)`, `orbit(t)`, `handheld(seed)` (noise shake), `push_in(t)`; every path eased (cubic in-out); handheld only in shots 05, 08, 09.
- Characters: keyframes via f-curves; walk cycles with hip bounce; limp = gait asymmetry; ragdoll in shot 10 = pre-keyed arcs or baked simple physics; blinking on 2–6 s random timers; breathing = chest scale 1.0→1.03.
- Particles: fog (large slow volume sprites), dust motes in light shafts, embers around AM (additive orange), snow burst (shot 13), sparks (shots 03, 14).
- Compositor (all shots): slight bloom, volumetric glow, vignette, animated 35 mm grain, and a global grade enforcing the palette law (warm channel reserved for AM fire).

## 7) AUDIO SYNC & ASSEMBLY

- Video timeline == audio timeline exactly (Section 5 seconds). The narration is a voice-over: no lip-sync anywhere.
- Cut points land in narration pauses (boundaries are already at punctuation gaps — shift no more than ±0.2 s).
- Insert the three 0.45 s dark holds and the 3 s end card as separate segments in `pack.sh`.
- Verify with ffprobe: duration = 427.2 s ± 1.0; audio stream present; loudness −14 LUFS.

## 8) SELF-TEST / ACCEPTANCE GATES (run `tests.py`, print a report, fix until green)

1. **Motion gate:** sample the master at 2 fps → for every shot interval, mean absolute pixel difference between consecutive samples > 0.5 (end card "24" exempt). A failing shot lacks motion → fix its camera/action/env.
2. **Duration gate:** |duration − 427.2 s| ≤ 1.0 s.
3. **Sync gate:** check three boundaries (106.9, 214.0, 356.9) against narration pauses — drift ≤ 0.2 s.
4. **Style gate:** sample one frame per shot → warm-channel energy (R>B) must cluster around AM/fire sources only (heuristic: global warm ratio < 30%).
5. **Cleanliness gate:** no long-lived high-contrast text-like rectangular regions (no leaked UI text).
6. **Safety gate:** the codebase contains no explicit-gore assets (no blood-splatter geometry/particles).

## 9) DELIVERABLES

1. `out/master.mp4` — 1920×1080 (or 4K), 24 fps, H.264, narration muxed, −14 LUFS.
2. `out/thumbnail.png` — the ONLY allowed still render (reuse the shot 04 scene: AM's grin towering over the five, water pistol in Ted's hand, no text).
3. The full `fish3d/` codebase, reproducible via `python build.py && bash pack.sh && python tests.py`.
4. `REPORT.md`: renderer chosen, probe timings, per-shot render times, gate results.

## 10) HARD NEGATIVES (for the coding agent)

```
No text-to-image/video API calls anywhere. No downloaded footage/meshes/textures
(procedural only; library APIs like bpy/three.js are allowed). No still frames,
no slideshow, no Ken Burns, no 2D/cel style, no motion comics. No frozen
characters, no static camera shots (except end card). No on-screen text or
watermarks in film frames. No explicit gore. No bright cheerful palette drift.
Do not hardcode narration text into any frame. Do not shift shot boundaries
beyond ±0.2 s. Never deliver without running the acceptance gates.
```

---

## 11) TITLE, THUMBNAIL & UPLOAD METADATA

- **Title:** The Machine That Hates You — I Have No Mouth, and I Must Scream
- **Thumbnail:** still render from the film's own scene (shot 04): AM's colossal amber fire-grin over five tiny worn humans in a steel cavern, water pistol in Ted's hand, deep blacks, no text.
- **Description first line:** A man hangs from the ceiling, drained of blood. Then he walks in and looks up at himself. Harlan Ellison's 1967 nightmare, built and animated in 3D entirely with code.
- **Tags:** i have no mouth and i must scream, harlan ellison, AM, dark sci-fi, 3d animation, coded animation, blender, story explained
