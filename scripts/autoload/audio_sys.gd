extends Node
## AudioSys — procedurally-loaded WAV sfx + layered ambience that follows
## weather, location and game mode. No music: the world is the soundtrack.

var _sfx_cache: Dictionary = {}
var _ambience: Dictionary = {}
var _targets: Dictionary = {}
var master_volume: float = 1.0

const SFX_DIR := "res://assets/sfx/"

func _ready() -> void:
	for name in ["ocean_loop", "wind_loop", "rain_loop", "underwater_loop", "port_loop", "tavern_loop"]:
		var p := AudioStreamPlayer.new()
		p.name = "amb_" + name
		p.stream = _load_wav(name, true)
		p.volume_db = -60.0
		p.bus = "Master"
		add_child(p)
		_ambience[name] = p
		_targets[name] = 0.0
	if _ambience.has("ocean_loop"):
		_ambience["ocean_loop"].play()
	for name in ["wind_loop", "rain_loop", "underwater_loop", "port_loop", "tavern_loop"]:
		_ambience[name].play()

func _process(delta: float) -> void:
	var mode = GameState.mode
	var region: Dictionary = Data.region_at(GameState.ship_pos)
	var w: String = TimeSys.get_weather(region.get("id", "emerald_shallows"))
	var daylight = TimeSys.daylight()

	# default targets
	for k in _targets:
		_targets[k] = 0.0

	match mode:
		"sail":
			_targets["ocean_loop"] = -8.0 if w != "storm" else -4.0
			_targets["wind_loop"] = -14.0 + TimeSys.wind_strength * 6.0
			if w == "rain" or w == "storm":
				_targets["rain_loop"] = -10.0 if w == "rain" else -16.0
			if TimeSys.is_night():
				_targets["ocean_loop"] -= 3.0
		"island":
			_targets["port_loop"] = -12.0
			_targets["ocean_loop"] = -20.0
			_targets["wind_loop"] = -26.0
		"dive":
			_targets["underwater_loop"] = -6.0
		"tavern":
			_targets["tavern_loop"] = -10.0
			_targets["port_loop"] = -24.0
	if mode == "island" and GameState.docked_at != "":
		var isl = Data.get_island(GameState.docked_at)
		if isl.get("shops", []).has("tavern") and _in_tavern_zone():
			_targets["tavern_loop"] = -12.0
			_targets["port_loop"] = -26.0

	for k in _targets:
		var p: AudioStreamPlayer = _ambience[k]
		var t: float = _targets[k]
		if t <= -55.0:
			p.volume_db = -60.0
		else:
			p.volume_db = lerpf(p.volume_db, t, clampf(delta * 2.0, 0.0, 1.0))

func _in_tavern_zone() -> bool:
	# World sets this hint; default false.
	return get_node_or_null(^"/root/Main/World") != null and get_node(^"/root/Main/World").has_method("in_tavern_zone") \
		and get_node(^"/root/Main/World").in_tavern_zone()

# ------------------------------------------------------------------ sfx

func play(name: String, volume_db = 0.0, pitch_jitter = 0.0) -> void:
	var stream := _load_wav(name, false)
	if stream == null:
		return
	var p := AudioStreamPlayer.new()
	p.stream = stream
	p.volume_db = volume_db
	p.pitch_scale = 1.0 + randf_range(-pitch_jitter, pitch_jitter)
	p.finished.connect(p.queue_free)
	add_child(p)
	p.play()

func play_at(name: String, world_pos: Vector2, volume_db = 0.0, pitch_jitter = 0.0) -> void:
	var stream := _load_wav(name, false)
	if stream == null:
		return
	var p := AudioStreamPlayer2D.new()
	p.stream = stream
	p.volume_db = volume_db
	p.pitch_scale = 1.0 + randf_range(-pitch_jitter, pitch_jitter)
	p.max_distance = 900.0
	p.bus = "Master"
	p.finished.connect(p.queue_free)
	add_child(p)
	p.global_position = world_pos
	p.play()

func _load_wav(name: String, loop: bool) -> AudioStreamWAV:
	var key := name + ("_loop" if loop else "")
	if _sfx_cache.has(key):
		return _sfx_cache[key]
	var path := SFX_DIR + name + ".wav"
	if not FileAccess.file_exists(path):
		push_warning("Missing sfx: " + path)
		return null
	var stream := _read_wav(path)
	if stream == null:
		return null
	if loop:
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		stream.loop_begin = 0
		stream.loop_end = stream.data.size() / 2   # 16-bit mono -> frames
	_sfx_cache[key] = stream
	return stream

func _read_wav(path: String) -> AudioStreamWAV:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return null
	var magic := f.get_buffer(4)
	if magic.get_string_from_ascii() != "RIFF":
		return null
	f.get_buffer(4)                    # file size
	if f.get_buffer(4).get_string_from_ascii() != "WAVE":
		return null
	var fmt_channels := 1
	var fmt_rate := 22050
	var fmt_bits := 16
	var pcm := PackedByteArray()
	while f.get_position() < f.get_length():
		var chunk_id := f.get_buffer(4).get_string_from_ascii()
		var chunk_size := f.get_32()
		if chunk_id == "fmt ":
			var format := f.get_16()
			fmt_channels = f.get_16()
			fmt_rate = f.get_32()
			f.get_32()                  # byte rate
			f.get_16()                  # block align
			fmt_bits = f.get_16()
			if format == 0xFFFF:        # WAVE_FORMAT_EXTENSIBLE skip rest
				f.seek(f.get_position() + chunk_size - 16)
		elif chunk_id == "data":
			pcm = f.get_buffer(chunk_size)
			break
		else:
			f.seek(f.get_position() + chunk_size)
	f.close()
	if pcm.is_empty():
		return null
	var s := AudioStreamWAV.new()
	if fmt_bits == 16:
		s.format = AudioStreamWAV.FORMAT_16_BITS
	elif fmt_bits == 8:
		s.format = AudioStreamWAV.FORMAT_8_BITS
	else:
		s.format = AudioStreamWAV.FORMAT_16_BITS
	s.mix_rate = fmt_rate
	s.stereo = fmt_channels == 2
	s.data = pcm
	return s

func set_master_volume(v: float) -> void:
	master_volume = clampf(v, 0.0, 1.0)
	var bus := AudioServer.get_bus_index("Master")
	if bus >= 0:
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(master_volume, 0.001)))
