class_name ShipPanel
extends Control
## ShipPanel — status sheet: stats, cargo, crew capacity, repair summary.

var ui: UIRoot
var panel: PanelContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("The Ship", 740, 520)
	add_child(panel)

func on_open() -> void:
	refresh()

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children().slice(2):
		c.queue_free()

	var def = GameState.get_ship_def()
	body.add_child(UIKit.make_label("%s — %s  (tier %d)" % [str(def.get("name", "")), str(def.get("class", "")), int(def.get("tier", 0))], 18, Color("#ffe9a8")))
	body.add_child(UIKit.rich(str(def.get("desc", "")), 14, Color("#cfe0ee")))

	var stats := [
		["Hull", "%d / %d" % [int(GameState.ship_hp), int(GameState.max_hull())]],
		["Speed", "%d" % int(GameState.ship_stat("speed"))],
		["Turning", "%d °/s" % int(GameState.ship_stat("turn") * 55)],
		["Broadside", "%d damage" % int(GameState.ship_stat("damage"))],
		["Cannons", "%d" % int(def.get("cannons", 0))],
		["Cargo", "%d / %d" % [GameState.cargo_used(), GameState.cargo_capacity()]],
		["Crew", "%d / %d" % [GameState.crew_hired.size(), GameState.crew_manager.capacity_slots()]],
		["Prizes taken", "%d" % GameState.prizes.size()],
	]
	for row in stats:
		var h := HBoxContainer.new()
		var l := UIKit.make_label(str(row[0]), 15, Color("#8fa3b5"))
		l.custom_minimum_size = Vector2(220, 0)
		h.add_child(l)
		h.add_child(UIKit.make_label(str(row[1]), 15, Color("#e8dcc0")))
		body.add_child(h)

	body.add_child(UIKit.framed_bar(GameState.ship_hp, GameState.max_hull(), "ui_fill_red", 480, 18))

	# upgrades fitted
	var ups: Array = []
	for up in Data.upgrades:
		var tier: int = GameState.ship_upgrades.get(up["id"], 0)
		if tier > 0:
			ups.append("%s %d" % [str(up.get("name", up["id"])), tier])
	body.add_child(UIKit.make_label("Fitted: " + (", ".join(ups) if not ups.is_empty() else "stock rig"), 13, Color("#8fd6c4")))

	if GameState.docked_at != "" and Data.get_island(GameState.docked_at).get("shops", []).has("shipyard"):
		body.add_child(UIKit.make_label("At a shipyard you may repair, refit or change command [P].", 13, Color("#ffd75e")))

	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("ship", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)
