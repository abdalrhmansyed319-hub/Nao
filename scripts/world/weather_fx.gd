class_name WeatherFX
extends CanvasLayer
## Fullscreen weather & time-of-day overlays: rain, fog, lightning, snow.

var rain: Line2D
var fog_rect: ColorRect
var night_rect: ColorRect
var flash_rect: ColorRect
var snow: Line2D
var drops: Array = []
var snowflakes: Array = []
var lightning_timer := 6.0
var layer_z := 5

func _ready() -> void:
	layer = 5
	# night tint
	night_rect = ColorRect.new()
	night_rect.color = Color(0.04, 0.06, 0.16, 0.0)
	night_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	night_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(night_rect)
	# fog
	fog_rect = ColorRect.new()
	fog_rect.color = Color(0.78, 0.84, 0.86, 0.0)
	fog_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	fog_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(fog_rect)
	# rain layer
	rain = Line2D.new()
	rain.width = 1.0
	rain.default_color = Color(0.65, 0.78, 0.9, 0.0)
	rain.joint_mode = Line2D.LINE_JOINT_ROUND
	add_child(rain)
	# snow
	snow = Line2D.new()
	snow.width = 2.0
	snow.default_color = Color(1, 1, 1, 0.0)
	add_child(snow)
	for i in range(90):
		drops.append({
			"pos": Vector2(randf() * 1280.0, randf() * 720.0),
			"len": randf_range(10.0, 22.0),
			"spd": randf_range(700.0, 1100.0),
		})
	for i in range(70):
		snowflakes.append({
			"pos": Vector2(randf() * 1280.0, randf() * 720.0),
			"spd": randf_range(40.0, 90.0),
			"sway": randf() * TAU,
		})
	# lightning flash (on top)
	flash_rect = ColorRect.new()
	flash_rect.color = Color(1, 1, 1, 0.0)
	flash_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(flash_rect)

func _process(delta: float) -> void:
	var region: Dictionary = Data.region_at(GameState.ship_pos)
	var region_id: String = region.get("id", "")
	var weather: String = TimeSys.get_weather(region_id)
	var night: float = 1.0 - TimeSys.daylight()
	var vp := Vector2(1280.0, 720.0)
	if get_viewport() != null:
		vp = get_viewport().get_visible_rect().size

	# night tint
	var night_alpha := clampf(night * 0.55, 0.0, 0.55)
	# deeper in abyssal region
	if region_id == "abyssal_deep":
		night_alpha = maxf(night_alpha, 0.45)
	night_rect.color = Color(0.05, 0.07, 0.18, night_alpha)

	# fog
	var fog_alpha := 0.0
	if weather == "fog":
		fog_alpha = 0.42
	elif weather == "rain":
		fog_alpha = 0.10
	fog_rect.color.a = lerpf(fog_rect.color.a, fog_alpha, clampf(delta * 1.5, 0.0, 1.0))

	# rain
	var rain_alpha := 0.0
	if weather in ["rain", "storm"]:
		rain_alpha = 0.55 if weather == "rain" else 0.8
	rain.default_color.a = lerpf(rain.default_color.a, rain_alpha, clampf(delta * 3.0, 0.0, 1.0))
	if rain.default_color.a > 0.02:
		var pts := PackedVector2Array()
		for d in drops:
			d["pos"] += Vector2(-0.35, 1.0) * float(d["spd"]) * delta
			if d["pos"].y > vp.y + 20.0:
				d["pos"] = Vector2(randf() * vp.x, -20.0)
			if d["pos"].x < -20.0:
				d["pos"].x = vp.x + 10.0
			var p: Vector2 = d["pos"]
			pts.append(p)
			pts.append(p + Vector2(-0.35, 1.0).normalized() * float(d["len"]))
		rain.points = pts

	# snow only in arctic (frostwake) even when "clear"
	var is_arctic: bool = region.get("biome", "") == "arctic" or region_id == "frostwake"
	var snow_alpha := 0.0
	if is_arctic and weather in ["clear", "cloudy", "rain", "fog", "storm"]:
		snow_alpha = 0.7 if weather != "storm" else 0.9
	snow.default_color.a = lerpf(snow.default_color.a, snow_alpha, clampf(delta * 2.0, 0.0, 1.0))
	if snow.default_color.a > 0.02:
		var pts := PackedVector2Array()
		for f in snowflakes:
			f["sway"] += delta * 2.0
			f["pos"] += Vector2(sin(float(f["sway"])) * 22.0, float(f["spd"])) * delta
			if f["pos"].y > vp.y + 10.0:
				f["pos"] = Vector2(randf() * vp.x, -10.0)
			var p: Vector2 = f["pos"]
			pts.append(p + Vector2(-2, -2))
			pts.append(p + Vector2(2, 2))
			pts.append(p + Vector2(-2, 2))
			pts.append(p + Vector2(2, -2))
		snow.points = pts

	# lightning during storms
	var flash := 0.0
	if weather == "storm":
		lightning_timer -= delta
		if lightning_timer <= 0.0:
			lightning_timer = randf_range(4.0, 12.0)
			flash = 0.55
			AudioSys.play("thunder", -4.0, 0.1)
	if flash_rect.color.a > 0.0:
		flash_rect.color.a = maxf(0.0, flash_rect.color.a - delta * 3.0)
	if flash > 0.0:
		flash_rect.color.a = flash
