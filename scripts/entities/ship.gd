class_name Ship
extends CharacterBody2D
## Ship — sailing physics: wind points of sail, trim, collisions, hull & wakes.

signal ship_hit(amount: int, source: String)
signal destroyed

var ship_id := "sloop"
var faction := "player"        # player|pirate|navy|merchant|fishing
var is_player := false
var hull := 100
var max_hull := 100
var sail_trim := 0.7           # 0..1 how much canvas is set
var heading := -PI / 2.0       # direction of travel (art points up)
var speed_now := 0.0
var ai: RefCounted = null      # AIShipController when not the player
var wake_timer := 0.0
var bob_t := 0.0
var invuln := 0.0
var anchor_held := false
var last_hit_by := ""          # faction that last damaged us
var sprite_root: Node2D
var hull_sprite: Sprite2D
var sail_sprite: Sprite2D
var team_color := Color.WHITE

func _ready() -> void:
	collision_layer = 2
	collision_mask = 1 | 2 | 8
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	add_to_group("ships")
	_build_visual()
	# hull from data
	var def = Data.get_ship(ship_id)
	max_hull = int(def.get("hull", 60))
	if is_player:
		max_hull = maxi(max_hull, int(GameState.ship_stat("hull")))
	if hull <= 0:
		hull = max_hull
	hull = mini(hull, max_hull)

func _variant() -> String:
	if faction in ["player", "pirate", "navy", "merchant", "fishing"]:
		return faction
	return "pirate"

func _build_visual() -> void:
	sprite_root = Node2D.new()
	sprite_root.name = "Visual"
	add_child(sprite_root)
	var v := _variant()
	var hull_name := "ship_%s_%s" % [ship_id, v]
	if not Art.has(hull_name):
		hull_name = "ship_%s_player" % ship_id
	if not Art.has(hull_name):
		hull_name = "ship_sloop_player"
	hull_sprite = Art.spr(hull_name)
	sprite_root.add_child(hull_sprite)
	var sail_name := "sail_%s_%s" % [ship_id, v]
	if not Art.has(sail_name):
		sail_name = "sail_%s_player" % ship_id
	if Art.has(sail_name):
		sail_sprite = Sprite2D.new()
		sail_sprite.texture = Art.tex(sail_name)
		sail_sprite.modulate = _sail_color()
		sprite_root.add_child(sail_sprite)
	else:
		sail_sprite = hull_sprite   # no separate layer; trim animates hull instead
	# collision shape: elongated along heading
	var shape := CollisionShape2D.new()
	var capsule := CapsuleShape2D.new()
	capsule.radius = 14.0
	capsule.height = 56.0
	shape.shape = capsule
	shape.rotation = 0.0   # capsule default is vertical = ship local forward is -Y
	add_child(shape)

func _faction_color() -> Color:
	match faction:
		"pirate": return Color(1.0, 0.72, 0.72)
		"navy": return Color(0.72, 0.82, 1.0)
		"merchant": return Color(1.0, 0.95, 0.8)
		"fishing": return Color(0.8, 1.0, 0.88)
	return Color.WHITE

func _sail_color() -> Color:
	match faction:
		"pirate": return Color(0.85, 0.55, 0.55)
		"navy": return Color(0.6, 0.72, 0.95)
		"merchant": return Color(0.95, 0.9, 0.75)
		"fishing": return Color(0.8, 0.9, 0.8)
	return Color.WHITE

func ship_def() -> Dictionary:
	return Data.get_ship(ship_id)

func current_max_hull() -> int:
	return maxi(1, int(GameState.ship_stat("hull")))

func _physics_process(delta: float) -> void:
	if invuln > 0.0:
		invuln -= delta
	if ai != null:
		ai.think(delta)
	_sail_physics(delta)
	_visuals(delta)
	_emit_wake(delta)

func _sail_physics(delta: float) -> void:
	var wind: Dictionary = TimeSys.wind_at(global_position)
	var wind_vec: Vector2 = wind.get("dir", Vector2.RIGHT)
	var wind_dir: float = wind_vec.angle()
	var wind_strength: float = float(wind.get("strength", 1.0))
	var weather: String = str(wind.get("weather", "clear"))

	# rotation control
	var turn_input := 0.0
	if is_player and ai == null:
		if Input.is_action_pressed("move_left"):
			turn_input -= 1.0
		if Input.is_action_pressed("move_right"):
			turn_input += 1.0
	var turn_rate := float(ship_def().get("turn", 1.3)) * 55.0   # deg/s baseline
	if is_player:
		turn_rate = GameState.ship_stat("turn") * 55.0
	var turn_mult := 0.75 + 0.35 * clampf(speed_now / 80.0, 0.0, 1.0)
	heading += turn_input * deg_to_rad(turn_rate) * turn_mult * delta
	heading = wrapf(heading, -PI, PI)

	# player auto-trim (anchor handled by world)
	if is_player and ai == null:
		var want_trim := 0.85 if not anchor_held else 0.1
		sail_trim = lerpf(sail_trim, want_trim, clampf(delta * 1.5, 0.0, 1.0))

	# point-of-sail factor
	var rel := absf(wrapf(wind_dir - heading, -PI, PI))
	var point: float
	if rel < 1.1:
		point = 1.0            # running
	elif rel < 2.1:
		point = 0.82           # broad reach
	elif rel < 2.62:
		point = 0.5            # close haul
	else:
		point = 0.14           # head to wind — irons

	var base_speed := float(ship_def().get("speed", 60.0))
	if is_player:
		base_speed = GameState.ship_stat("speed")
		base_speed *= GameState.crew_manager.morale_mult()
	var weather_mult := 1.0
	match weather:
		"storm": weather_mult = 0.92
		"fog": weather_mult = 0.8
		"rain": weather_mult = 0.92
		"clear": weather_mult = 1.05
	var trim_factor := 0.55 + 0.45 * sail_trim
	var target := base_speed * point * trim_factor * weather_mult * (0.55 + 0.55 * wind_strength)
	if is_player and GameState.mode != "sail":
		target = 0.0
	# accelerate / decelerate
	speed_now = move_toward(speed_now, target, delta * (base_speed * 0.9 if target > speed_now else base_speed * 1.4))
	var vel := Vector2(cos(heading), sin(heading)) * speed_now
	# gentle leeway push downwind
	vel += Vector2(cos(wind_dir), sin(wind_dir)) * wind_strength * 6.0 * delta * 10.0 * (1.0 if point < 0.5 else 0.2)
	velocity = vel
	move_and_slide()

	# collision damage against rocks/buildings at speed
	if get_slide_collision_count() > 0 and speed_now > 130.0 and invuln <= 0.0:
		var impact := int(speed_now / 45.0)
		if impact > 0:
			take_damage(impact, "reef")
			speed_now *= 0.4
			invuln = 0.6

func _visuals(delta: float) -> void:
	bob_t += delta * (2.0 + speed_now * 0.01)
	var target_rot := heading + PI / 2.0
	sprite_root.rotation = lerp_angle(sprite_root.rotation, target_rot, clampf(delta * 8.0, 0.0, 1.0))
	sprite_root.position.y = sin(bob_t) * 2.0
	sprite_root.position.x = cos(bob_t * 0.7) * 1.0
	if sail_sprite != null and sail_sprite != hull_sprite:
		# trim: sails furl (scale Y) when trim low; also luff in headwind
		var wvec: Vector2 = TimeSys.wind_at(global_position).get("dir", Vector2.RIGHT)
		var rel := absf(wrapf(wvec.angle() - heading, -PI, PI))
		var furl := sail_trim
		if rel > 2.62:
			furl = minf(sail_trim, 0.3)
		sail_sprite.scale.y = lerpf(sail_sprite.scale.y, maxf(0.15, furl), clampf(delta * 4.0, 0.0, 1.0))

func _emit_wake(delta: float) -> void:
	if speed_now < 25.0:
		return
	wake_timer -= delta
	if wake_timer > 0.0:
		return
	wake_timer = lerpf(0.35, 0.08, clampf(speed_now / 160.0, 0.0, 1.0))
	EventBus.wake_spawned.emit(global_position - Vector2(cos(heading), sin(heading)) * 26.0, speed_now)

# ------------------------------------------------------------------ combat

func take_damage(amount: int, source = "cannon") -> void:
	if amount <= 0 or invuln > 0.0:
		return
	hull -= amount
	EventBus.ship_hit.emit(hull, source)
	ship_hit.emit(amount, source)
	if hull <= 0:
		_sink()

func credit_kill(faction_of_attacker: String) -> void:
	last_hit_by = faction_of_attacker

func repair_to(amount: int) -> void:
	hull = mini(hull + amount, max_hull)

func _sink() -> void:
	EventBus.notify("The %s goes down!" % str(ship_def().get("name", ship_id)), "bad" if is_player else "info")
	AudioSys.play_at("splash", global_position, -4.0)
	destroyed.emit()
	if is_player:
		GameState.ship_sunk()
	else:
		if last_hit_by == "player":
			_reward_sinker()
		queue_free()

func _reward_sinker() -> void:
	## You sank it — coin, combat xp, reputation, quest hooks.
	var bounty: int = int(ship_def().get("price", 360)) / 12 + 20
	GameState.kills += 1
	GameState.add_money(bounty)
	GameState.add_skill_xp("combat", 25)
	GameState.reputation.on_enemy_sunk(faction)
	GameState.quest_log.on_event("enemy_sunk", {"faction": faction})
	EventBus.enemy_defeated.emit(str(ship_def().get("name", ship_id)), bounty)
	EventBus.notify("%s sunk — %d gold in bounty." % [str(ship_def().get("name", ship_id)), bounty], "good")

func is_hostile_to(other: Ship) -> bool:
	if faction == other.faction:
		return false
	if faction == "merchant" or faction == "fishing":
		return false   # passive unless pirated... handled by AI aggression
	if other.faction == "merchant" or other.faction == "fishing":
		return faction == "pirate" or faction == "navy"
	# player vs pirates/navy hostility rules
	if faction == "player":
		return other.faction in ["pirate"] or (other.faction == "navy" and GameState.infamy >= 60.0)
	if other.faction == "player":
		return faction == "pirate" or (faction == "navy" and GameState.infamy >= 60.0)
	return faction != other.faction
