extends RefCounted
## EncyclopediaSystem — catches, creatures, locations, monsters.

var gs

func setup(state) -> void:
	gs = state

func log_fish(fish_id: String, size: float) -> void:
	if not gs.fish_logged.has(fish_id):
		gs.fish_logged[fish_id] = {"count": 0, "biggest": 0.0}
		EventBus.notify("New species logged: %s" % Data.get_fish(fish_id).get("name", fish_id), "good")
		AudioSys.play("discovery", -8.0)
	var entry: Dictionary = gs.fish_logged[fish_id]
	entry["count"] = int(entry["count"]) + 1
	entry["biggest"] = maxf(float(entry["biggest"]), size)
	gs.add_skill_xp("exploration", 3)
	EventBus.creature_registered.emit("fish", fish_id)

func log_creature(creature_id: String) -> void:
	if gs.creatures_logged.has(creature_id):
		return
	gs.creatures_logged[creature_id] = true
	EventBus.notify("Marine entry added: %s" % creature_id.replace("_", " ").capitalize(), "good")
	AudioSys.play("discovery", -8.0)
	gs.add_skill_xp("exploration", 8)
	EventBus.creature_registered.emit("creature", creature_id)

func discover_location(island_id: String) -> void:
	if gs.locations_discovered.has(island_id):
		return
	gs.locations_discovered[island_id] = true
	var isl = Data.get_island(island_id)
	EventBus.location_discovered.emit(island_id)
	EventBus.notify("Discovered: %s" % isl.get("name", island_id), "good")
	AudioSys.play("discovery")
	gs.add_skill_xp("exploration", 20)
	gs.quest_log.on_event("visit", {"island": island_id})

func log_monster(monster_id: String) -> void:
	gs.monsters_slain[monster_id] = int(gs.monsters_slain.get(monster_id, 0)) + 1
	log_creature(monster_id)

func fish_count() -> int:
	return gs.fish_logged.size()

func fish_total_species() -> int:
	return Data.fish.size()

func completion_pct() -> float:
	if Data.fish.is_empty():
		return 0.0
	return 100.0 * gs.fish_logged.size() / Data.fish.size()

func locations_pct() -> float:
	if Data.islands.is_empty():
		return 0.0
	var n := 0
	for i in Data.islands:
		if gs.locations_discovered.has(i["id"]):
			n += 1
	return 100.0 * n / Data.islands.size()

func creatures_seen() -> int:
	return gs.creatures_logged.size()
