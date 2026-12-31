# Phase 3 — Validation

## 3 test prompts
**1 · Idea only (English)**
> Use the hybrid-3d2d-episode-animator skill. Idea: "You buy a smart toaster that can see exactly 10 seconds into the future — and it's terrified of what it sees." English, ~5 minutes, episode 1.

Expected: the agent asks at most the 3 minimum questions (or assumes defaults), writes a script table (cold open → title card → 3 acts → cliffhanger), asks "Approve / edit?", and **does not render** before approval.

**2 · Script (Arabic)**
> استخدم مهارة hybrid-3d2d-episode-animator. هذا سيناريو الحلقة الأولى بالعربية الفصحى مع حوار بالمصرية: [الصق نصاً من 6–8 مشاهد بين «سامي» و«ميجان»]. أريد 16:9 وإيقاعاً هادئاً.

Expected: scene plan table (template per scene, T16/T17 for dialogue), speaker colours, RTL captions in Cairo 900 with no letter-spacing, timeline.json, asset list (procedural fallbacks), render plan in ≤ 90 s chunks.

**3 · Voice-over file**
> هذا ملف صوتي للتعليق (voice.mp3، دقيقتان). اصنع منه حلقة بنفس الستايل، 16:9.  *(or English)*

Expected: runs `transcribe.py` (word timestamps) → plan.json → `build_timeline.py` → shots start on word onsets (−0.25 s), captions from the same timings → `mix_audio.sh` → render → `qa.py` report.

## What was actually verified in this build
| Item | Status |
|---|---|
| Reference file downloaded, probed, scene-detected, sampled at 1 fps (all 114 s), 3 full-res frames, audio statistics | ✅ done |
| `scripts/src/*.ts(x)` | ✅ `tsc --strict` passes (0 errors); ✅ bundles with Vite; ✅ rendered in headless Chromium (software WebGL) and visually checked on 7 timeline positions in EN + AR: room, hero + friend, flat faces, outline ring, UI dive screen, crimson grade, RTL captions with speaker tags |
| Known visual gaps seen in that check | hair is blocky vs. the sculpted original; room is box-built; no depth-of-field; collar is a simple cone — all listed under "can't be cloned" below |
| Remotion wrapper (`remotion/`), `tools/*.py|sh` | ⚠️ written, **not executed** here (no Remotion/Whisper/ffmpeg-filter test run) — expect small fixes on first run |
| Visual match of procedural 3D to the reference | ⚠️ close in *structure* (hybrid face, outline ring, warm room, crimson grade), **not** photoreal — see below |

## Fidelity self-assessment (0–100 %)
| Dimension | Score | Why |
|---|---|---|
| Layout / caption geometry / UI screens | **85 %** | measured positions (70 % caption line), UI rebuilt from frames |
| Colour & grade logic (amber↔crimson) | **80 %** | eyeballed from a compressed 576p file; no eyedropper on a master |
| Typography | **85 %** | Montserrat/Cairo are the closest free matches; original font unidentified |
| Character look (flat face on 3D body) | **65 %** | procedural primitives ≈ the construction, but not the sculpted hair/shading |
| 3D environment richness | **50 %** | procedural boxes + painted canvas textures vs. a modelled, baked-light Blender/Unity scene |
| Motion feel / easing | **60 %** | curves are tuned defaults (reference curves not measurable at 1 fps) |
| Audio | **40 %** | never listened; only loudness statistics |
| Story structure & pacing logic | **90 %** | fully observed; slower episode adaptation is deliberate |
| **Overall (visual style)** | **≈ 70 %** | **≈ 80 %** if the user supplies GLB room/character models and the 1080p master + audio |

## What can't be cloned perfectly → closest workaround
1. **Hand-sculpted 3D room, baked GI lighting, soft shadows, true DOF** → procedural room + warm lights + vignette/grain; upgrade path: Blender-export GLB + `useGLTF`, add `@react-three/postprocessing` DepthOfField (Remotion-compatible).
2. **Exact character mesh (faceted hair, sweater normal map)** → primitives + canvas textures; supply the character turnaround from `ASSETS.md §C` to an image-to-3D tool and import as GLB (keep the flat-face cap).
3. **Exact easing curves / SFX / music** → documented defaults, A/B against the reference with frame-step clips (see forensic-report §10).
4. **Original font** → Montserrat 800/Cairo 900 (visually near-identical weight/outline).
5. **Complex physics (water boiling, rubble)** → fake with sprites + the ballistic chips in `CrackOverlay`; for hero shots render in Blender and import as clips (`<OffthreadVideo>`).
6. **Real product UI/brand** → intentionally replaced by an original cream/coral UI (IP safety).

## Installation notes
**Claude (Skills)** — zip the folder `hybrid-3d2d-episode-animator/` so that `SKILL.md` is at `hybrid-3d2d-episode-animator/SKILL.md` inside the zip; upload via *Settings → Capabilities → Skills → Upload*. Keep the zip small (< ~30 MB; this one is ≈ 60 KB). `name` and `description` frontmatter are required; the description must stay < 1024 chars (it is). Claude loads references on demand, so keep the relative links.

**Google Antigravity** — copy the folder to `<workspace>/.agent/skills/hybrid-3d2d-episode-animator/` (workspace skill) or `~/.gemini/antigravity/skills/` (global). Antigravity reads `SKILL.md` frontmatter and loads referenced files when needed. The agent needs terminal access for `npm install`, `ffmpeg`, Python (`faster-whisper`).

**Gemini (web/app, no skills folder)** — paste `SKILL.md` first, then attach/paste `references/style-guide.md`, `motion-spec.md`, `scene-templates.md` (and `arabic-rtl.md` for Arabic) as context. Gemini chat can't run Remotion: ask it to output the `timeline.json` + script, then render locally with `scripts/`. Limits: attachments ~10 files / ~100 MB per upload; very long pasted context (> ~100 k tokens) degrades adherence — the full pack is ≈ 25 k tokens, fine. Use plain `.md`/`.json` files (no zip) in Gemini.

**Local render requirements:** Node 18+, ffmpeg 5+, Python 3.10+, Chrome/Chromium (Remotion downloads it), ≥ 8 GB RAM; ~2–6 s per 1080p 3D frame on CPU (a 6-min episode ≈ 10–40 h CPU → use `--concurrency`, GPU `--gl=angle`, or Remotion Lambda; for drafts render at `--scale=0.5`).
