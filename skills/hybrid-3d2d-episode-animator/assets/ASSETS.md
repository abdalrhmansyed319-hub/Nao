# Assets

**Nothing here is blocking**: `scripts/src/Room.tsx`, `Character.tsx`, `Props.tsx` generate a complete procedural room, hero, friend and props.
Use the generated assets below only to *upgrade fidelity*. The original video's characters/music/logos are not available and must not be copied;
every prompt describes an **original equivalent** in the style.

Generation conventions: square or 16:9 PNG, no text, no watermark. For textures add "seamless tileable, flat lighting, no shadows". Keep palette words from `style-guide.md`.
Master prompt prefix for all images (paste first): *"Stylised 3D render, warm painterly look, amber and terracotta palette, soft key light from upper-left, subtle film grain, shallow depth of field, miniature diorama feel, clean shapes, no text."*

## A. Textures (tileable, 1024²)
| File | Used in | Prompt |
|---|---|---|
| `assets/tex/wall_painted.png` | Room walls | "seamless tileable mottled painted plaster wall, warm ochre #C98B55 with soft darker blotches #8E5530, hand-painted feel, no objects, flat lighting" |
| `assets/tex/floor_planks.png` | floor | "seamless tileable wooden floor planks, warm brown #7A4422, visible grain, slight wear, top-down flat lighting" |
| `assets/tex/ceiling.png` | ceiling | "seamless tileable plaster ceiling, warm tan #B8794A, subtle cloudy mottling" |
| `assets/tex/knit_chevron_green.png` | hero sweater | "seamless tileable knitted wool chevron zig-zag pattern, green #4F7A2E with lighter #6FA043 stitches, macro" |
| `assets/tex/knit_chevron_orange.png` | friend sweater | same with orange #D9702B / #F0954A |
| `assets/tex/paper_grain.png` | overlay (optional) | "seamless subtle paper grain overlay, mid-grey, very low contrast" |

## B. Props (transparent PNG, 3/4 view, 1024²; or GLB if available)
| File | Prompt |
|---|---|
| `assets/props/mug_red.png` | "glossy red ceramic coffee mug, simple stylised 3D, 3/4 view, transparent background, soft highlight" |
| `assets/props/glass_water.png` | "clear plastic cup of tap water, stylised 3D, transparent background, subtle refraction" |
| `assets/props/dev_board.png` | "small green microcontroller development board with black chips and pin headers, stylised 3D, transparent background" |
| `assets/props/wires.png` | "two red-orange jumper wires curling, stylised 3D, transparent background" |
| `assets/props/drawer_open.png` | "old wooden desk drawer pulled open showing clutter: pencil, rubber ring, paper, stylised 3D, warm light" |
| `assets/props/fly_frozen.png` | "housefly mid-air, side view, red eye, translucent wings frozen mid-beat, stylised 3D, transparent background" |
| `assets/props/hotdog.png` | "stylised 3D hot dog with mustard, side view, transparent background" |
| `assets/props/sticky_notes.png` | "cork board with five coloured sticky notes (yellow, pink, blue), stylised, flat lighting" |
| `assets/props/poster_planet.png` | "small framed poster, ringed planet on deep navy #25305A, flat illustration" |
| `assets/props/plant.png` | "small potted cactus in terracotta pot, stylised 3D, transparent background" |

## C. Character reference sheets (for look-dev or image-to-3D)
| File | Prompt |
|---|---|
| `assets/char/hero_turnaround.png` | "character turnaround sheet (front, 3/4, side, back): giant smooth cream-white spherical head with a thick dark aubergine outline ring, tiny flat 2D face with thick brush eyebrows, ring-outlined eyes with a white highlight dot, small dark mouth, chunky faceted brown hair shards, egg-shaped green knitted sweater with zig-zag pattern and orange collar, thin dark stick limbs without elbows, glossy black sphere hands with two small amber highlights. Stylised 3D with flat 2D face, neutral grey background." |
| `assets/char/hero_expressions.png` | "grid of 8 flat 2D face expressions on a cream sphere head: neutral, smug half-lidded, sleepy, shocked wide eyes small round mouth, worried, angry, happy closed-eye smile, talking. Thick brush brows, ring-outlined eyes. Same dark outline ring." |
| `assets/char/friend_turnaround.png` | same as hero but long straight red hair with fringe, orange knit sweater, blush circles on cheeks, long lashes |

## D. UI kit (flat, 2048×… PNG/SVG; or rely on `ScreenUI.tsx`)
| File | Prompt |
|---|---|
| `assets/ui/app_icon_burst.svg` | (draw yourself) 8 rounded bars radiating from centre, coral #F0987A — **do not copy any real brand mark** |
| `assets/ui/screen_bg.png` | "soft cream UI background #FBF9F0 with very faint warm gradient at top, no elements" |
| `assets/ui/icons_pack.png` | "set of 6 flat rounded icons on transparent: microcontroller board, twisted wires, glass of water, checkmark, plus, arrow-up in coral circle; coral and warm grey palette" |

## E. VFX
| File | Prompt |
|---|---|
| `assets/vfx/crack_decal.png` | "branching dark cracks radiating from a point, thin sharp dark aubergine #2B1B2B lines on transparent background, top-down" (×3 variants) |
| `assets/vfx/dust_motes.png` | "soft floating dust particles, warm cream, transparent background, bokeh, varied sizes" |
| `assets/vfx/debris_chips.png` | "set of angular wood/plaster debris chips, warm brown, transparent background, stylised" |
| `assets/vfx/vignette.png` | "radial black vignette, transparent centre, 1920×1080" |

## F. Audio (original/royalty-free only)
`assets/audio/music_calm.mp3` (80–96 BPM felt-piano/pizzicato loop, 2 min) · `music_tension.mp3` (drone + pulse) · `room_tone.wav` ·
SFX: `pop.wav, tick.wav, click.wav, whoosh.wav, whoomp_dive.wav, riser.wav, crack_snap.wav, wood_creak.wav, glass_clink.wav, bubbles.wav, crackle.wav, hit_low.wav, typing.wav`.
Prompts (for audio generators): "soft UI pop, 80 ms, warm, no reverb", "cinematic low whoosh 300 ms, medium air", "sub-bass riser 2 s ending abruptly", "wood crack snap with short debris tinkle", etc.

## G. Fonts (Google Fonts, all free/OFL)
Montserrat (700/800/900) · Cairo (700/900) · Tajawal (400/700/800) · Nunito Sans (400/700/800) · JetBrains Mono (400).

## How assets plug in
- Textures: replace the `paintedTexture()/plankTexture()` canvases in `Room.tsx` with `useTexture('/assets/tex/…')` (`@react-three/drei`) — keep `repeat` values.
- Props PNGs as billboards: `<mesh><planeGeometry/><meshBasicMaterial map transparent/></mesh>` facing camera, or load GLBs with `useGLTF`.
- Put everything under `scripts/public/assets/…` so Remotion's `staticFile()` can reach it.
