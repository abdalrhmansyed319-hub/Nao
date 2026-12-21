extends RefCounted
## EventsDirector — schedules dynamic world events and applies their outcomes.

var gs
var pending: Dictionary = {}          # active choice-event
var last_event_day := 0
var next_check_minutes := 40.0

func setup(state) -> void:
	gs = state

func tick(delta_minutes: float) -> void:
	if not pending.is_empty():
		return
	next_check_minutes -= delta_minutes
	if next_check_minutes > 0.0:
		return
	next_check_minutes = randf_range(35.0, 90.0)
	if randf() < 0.55:
		return
	var ev := roll_event()
	if ev.is_empty():
		return
	pending = {"event": ev, "choices": ev.get("choices", [])}
	EventBus.say(_event_speaker(ev), ev.get("text", ""))   # UI will show choices via event_ready
	EventBus.event_choice.emit(ev["id"], "presented")

func roll_event() -> Dictionary:
	var pool: Array = []
	var total := 0
	for ev in Data.events:
		if int(ev.get("min_day", 1)) > GameState.day:
			continue
		var cd := int(gs.event_cooldowns.get(ev["id"], 0))
		if GameState.day < cd:
			continue
		if ev.get("requires_crew", 0) > 0 and gs.crew_hired.size() < int(ev["requires_crew"]):
			continue
		# weight grows with skills/progress a little
		var w := int(ev.get("weight", 1))
		if ev.get("type", "") == "mystery" and gs.skill_level("exploration") < 4:
			w = 0
		if w <= 0:
			continue
		pool.append([ev, w])
		total += w
	if total <= 0:
		return {}
	var r := randi() % total
	for p in pool:
		r -= p[1]
		if r < 0:
			return p[0]
	return {}

func has_pending() -> bool:
	return not pending.is_empty()

func pending_event() -> Dictionary:
	return pending.get("event", {})

func choose(index: int) -> void:
	if pending.is_empty():
		return
	var ev: Dictionary = pending["event"]
	var choices: Array = ev.get("choices", [])
	if index < 0 or index >= choices.size():
		pending = {}
		return
	var choice: Dictionary = choices[index]
	if choice.has("cost") and choice["cost"].has("money"):
		if gs.money < int(choice["cost"]["money"]):
			EventBus.notify("You can't afford that.", "warn")
			return
		gs.add_money(-int(choice["cost"]["money"]))
	var result: String = str(choice.get("result", "none"))
	_apply_result(ev, choice, result)
	gs.event_cooldowns[ev["id"]] = GameState.day + randi_range(3, 7)
	if choice.has("rep"):
		var r: Dictionary = choice["rep"]
		gs.add_rep(float(r.get("infamy", 0)), float(r.get("fame", 0)), float(r.get("respect", 0)))
	EventBus.event_choice.emit(ev["id"], result)
	pending = {}
	AudioSys.play("notify")

func _event_speaker(ev: Dictionary) -> String:
	match ev.get("type", ""):
		"ship": return "First Mate"
		"world": return "Harbour Telegraph"
		"mystery": return "The Horizon"
	return "Lookout"

func _apply_result(ev: Dictionary, choice: Dictionary, result: String) -> void:
	match result:
		"fight":
			EventBus.notify("Enemy sails close — to quarters!", "warn")
			EventBus.event_choice.emit("spawn_combat", "pirate")
		"loot_both":
			gs.add_money(randi_range(80, 260))
			gs.add_item("spices", randi_range(1, 3))
			gs.add_rep(8, -5, -2)
		"crate_loot":
			var crate: Dictionary = Data.event_results.get("crate_loot", {})
			var money: Array = crate.get("money", [50, 150])
			gs.add_money(randi_range(int(money[0]), int(money[1])))
			var items: Array = crate.get("items", ["rum"])
			gs.add_item(str(items[randi() % items.size()]), 1)
		"rescue":
			gs.add_rep(0, 8, 4)
			gs.add_skill_xp("sailing", 10)
		"ghost_follow":
			var gh: Dictionary = Data.event_results.get("ghost_follow", {})
			var money: Array = gh.get("money", [200, 400])
			gs.add_money(randi_range(int(money[0]), int(money[1])))
			gs.add_item(str(gh.get("items", ["captains_log"])[0]), 1)
			gs.encyclopedia.log_creature("ghost_ship")
		"rumor_new":
			gs.add_item("message_bottle", 1)
			_random_rumor()
		"navy_clear":
			pass
		"navy_hostile":
			EventBus.event_choice.emit("spawn_combat", "navy")
		"navy_fight":
			EventBus.event_choice.emit("spawn_combat", "navy")
		"pay_off":
			EventBus.notify("The gold buys you silence. Barely.", "info")
		"flee":
			gs.add_skill_xp("sailing", 12)
		"whale_spare":
			gs.encyclopedia.log_creature("blue_whale")
			gs.add_rep(0, 10, 2)
		"whale_kill":
			gs.add_money(500)
			gs.add_item("ambergris", 1)
			gs.encyclopedia.log_creature("beached_whale")
		"market_down":
			_market(ev, 0.72)
		"market_up":
			_market(ev, 1.5)
		"bio_loot":
			gs.add_item("pearl", 1)
			gs.add_item("coral_pink", 1)
			gs.encyclopedia.log_creature("bioluminescence")
		"watch_night":
			gs.add_rep(0, 3, 0)
		"fog_listen":
			gs.add_rep(0, 4, 0)
			_random_rumor()
		"fog_boom":
			gs.add_rep(3, 0, 0)
		"festival":
			gs.add_rep(0, 4, 2)
			_random_rumor()
		"sea_fire_dive":
			gs.add_item("coin_silver", 1)
			gs.add_item("relic_shard", 1)
		"mutiny_pay":
			gs.morale = clampf(gs.morale + 15.0, 0.0, 100.0)
		"mutiny_iron":
			gs.add_rep(4, -3, -2)
			gs.morale = clampf(gs.morale - 8.0, 0.0, 100.0)
		"monster_hint":
			_random_rumor()
			gs.add_rep(0, 6, 0)
		"none":
			pass
		_:
			pass
	if choice.has("reward"):
		var reward: Dictionary = choice["reward"]
		if reward.has("money"):
			gs.add_money(int(reward["money"]))
		if reward.has("item"):
			gs.add_item(str(reward["item"]), 1)
		if reward.get("rumor", false):
			_random_rumor()

func _market(ev: Dictionary, mult: float) -> void:
	var region: String = str(ev.get("region", Data.region_at(gs.ship_pos).get("id", "")))
	var goods := ["spices", "rum", "timber", "iron", "fruit"]
	var good: String = goods[randi() % goods.size()]
	economy_set_region_mod(region, good, mult, 4)

func economy_set_region_mod(region: String, good: String, mult: float, days: int) -> void:
	gs.economy.set_region_mod(region, good, mult, days)
	EventBus.notify("Market report: prices in that region shift for %d days." % days, "info")

func _random_rumor() -> void:
	var pool: Array = []
	for m in Data.treasure_maps:
		if not gs.maps_found.has(m["id"]) and not gs.treasures_dug.has(m["id"]):
			pool.append(m)
	if pool.is_empty():
		gs.add_money(50)
		return
	var m: Dictionary = pool[randi() % pool.size()]
	gs.maps_found[m["id"]] = true
	gs.add_item(m["id"], 1)
	EventBus.notify("You pocket a scrap of map: %s" % m.get("name", "map"), "good")

# daily housekeeping
func on_new_day() -> void:
	last_event_day = GameState.day
	gs.economy.tick_daily()
	gs.crew_manager.settle_day(GameState.day)
	# dive sites may restock slowly (loot returns after 10 days)
	for site_id in gs.dive_state.keys():
		var st: Dictionary = gs.dive_state[site_id]
		if int(st.get("day", 0)) + 10 <= GameState.day:
			gs.dive_state.erase(site_id)
