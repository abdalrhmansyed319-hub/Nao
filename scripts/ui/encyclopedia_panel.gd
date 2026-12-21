class_name EncyclopediaPanel
extends Control
## EncyclopediaPanel — fish species grid, marine creature log, discoveries.

var ui: UIRoot
var panel: PanelContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("Field Book", 860, 580, true)
	add_child(panel)

func on_open() -> void:
	refresh()

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children().slice(2):
		c.queue_free()

	var head := UIKit.make_label("Species %d/%d   ·   Isles charted %d/%d   ·   Creatures seen %d" % [
		GameState.fish_logged.size(), Data.fish.size(),
		GameState.locations_discovered.size(), Data.islands.size(),
		GameState.creatures_logged.size()], 15, Color("#8a5a1a"))
	body.add_child(head)

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(800, 430)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = 11
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	scroll.add_child(grid)

	for f in Data.fish:
		var id: String = str(f.get("id", ""))
		var logged: bool = GameState.fish_logged.has(id)
		var icon := "fish_" + id
		if not Art.has(icon):
			icon = "hud_fish"
		var entry: Dictionary = GameState.fish_logged.get(id, {})
		var tip: String
		if logged:
			tip = "%s — %d caught, best %.1f cm\n%s" % [str(f.get("name", id)), int(entry.get("count", 0)), float(entry.get("biggest", 0.0)), str(f.get("desc", ""))]
		else:
			tip = "??? — not yet logged"
		var s := UIKit.slot(icon if logged else "", -1, tip)
		if not logged:
			var q := UIKit.make_label("?", 16, Color("#6a6050"))
			q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			s.add_child(q)
		grid.add_child(s)

	# creature log
	body.add_child(UIKit.make_label("Marine & monster encounters", 14, Color("#8a5a1a")))
	var cparts: Array = []
	for cid in GameState.creatures_logged:
		cparts.append(str(cid).replace("_", " ").capitalize())
	body.add_child(UIKit.make_label(", ".join(cparts) if not cparts.is_empty() else "— nothing logged yet —", 13, Color("#4a3722")))

	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("encyclopedia", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)
