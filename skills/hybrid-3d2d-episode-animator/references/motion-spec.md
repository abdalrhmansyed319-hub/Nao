# Motion spec

Reference easing curves could **not** be measured (source only inspected at 1 fps + scene-change detection). Values marked **DEF** are tuned defaults that
reproduce the *feel* seen in stills; replace with measured values if the user supplies frame-step clips. All code lives in `scripts/src/easing.ts`.

## 0. Global rules
- Everything is a pure function of `t` (seconds). No `setTimeout`, `Date.now`, `Math.random` (use seeded RNG).
- Camera = interpolation between two `CamKey`s per shot, eased. Never linear except grain/spinners.
- Stagger = 0.18 s (UI list, short) / 0.45–0.6 s (episode, reading time).
- Overshoot budget: pop-ins 12 %, UI cards 5 %, camera 0 %.
- Timing unit: 30 fps → 1 frame = 33.3 ms. Durations below are rounded to whole frames.

## 1. Easing library
| Name | cubic-bezier | Use |
|---|---|---|
| `outBack` | (0.34, 1.56, 0.64, 1) | caption pop, checkbox tick, button press release — 12 % overshoot |
| `outBackSoft` | (0.30, 1.25, 0.50, 1) | UI cards/bubbles — ~5 % overshoot |
| `inOut` | (0.45, 0, 0.55, 1) | camera moves, dial, grade ramps, dissolves |
| `inOutStrong` | (0.65, 0, 0.35, 1) | monitor dive |
| `outCubic` | (0.33, 1, 0.68, 1) | settles, title rule, fades-in |
| `outExpo` | (0.16, 1, 0.30, 1) | whip settle, crack growth |
| `inCubic` | (0.32, 0, 0.67, 0) | falling objects (gravity feel), exits |
Spring alternative (Remotion `spring`/our `spring()`): `{stiffness:170, damping:15, mass:1}` → ≈ 12 % overshoot, settles ≈ 0.55 s; soft UI: `{stiffness:140, damping:20}` → ≈ 4 %.

## 2. Animation catalogue
| # | Animation | Where | Duration | Easing | Params / delay / overshoot | Status |
|---|---|---|---|---|---|---|
| A1 | Caption pop-in | every caption chunk | **0.14 s** (4 frames) | outBack | scale 0.82→1, opacity 0→1 in 0.06 s; chunk holds to next chunk start (max +0.25 s) | DEF (pop seen? UNC) |
| A2 | Caption exit | — | none (hard swap) | — | the next chunk replaces it; phrase mode: 0.1 s fade-out | OBS swap |
| A3 | UI element appear | list cards, bubbles, status, button | **0.35 s** | outBackSoft | translateY 26 px→0, scale .96→1, opacity 0→1 in 0.2 s | DEF |
| A4 | List stagger | "You will need" | item k at `at + 0.2 + k·stagger` | A3 | stagger 0.18 (short) / 0.6 (episode) | OBS (3 sequential) |
| A5 | Prompt typing | composer | 14 chars/s, caret blinks 0.5 s on/off | linear | starts 0.2 s after dive finishes | OBS (typed text w/ caret) |
| A6 | Thinking counter | "Thinking 12:02" | counts real seconds ×(timelapse) e.g. 722→875 over 8 s | linear | burst icon spins 120°/s | OBS (timer values 12:02, 14:35, 16:44) |
| A7 | Cursor glide | picker, Start, Exclude, Add credits | 0.6–1.2 s per leg | inOut | no overshoot; click = button scale .94 for 0.18 s + opacity .55 | OBS positions |
| A8 | Button press | Start / Add credits | 0.18 s | outCubic | scale 1→.94→1, fade to 55 % then recovers | DEF |
| A9 | Checkbox tick | Exclude user | 0.25 s | outBack | scale .8→1, coral fill | DEF |
| A10 | Dial sweep | Time control | 2–4 s | inOut | 270° arc (135°→405°), knob tick line, centre label "TIME" | OBS |
| A11 | **Monitor dive (in)** | 3D→UI | **0.7 s** (21 fr) | inOutStrong | camera from 5 u away → 1.3 u from screen, fov 38→30; UI opacity 0→1 over same 0.7 s with inOut | OBS dissolve 0.4–0.7 s |
| A12 | Monitor dive (out) | UI→3D | 0.7 s | inOutStrong | reverse camera pull-back; UI fades 1→0 | OBS |
| A13 | Screen push-in | all UI shots | shot length | inOut | scale 1→1.06, origin 50 %/30 % | DEF |
| A14 | Establishing push | room wide | 5–8 s | inOut | camera dolly 8–15 % closer, handheld 0.004 u | OBS push |
| A15 | Close-up creep | face shots | 3–6 s | inOut | fov 38→34 or dolly 12 % | OBS |
| A16 | Whip pan | act changes | **0.25 s** | outExpo | blur 22 px→0, camera yaw 35° in 0.1 s then settle; add SFX whoosh | DEF |
| A17 | Dutch roll | crisis | 1.5 s ramp | inOut | roll 0→±0.12–0.35 rad (up to π for "upside-down" gag) | OBS |
| A18 | Grade ramp | amber↔crimson | **1.2–2.5 s** | inOut | `crisis` 0→1: wash soft-light 0→45 %, head pink, fog red | OBS |
| A19 | Slow-motion object | mug fall | 3–5 s for 3 u drop (real ≈ 0.55 s → ×6–9 slower) | inCubic | dust motes keep drifting; camera tracks object | OBS |
| A20 | Crack growth | chair/ceiling | 0.9–1.2 s | outExpo | dark vein polylines draw from impact point (dashoffset 1→0), 8–14 branches; chips spawn at t+0.2 s | OBS look |
| A21 | Title card | end of cold open / episode | 4–5 s | outCubic | bg fade .45 s, crack draw .9 s (outExpo), rule .4 s @ .45 s, sub-label fade .4 s @ .7 s | OBS |
| A22 | Idle breathing | all characters | loop 4 s | sine | body scale-y ±1.2 %, head bob ±0.012 u | DEF |
| A23 | Blink | all characters | 0.14 s every 4.2 s (offset per char) | step | swap face texture to closed eyes | DEF |
| A24 | Talk flap | speaking chars | 3.5 Hz mouth open 0→1 + head bob 0.03 u @1.8 Hz | sine | stop 0.15 s after last word | DEF |
| A25 | Dust drift | all 3D | continuous | sine | y ±0.2 u @0.05 Hz, rotate 0.02 rad/s | OBS motes |
| A26 | Grain | all 3D | re-seed 12 fps | step | opacity 7 %, overlay | OBS |
| A27 | Dip to black | episode start / act break | 0.8 s | outCubic | black→scene | DEF |

## 3. Camera behaviour table
| Shot type | Start → end | Speed | Extra |
|---|---|---|---|
| Establishing wide | pos (5,1.2,11) → (2.6,.6,8) | 6 s, inOut | handheld .004 |
| Face close-up | 2.2–3.9 u from head, fov 38→34 | 3–6 s | roll 0 (calm) / ±.12 (tense) |
| Over-the-shoulder | camera behind speaker at 30° | 5–8 s, drift 4 % | focus on listener's reaction |
| Monitor dive | 5 u → 1.3 u | 0.7 s inOutStrong | fov 38→30 |
| Insert (prop) | 1.6–2.4 u from prop, 25° down | 1.5–3 s | slight orbit 12° |
| Crisis float | any, roll up to ±π, handheld .012 | 2–4 s | slow-mo on objects |

## 4. Transitions
| Type | Duration | Implementation |
|---|---|---|
| `cut` | 0 | plain; use only on word boundaries |
| `dissolve` | 0.5–0.7 s | UI/title layer opacity, inOutStrong |
| `dive` | 0.7 s | camera move + UI dissolve (A11/A12) |
| `whip` | 0.25 s | `canvasFilter` blur 22→0 px + camera yaw |
| `dip-black` | 0.8 s | black overlay 1→0 |
| Hard cut with grade change | 0 | the single real hard cut in the reference (41.03 s) — "reset" to amber wide shot |

## 5. Code snippets
```ts
import { EASE, prog, spring } from './easing';
// A3 UI appear
const p = prog(t, at, 0.35, EASE.outBackSoft);          // 0→1 with ~5 % overshoot
const style = { transform: `translateY(${(1-p)*26}px) scale(${0.96+0.04*p})`, opacity: prog(t, at, 0.2, 'outCubic') };
// A1 caption pop
const pop = prog(age, 0, 0.14, EASE.outBack); const scale = 0.82 + 0.18*pop;
// A18 grade ramp inside a shot
const crisis = lerp(shot.grade.from, shot.grade.to, prog(t - shot.start, 0, shot.end - shot.start, 'inOut'));
// Remotion-native spring equivalent of A3
import { spring as rSpring } from 'remotion'; const s = rSpring({ frame, fps, config: { stiffness: 140, damping: 20 } });
// A19 slow-mo fall
y = y0 - dropY * EASE.inCubic((t - from) / (to - from));
```
```css
/* DOM-only (GSAP/CSS) fallback */
.pop   { animation: pop .14s cubic-bezier(.34,1.56,.64,1) both }
@keyframes pop { from { transform: scale(.82); opacity: 0 } to { transform: scale(1); opacity: 1 } }
.card  { animation: up .35s cubic-bezier(.3,1.25,.5,1) both }
@keyframes up { from { transform: translateY(26px) scale(.96); opacity: 0 } to { transform: none; opacity: 1 } }
```
```js
// GSAP equivalent
gsap.from(".card", { y: 26, scale: .96, opacity: 0, duration: .35, ease: "back.out(1.25)", stagger: .18 });
```
