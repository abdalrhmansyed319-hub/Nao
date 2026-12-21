class_name NPC
extends Node2D
## Island NPC: idle wander, look at player, dialogue bubbles via EventBus.

var npc_name := "Villager"
var role := "villager"          # villager|harbormaster|shop|captain|crew
var island_id := ""
var sprite: AnimatedSprite2D
var home := Vector2.ZERO
var wander_target := Vector2.ZERO
var wander_timer := 0.0
var walk_speed := 28.0
var facing := "down"
var talk_timer := 0.0
var lines: Array = []
var dialogue_kind := ""         # "" | shop | talk | recruit | rumor
var dialogue_payload := {}

func _ready() -> void:
	z_index = 0
	add_to_group("npcs")
	home = position
	_build_visual()
	_pick_wander()

func _build_visual() -> void:
	sprite = AnimatedSprite2D.new()
	var sheet_name := role
	if not Art.has(sheet_name):
		sheet_name = "npc_a"
	if Art.has(sheet_name):
		var sheet := Art.tex(sheet_name)
		var frames := SpriteFrames.new()
		var rows := ["down", "up", "right", "left"]
		for r in range(4):
			frames.add_animation(rows[r])
			frames.set_animation_speed(rows[r], 7.0)
			frames.set_animation_loop(rows[r], true)
			for f in range(4):
				var img := sheet.get_image().get_region(Rect2i(f * 16, r * 22, 16, 22))
				frames.add_frame(rows[r], ImageTexture.create_from_image(img))
		sprite.sprite_frames = frames
		sprite.scale = Vector2(1.5, 1.5)
		add_child(sprite)
		sprite.play("down")
	else:
		var s := Sprite2D.new()
		s.texture = Art.tex("prop_barrel")
		add_child(s)

func _pick_wander() -> void:
	wander_timer = randf_range(1.5, 5.0)
	var a := randf() * TAU
	var r := randf_range(20.0, 70.0)
	wander_target = home + Vector2(cos(a), sin(a)) * r

func _physics_process(delta: float) -> void:
	wander_timer -= delta
	if wander_timer <= 0.0:
		_pick_wander()
	var to := wander_target - position
	if to.length() > 6.0 and talk_timer <= 0.0:
		var step := to.normalized() * walk_speed * delta
		var prev := position
		position += step
		var isl = get_meta("island", null)
		if isl != null and isl.has_method("is_walkable_world") and not isl.is_walkable_world(global_position):
			position = prev
			_pick_wander()
		if absf(step.x) > absf(step.y):
			facing = "right" if step.x > 0 else "left"
		else:
			facing = "down" if step.y > 0 else "up"
	elif talk_timer > 0.0:
		talk_timer -= delta
	if sprite != null and sprite.sprite_frames != null and sprite.sprite_frames.has_animation(facing):
		if position.distance_to(wander_target) > 6.0 and talk_timer <= 0.0:
			sprite.play(facing)
		else:
			sprite.stop()
			sprite.set_frame_and_progress(0, 0.0)

func face_point(world_pos: Vector2) -> void:
	var to := world_pos - global_position
	if absf(to.x) > absf(to.y):
		facing = "right" if to.x > 0 else "left"
	else:
		facing = "down" if to.y > 0 else "up"
	if sprite != null and sprite.sprite_frames != null and sprite.sprite_frames.has_animation(facing):
		sprite.play(facing)
		sprite.stop()
		sprite.set_frame_and_progress(0, 0.0)

func greet(player_pos: Vector2) -> void:
	face_point(player_pos)
	talk_timer = 2.0
	var line := str(lines[randi() % lines.size()]) if lines.size() > 0 else "..."
	EventBus.say(npc_name, line)
