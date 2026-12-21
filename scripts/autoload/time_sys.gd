extends Node
## TimeSys — clock, day/night, seasons, per-region weather and the wind model.

const SECONDS_PER_GAME_MINUTE := 0.25   # 1 real second = 4 game minutes -> 6 min days
const NIGHT_START := 20                 # hour >= 20 or < 6 is night
const DAWN_HOUR := 6

var total_minutes: float = 8.0 * 60.0   # start at 08:00 day 1
var weather: Dictionary = {}            # region_id -> "clear"|"cloudy"|"rain"|"storm"|"fog"
var weather_timer: Dictionary = {}      # region_id -> seconds until next check
var wind_angle: float = -PI * 0.25
var wind_strength: float = 0.85
var wind_target_angle: float = -PI * 0.25
var _last_hour := -1
var _last_day := -1
var _last_season := -1
var _phase_is_night := false

func _ready() -> void:
	for rid in Data.regions:
		weather[rid] = _seed_weather(rid)
		weather_timer[rid] = randf_range(20.0, 50.0)

func _seed_weather(rid: String) -> String:
	var bias: Dictionary = Data.regions[rid].get("weather_bias", {"clear": 1})
	return _weighted_pick(bias)

func _process(delta: float) -> void:
	total_minutes += delta / SECONDS_PER_GAME_MINUTE
	GameState.play_seconds += delta
	var day := get_day()
	var hour := get_hour()
	var minute := int(total_minutes) % 60

	# day rollover
	if day != _last_day:
		if _last_day != -1:
			_last_day = day
			GameState.day = day
			EventBus.notify("Day %d dawns over the endless sea." % day, "info")
		else:
			_last_day = day
			GameState.day = day
		for rid in Data.regions:
			weather_timer[rid] = 0.0

	# season change
	var season := get_season_index()
	if season != _last_season:
		_last_season = season
		EventBus.season_changed.emit(Data.seasons[season]["id"])

	# clock tick (throttled to minute changes)
	if hour != _last_hour or minute != int(total_minutes) % 60:
		_last_hour = hour
		EventBus.time_changed.emit(day, hour, minute)

	# phase (night/day) transitions
	var is_night := is_night()
	if is_night != _phase_is_night:
		_phase_is_night = is_night
		EventBus.phase_changed.emit(is_night)

	_update_weather(delta)
	_update_wind(delta)

# ------------------------------------------------------------------ clock

func get_day() -> int:
	return int(total_minutes / (24.0 * 60.0)) + 1

func get_hour() -> int:
	return int(total_minutes / 60.0) % 24

func get_minute() -> int:
	return int(total_minutes) % 60

func is_night() -> bool:
	var h := get_hour()
	return h >= NIGHT_START or h < DAWN_HOUR

func get_season_index() -> int:
	var days_per_season := 8
	return (int((get_day() - 1) / days_per_season)) % Data.seasons.size()

func get_season() -> Dictionary:
	return Data.seasons[get_season_index()]

func clock_text() -> String:
	return "%02d:%02d" % [get_hour(), get_minute()]

func day_frac() -> float:
	# 0..1 through the current day (0 = midnight)
	return fposmod(total_minutes, 24.0 * 60.0) / (24.0 * 60.0)

func daylight() -> float:
	## 0 at deep night, 1 at midday. Smooth cosine curve.
	var f := day_frac()
	# daylight between 06:00 (0.25) and 20:00 (0.833)
	var start := DAWN_HOUR / 24.0
	var end := NIGHT_START / 24.0
	if f < start or f > end:
		return 0.0
	var t := (f - start) / (end - start)
	return clampf(sin(t * PI), 0.0, 1.0)

func time_until(hour_target: int) -> float:
	## Real seconds until the next occurrence of a game hour.
	var now := total_minutes
	var target: float = floorf(now / (24.0 * 60.0)) * 24.0 * 60.0 + float(hour_target) * 60.0
	if target <= now:
		target += 24.0 * 60.0
	return (target - now) * SECONDS_PER_GAME_MINUTE

func advance_minutes(minutes: float) -> void:
	total_minutes += minutes
	EventBus.time_changed.emit(get_day(), get_hour(), get_minute())

# ------------------------------------------------------------------ weather

func get_weather(region_id: String) -> String:
	return weather.get(region_id, "clear")

func _update_weather(delta: float) -> void:
	for rid in Data.regions:
		weather_timer[rid] = float(weather_timer[rid]) - delta
		if weather_timer[rid] <= 0.0:
			weather_timer[rid] = randf_range(35.0, 90.0)
			weather[rid] = _next_weather(rid)
			if GameState.ship_pos != null and Data.region_at(GameState.ship_pos)["id"] == rid:
				EventBus.weather_changed.emit(rid, weather[rid])

func _next_weather(rid: String) -> String:
	var bias: Dictionary = Data.regions[rid].get("weather_bias", {"clear": 1}).duplicate(true)
	# season shift
	var season_shift: Dictionary = get_season().get("weather_shift", {})
	for k in season_shift:
		bias[k] = int(bias.get(k, 0)) + int(season_shift[k])
	# soften transitions: keep current weather somewhat sticky
	var cur: String = weather.get(rid, "clear")
	bias[cur] = int(bias.get(cur, 0)) + 3
	return _weighted_pick(bias)

func _weighted_pick(bias: Dictionary) -> String:
	var total := 0
	for k in bias:
		total += int(bias[k])
	if total <= 0:
		return "clear"
	var r := randi() % total
	for k in bias:
		r -= int(bias[k])
		if r < 0:
			return k
	return "clear"

# ------------------------------------------------------------------ wind

func _update_wind(delta: float) -> void:
	# wind slowly veers; storms whip it harder
	if absf(wind_angle - wind_target_angle) < 0.05:
		wind_target_angle = wind_angle + randf_range(-1.1, 1.1)
	wind_angle = lerp_angle(wind_angle, wind_target_angle, delta * 0.08)
	var region: Dictionary = Data.region_at(GameState.ship_pos)
	var w: String = weather.get(region.get("id", "emerald_shallows"), "clear")
	var target_strength := 0.85
	match w:
		"storm": target_strength = 1.7
		"rain": target_strength = 1.1
		"fog": target_strength = 0.45
		"cloudy": target_strength = 0.75
		_: target_strength = 0.9
	# season influence
	var season_mult := 1.0
	var season_id: String = get_season()["id"]
	if season_id == "monsoon":
		season_mult = 1.25
	elif season_id == "longnight":
		season_mult = 1.1
	wind_strength = lerpf(wind_strength, target_strength * season_mult, delta * 0.3)

func wind_dir() -> Vector2:
	return Vector2(cos(wind_angle), sin(wind_angle))

func wind_at(pos: Vector2) -> Dictionary:
	## Wind with local weather modifiers for a world position.
	var region: Dictionary = Data.region_at(pos)
	var w: String = weather.get(region["id"], "clear")
	var strength := wind_strength
	match w:
		"storm": strength = maxf(strength, 1.6)
		"fog": strength = minf(strength, 0.5)
	return {"dir": wind_dir(), "strength": strength, "weather": w, "region": region}

func weather_badness(w: String) -> float:
	match w:
		"storm": return 1.0
		"rain": return 0.5
		"fog": return 0.6
		"cloudy": return 0.2
	return 0.0

# ------------------------------------------------------------------ save

func to_dict() -> Dictionary:
	return {
		"total_minutes": total_minutes,
		"weather": weather.duplicate(true),
		"wind_angle": wind_angle,
		"wind_strength": wind_strength,
		"wind_target_angle": wind_target_angle,
	}

func from_dict(d: Dictionary) -> void:
	total_minutes = float(d.get("total_minutes", 8.0 * 60.0))
	weather = d.get("weather", {}).duplicate(true) if d.get("weather", {}) is Dictionary else {}
	for rid in Data.regions:
		if not weather.has(rid):
			weather[rid] = "clear"
	wind_angle = float(d.get("wind_angle", -PI * 0.25))
	wind_strength = float(d.get("wind_strength", 0.85))
	wind_target_angle = float(d.get("wind_target_angle", wind_angle))
	_last_hour = -1
	_last_day = -1
	_last_season = -1
	_phase_is_night = is_night()
