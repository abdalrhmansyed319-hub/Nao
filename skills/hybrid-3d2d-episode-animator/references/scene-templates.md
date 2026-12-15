# Scene templates (parameterised)

Each template = a recipe that fills `Shot` fields in `timeline.json`. **Slots** in `{braces}`. Durations: **S** = short/9:16 (reference speed), **E** = episode 16:9 (default).
Camera coordinates assume the default room (see style-guide §5). Hero seated at `[-3.0,-0.15,0]`, `rotY -1.5708`, `pose:"sit"`; standing hero feet at y −0.1.

---
## T1 · Establishing Push
Wide of the room with the hero doing something small. **Use:** scene/location opener, "reset" after chaos.
Slots: `{time_of_day: grade 0}`, `{hero_expression}`, `{prop list}`. **Dur** S 1–2 s · E 5–7 s. **In:** dip-black (ep start) / cut / dive-out.
```json
{"kind":"room","template":"establishing-push","cam":{"from":{"pos":[5,1.2,11],"look":[-3,-1.5,0],"fov":38},"to":{"pos":[2.6,0.6,8],"look":[-3.4,-1.3,0],"fov":38},"ease":"inOut"},
 "characters":[{"id":"hero","pos":[-3,-0.15,0],"rotY":-1.5708,"pose":"sit","expression":"{expr}","handL":[-0.4,-2.3,1.2],"handR":[0.5,-2.3,1.2]}],"shake":0.004}
```
## T2 · Monitor Dive (in / out)
Camera pushes into the monitor while the UI dissolves up (in) or reverses (out). **Slots:** next screen template. **Dur** 0.7 s transition, S+E same.
Set on the *screen* shot: `"transitionIn":{"type":"dive","dur":0.7}` and `cam` from 5 u away to 1.3 u: `from.pos[-0.5,-0.4,5] → to.pos[-3.9,-1.3,0.1]`, look at `[-5.2,-1.35,0]`, fov 38→30, ease `inOutStrong`.
On the following room shot use `"transitionIn":{"type":"dive","dur":0.7}` to dissolve the UI out.
## T3 · Prompt Typing
Slots: `{user_text}`, `{model_name}`, `{badge}`. UI: `picker` (0.5 s) → `bubble` user (at 2.2 s) → composer caret. **Dur** S 3 s · E 6–8 s (hold 1.5 s after text).
```json
"ui":[{"type":"picker","at":0.5,"items":[{"text":"{model}","badge":"New","selected":true},{"text":"{old_model}"}]},{"type":"bubble","side":"user","text":"{user_text}","at":2.2}]
```
## T4 · Thinking Counter
`{"type":"thinking","label":"Thinking","from":722,"to":875,"at":3.4}` — a timer that runs **faster than real time** to imply long processing. Pair with a 1.2 s ghost-dissolve of the hero. **Dur** S 2–3 s · E 4–5 s.
## T5 · List Pop ("You will need")
Slots: `{items[3–5]: icon(board|wire|glass|dot)+text}`. Items appear every `stagger` s. **Dur** S 3 s (stagger .18) · E 6–9 s (stagger .6, voice reads each). Hold 1 s.
```json
{"type":"list","at":0.3,"stagger":0.6,"items":[{"icon":"board","text":"{a}"},{"icon":"wire","text":"{b}"},{"icon":"glass","text":"{c}"}]}
```
## T6 · Code Reveal
Slots: `{lines[]}` (≤ 14, ≤ 38 chars, LTR even in Arabic). Typewriter 70 cps; screen pushes 6 %. Use for "technical nonsense" comedy; follow by a deadpan reaction (T7). **Dur** S 3 s · E 5 s.
## T7 · Close Reaction
Hero face fills 60–90 % of frame, 3–6 s creep. Slots: `{expression: sleepy|smug|shock|worried|angry|happy}`, `{look:[yaw,pitch]}`, `{grade}`. Camera `pos[-5.1,0.3,3.4]→[-4.5,0.15,2.6]`, look at head. **Dur** S 1–2 s · E 3–6 s. Comic beats: `sleepy`/`smug`. Fear beats: `worried` → `shock` with grade ramp.
## T8 · Prop Insert
Macro of a prop (mug, glass, board, drawer). 25° down angle, 12° orbit, 1.6–2.4 u. Slots `{prop}`, `{hand_action}` (black hand enters frame). **Dur** S 0.8–1.5 s · E 2–3 s. Use 3–4 in a row (S: 1 s each) for "gathering items" montages (E: 2.5 s each with SFX).
## T9 · Slow-Mo Object
`props:[{"type":"mug","pos":[x,y,z],"fall":{"from":0.2,"to":4.2,"dropY":3.2}}]` + camera tracking the object, dust motes visible, hero reaction cutaway at 40 % of the shot. **Dur** S 3–4 s · E 5–7 s. Audio: low-pass 800 Hz + pitch −2 st on ambience during.
## T10 · Dial / Control UI
```json
{"type":"dial","labelLeft":"normal","labelRight":"slow","center":"TIME","from":0.05,"to":0.35,"at":0.4,"dur":3},
{"type":"checkbox","text":"Exclude user","at":1.2,"checkAt":2.6},{"type":"cursor","path":[...]}
```
Slots: `{label_left, label_right, center_word, from, to}`. Use for "rules of the world" the hero manipulates. **Dur** S 3–4 s · E 6–8 s.
## T11 · Status + CTA Button
`status` (error:true for failure in coral-red) + `button` (`Start`, `Add credits`) + `cursor` path to button; `pressAt` triggers A8. **Dur** S 2–3 s · E 4–6 s. Comedic reversal slot (limits, paywall, error).
## T12 · Crisis Float (dutch / inverted)
Grade `{from:.6,to:1}`, camera roll `0.15 → 0.35` (or π for upside-down), handheld 0.012, hero `pos` y raised 2–6 u, limbs splayed (`handL/R` ±(1.6,−1.6,0)), frozen props (fly, dust) hold still. **Dur** S 1–2 s · E 3–5 s.
## T13 · Crack Growth
Use `shot.cracks`: `"cracks":[{"x":0.5,"y":0.55,"at":0.6,"branches":11,"seed":7}]` (x,y = impact point as 0–1 of the frame, `at` = s from shot start). Rendered by `CrackOverlay.tsx`: 8–14 jagged branches, stroke `#2B1B2B` 2–4 px, dash-offset 1→0 in 0.9 s `outExpo`; 16 debris chips (`#C98B55`) fall ballistically from 0.2 s after impact. For 3D-attached cracks, use the decal in `assets/ASSETS.md §E`. **Dur** S 1.5 s · E 3 s.
## T14 · Reveal Cameo
New character enters (frozen mid-action = comedic: "Megan, hot dog in mouth"). Static medium, push 5 %, grade crimson. Slots `{character, style, frozen_action, prop_in_mouth}`. **Dur** S 1 s · E 3 s.
## T15 · Title Card
`{"kind":"title","title":{"main":"{SERIES}","sub":"{EPISODE n}"},"transitionIn":{"type":"dissolve","dur":0.5}}`. **Dur** 2.5 s (S) / 4–5 s (E). Use after cold open (E) or at the end (S, as in reference).

## Episode additions (not in the short; derived for slower, dialogue-driven pacing — ADAPT)
### T16 · Dialogue Two-Shot
Two characters on thirds lines, facing in at ±0.55 rad, camera 8–11 u back, 4 % drift. Speaker: `speaking:true` (mouth flap + bob), listener: reaction expression. Caption with speaker tag (colour). **Dur** 5–9 s.
### T17 · Dialogue Reverse / Reaction
Over-the-shoulder on the listener (fov 32–34) → hold 1.0–1.8 s *after* the line ends to show the reaction. Cut on the first word of the reply (−0.25 s). **Dur** 3–7 s. Shot/reverse ratio ≈ 60/40, never > 3 same-side shots in a row.
### T18 · Cold Open Montage
30–60 s before the title card: hook line + 3–4 fast inserts (T8/T7, 1.5–2.5 s each) giving the premise, then T15. Fast cuts are allowed *only* here and in action peaks.

## Template → pacing matrix
| Template | S (short) | E (episode) | Min hold after last word |
|---|---|---|---|
| T1 | 1–2 | 5–7 | 0.6 |
| T2 | 0.7 | 0.7 | — |
| T3 | 3 | 6–8 | 1.5 |
| T5 | 3 | 6–9 | 1.0 |
| T7 | 1–2 | 3–6 | 0.8 |
| T9 | 3–4 | 5–7 | 0.5 |
| T10 | 3–4 | 6–8 | 1.0 |
| T16/17 | — | 5–9 / 3–7 | 1.2 |
