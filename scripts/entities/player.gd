class_name Player
extends CharacterBody2D
## Captain on foot (island / dive modes). Movement is clamped to walkable
## polygons by the World; physics handles buildings & NPCs only.

var speed := 96.0
var facing := "down"
var anim_frame := 0.0
var anim_timer := 0.0
var sprite: AnimatedSprite2D
var in_water := false     # swimming (dive mode)
var tool_sprite: Sprite2D

func _ready() -> void:
	collision_layer = 3
	collision_mask = 8       # buildings only; land handled by walkable clamp
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 7.0
	shape.shape = circle
	add_child(shape)
	_build_visual()

func _build_visual() -> void:
	sprite = AnimatedSprite2D.new()
	if Art.has("captain"):
		var sheet := Art.tex("captain")
		var frames := SpriteFrames.new()
		var row_names := ["down", "up", "right", "left"]
		var cell_w := 16
		var cell_h := 22
		for r in range(4):
			var anim: String = row_names[r]
			frames.add_animation(anim)
			frames.set_animation_speed(anim, 7.0)
			frames.set_animation_loop(anim, true)
			for f in range(4):
				var img := sheet.get_image().get_region(Rect2i(f * cell_w, r * cell_h, cell_w, cell_h))
				var tex := ImageTexture.create_from_image(img)
				frames.add_frame(anim, tex)
		sprite.sprite_frames = frames
		sprite.scale = Vector2(1.6, 1.6)
	else:
		# fallback: a simple marker
		var s := Sprite2D.new()
		s.texture = Art.tex("prop_barrel")
		s.position = Vector2(0, -8)
		add_child(s)
		return
	add_child(sprite)
	sprite.play("down")

func set_costume(kind: String) -> void:
	## swap to another character sheet ("npc_a".."npc_f", "captain")
	var sheet_name := kind
	if Art.has(sheet_name):
		var sheet := Art.tex(sheet_name)
		var frames := SpriteFrames.new()
		var row_names := ["down", "up", "right", "left"]
		for r in range(4):
			frames.add_animation(row_names[r])
			frames.set_animation_speed(row_names[r], 7.0)
			frames.set_animation_loop(row_names[r], true)
			for f in range(4):
				var img := sheet.get_image().get_region(Rect2i(f * 16, r * 22, 16, 22))
				frames.add_frame(row_names[r], ImageTexture.create_from_image(img))
		sprite.sprite_frames = frames

func _physics_process(delta: float) -> void:
	var dir := Vector2.ZERO
	if Input.is_action_pressed("move_up"):
		dir.y -= 1.0
	if Input.is_action_pressed("move_down"):
		dir.y += 1.0
	if Input.is_action_pressed("move_left"):
		dir.x -= 1.0
	if Input.is_action_pressed("move_right"):
		dir.x += 1.0
	var moving := dir.length() > 0.0
	if moving:
		dir = dir.normalized()
		velocity = dir * speed
	else:
		velocity = Vector2.ZERO
	move_and_slide()
	_update_facing(dir, moving, delta)

func _update_facing(dir: Vector2, moving: bool, delta: float) -> void:
	if moving:
		if absf(dir.x) > absf(dir.y):
			facing = "right" if dir.x > 0 else "left"
		else:
			facing = "down" if dir.y > 0 else "up"
	if sprite != null and sprite.sprite_frames != null:
		if moving:
			if sprite.sprite_frames.has_animation(facing):
				sprite.play(facing)
			anim_timer += delta
			if anim_timer > 0.12:
				anim_timer = 0.0
				anim_frame = fmod(anim_frame + 1.0, 4.0)
		else:
			sprite.stop()
			if sprite.sprite_frames.has_animation(facing):
				sprite.set_frame_and_progress(0, 0.0)
