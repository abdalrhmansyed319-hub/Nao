# Arabic / RTL handling (mandatory for every Arabic project)

## Why Chromium/DOM
Chromium (inside Remotion and the browser preview) shapes Arabic correctly (joining forms, ligatures like لا, marks). **Do not** render Arabic through
PIL/MoviePy/canvas `fillText` without a shaper, and **never** reverse strings yourself — store text logically (as written) and let the engine do bidi.

## Rules
1. Wrap text with `dir="rtl" lang="ar"`. Captions, UI, title card already do this when `meta.lang === "ar"`.
2. **No `letter-spacing`** (any non-zero value breaks cursive connections). Title "tracked-out" sub-labels become 0 in Arabic.
3. **Never split a word into per-letter elements** (typewriter by character is forbidden). Reveal by **word**, or by a right-to-left mask wipe (`clip-path: inset(0 0 0 X%)` growing from the right).
4. **No `text-transform`**, no `font-variant-caps`, no fake italic (use none).
5. Outline = text-shadow ring (`Captions.outline()`), **not** `-webkit-text-stroke` (creates blobs where letters overlap).
6. Line-height ≥ 1.4 (dots/marks), `font-weight` 800–900 only with fonts that ship those weights (Cairo/Tajawal/Almarai do).
7. Mixed text: wrap Latin/digits/code in `<bdi>` or `dir="ltr"` spans. Code blocks (`ScreenUI` code) are always LTR and left-aligned.
8. Digits: Western `0123456789` by default (matches timers/UI). If the user asks "Arabic-Indic", convert only inside text strings (`٠١٢٣…`), keep timer format `mm:ss` LTR.
9. Punctuation: use `،` `؛` `؟` and « » or " ". Trailing punctuation must appear on the **left** end of the line visually — verify on a render.
10. Mirror the UI: logical CSS (`marginInlineStart`, `insetInline`, flex `start/end`), progress/dial directions are NOT mirrored (a dial is a physical metaphor) but labels swap sides.
11. Camera/hero direction is physical, not textual — don't mirror the 3D room.
12. Caption chunking: break at spaces and at `، ؛ . ؟ !`; max 5 words per line; never break before a lone و/ف/ب/ل attached particle — keep with next word.
13. Diacritics (tashkeel): off by default; keep only if the script contains them (Cairo supports them; line-height 1.6 then).
14. Speaker names in Arabic, coloured per character via `meta.speakerColors`.

## Fonts matching the style (heavy geometric, friendly)
| Role | First choice | Alternatives |
|---|---|---|
| Caption/title | **Cairo 900** | Tajawal 900, Almarai 800, Changa 800, Readex Pro 700 |
| UI | **Tajawal 400/700** | IBM Plex Sans Arabic, Noto Sans Arabic, Almarai 400 |
| Handwritten sticky notes (optional) | Mada / Reem Kufi | — |
Remotion: `@remotion/google-fonts/Cairo` with `subsets:["arabic","latin"]` (already in `remotion/Root.tsx`). Browser: Google Fonts `<link>`.

## Dialects
Ask once only if unspecified. MSA narration + dialect dialogue is the most readable. Common mappings: Egyptian (ٌأنا مش فاهم) · Gulf (ما أفهم) · Levantine (ما فهمت). Transcription: Whisper `language="ar"` handles MSA/Egyptian/Gulf; verify names and numerals manually.

## Word timing for Arabic
Whisper Arabic word timestamps drift 80–200 ms; refine with `stable-ts`/WhisperX forced alignment. Clitics (و، ب، ل، ال) attach to words — do not re-split.

## Test strings (render these on a 3-frame test shot before the full build)
- `الحُرُوف المُتَّصِلة: لا لله بيت` (ligatures + tashkeel)
- `ضغطتَ على Start ثم انتظرت 12:02 دقيقة` (bidi: Latin + digits)
- `هل نجح الأمر؟! نعم، بالتأكيد.` (punctuation placement)
Pass = letters connect, no gaps/overlaps, punctuation on the left end, "Start" and "12:02" read left-to-right inside the RTL sentence.
