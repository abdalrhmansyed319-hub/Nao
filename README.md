# NAO CITY

Walk a living isometric metropolis in the browser — Google Maps locomotion, rooftop-first pixel architecture, and a renderer that never lets a building bury the player.

## Play

Open `index.html` via a local server (ES modules):

```bash
python3 -m http.server 8080
```

Then visit the page and press **ENTER THE CITY**.

| Control | Action |
| --- | --- |
| WASD / arrows | Walk (camera-relative, map-style) |
| Shift | Sprint |
| Drag | Pan the city (unlocks camera) |
| Scroll | Zoom |
| Space | Recenter / lock camera on you |
| Click ground | Pathfind there |
| Click building | Inspect the lot |

## Rendering

The engine is built so the city stays **readable from every heading**:

1. **High-angle 2:1 isometric** — short floor extrusion (`9px` per storey) so roofs and streets dominate, the way a survey camera would see a block.
2. **Painter’s depth sort** on buildings, people, and cars using map depth `x + y`.
3. **Cutaway** — any building whose sprite overlaps you *and* sits in front is drawn at ~28% opacity instead of covering the avatar.
4. **Chunk cache** — ground (asphalt, markings, water, building footprints) is rasterized once per 16×16 tile chunk into a pixel buffer and reused. Only the live layer (actors + facades) is sorted each frame.
5. **Nearest-neighbor scale** — art is painted at native isometric pixels, then integer-friendly zoomed with `imageSmoothingEnabled = false`.
6. **Viewport culling** — chunks, props, NPCs, and cars outside the camera frustum are skipped.

The city occupies a dense 160×160 tile core (downtown, neon market, townhouses, yards, harbor, greenbelt) inside a **480×480** world of grassland, dirt tracks, farm squares, and a southern coast.

Buildings are generated from a shared atlas (footprints, palettes, windows, neon signs, rooftop plant/AC/pool/billboard kits) so the drawing stays consistent — same light from the north-west, same 1px silhouette, same 32-color street grammar.
