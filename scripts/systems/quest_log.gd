extends RefCounted
## QuestSystem — step tracking with counts, deliveries, rumours and treasures.

var gs

func setup(state) -> void:
	gs = state

func start_quest(quest_id: String) -> void:
	if gs.quests_active.has(quest_id) or gs.quests_done.has(quest_id):
		return
	var q = Data.get_quest(quest_id)
	if q.is_empty():
		return
	gs.quests_active[quest_id] = {"step_idx": 0, "progress": 0}
	EventBus.quest_started.emit(quest_id)
	EventBus.notify("New tale: %s" % q.get("name", quest_id), "good")
	AudioSys.play("notify")

func active_quests() -> Array:
	var out: Array = []
	for qid in gs.quests_active:
		var q = Data.get_quest(qid)
		if q.is_empty():
			continue
		var st: Dictionary = gs.quests_active[qid]
		var idx := int(st.get("step_idx", 0))
		if idx >= q["steps"].size():
			continue
		var step: Dictionary = q["steps"][idx]
		out.append({"quest": q, "step": step, "idx": idx, "total": q["steps"].size(),
			"progress": int(st.get("progress", 0)), "count": int(step.get("count", 1))})
	return out

func quest_text(quest_id: String) -> String:
	var q = Data.get_quest(quest_id)
	return str(q.get("name", quest_id))

# ------------------------------------------------------------------ events

func on_event(kind: String, payload: Dictionary) -> void:
	for qid in gs.quests_active.keys():
		var q = Data.get_quest(qid)
		if q.is_empty():
			continue
		var st: Dictionary = gs.quests_active[qid]
		var idx := int(st.get("step_idx", 0))
		if idx >= q["steps"].size():
			continue
		var step: Dictionary = q["steps"][idx]
		if not _step_matches(step, kind, payload):
			continue
		_advance(qid, q, st, step)

func on_interact(island_id: String) -> void:
	## Called whenever the player talks/uses something on an island:
	## deliveries and harbormaster/talk steps resolve here.
	for qid in gs.quests_active.keys():
		var q = Data.get_quest(qid)
		if q.is_empty():
			continue
		var st: Dictionary = gs.quests_active[qid]
		var idx := int(st.get("step_idx", 0))
		if idx >= q["steps"].size():
			continue
		var step: Dictionary = q["steps"][idx]
		var target: String = str(step.get("target", ""))
		# deliveries
		if target in ["deliver", "deliver_back"]:
			var allowed := island_id == str(q.get("giver", ""))
			if target == "deliver_back":
				allowed = allowed or island_id in ["merchants_rest", "coral_haven"]
			if not allowed:
				continue
			var item: String = str(step.get("item", ""))
			var need: int = int(step.get("count", 1))
			if item != "" and gs.count_item(item) >= need:
				gs.remove_item(item, need)
				EventBus.notify("Delivered %d x %s." % [need, Data.item_name(item)], "good")
				AudioSys.play("page", -6.0)
				_advance(qid, q, st, step)
		# harbormaster talk steps bound to this island
		elif target.begins_with("harbormaster_"):
			if target == "harbormaster_" + island_id:
				_advance(qid, q, st, step)
		# rumour steps resolve at tavern or harbormaster
		elif target.begins_with("rumor_"):
			var rumor_id: String = target.substr(6)
			learn_rumor(rumor_id, str(step.get("text", "")))
			_advance(qid, q, st, step)

func advance_talk(island_id: String) -> void:
	on_interact(island_id)

func _advance(qid: String, q: Dictionary, st: Dictionary, step: Dictionary) -> void:
	st["step_idx"] = int(st.get("step_idx", 0)) + 1
	st["progress"] = 0
	EventBus.quest_step.emit(qid, step["id"])
	AudioSys.play("notify", -4.0)
	if int(st["step_idx"]) >= q["steps"].size():
		_complete(qid, q)
	else:
		var nxt: Dictionary = q["steps"][int(st["step_idx"])]
		EventBus.notify("Journal: %s" % str(nxt["text"]), "info")

func _step_matches(step: Dictionary, kind: String, payload: Dictionary) -> bool:
	var target: String = str(step.get("target", ""))
	var need: int = int(step.get("count", 1))
	match target:
		"sell_fish":
			return kind == "sell_fish"
		"buy_bait":
			return kind == "buy_bait"
		"visit_coconut_atoll":
			return kind == "visit" and payload.get("island", "") == "coconut_atoll"
		"deliver", "deliver_back":
			return false   # handled by on_interact
		"rumor_fog_serpent", "rumor_archive":
			return false   # handled by on_interact (talk)
		"kill_fog_serpent":
			return kind == "kill_monster" and payload.get("monster", "") == "fog_serpent"
		"dive_drowned_archive":
			return kind == "dive" and payload.get("site", "") == "drowned_archive"
		"item_relic_shard":
			return kind == "has_item" and payload.get("item", "") == "relic_shard"
		"catch_crown_marlin":
			return kind == "catch_fish" and payload.get("fish", "") == "crown_marlin"
		"sell_crown_marlin":
			return kind == "sell_fish" and payload.get("fish", "") == "crown_marlin"
		"harbormaster_port_mercy", "harbormaster_grey_harbor":
			return false   # handled by on_interact
	return false

# ------------------------------------------------------------------ completion

func _complete(quest_id: String, q: Dictionary) -> void:
	gs.quests_active.erase(quest_id)
	gs.quests_done[quest_id] = true
	var reward: Dictionary = q.get("reward", {})
	if reward.has("money"):
		gs.add_money(int(reward["money"]))
	if reward.has("item"):
		gs.add_item(str(reward["item"]), 1)
	if reward.has("xp"):
		for sk in reward["xp"]:
			gs.add_skill_xp(sk, int(reward["xp"][sk]))
	EventBus.quest_completed.emit(quest_id)
	EventBus.notify("Tale completed: %s" % q.get("name", quest_id), "good")
	AudioSys.play("discovery")

func has_item_step_check() -> void:
	for qid in gs.quests_active:
		on_event("has_item", {"item": "relic_shard"})

# ------------------------------------------------------------------ rumours

func learn_rumor(rumor_id: String, text: String) -> void:
	if gs.rumors_heard.has(rumor_id):
		return
	gs.rumors_heard.append({"id": rumor_id, "text": text, "day": GameState.day})
	EventBus.rumor_learned.emit(rumor_id)
	EventBus.notify("A new rumour joins your journal.", "info")
	gs.add_skill_xp("exploration", 6)

func known_rumors() -> Array:
	return gs.rumors_heard.duplicate(true)

func rumor_targets() -> Array:
	var out: Array = []
	for m in Data.treasure_maps:
		if not gs.maps_found.has(m["id"]) and not gs.treasures_dug.has(m["id"]):
			out.append(m)
	return out

# ------------------------------------------------------------------ treasure

func dig_at(pos: Vector2) -> Dictionary:
	var best := {}
	for m in Data.treasure_maps:
		if gs.treasures_dug.has(m["id"]):
			continue
		if m.has("requires") and m["requires"] != null and not gs.has_item(str(m["requires"])):
			continue
		if not gs.maps_found.has(m["id"]):
			continue
		var d := Vector2(m["dig"][0], m["dig"][1]).distance_to(pos)
		if d < 90.0:
			best = m
			break
	return best

func dig_result(treasure: Dictionary) -> void:
	gs.treasures_dug.append(treasure["id"])
	gs.maps_found.erase(treasure["id"])
	if treasure.has("requires") and treasure["requires"] != null:
		gs.remove_item(str(treasure["requires"]), 1)
	var money := int(treasure.get("reward_money", 0))
	if money > 0:
		gs.add_money(money)
	if treasure.has("reward_item"):
		gs.add_item(str(treasure["reward_item"]), 1)
	gs.add_skill_xp("exploration", 40)
	EventBus.treasure_dug.emit(treasure["id"])
	EventBus.notify("You unearth: %s" % treasure.get("name", "treasure"), "good")
	AudioSys.play("discovery")
