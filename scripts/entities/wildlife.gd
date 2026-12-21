class_name WildlifeManager
extends Node2D
## Ambient marine life around the camera + huntable whales.

const AMBIENT := {
	"emerald_shallows": ["fish_school", "dolphin", "seagull", "turtle"],
	"sapphire_reef": ["fish_school", "dolphin", "turtle", "seagull"],
	"ashen_reach": ["fish_school", "seagull", "crab_giant"],
	"frostwake": ["seal", "fish_school", "seagull"],
	"stormbelt": ["fish_school", "squid", "seagull"],
	"abyssal_deep": ["jellyfish", "squid", "fish_school"],
}

var ambient_pool: Array = []
var whales: Array = []
var spawn_timer := 0.0
var whale_timer := 40.0
var world: Node2D
const AMBIENT_SWIM := preload("res://scripts/entities/ambient_swim.gd")

func setup(world_node: Node2D) -> void:
	world = world_node

func _process(delta: float) -> void:
	var cam: Camera2D = world.get_view_camera() if world != null and world.has_method("get_view_camera") else null
	if cam == null:
		return
	var center: Vector2 = cam.get_screen_center_position()
	spawn_timer -= delta
	if spawn_timer <= 0.0:
		spawn_timer = randf_range(0.8, 2.2)
		_maintain_ambient(center)
	whale_timer -= delta
	if whale_timer <= 0.0:
		whale_timer = randf_range(35.0, 70.0)
		_maybe_spawn_whale(center)

func _maintain_ambient(center: Vector2) -> void:
	# despawn far entities
	for node in ambient_pool.duplicate():
		if not is_instance_valid(node) or node.global_position.distance_to(center) > 1400.0:
			if is_instance_valid(node):
				node.queue_free()
			ambient_pool.erase(node)
	if ambient_pool.size() >= 9:
		return
	if randf() < 0.4:
		return
	var region: String = Data.region_at(center).get("id", "emerald_shallows")
	var pool: Array = AMBIENT.get(region, AMBIENT["emerald_shallows"])
	var creature: String = pool[randi() % pool.size()]
	var angle := randf() * TAU
	var pos := center + Vector2(cos(angle), sin(angle)) * randf_range(500.0, 800.0)
	var node := _make_ambient(creature, pos)
	if node != null:
		add_child(node)
		ambient_pool.append(node)

func _make_ambient(creature: String, pos: Vector2) -> Node2D:
	var n := Node2D.new()
	n.position = pos
	var s := Sprite2D.new()
	if Art.has(creature):
		s.texture = Art.tex(creature)
	else:
		s.texture = Art.tex("fish_bluegill")
	n.add_child(s)
	# movement params
	n.set_meta("creature", creature)
	n.set_meta("vel", Vector2(cos(randf() * TAU), sin(randf() * TAU)) * randf_range(18.0, 46.0))
	n.set_meta("t", randf() * TAU)
	n.set_meta("is_bird", creature in ["seagull", "seagull_fly"])
	n.set_script(AMBIENT_SWIM)
	return n

func _maybe_spawn_whale(center: Vector2) -> void:
	if Data.whales.is_empty():
		return
	# whales appear in deep-ish regions, rare
	var region: Dictionary = Data.region_at(center)
	if region.get("depth", "") == "shallow" and randf() < 0.6:
		return
	if whales.size() >= 1:
		return
	var wdef: Dictionary = Data.whales[randi() % Data.whales.size()]
	var angle := randf() * TAU
	var pos := center + Vector2(cos(angle), sin(angle)) * randf_range(650.0, 900.0)
	var whale := Whale.new()
	whale.setup(wdef, self)
	whale.position = pos
	add_child(whale)
	whales.append(whale)
	EventBus.notify("A shape moves under the keel...", "info")

func remove_whale(whale: Node2D) -> void:
	whales.erase(whale)

class Whale extends Node2D:
	var def: Dictionary
	var hp: int
	var max_hp: int
	var vel := Vector2.ZERO
	var flee_timer := 0.0
	var t := 0.0
	var sprite: Sprite2D
	var manager: WildlifeManager

	func setup(whale_def: Dictionary, mgr: WildlifeManager) -> void:
		def = whale_def
		manager = mgr
		max_hp = int(def.get("hp", 400))
		hp = max_hp
		z_index = -1

	const SPRITE_BY_ID := {"blue_whale": "whale_blue", "sperm_whale": "whale_sperm", "right_whale": "whale_right"}

	func _ready() -> void:
		add_to_group("whales")
		sprite = Sprite2D.new()
		var sname := str(SPRITE_BY_ID.get(str(def.get("id", "blue_whale")), "whale_blue"))
		if not Art.has(sname):
			sname = "whale_blue"
		sprite.texture = Art.tex(sname)
		var sc: float = float(def.get("size", 200.0)) / 110.0
		sprite.scale = Vector2(sc, sc)
		add_child(sprite)
		vel = Vector2(cos(randf() * TAU), sin(randf() * TAU)) * 22.0
		EventBus.creature_registered.emit("whale", str(def.get("id", "whale")))

	func _process(delta: float) -> void:
		t += delta
		if flee_timer > 0.0:
			flee_timer -= delta
			vel = vel.move_toward(vel.normalized() * 90.0, delta * 40.0)
		else:
			vel = vel.rotated(sin(t * 0.35) * 0.25 * delta)
			vel = vel.move_toward(vel.normalized() * 22.0, delta * 10.0)
		position += vel * delta
		rotation = lerpf(rotation, vel.angle() + PI / 2.0, delta * 2.0)   # sprite points up
		position.y += sin(t * 1.4) * 0.25
		if position.x < 100.0 or position.x > 15900.0:
			vel.x = -vel.x
		if position.y < 100.0 or position.y > 11900.0:
			vel.y = -vel.y

	func take_damage(amount: int) -> bool:
		hp -= amount
		flee_timer = 8.0
		AudioSys.play_at("whale_call", global_position, -4.0)
		EventBus.notify("%s strikes back at your steel." % str(def.get("name", "Whale")), "info")
		return hp <= 0

	func kill() -> void:
		AudioSys.play_at("splash", global_position, -4.0)
		EventBus.notify("The great %s is down!" % str(def.get("name", "whale")), "good")
		if manager != null:
			manager.remove_whale(self)
		queue_free()
