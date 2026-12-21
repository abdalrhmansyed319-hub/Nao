class_name MapPanel
extends Control
## MapPanel — drawn world chart: islands, player, dig spots, dive sites.

var ui: UIRoot
var panel: PanelContainer
var chart: Control

const WORLD := Vector2(16000, 12000)
const MAP_SIZE := Vector2(760, 540)

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("The Chart", 840, 620, true)
	add_child(panel)

func on_open() -> void:
	refresh()

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children():
		if c is Control and c != null and (c is Button and str((c as Button).text).begins_with("Close")):
			continue
		# rebuild simple: clear everything except title/divider (first 2 children)
	for c in body.get_children().slice(2):
		c.queue_free()

	chart = Control.new()
	chart.custom_minimum_size = MAP_SIZE
	chart.draw.connect(_draw_chart)
	chart.clip_contents = true
	body.add_child(chart)

	var legend := UIKit.make_label("◆ you    ● island    ▲ dive site    ✦ dig spot (map in hand)    — undiscovered waters stay blank", 13, Color("#4a3722"))
	body.add_child(legend)
	var hint := UIKit.make_label("Discovered: %d/%d isles · %d dig maps held" % [GameState.locations_discovered.size(), Data.islands.size(), GameState.maps_found.size()], 13, Color("#4a3722"))
	body.add_child(hint)
	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("map", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)
	if chart != null:
		chart.queue_redraw()

func _to_map(world_pos: Vector2) -> Vector2:
	return Vector2(world_pos.x / WORLD.x, world_pos.y / WORLD.y) * MAP_SIZE

func _draw_chart() -> void:
	if chart == null:
		return
	var bg := Art.tex("ui_map_bg")
	if bg != null:
		chart.draw_texture_rect(bg, Rect2(Vector2.ZERO, MAP_SIZE), false)
	# sea tone
	chart.draw_rect(Rect2(Vector2.ZERO, MAP_SIZE), Color(0.16, 0.34, 0.42, 0.35), true)

	# dive sites
	for site in Data.dive_sites:
		var p := _to_map(Vector2(site["pos"][0], site["pos"][1]))
		chart.draw_circle(p, 4, Color("#5fd0e0"))
		chart.draw_string(ThemeDB.fallback_font, p + Vector2(6, -4), str(site.get("id", "")).replace("_", " "), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color("#2e5a66"))

	# islands
	for isl in Data.islands:
		var discovered: bool = GameState.locations_discovered.has(str(isl.get("id", "")))
		var p := _to_map(Vector2(isl["pos"][0], isl["pos"][1]))
		var r: float = clampf(float(isl.get("size", 400)) / WORLD.x * MAP_SIZE.x * 1.6, 5.0, 16.0)
		if discovered:
			chart.draw_circle(p, r, Color("#6b5b3a"))
			chart.draw_circle(p, r * 0.7, Color("#87a05e"))
			var font := ThemeDB.fallback_font
			chart.draw_string(font, p + Vector2(r + 4, 4), str(isl.get("name", "")), HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("#3a2e1c"))
		else:
			chart.draw_circle(p, r * 0.6, Color(0.3, 0.34, 0.34, 0.5))

	# treasure dig spots (only when the map is in hand)
	for m in Data.treasure_maps:
		if GameState.maps_found.has(str(m.get("id", ""))) and not GameState.treasures_dug.has(str(m.get("id", ""))):
			var p := _to_map(Vector2(m["dig"][0], m["dig"][1]))
			chart.draw_string(ThemeDB.fallback_font, p + Vector2(-4, -6), "✦", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#c8a020"))

	# player
	var pp := _to_map(GameState.ship_pos)
	chart.draw_circle(pp, 6, Color("#ff4f4f"))
	chart.draw_circle(pp, 3, Color.WHITE)
	# compass
	chart.draw_string(ThemeDB.fallback_font, Vector2(MAP_SIZE.x - 60, 24), "N ↑", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#4a3722"))
