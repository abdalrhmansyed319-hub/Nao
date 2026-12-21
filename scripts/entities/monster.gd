class_name Monster
extends Node2D
## Sea monsters: fog serpent & kraken encounters. Approach, strike, die.

var def: Dictionary
var hp: int
var max_hp: int
var state := "lurk"        # lurk|approach|strike|flee|dead
var t := 0.0
var attack_timer := 2.0
var sprite: Sprite2D
var world: Node2D
var segments: Array = []
var target_pos := Vector2.ZERO

func setup(monster_def: Dictionary, world_node: Node2D, spawn_pos: Vector2) -> void:
	def = monster_def
	world = world_node
	max_hp = int(def.get("hp", 300))
	hp = max_hp
	position = spawn_pos
	target_pos = spawn_pos

const SPRITE_OVERRIDES := {
	"fog_serpent": "serpent_head",
	"cinder_leviathan": "serpent_head",
	"abyss_maw": "kraken_maw",
}

func _ready() -> void:
	z_index = 3
	add_to_group("monsters")
	sprite = Sprite2D.new()
	var sname := str(def.get("sprite", ""))
	if sname == "" or not Art.has(sname):
		sname = str(SPRITE_OVERRIDES.get(str(def.get("id", "")), "serpent_head"))
	if not Art.has(sname):
		sname = "serpent_head"
	sprite.texture = Art.tex(sname)
	sprite.scale = Vector2(float(def.get("size", 100.0)) / 80.0, float(def.get("size", 100.0)) / 80.0)
	add_child(sprite)
	# trailing segments for the serpent
	if str(def.get("id", "")) == "fog_serpent":
		for i in range(6):
			var seg := Sprite2D.new()
			seg.texture = Art.tex("serpent_seg")
			seg.z_index = 2
			add_child(seg)
			segments.append(seg)
	AudioSys.play_at("roar", global_position, -4.0)
	EventBus.notify("The %s breaks the surface!" % str(def.get("name", "beast")), "bad")

func _process(delta: float) -> void:
	t += delta
	var player_pos := _player_pos()
	if player_pos == Vector2.INF:
		return
	match state:
		"lurk":
			position = position.lerp(target_pos, delta * 0.8)
			if t > 1.4:
				state = "approach"
		"approach":
			var to := player_pos - position
			position += to.normalized() * delta * float(def.get("speed", 90.0)) * 0.55
			sprite.rotation = lerpf(sprite.rotation, to.angle() + PI / 2.0, delta * 3.0)
			attack_timer -= delta
			if to.length() < 130.0 and attack_timer <= 0.0:
				state = "strike"
				attack_timer = 0.5
			if to.length() > 900.0:
				state = "flee"
		"strike":
			sprite.scale = Vector2(1.25, 1.25) if int(t * 10.0) % 2 == 0 else Vector2.ONE
			var ps := _player_ship()
			if ps != null:
				ps.take_damage(int(def.get("damage", 12)), "monster")
				AudioSys.play_at("splash", global_position, -4.0)
			state = "approach"
			attack_timer = randf_range(2.4, 3.6)
		"flee":
			var away := position - player_pos
			position += away.normalized() * delta * 90.0
			if away.length() > 1100.0:
				die(false)
	# segment trailing
	for i in range(segments.size()):
		var seg: Sprite2D = segments[i]
		var back := position - (player_pos - position).normalized() * (26.0 * (i + 1))
		seg.position = (back - position).rotated(-sprite.rotation)
		seg.rotation = 0.0
		seg.visible = state != "flee" or i < 3

func take_damage(amount: int) -> void:
	hp -= amount
	sprite.modulate = Color(1, 0.6, 0.6)
	var tw := create_tween()
	tw.tween_property(sprite, "modulate", Color.WHITE, 0.25)
	if hp <= 0:
		die(true)

func die(by_player: bool) -> void:
	state = "dead"
	AudioSys.play_at("splash", global_position, -6.0)
	EventBus.notify("The %s slides beneath the waves!" % str(def.get("name", "beast")), "good" if by_player else "info")
	if by_player:
		EventBus.monster_defeated.emit(str(def.get("id", "")))
		GameState.encyclopedia.log_monster(str(def.get("id", "")))
		GameState.quest_log.on_event("kill_monster", {"monster": str(def.get("id", ""))})
		for drop in def.get("drops", []):
			GameState.add_item(str(drop), 1)
			EventBus.notify("+ %s" % Data.item_name(str(drop)), "good")
		GameState.add_rep(12, 10, 0)
		GameState.add_skill_xp("combat", 60)
	queue_free()

func _player_pos() -> Vector2:
	var ps := _player_ship()
	if ps != null:
		return ps.global_position
	return Vector2.INF

func _player_ship() -> Ship:
	var root := get_tree().current_scene
	if root != null:
		for s in root.get_tree().get_nodes_in_group("ships"):
			if s is Ship and s.is_player:
				return s
	return null
