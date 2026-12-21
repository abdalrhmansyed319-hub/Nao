extends RefCounted
## DivingSystem — oxygen, depth pressure, loot rolls and dive-site state.

var gs

func setup(state) -> void:
	gs = state

func has_gear() -> bool:
	return gs.equipment.get("tool", "") in ["diving_bell", "diving_deep"]

func gear_power() -> float:
	var t: String = gs.equipment.get("tool", "")
	if Data.item_defs.has(t):
		return float(Data.item_defs[t].get("power", 1.0))
	return 1.0

func max_depth() -> float:
	var base: float = 30.0 * gear_power()
	base += gs._upg_effect("diving_gear", "dive")
	return base

func max_oxygen() -> float:
	var base: float = 45.0 + float(gs.skill_level("diving")) * 4.0
	base *= gear_power()
	base *= 1.0 + gs.crew_manager.sum_bonus("oxygen")
	return base

func depth_rate() -> float:
	## oxygen consumed per second at current activity
	return 1.0

func site_by_id(site_id: String) -> Dictionary:
	for s in Data.dive_sites:
		if s["id"] == site_id:
			return s
	return {}

func nearest_site(pos: Vector2, max_dist: float = 260.0) -> Dictionary:
	var best := {}
	var best_d: float = max_dist
	for s in Data.dive_sites:
		var d := Vector2(s["pos"][0], s["pos"][1]).distance_to(pos)
		if d < best_d:
			best_d = d
			best = s
	return best

func can_dive(site: Dictionary) -> bool:
	if site.is_empty():
		return false
	if not has_gear():
		return false
	if float(site.get("depth", 0)) > max_depth():
		return false
	return true

func roll_loot(site: Dictionary) -> Array:
	var out: Array = []
	var loot: Array = site.get("loot", [])
	var skill: int = gs.skill_level("diving")
	var count: int = 1 + (1 if randf() < 0.35 + skill * 0.02 else 0)
	for i in count:
		if loot.is_empty():
			break
		var id: String = loot[randi() % loot.size()]
		# some loot is gated by depth skill
		var value = Data.item_value(id)
		if value > 250 and skill < 8 and randf() < 0.5:
			id = loot[0]
		out.append(id)
	# coins sprinkled
	if randf() < 0.4 + skill * 0.03:
		out.append("coin_silver" if randf() < 0.7 else "coin_gold")
	return out

func finish_dive(site: Dictionary, loot: Array) -> void:
	var id: String = site.get("id", "")
	gs.dive_state[id] = {"looted": true, "day": GameState.day}
	var weight_total := 0
	for item_id in loot:
		if gs.add_item(item_id, 1):
			weight_total += 1
			EventBus.notify("+ %s" % Data.item_name(item_id), "good")
	gs.add_skill_xp("diving", 15 + int(site.get("depth", 20) / 3))
	gs.quest_log.on_event("dive", {"site": id})
	gs.quest_log.has_item_step_check()
	EventBus.dive_finished.emit(id, loot)
	AudioSys.play("dive_enter")

func site_looted(site_id: String) -> bool:
	return gs.dive_state.has(site_id)

func oxygen_seconds_left() -> float:
	return max_oxygen()
