class_name Projectile
extends Node2D
## Cannonball / harpoon — simple travel + hit resolution against ships & land.

var velocity := Vector2.ZERO
var damage := 20
var faction := "player"
var life := 4.0
var from_ship: Ship = null
var kind := "cannon"          # cannon|harpoon
var arc_t := 0.0
var sprite: Sprite2D
var world: Node2D = null

func _ready() -> void:
	z_index = 6
	sprite = Sprite2D.new()
	if kind == "harpoon":
		sprite.texture = Art.tex("fx_harpoon")
		if sprite.texture == null or not Art.has("fx_harpoon"):
			sprite.texture = Art.tex("fx_cannonball")
	else:
		sprite.texture = Art.tex("fx_cannonball")
	add_child(sprite)
	AudioSys.play_at("cannon_fire", global_position, -6.0, 0.06)

func _physics_process(delta: float) -> void:
	life -= delta
	if life <= 0.0:
		_splash()
		return
	arc_t += delta
	position += velocity * delta
	# gravity-ish arc for feel
	sprite.position.y = -sin(minf(arc_t * 2.2, PI)) * 8.0
	sprite.rotation += delta * 6.0
	# ship hits
	for s in get_tree().get_nodes_in_group("ships"):
		if s == from_ship or s.hull <= 0:
			continue
		if not _hostile(s):
			continue
		if s.global_position.distance_to(global_position) < 20.0:
			_hit_ship(s)
			return
	# whale hits (harpoons)
	if kind == "harpoon":
		for w in get_tree().get_nodes_in_group("whales"):
			if is_instance_valid(w) and w.global_position.distance_to(global_position) < 30.0:
				var died: bool = w.take_damage(damage)
				AudioSys.play_at("harpoon", global_position, -6.0)
				if died and world != null and world.has_method("harvest_whale"):
					world.harvest_whale(w)
				else:
					_spawn_fx("fx_splash")
				queue_free()
				return
	# land hits
	if world != null and world.has_method("is_point_on_land") and world.is_point_on_land(global_position):
		AudioSys.play_at("splash", global_position, -8.0)
		_spawn_fx("fx_splash")
		queue_free()

func _hostile(s: Ship) -> bool:
	if s.faction == faction:
		return false
	if faction == "player":
		return s.faction != "merchant" and s.faction != "fishing" or GameState.infamy > 40.0
	if s.faction == "player":
		return faction == "pirate" or (faction == "navy" and GameState.infamy >= 60.0)
	return true

func _hit_ship(s: Ship) -> void:
	s.credit_kill(faction)
	if kind == "harpoon":
		EventBus.notify("Harpoon strikes home!", "good")
		s.take_damage(damage, "harpoon")
	else:
		s.take_damage(damage, "cannon")
	AudioSys.play_at("cannon_impact", global_position, -6.0, 0.08)
	_spawn_fx("fx_smoke")
	if faction == "player":
		GameState.quest_log.on_event("damage", {})
	queue_free()

func _splash() -> void:
	_spawn_fx("fx_ripples")
	queue_free()

func _spawn_fx(name: String) -> void:
	if world == null or not world.has_method("spawn_fx"):
		return
	world.spawn_fx(name, global_position)
