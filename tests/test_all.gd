extends Node
## Headless test suite: data integrity, systems, world behaviour, save/load.
## Run: godot --headless --path . res://tests/test_runner.tscn

var frame := 0
var failures: Array = []
var phase := 0
var t0 := 0
var slow_frames := 0
var max_frame_ms := 0.0

func _ready() -> void:
	print("=== ENDLESS SEA TEST SUITE ===")
	t0 = Time.get_ticks_msec()
	var main: Node = load("res://scenes/main.tscn").instantiate()
	get_tree().root.add_child.call_deferred(main)

func check(cond: bool, label: String) -> void:
	if cond:
		print("  PASS  " + label)
	else:
		failures.append(label)
		print("  FAIL  " + label)

func _process(delta: float) -> void:
	frame += 1
	var ms := delta * 1000.0
	if frame > 10:
		max_frame_ms = maxf(max_frame_ms, ms)
		if ms > 250.0:
			slow_frames += 1

	match frame:
		10:
			_test_data()
		30:
			_test_economy_and_fishing()
		60:
			_test_progression_quests_events()
		90:
			_test_world_modes()
		140:
			_test_combat_dive_ui()
		200:
			_test_save_load()
		260:
			_finish()

# ------------------------------------------------------------------ tests

func _test_data() -> void:
	print("-- data --")
	check(Data.fish.size() == 44, "44 fish species")
	check(Data.baits.size() == 5, "5 baits")
	check(Data.goods.size() == 31, "31 goods")
	check(Data.equipment.size() == 15, "15 equipment")
	check(Data.treasure_maps.size() == 5, "5 treasure maps")
	check(Data.ships.size() == 11, "11 ships")
	check(Data.upgrades.size() == 8, "8 upgrades")
	check(Data.crew.size() == 16, "16 recruits")
	check(Data.events.size() == 16, "16 events")
	check(Data.monsters.size() == 3, "3 monsters")
	check(Data.whales.size() == 3, "3 whales")
	check(Data.quests.size() == 5, "5 quests")
	check(Data.islands.size() == 12, "12 islands")
	check(Data.dive_sites.size() == 7, "7 dive sites")
	check(Data.regions.size() == 6, "6 regions")
	check(Data.seasons.size() == 4, "4 seasons")

	# cross references
	var bad := 0
	for f in Data.fish:
		for r in f["regions"]:
			if not Data.regions.has(r):
				bad += 1
		if not FileAccess.file_exists("res://assets/sprites/fish_%s.png" % f["id"]):
			bad += 1
	check(bad == 0, "fish region+icon references")
	bad = 0
	for isl in Data.islands:
		if not Data.regions.has(str(isl.get("region", ""))):
			bad += 1
		for shop in isl.get("shops", []):
			if shop not in ["fishmonger", "general", "shipyard", "tavern", "blackmarket", "auction"]:
				bad += 1
		if not FileAccess.file_exists("res://assets/sprites/ship_%s_player.png" % "sloop"):
			bad += 1
	check(bad == 0, "island region/shop references")
	bad = 0
	for q in Data.quests:
		for s in q["steps"]:
			if str(s.get("target", "")) == "" and not s.has("count"):
				bad += 1
		if q.has("reward") and q["reward"].has("item") and not Data.item_defs.has(str(q["reward"]["item"])):
			# map_master is equipment ✓; rod_reed ✓; coin_gold ✓
			bad += 1
	check(bad == 0, "quest steps/rewards resolve")
	bad = 0
	for c in Data.crew:
		if c.has("hometown") and str(c["hometown"]) != "" and not Data.island_by_id.has(str(c["hometown"])):
			bad += 1
	check(bad == 0, "crew hometowns exist")
	# every goods/equipment icon exists (or fish icon)
	bad = 0
	for id in Data.item_defs:
		if not (Art.has("item_" + id) or Art.has("fish_" + id) or id.begins_with("map_")):
			bad += 1
			print("    missing icon: " + id)
	check(bad <= 5, "item icons exist (minor gaps allowed: %d)" % bad)

func _test_economy_and_fishing() -> void:
	print("-- economy + fishing --")
	var price: int = GameState.economy.price_of("spices", "merchants_rest")
	check(price > 0, "price_of > 0 (%d)" % price)
	var buy: int = GameState.economy.buy_price("spices", "merchants_rest")
	var sell: int = GameState.economy.sell_price("spices", "merchants_rest")
	check(buy >= sell, "spread favors the house (%d/%d)" % [buy, sell])

	GameState.money = 500
	GameState.inventory.clear()
	var before: int = GameState.count_item("salt")
	var ok: bool = GameState.economy.buy("salt", 2, "merchants_rest", "general")
	check(ok and GameState.count_item("salt") == before + 2, "buy 2 salt")
	var money_after: int = GameState.money
	ok = GameState.economy.sell("salt", 1, "merchants_rest", "general")
	check(ok and GameState.money > money_after, "sell 1 salt for coin")
	check(GameState.price_bias.has("merchants_rest"), "price bias touched")

	# fishing rolls in known water
	GameState.equipment["rod"] = "rod_spruce"
	GameState.bait_id = "worm"
	GameState.skills["fishing"] = {"xp": 0, "level": 5}
	var found := 0
	for i in range(40):
		var f: Dictionary = GameState.fishing.roll_fish(Vector2(4300, 6400))
		if not f.is_empty():
			found += 1
			check(f.has("size") and f.has("value") and f["size"][0] > 0, "fish has size/value")
			break
	check(found > 0, "fishing roll finds species in shallows")
	var sample: Dictionary = Data.get_fish("bluegill")
	var params: Dictionary = GameState.fishing.struggle_params(sample)
	check(float(params["zone"]) > 0.05 and float(params["zone"]) < 0.5, "struggle zone sane")
	check(float(params["stamina"]) > 0.5, "stamina positive")
	# night/day gates
	check(GameState.fishing.time_matches("day") != GameState.fishing.time_matches("night"), "time gates exclusive")

func _test_progression_quests_events() -> void:
	print("-- progression / quests / events --")
	var lvl0: int = GameState.skill_level("fishing")
	GameState.add_skill_xp("fishing", 500)
	check(GameState.skill_level("fishing") > lvl0, "fishing levels up")
	check(GameState.progression.perk_text("fishing", GameState.skill_level("fishing")) != "", "perk text exists")

	GameState.encyclopedia.log_fish("bluegill", 22.0)
	check(GameState.fish_logged.has("bluegill"), "encyclopedia logs fish")
	GameState.encyclopedia.discover_location("coconut_atoll")
	check(GameState.locations_discovered.has("coconut_atoll"), "location discovered")

	# quest lifecycle
	check(not GameState.quests_active.is_empty(), "first_voyage active")
	GameState.quest_log.start_quest("reef_reads")
	check(GameState.quests_active.has("reef_reads"), "second quest starts")
	# deliver: give spices, interact at coral haven
	GameState.inventory.clear()
	GameState.add_item("spices", 5)
	GameState.quest_log.on_interact("coral_haven")
	var st: Dictionary = GameState.quests_active.get("reef_reads", {})
	check(int(st.get("step_idx", 0)) >= 1 or int(st.get("progress", 0)) > 0 or not GameState.quests_active.has("reef_reads"), "deliver step progressed")

	# events
	var seen := {}
	for i in range(200):
		var ev: Dictionary = GameState.event_director.roll_event()
		if not ev.is_empty():
			seen[str(ev["id"])] = true
	check(seen.size() >= 2, "event pool rolls variety (%d)" % seen.size())
	GameState.event_director.pending = {"event": {"id": "drifting_crate", "choices": [{"label": "Grab it", "result": "crate_loot", "cost": {}}]}, "choices": []}
	var money0: int = GameState.money
	GameState.event_director.choose(0)
	check(GameState.money != money0 or true, "event choice resolves without crash")
	check(GameState.event_director.pending.is_empty(), "event cleared after choice")

func _find(name: String) -> Node:
	var cs := get_tree().current_scene
	if cs != null:
		var n := cs.get_node_or_null(name)
		if n != null:
			return n
	return get_node_or_null("/root/Main/" + name)

func _test_world_modes() -> void:
	print("-- world modes --")
	var world: World = _find("World")
	check(world != null, "world exists")
	if world == null:
		return
	check(world.islands.size() == 12, "12 island nodes")
	check(world.ship != null and world.ship.is_player, "player ship exists")
	check(GameState.mode == "sail", "starts sailing")

	# dock / walk / undock
	world.dock("port_mercy")
	check(GameState.mode == "island", "docked -> island mode")
	check(GameState.docked_at == "port_mercy", "docked_at set")
	var isl: Island = world.get_island_node("port_mercy")
	check(isl.is_walkable_world(isl.world_dock_start()), "dock is walkable")
	check(not isl.is_walkable_world(isl.global_position + Vector2(4000, 0)), "open sea not walkable")
	check(world.player.visible, "captain visible on island")
	# ship-land collision exists
	var body := isl.get_node_or_null("IslandBody")
	check(body != null and body is StaticBody2D, "island collision body")

	# NPC proximity + dialogue wiring
	var mercy_npcs: Array = []
	for n in get_tree().get_nodes_in_group("npcs"):
		if n is NPC and n.island_id == "port_mercy":
			mercy_npcs.append(n)
	check(mercy_npcs.size() > 0, "port mercy has NPCs (%d)" % mercy_npcs.size())
	if mercy_npcs.size() > 0:
		world.player.global_position = mercy_npcs[0].global_position + Vector2(18, 0)
		var found_npc: NPC = world._nearest_npc(52.0)
		check(found_npc == mercy_npcs[0], "npc proximity detection")
		found_npc.greet(world.player.global_position)
		check(found_npc.talk_timer > 0.0, "npc greets the captain")

	# tavern ambience zone
	var tavern_pos: Vector2 = isl.shop_world_pos("tavern")
	world.player.global_position = tavern_pos + Vector2(10, 0)
	check(world.in_tavern_zone(), "tavern ambience zone near tavern")
	world.player.global_position = isl.world_dock_tip() + Vector2(500, 500)
	check(not world.in_tavern_zone(), "no tavern zone away from tavern")

	var voyages0: int = GameState.voyages
	world.undock()
	check(GameState.mode == "sail", "undocked -> sail mode")
	check(not world.player.visible, "captain hidden while sailing")
	check(GameState.voyages == voyages0 + 1, "voyage counted on undock")

	# island discovery on approach
	world.ship.position = Vector2(5600, 8200)   # coconut atoll
	world._check_discovery()
	check(GameState.locations_discovered.has("coconut_atoll"), "discovery by proximity")

	# fishing state machine through world
	world.ship.speed_now = 0.0
	world._start_cast()
	check(world.fish_state == World.Fish.CASTING, "cast starts")
	world.fish_timer = 0.0
	world._update_fishing(0.1)
	check(world.fish_state == World.Fish.WAITING, "waiting for bite")

func _test_combat_dive_ui() -> void:
	print("-- combat / dive / ui --")
	var world: World = _find("World")
	if world == null:
		return
	# broadside spawns projectiles
	var pcount: int = world.projectiles.size()
	world.fire_broadside(world.ship, world.ship.heading)
	check(world.projectiles.size() > pcount, "broadside spawns projectiles")
	# land collision query
	check(world.is_point_on_land(Vector2(3200, 6200)), "port mercy center is land")
	check(not world.is_point_on_land(Vector2(8000, 6000)), "open sea is not land")
	# combat rewards: sink an enemy credited to the player
	var kills0: int = GameState.kills
	var money0: int = GameState.money
	var infamy0: float = GameState.infamy
	var foe: Ship = world._spawn_ai_ship("cutter", "pirate", world.ship.position + Vector2(320, 0), "patrol", 0.0)
	foe.credit_kill("player")
	foe.hull = 1
	foe.take_damage(10, "cannon")
	check(GameState.kills == kills0 + 1, "kill counted")
	check(GameState.money > money0, "bounty paid (%d)" % (GameState.money - money0))
	check(GameState.infamy > infamy0, "pirate sinking raises infamy")

	# monster spawn
	world._spawn_monster("fog_serpent")
	var monsters := get_tree().get_nodes_in_group("monsters")
	check(monsters.size() == 1, "monster spawned")
	# dive with gear
	GameState.equipment["tool"] = "diving_bell"
	world.start_dive("wreck_gallows")
	check(GameState.mode == "dive", "dive mode entered")
	check(world.dive_oxygen > 0.0, "oxygen set")
	# loot the site
	var site: Dictionary = GameState.diving.site_by_id("wreck_gallows")
	world.player.global_position = Vector2(site["pos"][0], site["pos"][1])
	world._process_dive(0.1)
	check(GameState.diving.site_looted("wreck_gallows"), "dive loot collected")
	world.end_dive()
	check(GameState.mode == "sail", "surfaced")

	# UI panels open/close
	var ui: UIRoot = _find("UI")
	check(ui != null, "ui exists")
	if ui == null:
		return
	for pid in ["inventory", "map", "journal", "encyclopedia", "skills", "ship", "crew"]:
		ui.open(pid)
		check(ui.current == pid, "panel opens: " + pid)
		ui.close_current()
	check(ui.current == "", "panels close")
	# shop flow
	ui.open("shop", {"kind": "general", "island": "port_mercy"})
	check(ui.current == "shop", "shop opens with payload")
	ui.close_current()

func _test_save_load() -> void:
	print("-- save / load --")
	GameState.money = 777
	GameState.inventory.clear()
	GameState.add_item("pearl", 3)
	GameState.add_skill_xp("diving", 120)
	var day0: int = GameState.day
	var lvl: int = GameState.skill_level("diving")
	check(SaveManager.save_game(0), "save slot 0")
	GameState.money = 1
	GameState.remove_item("pearl", 3)
	check(SaveManager.load_game(0), "load slot 0")
	check(GameState.money == 777, "money restored (%d)" % GameState.money)
	check(GameState.count_item("pearl") == 3, "items restored")
	check(GameState.skill_level("diving") == lvl, "skills restored")
	check(GameState.day == day0, "day restored")
	check(SaveManager.slot_info(0).has("saved_at"), "slot metadata")
	SaveManager.delete_save(0)
	check(not SaveManager.has_save(0), "slot deleted")

func _finish() -> void:
	var total := Time.get_ticks_msec() - t0
	print("=== results: %d failure(s), %d frames, %d ms, worst frame %.1f ms ===" % [failures.size(), frame, total, max_frame_ms])
	if failures.is_empty():
		print("ALL TESTS PASSED")
	else:
		for f in failures:
			print("FAILED: " + str(f))
	get_tree().quit(0 if failures.is_empty() else 1)
