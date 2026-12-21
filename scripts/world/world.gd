class_name World
extends Node2D
## World — orchestrates ocean, islands, entities, modes (sail/island/dive),
## docking, discovery, fishing, harpooning, cannons, combat and monsters.

const OCEAN_SHADER := preload("res://scripts/world/ocean.gdshader")

var ocean_a: Sprite2D
var ocean_b: Sprite2D
var ocean_mat: ShaderMaterial
var camera: Camera2D
var weather_fx: WeatherFX
var wildlife: WildlifeManager
var player: Player
var ship: Ship
var islands: Array = []          # Island nodes
var projectiles: Array = []
var fx_nodes: Array = []
var ui = null                    # UI root (set by main)
var world_time := 0.0
var prompt_text := ""
var pending_prompt_action := ""
var save_spawned := false

# fishing state machine
enum Fish { IDLE, CASTING, WAITING, BITE, STRUGGLE, RESULT }
var fish_state: int = Fish.IDLE
var fish_timer := 0.0
var hooked_fish: Dictionary = {}
var fish_progress := 0.0
var fish_escape := 0.0
var fish_cursor := 0.0
var fish_cursor_dir := 1.0
var fish_zone := Vector2(0.3, 0.6)
var bobber: Node2D = null

# harpoon
var harpoon_timer := 0.0
var anchor_down := false

# combat / monster
var combat_cooldown := 0.0

func _ready() -> void:
	name = "World"
	_build_ocean()
	_build_islands()
	weather_fx = WeatherFX.new()
	add_child(weather_fx)
	camera = Camera2D.new()
	camera.zoom = Vector2(1, 1)
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	add_child(camera)
	camera.make_current()
	wildlife = WildlifeManager.new()
	wildlife.setup(self)
	add_child(wildlife)

	# player ship at Port Mercy dock
	ship = Ship.new()
	ship.ship_id = GameState.ship_id
	ship.faction = "player"
	ship.is_player = true
	ship.hull = GameState.ship_hp
	var mercy := get_island_node("port_mercy")
	if mercy != null:
		ship.position = mercy.world_dock_tip() + Vector2(60, 0)
		ship.heading = mercy.dock_angle + PI
	else:
		ship.position = Vector2(7600, 5600)
	add_child(ship)
	GameState.ship_pos = ship.position

	# on-foot player (hidden while sailing)
	player = Player.new()
	player.position = ship.position
	player.visible = false
	player.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(player)

	_spawn_island_npcs()
	_spawn_ambient_shipping()

	# wire events
	EventBus.mode_changed.connect(_on_mode_changed)
	EventBus.save_loaded.connect(_on_save_loaded)
	EventBus.event_choice.connect(_on_event_choice)
	EventBus.wake_spawned.connect(_on_wake)

	GameState.mode = "sail"
	AudioSys.play("bell", -8.0)
	EventBus.notify("The Age of the Endless Sea begins. Fair winds, Captain.", "good")

# ------------------------------------------------------------------ build

func _build_ocean() -> void:
	ocean_mat = ShaderMaterial.new()
	ocean_mat.shader = OCEAN_SHADER
	var img := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	var tex := ImageTexture.create_from_image(img)
	ocean_a = Sprite2D.new()
	ocean_a.texture = tex
	ocean_a.centered = true
	ocean_a.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ocean_a.material = ocean_mat
	ocean_a.z_index = -100
	add_child(ocean_a)
	# second quad for coverage at edges (shared material)
	ocean_b = Sprite2D.new()
	ocean_b.texture = tex
	ocean_b.centered = true
	ocean_b.material = ocean_mat
	ocean_b.z_index = -101
	add_child(ocean_b)

func _build_islands() -> void:
	for isl in Data.islands:
		var node := Island.new()
		node.build(isl)
		node.position = Vector2(isl["pos"][0], isl["pos"][1])
		node.z_index = 0
		add_child(node)
		islands.append(node)

func _spawn_island_npcs() -> void:
	var sheet_pool := ["npc_a", "npc_b", "npc_c", "npc_d", "npc_e", "npc_f"]
	var si := 0
	for isl in islands:
		if not isl.has_body:
			continue
		var count := 1 + (1 if bool(isl.data.get("capital", false)) or str(isl.data.get("biome", "")) in ["town", "city"] else 0)
		for i in range(count):
			var npc := NPC.new()
			npc.role = sheet_pool[si % sheet_pool.size()]
			si += 1
			npc.island_id = str(isl.data.get("id", ""))
			npc.npc_name = _npc_name(npc.role, npc.island_id)
			if isl.npc_spots.size() > 0:
				npc.position = isl.to_global(isl.npc_spots[i % isl.npc_spots.size()])
			else:
				npc.position = isl.global_position + Vector2(40, 40)
			npc.lines = _npc_lines(npc.island_id, npc.role)
			npc.dialogue_kind = "villager"
			# pin NPC home so they stay on their island
			npc.set_meta("island", isl)
			add_child(npc)

func _npc_name(role: String, island_id: String) -> String:
	var name_pool := ["Mara", "Bosun", "Calla", "Dunn", "Ely", "Fenn", "Gara", "Hobb", "Ines", "Jory"]
	var isl = Data.get_island(island_id)
	var h: int = absi((str(isl.get("name", "")) + role).hash())
	return "%s of %s" % [name_pool[h % name_pool.size()], str(isl.get("name", ""))]

func _npc_lines(island_id: String, role: String) -> Array:
	var isl = Data.get_island(island_id)
	var isle_name: String = str(isl.get("name", "this isle"))
	var biome: String = str(isl.get("biome", "tropical"))
	var base: Array = [
		"The tide's turned. Best keep an eye on the horizon.",
		"%s remembers when you could sail west without charts." % isle_name,
		"Whales have been singing closer to the docks lately.",
		"A merchant convoy came through two days ago. Nervous lot.",
		"Storm's brewing out past the reef. I can feel it in my knees.",
	]
	match biome:
		"volcanic": base.append("The vents sing at night. We don't dig too deep here.")
		"arctic": base.append("Ice grows thick this season. The whalers curse it.")
		"jungle": base.append("The green swallows paths whole. Follow the ribbons.")
		"pirate": base.append("Haven's full of shadows. Watch your purse, captain.")
	if str(isl.get("biome", "")) == "city" or bool(isl.get("capital", false)):
		base.append("The Auction House moves more coin than the navy earns in a year.")
	return base

func _spawn_ambient_shipping() -> void:
	# merchants on trade routes, fishing boats near towns, pirates far out
	var merchant_spots := [Vector2(4000, 4000), Vector2(11000, 3000), Vector2(8000, 9000)]
	for i in range(merchant_spots.size()):
		_spawn_ai_ship("schooner" if i % 2 == 0 else "fluyt", "merchant", merchant_spots[i], "patrol", 0.0)
	_spawn_ai_ship("fishing_smack", "fishing", Vector2(7000, 5200), "patrol", 0.0)
	_spawn_ai_ship("fishing_smack", "fishing", Vector2(9500, 7400), "patrol", 0.0)
	_spawn_ai_ship("cutter", "pirate", Vector2(2500, 9500), "patrol", 1.1)
	_spawn_ai_ship("brigantine", "pirate", Vector2(13500, 2500), "patrol", 1.1)
	_spawn_ai_ship("corvette" if Art.has("ship_corvette_navy") else "cutter", "navy", Vector2(6500, 7000), "patrol", 1.0)

func _spawn_ai_ship(ship_id: String, faction: String, pos: Vector2, mode: String, aggression: float) -> Ship:
	var s := Ship.new()
	s.ship_id = ship_id
	s.faction = faction
	s.is_player = false
	s.hull = s.max_hull
	s.position = pos
	s.heading = randf() * TAU
	s.ai = AIShipController.new(s, mode, maxf(aggression, 0.8))
	add_child(s)
	s.max_hull = int(s.ship_def().get("hull", 60))
	s.hull = s.max_hull
	return s

# ------------------------------------------------------------------ loop

var _last_day := 1

func _process(delta: float) -> void:
	world_time += delta
	GameState.event_director.tick(delta * 4.0)
	if GameState.day != _last_day:
		_last_day = GameState.day
		GameState.event_director.on_new_day()
		EventBus.notify("Day %d — %s" % [GameState.day, str(TimeSys.get_season().get("name", ""))], "info")
	_update_ocean()
	_update_camera_target()
	_update_prompts()
	_update_fishing(delta)
	_update_harpoon(delta)
	_check_discovery()
	_manage_projectiles(delta)
	_combat_ticks(delta)
	if Input.is_action_just_pressed("ui_cancel"):
		_try_cancel_or_pause()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("interact"):
		_do_interact()
	elif event.is_action_pressed("cast_line"):
		if fish_state == Fish.STRUGGLE:
			_hook_press()
		else:
			_do_fish()
	elif event.is_action_pressed("fire"):
		if fish_state == Fish.STRUGGLE:
			_hook_press()
		elif GameState.mode == "sail":
			_fire_player_broadside()
	elif event.is_action_pressed("drop_anchor"):
		if GameState.mode == "sail":
			anchor_down = not anchor_down
			ship.anchor_held = anchor_down
			EventBus.notify("Anchor %s." % ("dropped" if anchor_down else "raised"), "info")
			AudioSys.play("anchor")

func _update_ocean() -> void:
	var center: Vector2 = camera.get_screen_center_position()
	var colors: Dictionary = Data.region_colors_at(center)
	var night := 1.0 - TimeSys.daylight()
	var weather: String = TimeSys.get_weather(str(colors.get("id", "")))
	ocean_mat.set_shader_parameter("u_origin", center)
	ocean_mat.set_shader_parameter("u_size", Vector2(2600, 1700))
	ocean_mat.set_shader_parameter("u_deep", _vec3(colors.get("deep", Color(0.03, 0.16, 0.24))))
	ocean_mat.set_shader_parameter("u_shallow", _vec3(colors.get("shallow", Color(0.1, 0.42, 0.44))))
	ocean_mat.set_shader_parameter("u_foam", _vec3(colors.get("foam", Color(0.75, 0.95, 0.92))))
	ocean_mat.set_shader_parameter("u_time", world_time)
	ocean_mat.set_shader_parameter("u_night", night)
	ocean_mat.set_shader_parameter("u_storm", 1.0 if weather == "storm" else (0.45 if weather == "rain" else 0.0))
	# second quad offsets along camera diagonal for seamless edges
	ocean_a.position = center
	ocean_b.position = center + Vector2(1300, 850) * Vector2(signf(fmod(world_time, 2.0) - 1.0), 0)
	# keep b always covering the far corner
	ocean_b.position = center + Vector2(1299, 849)

func _vec3(c) -> Vector3:
	var col: Color = c if c is Color else Color.WHITE
	return Vector3(col.r, col.g, col.b)

func _update_camera_target() -> void:
	var target := ship.global_position
	if GameState.mode in ["island", "dive"] and player != null:
		target = player.global_position
	camera.position = target
	var want_zoom := 1.0
	if GameState.mode == "island":
		want_zoom = 1.25
	elif GameState.mode == "dive":
		want_zoom = 1.35
	camera.zoom = camera.zoom.lerp(Vector2(want_zoom, want_zoom), 0.04)

func _update_prompts() -> void:
	var new_prompt := ""
	var action := ""
	match GameState.mode:
		"sail":
			var isl := _nearest_dock_island(170.0)
			if isl != null:
				new_prompt = "Dock at %s [E]" % str(isl.data.get("name", "?"))
				action = "dock:" + str(isl.data.get("id", ""))
			else:
				var site: Dictionary = diving_nearest_site(220.0)
				if not site.is_empty():
					if diving_can(site):
						new_prompt = "Dive: %s [E]" % _site_name(site)
						action = "dive:" + str(site.get("id", ""))
					else:
						new_prompt = "Dive site too deep — better gear needed"
						action = ""
				elif _nearest_treasure_beacon(140.0):
					new_prompt = "Treasure shore — dock and dig"
		"island":
			var nearest = _nearest_interactable(46.0)
			if nearest != null:
				new_prompt = str(nearest.get("label", ""))
				action = "interact"
			elif _nearest_npc(52.0) != null:
				var npc_talk: NPC = _nearest_npc(52.0)
				new_prompt = "Talk to %s [E]" % npc_talk.npc_name
				action = "talk"
			else:
				# treasure dig?
				var t: Dictionary = GameState.quest_log.dig_at(player.global_position)
				if not t.is_empty():
					new_prompt = "Dig for %s [E]" % str(t.get("name", "treasure"))
					action = "dig"
				elif player.global_position.distance_to(_current_island().world_dock_start()) < 70.0:
					new_prompt = "Set sail [E]"
					action = "undock"
		"dive":
			new_prompt = "Surface [E] — oxygen %.0f" % dive_oxygen
			action = "surface"
	if prompt_text != new_prompt:
		prompt_text = new_prompt
		pending_prompt_action = action
		EventBus.interact_prompt.emit(new_prompt)
	else:
		pending_prompt_action = action

func _do_interact() -> void:
	match GameState.mode:
		"sail":
			if pending_prompt_action.begins_with("dock:"):
				dock(pending_prompt_action.substr(5))
			elif pending_prompt_action.begins_with("dive:"):
				start_dive(pending_prompt_action.substr(5))
		"island":
			if pending_prompt_action == "talk":
				var npc: NPC = _nearest_npc(52.0)
				if npc != null:
					npc.greet(player.global_position)
					AudioSys.play("page", -10.0)
					GameState.add_skill_xp("exploration", 1)
			elif pending_prompt_action == "undock":
				undock()
			elif pending_prompt_action == "dig":
				var t: Dictionary = GameState.quest_log.dig_at(player.global_position)
				if not t.is_empty():
					GameState.quest_log.dig_result(t)
					spawn_fx("fx_sparkle", player.global_position)
			elif pending_prompt_action == "interact":
				_do_interact_island()
		"dive":
			if pending_prompt_action == "surface":
				end_dive()

func _do_interact_island() -> void:
	var isl := _current_island()
	if isl == null:
		return
	var nearest = _nearest_interactable(46.0)
	if nearest == null:
		return
	var kind: String = str(nearest.get("kind", ""))
	var pos: Vector2 = isl.to_global(nearest.get("pos", Vector2.ZERO))
	AudioSys.play("page", -6.0)
	match kind:
		"harbormaster":
			EventBus.say(str(nearest.get("label", "Harbormaster")), _harbormaster_line(isl))
			GameState.quest_log.on_interact(str(isl.data.get("id", "")))
		"sign":
			EventBus.say("Signpost", "%s — %s" % [str(isl.data.get("name", "")), str(isl.data.get("desc", ""))])
		_:
			# shop kinds
			EventBus.shop_opened.emit(kind, str(isl.data.get("id", "")))
			if kind == "tavern":
				AudioSys.play("door")
				GameState.quest_log.on_interact(str(isl.data.get("id", "")))
			GameState.add_skill_xp("exploration", 1)

func _harbormaster_line(isl: Island) -> String:
	var isle_name: String = str(isl.data.get("name", "port"))
	var lines := [
		"Welcome to %s, captain. Weather holds — mostly." % isle_name,
		"Coin is good in these waters if you know the routes.",
		"Rumour is a currency too. Ask at the tavern.",
	]
	return lines[GameState.day % lines.size()]

func _do_fish() -> void:
	match GameState.mode:
		"sail":
			# harpoon takes priority when a whale is in reach
			if GameState.equipment.get("tool", "") in ["harpoon", "harpoon_heavy"] and _whale_in_reach():
				fire_harpoon()
				return
			_fishing_input()
		"dive":
			pass
		"island":
			pass

# ------------------------------------------------------------------ modes

func dock(island_id: String) -> void:
	var isl := get_island_node(island_id)
	if isl == null or not isl.has_body:
		return
	GameState.mode = "island"
	GameState.docked_at = island_id
	GameState.ship_pos = ship.position
	ship.velocity = Vector2.ZERO
	ship.speed_now = 0.0
	# park ship beside dock
	var tip := isl.world_dock_tip()
	var side := Vector2(-sin(isl.dock_angle), cos(isl.dock_angle))
	ship.position = tip + side * 44.0 + Vector2(cos(isl.dock_angle), sin(isl.dock_angle)) * 14.0
	ship.heading = isl.dock_angle + PI / 2.0
	ship.sprite_root.rotation = ship.heading + PI / 2.0
	# spawn player at dock head
	player.global_position = isl.world_dock_start() + Vector2(-sin(isl.dock_angle), cos(isl.dock_angle)) * 0.0 + Vector2(cos(isl.dock_angle), sin(isl.dock_angle)) * -18.0
	player.visible = true
	player.process_mode = Node.PROCESS_MODE_INHERIT
	player.velocity = Vector2.ZERO
	EventBus.dock_changed.emit(island_id, true)
	EventBus.mode_changed.emit("island")
	AudioSys.play("anchor")
	AudioSys.play("door", -6.0)
	EventBus.notify("Moored at %s." % str(isl.data.get("name", "")), "good")
	GameState.encyclopedia.discover_location(island_id)

func in_tavern_zone() -> bool:
	## Used by AudioSys to fade the tavern loop in when ashore near a tavern.
	if GameState.mode != "island" or GameState.docked_at == "":
		return false
	var isl := get_island_node(GameState.docked_at)
	if isl == null or not isl.data.get("shops", []).has("tavern"):
		return false
	if not isl.shop_points.has("tavern"):
		return true
	return player != null and isl.to_global(isl.shop_points["tavern"]).distance_to(player.global_position) < 160.0

func undock() -> void:
	var isl := _current_island()
	GameState.mode = "sail"
	GameState.docked_at = ""
	GameState.voyages += 1
	if isl != null:
		var dir := Vector2(cos(isl.dock_angle), sin(isl.dock_angle))
		ship.position = isl.world_dock_tip() + dir * 40.0
		ship.heading = isl.dock_angle
		ship.speed_now = 30.0
	player.visible = false
	player.process_mode = Node.PROCESS_MODE_DISABLED
	EventBus.dock_changed.emit("", false)
	EventBus.mode_changed.emit("sail")
	AudioSys.play("sail_flap", -6.0)
	EventBus.notify("Lines away. Sail set.", "info")

# ------------------------------------------------------------------ dive

var dive_oxygen := 60.0
var dive_max_oxygen := 60.0
var dive_site_id := ""
var dive_loot_taken := false

func start_dive(site_id: String) -> void:
	var site = GameState.diving.site_by_id(site_id)
	if site.is_empty() or not GameState.diving.can_dive(site):
		EventBus.notify("You can't dive there — check your gear.", "warn")
		return
	dive_site_id = site_id
	dive_max_oxygen = GameState.diving.max_oxygen()
	dive_oxygen = dive_max_oxygen
	dive_loot_taken = GameState.diving.site_looted(site_id)
	GameState.mode = "dive"
	ship.speed_now = 0.0
	ship.velocity = Vector2.ZERO
	# place player at dive site floor
	var pos := Vector2(site["pos"][0], site["pos"][1])
	player.global_position = pos + Vector2(20, 20)
	player.visible = true
	player.process_mode = Node.PROCESS_MODE_INHERIT
	AudioSys.play("dive_enter")
	EventBus.notify("Descending: %s — oxygen %.0f s." % [_site_name(site), dive_oxygen], "info")
	EventBus.mode_changed.emit("dive")
	EventBus.dive_started.emit(site_id)

func end_dive() -> void:
	var site = GameState.diving.site_by_id(dive_site_id)
	GameState.mode = "sail"
	player.visible = false
	player.process_mode = Node.PROCESS_MODE_DISABLED
	if not site.is_empty():
		var pos := Vector2(site["pos"][0], site["pos"][1])
		ship.position = pos + Vector2(70, 30)
	AudioSys.play("dive_enter", -4.0)
	EventBus.notify("You break the surface, gasping.", "info")
	EventBus.mode_changed.emit("sail")
	dive_site_id = ""

func diving_nearest_site(radius: float) -> Dictionary:
	return GameState.diving.nearest_site(ship.global_position, radius)

func diving_can(site: Dictionary) -> bool:
	return GameState.diving.can_dive(site)

func _process_dive(delta: float) -> void:
	if GameState.mode != "dive":
		return
	dive_oxygen -= delta * GameState.diving.depth_rate()
	# loot spot: stand near the marker
	var site = GameState.diving.site_by_id(dive_site_id)
	if not site.is_empty() and not dive_loot_taken:
		var loot_pos := Vector2(site["pos"][0], site["pos"][1])
		if player.global_position.distance_to(loot_pos) < 90.0:
			var loot: Array = GameState.diving.roll_loot(site)
			dive_loot_taken = true
			GameState.diving.finish_dive(site, loot)
			spawn_fx("fx_bubble", player.global_position)
	if dive_oxygen <= 0.0:
		dive_oxygen = 0.0
		EventBus.notify("Out of air! You rocket to the surface.", "bad")
		GameState.damage_ship(10.0)
		end_dive()
	if player.global_position.distance_to(ship.global_position) > 1400.0:
		end_dive()

# ------------------------------------------------------------------ fishing

func _fishing_input() -> void:
	match fish_state:
		Fish.IDLE:
			if GameState.equipment.get("rod", "") == "":
				EventBus.notify("You need a fishing rod equipped.", "warn")
				return
			if ship.speed_now > 55.0:
				EventBus.notify("Slow the ship to cast.", "warn")
				return
			_start_cast()
		Fish.WAITING, Fish.CASTING:
			# reel in early
			_end_fishing("You reel in nothing but water.")
		Fish.BITE:
			# set the hook on SPACE already handled in struggle start
			pass
		Fish.STRUGGLE:
			_hook_press()
		Fish.RESULT:
			_end_fishing("")

func _start_cast() -> void:
	fish_state = Fish.CASTING
	AudioSys.play("cast", -4.0)
	bobber = Node2D.new()
	bobber.z_index = -5
	var s := Sprite2D.new()
	s.texture = Art.tex("fx_bubble") if Art.has("fx_bubble") else Art.tex("fx_ripples")
	s.modulate = Color(1, 0.9, 0.4)
	bobber.add_child(s)
	bobber.position = ship.global_position + Vector2(cos(ship.heading), sin(ship.heading)) * 70.0
	add_child(bobber)
	fish_timer = 0.6
	EventBus.fishing_phase.emit("casting", {})

func _update_fishing(delta: float) -> void:
	if fish_state == Fish.CASTING:
		fish_timer -= delta
		if fish_timer <= 0.0:
			fish_state = Fish.WAITING
			fish_timer = GameState.fishing.bite_delay()
			EventBus.fishing_phase.emit("waiting", {"eta": fish_timer})
	elif fish_state == Fish.WAITING:
		fish_timer -= delta
		if bobber != null:
			bobber.position.y += sin(world_time * 3.0) * 0.4
		if fish_timer <= 0.0:
			hooked_fish = GameState.fishing.roll_fish(ship.global_position)
			if hooked_fish.is_empty():
				_end_fishing("No interest today.")
			else:
				_begin_struggle()
	elif fish_state == Fish.BITE:
		fish_timer -= delta
		if bobber != null:
			bobber.position.y += sin(world_time * 12.0) * 1.6
		AudioSys.play("bite", -6.0)
		_begin_struggle()
	elif fish_state == Fish.STRUGGLE:
		# cursor sweeps; SPACE handled by input
		fish_timer -= delta
		var params_speed := float(hooked_fish.get("rarity_speed", 1.0))
		fish_cursor += fish_cursor_dir * delta * (0.55 + 0.28 * GameState.fishing.rarity_strength(str(hooked_fish.get("rarity", "common"))))
		if fish_cursor >= 1.0:
			fish_cursor = 1.0
			fish_cursor_dir = -1.0
		if fish_cursor <= 0.0:
			fish_cursor = 0.0
			fish_cursor_dir = 1.0
		fish_escape -= delta
		# in-zone progress passively small
		if _fish_in_zone():
			fish_progress += delta * 6.0
		else:
			fish_progress -= delta * 3.0
		fish_progress = clampf(fish_progress, 0.0, 100.0)
		if fish_progress >= 100.0:
			_land_fish()
		elif fish_escape <= 0.0 or fish_progress <= 0.0:
			_end_fishing("It slips the hook...")
		EventBus.fishing_phase.emit("struggle", {
			"progress": fish_progress, "escape": fish_escape,
			"cursor": fish_cursor, "zone": fish_zone,
			"fish": hooked_fish.get("name", "?"), "rarity": hooked_fish.get("rarity", "common"),
		})

func _fish_in_zone() -> bool:
	return fish_cursor >= fish_zone.x and fish_cursor <= fish_zone.y

func _begin_struggle() -> void:
	fish_state = Fish.STRUGGLE
	var params = GameState.fishing.struggle_params(hooked_fish)
	fish_zone = Vector2(0.5 - float(params["zone"]) * 0.5, 0.5 + float(params["zone"]) * 0.5)
	fish_escape = float(params["escape_time"]) + 4.0
	fish_progress = 25.0
	fish_cursor = 0.5
	fish_cursor_dir = 1.0
	EventBus.fishing_phase.emit("struggle_start", {"fish": hooked_fish.get("name", "?")})
	EventBus.notify("Fish on! [SPACE] keep it in the zone", "good")

func _hook_press() -> void:
	if fish_state != Fish.STRUGGLE:
		return
	if _fish_in_zone():
		fish_progress += 14.0 + GameState.skill_level("fishing") * 0.4
		fish_escape += 0.35
		AudioSys.play("reel", -8.0, 0.1)
	else:
		fish_progress -= 9.0
		AudioSys.play("click", -14.0, 0.2)
	fish_progress = clampf(fish_progress, 0.0, 100.0)
	if fish_progress >= 100.0:
		_land_fish()

func _land_fish() -> void:
	var size := randf_range(hooked_fish["size"][0], hooked_fish["size"][1])
	GameState.fishing.complete_catch(hooked_fish, size)
	fish_state = Fish.RESULT
	fish_timer = 1.2
	spawn_fx("fx_splash", bobber.position if bobber != null else ship.global_position)
	EventBus.fishing_phase.emit("caught", {"fish": hooked_fish.get("name", "?"), "size": size})

func _end_fishing(message: String) -> void:
	if message != "":
		EventBus.notify(message, "info")
		AudioSys.play("splash", -10.0)
	if bobber != null:
		bobber.queue_free()
		bobber = null
	fish_state = Fish.IDLE
	hooked_fish = {}
	EventBus.fishing_phase.emit("idle", {})

func _whale_in_reach() -> bool:
	for w in wildlife.whales:
		if not is_instance_valid(w):
			continue
		var to: Vector2 = w.global_position - ship.global_position
		if to.length() < 520.0 and absf(wrapf(to.angle() - ship.heading, -PI, PI)) < 0.9:
			return true
	return false

func _update_harpoon(delta: float) -> void:
	harpoon_timer -= delta

func fire_harpoon() -> void:
	if harpoon_timer > 0.0:
		return
	if GameState.equipment.get("tool", "") not in ["harpoon", "harpoon_heavy"]:
		return
	harpoon_timer = 1.6
	AudioSys.play("harpoon", -4.0)
	# find whale in facing arc
	for w in wildlife.whales:
		if not is_instance_valid(w):
			continue
		var to: Vector2 = w.global_position - ship.global_position
		if to.length() > 520.0:
			continue
		var diff := absf(wrapf(to.angle() - ship.heading, -PI, PI))
		if diff > 0.9:
			continue
		# projectile fly (instant with delay for feel)
		var p := Projectile.new()
		p.kind = "harpoon"
		p.velocity = to.normalized() * 460.0
		p.damage = int(30 * GameState.fishing.harpoon_power())
		p.faction = "player"
		p.from_ship = ship
		p.position = ship.global_position
		p.life = 1.4
		p.world = self
		add_child(p)
		projectiles.append(p)
		return
	EventBus.notify("Nothing to harpoon in reach.", "info")

# ------------------------------------------------------------------ combat

func _fire_player_broadside() -> void:
	if anchor_down:
		EventBus.notify("Anchor is down — raise it first.", "warn")
		return
	fire_broadside(ship, ship.heading)
	# also slight chance to wake whales: no.

func fire_broadside(firing: Ship, aim: float) -> void:
	var dmg := int(GameState.ship_stat("damage")) if firing.is_player else int(firing.ship_def().get("damage", 12))
	for side in [-1.0, 1.0]:
		for i in range(2):
			var spread := deg_to_rad(randf_range(-6.0, 6.0))
			# broadside fires perpendicular to heading
			var ang: float = firing.heading + float(side) * (PI / 2.0) + spread
			var p := Projectile.new()
			p.kind = "cannon"
			p.velocity = Vector2(cos(ang), sin(ang)) * randf_range(430.0, 500.0)
			p.damage = dmg
			p.faction = firing.faction
			p.from_ship = firing
			p.position = firing.global_position + Vector2(cos(ang), sin(ang)) * 20.0
			p.world = self
			add_child(p)
			projectiles.append(p)
	AudioSys.play_at("cannon_fire", firing.global_position, -4.0, 0.08)

func _combat_ticks(delta: float) -> void:
	combat_cooldown -= delta

func _check_discovery() -> void:
	if GameState.mode != "sail":
		return
	for isl in islands:
		if GameState.locations_discovered.has(str(isl.data.get("id", ""))):
			continue
		var d: float = isl.size_r + 260.0
		if ship.global_position.distance_to(isl.position) < d:
			if bool(isl.data.get("dive_only", false)):
				GameState.locations_discovered[str(isl.data.get("id", ""))] = true
				EventBus.notify("You chart a wreck on the soundings: %s" % str(isl.data.get("name", "")), "good")
				GameState.add_skill_xp("exploration", 15)
			else:
				GameState.encyclopedia.discover_location(str(isl.data.get("id", "")))

func _manage_projectiles(delta: float) -> void:
	for p in projectiles.duplicate():
		if not is_instance_valid(p):
			projectiles.erase(p)
	# fx cleanup
	for f in fx_nodes.duplicate():
		if not is_instance_valid(f):
			fx_nodes.erase(f)

func _on_wake(pos: Vector2, speed: float) -> void:
	spawn_fx("fx_wake", pos)

func spawn_fx(name: String, pos: Vector2) -> void:
	var n := Node2D.new()
	n.position = pos
	n.z_index = 4
	var s := Sprite2D.new()
	if Art.has(name):
		s.texture = Art.tex(name)
	else:
		s.texture = Art.tex("fx_ripples")
	n.add_child(s)
	var tw := n.create_tween()
	s.modulate.a = 0.9
	tw.tween_property(s, "modulate:a", 0.0, 0.7)
	tw.tween_callback(n.queue_free)
	add_child(n)
	fx_nodes.append(n)

# ------------------------------------------------------------------ prompts helpers

func _nearest_dock_island(radius: float) -> Island:
	var best: Island = null
	var best_d := radius
	for isl in islands:
		if not isl.has_body:
			continue
		var d: float = isl.world_dock_tip().distance_to(ship.global_position)
		if d < best_d:
			best_d = d
			best = isl
	return best

func _nearest_treasure_beacon(radius: float) -> bool:
	for m in Data.treasure_maps:
		if GameState.treasures_dug.has(m["id"]) or not GameState.maps_found.has(m["id"]):
			continue
		var d: float = Vector2(m["dig"][0], m["dig"][1]).distance_to(ship.global_position)
		if d < radius:
			return true
	return false

func _nearest_npc(radius: float) -> NPC:
	if player == null or GameState.mode != "island":
		return null
	var best: NPC = null
	var best_d := radius
	for n in get_tree().get_nodes_in_group("npcs"):
		if n is NPC:
			var d: float = n.global_position.distance_to(player.global_position)
			if d < best_d:
				best_d = d
				best = n
	return best

func _nearest_interactable(radius: float) -> Dictionary:
	var isl := _current_island()
	if isl == null or player == null:
		return {}
	var best := {}
	var best_d := radius
	for entry in isl.interactables:
		var wp: Vector2 = isl.to_global(entry.get("pos", Vector2.ZERO))
		var d: float = wp.distance_to(player.global_position)
		if d < best_d:
			best_d = d
			best = entry
	return best

func _current_island() -> Island:
	return get_island_node(GameState.docked_at)

func _site_name(site: Dictionary) -> String:
	var id: String = str(site.get("id", "dive site"))
	return id.replace("_", " ").capitalize()

func get_island_node(id: String) -> Island:
	for isl in islands:
		if str(isl.data.get("id", "")) == id:
			return isl
	return null

func get_view_camera() -> Camera2D:
	return camera

func is_point_on_land(pos: Vector2) -> bool:
	for isl in islands:
		if not isl.has_body:
			continue
		if isl._point_in_poly(isl.to_local(pos), isl.land_poly):
			return true
	return false

# ------------------------------------------------------------------ events

func _on_mode_changed(mode: String) -> void:
	pass

func _on_save_loaded(slot: int) -> void:
	# reposition ship/player to the loaded state
	ship.ship_id = GameState.ship_id
	ship.hull = GameState.ship_hp
	ship.position = GameState.ship_pos
	if GameState.docked_at != "" and GameState.mode == "island":
		var isl := get_island_node(GameState.docked_at)
		if isl != null:
			dock(GameState.docked_at)
	elif GameState.mode == "sail":
		GameState.mode = "sail"
		player.visible = false
		player.process_mode = Node.PROCESS_MODE_DISABLED

func _on_event_choice(event_id: String, result: String) -> void:
	if event_id == "spawn_combat":
		_spawn_interceptor(str(result))
	elif result == "presented":
		# UI shows the pending choice panel
		pass

func _spawn_interceptor(faction: String) -> void:
	if GameState.mode != "sail":
		return
	var ship_id := "cutter"
	match faction:
		"pirate": ship_id = "cutter" if GameState.day < 12 else "brigantine"
		"navy": ship_id = "corvette" if Art.has("ship_corvette_navy") else "cutter"
	var angle := ship.heading + PI + randf_range(-0.7, 0.7)
	var pos: Vector2 = ship.global_position + Vector2(cos(angle), sin(angle)) * randf_range(420.0, 560.0)
	pos.x = clampf(pos.x, 150.0, 15850.0)
	pos.y = clampf(pos.y, 150.0, 11850.0)
	var s := _spawn_ai_ship(ship_id, faction, pos, "hunt", 1.3)
	s.heading = (ship.global_position - pos).angle()
	EventBus.notify("%s sails hard for you!" % ("Pirates" if faction == "pirate" else "The Navy"), "bad")

func _try_cancel_or_pause() -> void:
	if fish_state in [Fish.WAITING, Fish.CASTING, Fish.STRUGGLE, Fish.BITE]:
		_end_fishing("You reel in.")
		return
	if GameState.mode == "dive":
		end_dive()
		return
	EventBus.panel_toggled.emit("pause", true)

# ------------------------------------------------------------------ monster rolls

var monster_cooldown := 12.0

func _maybe_monsters(delta: float) -> void:
	if GameState.mode != "sail":
		return
	monster_cooldown -= delta
	if monster_cooldown > 0.0:
		return
	var region_id: String = str(Data.region_at(ship.global_position).get("id", ""))
	var weather: String = TimeSys.get_weather(region_id)
	if not get_tree().get_nodes_in_group("monsters").is_empty():
		return
	for mdef in Data.monsters:
		var mid: String = str(mdef.get("id", ""))
		if str(mdef.get("region", "")) != region_id:
			continue
		var trig: Dictionary = mdef.get("trigger", {})
		if GameState.day < int(trig.get("min_day", 1)):
			continue
		var weathers: Array = trig.get("weather", ["any"])
		if not (weathers.has("any") or weathers.has(weather)):
			continue
		var min_skill: Dictionary = trig.get("min_skill", {})
		var skill_ok := true
		for sk in min_skill:
			if GameState.skill_level(str(sk)) < int(min_skill[sk]):
				skill_ok = false
		if not skill_ok:
			continue
		# the serpent only rises for its hunt
		if mid == "fog_serpent" and _current_step_target("leviathan_wake") != "kill_fog_serpent":
			continue
		if randf() < delta * 0.05:
			monster_cooldown = 90.0
			_spawn_monster(mid)
			return

func _current_step_target(quest_id: String) -> String:
	if not GameState.quests_active.has(quest_id):
		return ""
	var q = Data.get_quest(quest_id)
	var st: Dictionary = GameState.quests_active[quest_id]
	var idx := int(st.get("step_idx", 0))
	if idx >= q["steps"].size():
		return ""
	return str(q["steps"][idx].get("target", ""))

func _spawn_monster(monster_id: String) -> void:
	var mdef = Data.get_monster(monster_id)
	if mdef.is_empty():
		return
	var m := Monster.new()
	m.setup(mdef, self, ship.global_position + Vector2(randf_range(-340, 340), randf_range(-340, 340)))
	add_child(m)
	EventBus.say("Lookout", str(mdef.get("encounter_text", "Something vast moves in the water.")))

func harvest_whale(whale: Node2D) -> void:
	if whale == null or not is_instance_valid(whale):
		return
	var def: Dictionary = whale.get("def")
	var value := int(def.get("value", 300))
	GameState.add_money(value)
	EventBus.notify("The %s is taken — %d gold in blubber and bone." % [str(def.get("name", "whale")), value], "good")
	for y in def.get("yield", []):
		GameState.add_item(str(y), 1)
		EventBus.notify("+ %s" % Data.item_name(str(y)), "good")
	GameState.encyclopedia.log_creature(str(def.get("id", "")))
	GameState.add_skill_xp("combat", 25)
	GameState.add_rep(2, 6, 1)
	if whale.has_method("kill"):
		whale.kill()
	AudioSys.play("whale_call", -6.0)

func _physics_process(delta: float) -> void:
	_maybe_monsters(delta)
	_process_dive(delta)
	# ship sync for save
	if GameState.mode in ["sail", "island"]:
		GameState.ship_pos = ship.global_position
	GameState.ship_hp = ship.hull
