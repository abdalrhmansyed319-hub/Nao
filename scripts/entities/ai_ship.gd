class_name AIShipController
extends RefCounted
## AI for non-player ships: patrol, hunt, trade routes, flee, and fire.

var ship: Ship
var mode := "patrol"          # patrol|hunt|flee|escort
var home := Vector2.ZERO
var wander_target := Vector2.ZERO
var wander_timer := 0.0
var fire_timer := 0.0
var think_timer := 0.0
var aggression := 1.0
var speed_mult := 1.0
var target: Ship = null

func _init(ship_node: Ship, ai_mode = "patrol", aggression_mult = 1.0) -> void:
	ship = ship_node
	mode = ai_mode
	aggression = aggression_mult
	home = ship.global_position
	_pick_wander()

func _pick_wander() -> void:
	wander_timer = randf_range(4.0, 9.0)
	var r := randf_range(160.0, 420.0)
	wander_target = home + Vector2(cos(randf() * TAU), sin(randf() * TAU)) * r
	wander_target.x = clampf(wander_target.x, 200.0, 15800.0)
	wander_target.y = clampf(wander_target.y, 200.0, 11800.0)

func think(delta: float) -> void:
	think_timer -= delta
	fire_timer -= delta
	wander_timer -= delta

	# target acquisition
	if target == null or not is_instance_valid(target) or target.hull <= 0:
		target = _find_target()
	if mode == "flee":
		_flee_steering(delta)
		return
	if target != null:
		_combat_steering(delta)
	else:
		if mode == "hunt":
			mode = "patrol"
		_patrol_steering(delta)
	if fire_timer <= 0.0 and target != null and mode != "flee":
		_try_fire()

func _find_target() -> Ship:
	var best: Ship = null
	var best_d := 620.0 * aggression
	for s in get_tree_nodes():
		if s == ship or s.hull <= 0:
			continue
		if not ship.is_hostile_to(s):
			continue
		var d := ship.global_position.distance_to(s.global_position)
		if d < best_d:
			best_d = d
			best = s
	# player-only: also hunt merchant shipping when pirating
	if best == null and ship.faction == "pirate":
		for s in get_tree_nodes():
			if s == ship or s.faction not in ["merchant", "fishing", "player"] or s.hull <= 0:
				continue
			var d := ship.global_position.distance_to(s.global_position)
			if d < 420.0 and (best == null or d < best_d):
				best_d = d
				best = s
	return best

func get_tree_nodes() -> Array:
	var out: Array = []
	var root := Engine.get_main_loop()
	if root is SceneTree:
		out = root.get_nodes_in_group("ships")
	return out

func _patrol_steering(delta: float) -> void:
	if wander_timer <= 0.0 or ship.global_position.distance_to(wander_target) < 70.0:
		_pick_wander()
	_steer_toward(wander_target, delta, 0.55)

func _combat_steering(delta: float) -> void:
	var d := ship.global_position.distance_to(target.global_position)
	var desired := 240.0
	if d > desired + 60.0:
		_steer_toward(target.global_position, delta, 1.0)
	elif d < desired - 80.0:
		# back off: steer away-ish while keeping broadside
		var away := ship.global_position + (ship.global_position - target.global_position).normalized() * 200.0
		_steer_toward(away, delta, 0.7)
	else:
		# circle: aim tangent
		var to_t := (target.global_position - ship.global_position).normalized()
		var tangent := to_t.rotated(PI * 0.5)
		_steer_toward(ship.global_position + tangent * 160.0, delta, 0.85)
	# flee when hopeless
	if ship.hull < ship.max_hull * 0.22 and mode == "hunt":
		mode = "flee"

func _flee_steering(delta: float) -> void:
	if target != null:
		var away := ship.global_position + (ship.global_position - target.global_position).normalized() * 500.0
		_steer_toward(away, delta, 1.0)
	else:
		mode = "patrol"

func _steer_toward(point: Vector2, delta: float, throttle: float) -> void:
	var to := point - ship.global_position
	var desired := to.angle()
	var diff := wrapf(desired - ship.heading, -PI, PI)
	var turn := deg_to_rad(float(ship.ship_def().get("turn", 1.3)) * 55.0) * 1.15 * speed_mult
	if absf(diff) > 0.12:
		ship.heading += signf(diff) * minf(absf(diff), turn * delta)
	ship.sail_trim = lerpf(ship.sail_trim, throttle, clampf(delta * 2.0, 0.0, 1.0))

func _try_fire() -> void:
	var d := ship.global_position.distance_to(target.global_position)
	if d > 330.0:
		return
	var to := (target.global_position - ship.global_position).normalized()
	var aim := to.angle()
	var diff := absf(wrapf(aim - ship.heading, -PI, PI))
	if diff > 0.55:
		return
	fire_timer = randf_range(2.2, 3.4) / maxf(0.5, aggression)
	EventBus.enemy_fired.emit(ship)
	# world spawns the projectiles (broadside: both sides)
	var world := ship.get_parent()
	if world != null and world.has_method("fire_broadside"):
		world.fire_broadside(ship, aim)
