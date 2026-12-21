# THE AGE OF THE ENDLESS SEA

A vast 2.5D pixel-art **pirate life simulation** built in Godot 4.3 — procedural
world, six ocean regions, twelve islands, dynamic weather and seasons, fishing,
whaling, diving, naval combat, trading, crew, quests, sea monsters, treasure and
long-term progression. All art is generated pixel work (376 PNGs), all audio is
procedurally synthesized ambience and effects (39 WAVs) — no music, by design.

![logo](assets/sprites/ui_logo.png)

## Running the game

You need **Godot 4.3+** (any standard build — this project was developed and
tested against a locally compiled `4.3.stable` editor binary).

```bash
godot --path .          # play
godot --path . --headless --quit-after 600   # smoke run (no window)
```

Or open `project.godot` in the Godot editor and press **F5**.

## Controls

| Key | Action |
| --- | --- |
| WASD / arrows | Steer ship · walk ashore |
| E | Interact: dock, dive, dig, shops, harbormaster |
| Space | Broadside (cannon) · strike fish in the struggle |
| F | Cast / reel · harpoon a whale in reach |
| G | Drop / raise anchor |
| I | Hold & kit (cargo, equipment, bait) |
| M | Chart (world map) |
| J | Captain's journal (quests, rumours, maps) |
| L | Field book (fish & creature encyclopedia) |
| K | Skills & standing |
| P | Ship status (repair/upgrade at a shipyard) |
| C | Crew roster |
| Esc | Pause · close panel (saves, volume, quit) |
| F5 / F9 | Quick-save to slot 1 |

## Tests

A headless suite covers data integrity, economy, fishing, progression, quests,
events, world modes (dock/walk/dive), combat, UI panels and save/load:

```bash
godot --headless --path . res://tests/test_runner.tscn
# -> "ALL TESTS PASSED" (83 checks), exit code 0
```

Static parse pass: `gdparse` over every script in `scripts/` and `tests/`.

## Project layout

```
project.godot          # Godot 4.3 project, autoloads, input map, physics layers
data/                  # 10 JSON content files (data-driven design)
assets/sprites/        # 376 pixel-art PNGs (ships, characters, props, icons, creatures, UI)
assets/sfx/            # 39 procedural WAVs (one-shots + ambience loops)
assets/fonts/          # Pixelify Sans (OFL) converted TTFs
scenes/main.tscn       # single entry scene — everything builds in code
scripts/autoload/      # EventBus, Data, GameState, TimeSys, SaveManager, AudioSys
scripts/systems/       # economy, fishing, progression, reputation, crew, encyclopedia,
                       # quest log, event director, diving (each a separate RefCounted)
scripts/world/         # world orchestration, island builder, ocean shader, weather FX
scripts/entities/      # ship + sailing physics, AI, player, NPCs, wildlife, monsters, projectiles
scripts/ui/            # HUD + one script per panel (kit, chart, journal, shop, shipyard,
                       # tavern, crew, skills, field book, pause, events, fishing minigame)
tools/                 # Python generators that produced every asset (pixkit + generators)
tests/                 # headless SceneTree test suite
docs/                  # design & architecture notes
```

## Content at a glance

- 6 ocean regions × 4 seasons (8 days each), per-region weather bias
- 12 islands + 7 dive sites, all assembled procedurally from data + seed
- 44 fish species (bait/time/weather/depth gates), 5 baits
- 11 ships, 8 upgrade lines, 16 recruits across 11 roles
- 16 dynamic events with choice-driven outcomes, 3 sea monsters, 3 whale species
- 5 story quests, treasure maps, rumours, titles & reputation (infamy/fame/respect)
- 6 skills with level perks, encyclopedia with catch records

## Building the engine (what this repo was tested with)

A full engine binary is not committed. To reproduce the test environment:

```bash
# download godot 4.3-stable sources, then:
scons p=linuxbsd target=editor x11=no wayland=no alsa=no pulseaudio=no dbus=no \
      speechd=no fontconfig=no udev=no libdecor=no module_openxr_enabled=no -j2
```

Export presets (`export_presets.cfg`) include `*.png, *.wav, *.ttf` so the
raw-asset loading path used by `Art`/`AudioSys` works in exported builds.
