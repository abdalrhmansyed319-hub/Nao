# Architecture — The Age of the Endless Sea

Godot 4.3 · GDScript · one scene (`scenes/main.tscn`) boots two trees built in
code: `World` (simulation) and `UI` (overlay). No scene-per-entity overhead;
concerns are split by script, never by giant file.

## Autoloads (singletons)

| Autoload | File | Role |
| --- | --- | --- |
| `EventBus` | `scripts/autoload/event_bus.gd` | all cross-system signals + `notify/say/prompt` helpers |
| `Data` | `data_registry.gd` | loads the 10 JSON files once; fast id lookups; region color blending |
| `GameState` | `game_state.gd` | player truth (money, hold, ship, crew, skills…); composes systems; save schema |
| `TimeSys` | `time_sys.gd` | clock, day/night, seasons, per-region weather, wind model |
| `SaveManager` | `save_manager.gd` | JSON slots in `user://saves/` |
| `AudioSys` | `audio_sys.gd` | WAV parser → `AudioStreamWAV`, SFX pool, layered ambience that follows mode/weather |

## Systems (`scripts/systems/`, RefCounted, `setup(game_state)`)

`economy` `fishing` `progression` `reputation` `crew_manager` `encyclopedia`
`quest_log` `event_director` `diving`

- Pure logic, no nodes — headless-testable.
- `GameState` exposes the fields they touch; systems emit through `EventBus`.
- Quest steps are data (`data/quests.json`); `quest_log` matches step targets
  against world events (`sell_fish`, `visit`, `dive`, `kill_monster`, talks…)
  with count/progress tracking and deliveries resolved at harbormasters.

## World (`scripts/world/`)

- `world.gd` — conductor: modes (`sail`/`island`/`dive`), docking, discovery,
  prompts, fishing state machine, harpoon, broadsides, monster rolls, camera,
  projectile/fx registries, save restore.
- `island.gd` — builds one island from data+seed: terrain polygons, foam &
  shallows, dock strip, buildings (blockers on physics layer 8), biome props,
  shop/harbormaster interactables, NPC spots. Walkability is polygon math
  (land ∪ dock); ship collision is a `StaticBody2D` on layer 1.
- `ocean.gdshader` — procedural fbm waves with region-blended uniforms
  (deep/shallow/foam), foam crests, storm/night grading.
- `weather_fx.gd` — rain/snow/fog/lightning canvas layers.

## Entities (`scripts/entities/`)

- `ship.gd` — sailing physics: wind angle vs heading gives point-of-sail
  factor; hull collisions damage; sail-trim visual; faction tinting.
- `ai_ship.gd` — controller (patrol/hunt/flee/circle, broadside timing).
- `projectile.gd` — cannonballs & harpoons resolve against ships, whales, land.
- `player.gd` — on-foot captain (island/dive), walk-clamped by World.
- `npc.gd`, `wildlife.gd` (+ whales), `monster.gd`, `ambient_swim.gd`.

## UI (`scripts/ui/`)

`ui_kit.gd` (styled builders, theme font) → `ui_root.gd` routes input actions
to panels; `hud.gd` (clock, hull, prompts, toasts, quest tracker, dialogue);
one script per panel: inventory, map, journal, encyclopedia, skills, crew,
ship, shop, shipyard, tavern, pause, event choices, fishing minigame.

## Data-driven content (`data/`)

`regions islands fish items ships crew events monsters quests` — every list the
game reads comes from JSON; systems never hardcode content. `tools/*.py`
regenerate all art/audio deterministically (seeds).

## Save format

`SaveManager` writes `GameState.to_dict()` + meta as JSON: inventory,
equipment, ship/upgrades, crew, skills, reputation, quests, encyclopedia,
prices/mods/cooldowns, dive state, time (`TimeSys.to_dict()`). Loading emits
`save_loaded`; World repositions the ship and re-enters the right mode.

## Physics layers

1 world (land+dock) · 2 ship · 3 player · 4 projectile · 5 interactable ·
6 npc · 7 wildlife · 8 building.

## Testing

`tests/test_runner.tscn` (Node script) boots the real main scene and asserts
83 checks across data/economy/fishing/quests/events/world/combat/dive/UI/save
over 260 frames; exit code 0 = green. `gdparse` is the static gate.
