class_name CrewPanel
extends Control
## CrewPanel — current roster, roles, wages, morale, dismissal.

var ui: UIRoot
var panel: PanelContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("The Crew", 820, 560)
	add_child(panel)

func on_open() -> void:
	refresh()

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children().slice(2):
		c.queue_free()

	var cap = GameState.crew_manager.capacity_slots()
	body.add_child(UIKit.make_label("Berths %d/%d  ·  Daily wages %d ◉  ·  Morale %d" % [
		GameState.crew_hired.size(), cap, GameState.crew_manager.daily_wage(), int(GameState.morale)], 15, Color("#ffd75e")))
	body.add_child(UIKit.framed_bar(GameState.morale, 100, "ui_fill_gold", 400, 14))

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(760, 400)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 6)
	scroll.add_child(list)

	if GameState.crew_hired.is_empty():
		list.add_child(UIKit.make_label("Just you and the gulls. Hire at taverns [C] opens this roster; recruiting happens at the tavern.", 14, Color("#cfe0ee")))

	for cid in GameState.crew_hired:
		var c = Data.get_crew(str(cid))
		if c.is_empty():
			continue
		var row := PanelContainer.new()
		row.add_theme_stylebox_override("panel", UIKit._tex_rect("ui_panel_dark"))
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		var name := UIKit.make_label("%s — %s" % [str(c.get("name", "")), str(GameState.crew_manager.role_label(str(c.get("role", ""))))], 15)
		name.custom_minimum_size = Vector2(280, 0)
		h.add_child(name)
		h.add_child(UIKit.make_label("skill %d" % int(c.get("skill", 0)), 13, Color("#b9c7d4")))
		h.add_child(UIKit.make_label("wage %d" % int(c.get("wage", 0)), 13, Color("#ffd75e")))
		var bonus: Dictionary = c.get("bonus", {})
		var bparts: Array = []
		for k in bonus:
			bparts.append("+%d%% %s" % [int(float(bonus[k]) * 100), str(k).capitalize()])
		var bl := UIKit.make_label(", ".join(bparts), 12, Color("#8fd6c4"))
		bl.custom_minimum_size = Vector2(210, 0)
		h.add_child(bl)
		var dismiss := UIKit.make_button("Shore leave", func():
			GameState.crew_manager.dismiss(str(c.get("id", "")))
			AudioSys.play("door", -8.0)
			refresh(), 110, 13)
		h.add_child(dismiss)
		row.add_child(h)
		list.add_child(row)

	# bonuses summary
	var sum_parts: Array = []
	for f in ["wind", "turn", "damage", "hull", "trade", "oxygen", "fishing", "repair", "sight", "reload", "morale", "wages"]:
		var v: float = GameState.crew_manager.sum_bonus(f)
		if v != 0.0:
			sum_parts.append("%+d%% %s" % [int(v * 100), f])
	if not sum_parts.is_empty():
		body.add_child(UIKit.make_label("Fleet bonuses: " + " · ".join(sum_parts), 13, Color("#8fd6c4")))

	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("crew", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)
