# Style guide — every numeric value

Legend: **OBS** = observed in reference (576×1024 source, colours eyeballed from frames → verify with eyedropper on a 1080p master) ·
**ADAPT** = 16:9/episode adaptation · **DEF** = recommended default (not measurable from source).
All values live in `scripts/src/tokens.ts`; change them there only.

## 1. Canvas
| | 16:9 (default, ADAPT) | 9:16 (OBS) |
|---|---|---|
| Size | 1920×1080 | 1080×1920 |
| FPS | 30 | 30 |
| Safe margin | 5 % of short side (54 px) | 6 % (65 px) |
| Caption centre-Y | **88 %** (y≈950) | **70 %** (y≈1344) |
| Caption width max | 78 % | 86 % |
| Subject centre | rule-of-thirds, eye line at 38–42 % from top | face centred, eye line ≈ 38 % |

## 2. Palette (HEX)
### World — normal "amber" grade (OBS/EST)
| Role | HEX |
|---|---|
| Wall light / main | `#C98B55` |
| Wall shadow | `#8E5530` |
| Ceiling | `#B8794A` |
| Desk / wood | `#8A4B24` (floor `#7A4422`, drawers `#6E3A1B`) |
| Rug red / cream | `#B23A2A` / `#E8C9A0` |
| Window glow | `#FFE2B0` |
| Ambient light | `#FFD9B0` ×0.85 · Key light `#FFC27A` ×1.5 from upper-left (2,6,8) · monitor point light `#FFF3D6` |
| Fog / BG | `#7A4A2A`, near 16, far 42 |

### Crisis "crimson" grade (OBS)
Wall `#A63F22` → deep `#7A2A18`; wash `#FF5A3A` (soft-light 45 %) + `#7A2A18` multiply 28 %; ambient `#FF6A4A`; key `#FF4A2A`; fog `#5A1A10`; head pink `#F0A59B`; sweater desaturates to olive `#6B6A2B`.
Ramp amber→crimson **1.2–2.5 s** with `inOut`. Return ramp ≥ 1.0 s.

### Character
Head `#F7EFE4` (emissive 28 % so it never goes muddy) · outline `#2B1B2B` (hull scale 1.055) · hair `#4A2B1A` / highlight shards `#6A4128` ·
sweater `#4F7A2E` + chevron `#6FA043` · collar `#F2A06A` · hands `#0E0A0F` glints `#FFB347` · ink for face `#1A0F14`.
Second character "friend": hair `#B8321F`, sweater `#D9702B`, collar `#F7D9B5`, blush `#F4A09A` circles on cheeks, longer lashes (add 3 short strokes per eye).
Extra: hair `#2A2A33`, sweater `#4A6FA5`.

### Props
Mug `#B3171E` · glass `#DCEBF2` @ 28 % + water `#B9D9E8` @ 45 % · dev-board `#2F8F4E` with black chips `#14161A` · wires `#E4684A`.

### Screen UI (cream + coral)
bg `#FBF9F0` (top glow `#FFFFFF`) · card `#FFFFFF` shadow `0 6px 22px rgba(120,90,60,.10)` · text `#A89E94` · strong `#6B625A` ·
coral `#F0987A` · coral soft `#F8C9B8` · error `#E4684A` · user-bubble `#F6ECDD` · bezel `#241E22`→`#120E12`.

### Captions / title
Caption fill `#FFFFFF`, outline `#000000`. Title bg `#0B0508`, glow `#5A0C12`, text `#F5EDE4`, rule `#C0392B`, sub `#C9B8AE`.

## 3. Typography
| Use | EN font (Google) | AR font (Google) | Weight | Size (% frame height) | Notes |
|---|---|---|---|---|---|
| Caption (9:16) | Montserrat | Cairo | 800 / 900 | 3.3 % (≈64 px @1920) | 1–3 words, centre, lh 1.18 (AR 1.45) |
| Caption (16:9) | Montserrat | Cairo | 800 / 900 | **5.2 %** (56 px @1080) | ≤ 8 words, ≤ 2 lines, balanced |
| Speaker tag | Montserrat 800 | Cairo 800 | 800 | 0.55 × caption | colour per speaker, same outline |
| UI body | Nunito Sans | Tajawal | 400–700 | 3.4–4.4 % of short side | warm grey |
| UI code | JetBrains Mono | (same, LTR) | 400 | 2.6 % | `#8A8076` on white |
| Title | Montserrat | Cairo | 900 | 14 % (16:9) / 10 % (9:16) of short side | caps EN; AR no caps, no tracking |
| Sub-label | Montserrat | Cairo | 700 | 0.2 × title | EN tracking 0.3 em; AR tracking **0** |

Free alternatives: Poppins ExtraBold, Outfit 800, Lexend 800 (EN) · Tajawal 900, Almarai 800, Readex Pro 700, Changa 800 (AR).
**Caption outline recipe** (`Captions.tsx → outline()`): 20-direction `text-shadow` ring at r = 0.095 em + inner ring 0.6 r + soft drop `0 .05em .12em rgba(0,0,0,.45)`. Fill white. No gradients, no glow.
Casing: sentence case (EN). Arabic: as written, no tashkeel unless the script has it.
Max words/line: 3 (9:16) · 8 per caption, 4–5 per line (16:9).

## 4. Character construction (units: head radius = 1)
| Part | Spec |
|---|---|
| Head | sphere r 1, roughness .9; outline hull ×1.055 back-face colour `#2B1B2B` |
| Face | spherical cap φ ±0.8 rad, θ ±0.7 rad, canvas 512×448, `MeshBasicMaterial` (unlit → flat) |
| Brows | lineWidth 17 px (of 512), round caps, length 62, curved |
| Eyes | ring ellipse 32×36, stroke 9, pupil r 13, highlight r 3.6; half-lid: flat lid stroke 15 + small pupil r 9 |
| Mouth | tiny dot 16×9 (neutral) · 'O' 15×22 (shock) · curve 34 wide (smile/frown) |
| Hair | faceted cap (14×10 segs, flatShading) tilted −0.3 rad + 5 cone spikes (r .16, h .5–.65, 4 sides) + 4 fringe boxes |
| Body | sphere scaled (0.85, 1.15, 0.72) at y −2.05, chevron texture 128 px repeat 3×4 |
| Collar | 3-sided cone r .36 h .3, tilted forward |
| Limbs | cylinders r .065 `#2B1B2B`, shoulder (±.72, −1.35, .1), hands r .17 |
| Legs | hip (±.35, −3.0) → foot (±.42, −4.6); sit pose: knee forward z 1.25 |
| Total height | ≈ 5.6 units; scale 1.0 = standing hero |

## 5. Room (world units; floor y = −4.7, ceiling y = 4.6)
Back wall z −6 · left wall x −6.8 (desk wall) · right wall x 9.5 · desk top y −2.7 at x −5 (3.2×7) · monitor x −5.35 · chair x −3.0 ·
bookshelf x 4.6 (4.2 wide, 5 shelves, ~13 books each, 8 book colours `#C0392B #2E6F8E #E1A93B #3D7A4A #7A4B8C #D9703A #E8DCC2 #2B3A55`) ·
window x −1.2 y .6 (3.2²) · rug 7×5 at (0.5, 1.5) · plant, poster `#25305A`, cork-board with sticky notes (add via assets).
Finishing: dust motes 150 pts, size .05, opacity .55, drift .3 u/10 s · vignette 45 % at corners from 55 % radius · grain 7 % overlay re-seeded at 12 fps · DOF blur on background 2–4 px (post, optional).

## 6. Layout patterns
- **Room shots**: subject in the central 60 %; leave the lower 22 % (16:9: lower 18 %) free for captions.
- **Screen shots**: UI column width 52 % (16:9) / 88 % (9:16), top at 10 %, composer bar at bottom 18 %, bezel strip bottom 14 % with 3 key-lights.
- **Title card**: title centre at 44 % height, rule 22 % of title height below, sub-label below; crack runs full height at 47–53 % x.
- **Dialogue 16:9**: speaker on thirds line (x 33 % or 66 %), looking toward the free side ("look room" 55 %).
