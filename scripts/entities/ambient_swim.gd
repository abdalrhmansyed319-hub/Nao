extends Node2D
## Ambient creature behaviour: gentle wander + wiggle. Attached by WildlifeManager.

var t := 0.0

func _process(delta: float) -> void:
	t += delta
	var vel: Vector2 = get_meta("vel", Vector2.RIGHT * 20.0)
	vel = vel.rotated(sin(t * 0.6) * 0.4 * delta)
	set_meta("vel", vel)
	position += vel * delta
	rotation = vel.angle()
	if get_meta("is_bird", false):
		position.y += sin(t * 4.0) * 0.35
