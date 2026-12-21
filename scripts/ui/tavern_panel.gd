class_name TavernPanel
extends Control
## TavernPanel — recruits, rumours, rest until morning.

var ui: UIRoot
var island_id := ""
var panel: PanelContainer
var body: VBoxContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("The Tavern", 860, 560, true)
	add_child(panel)

func set_payload(payload: Dictionary) -> void:
	island_id = str(payload.get("island", ""))
	AudioSys.play("door")
	AudioSys.play("page", -8.0)
	_rebuild()
	refresh()

func _rebuild() -> void:
	body = UIKit.body(panel)
	while body.get_child_count() > 2:
		var extra := body.get_child(body.get_child_count() - 1)
		body.remove_child(extra)
		extra.queue_free()
	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("tavern", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)

func refresh() -> void:
	if body == null:
		return
	for c in body.get_children():
		if c is Button and str(c.text).begins_with("Close"):
			continue
		c.queue_free()

	var isl = Data.get_island(island_id)
	body.add_child(UIKit.make_label("Welcome to %s. The room smells of rope-dye and rum." % str(isl.get("name", "the port")), 15, Color("#4a3722")))

	# rest
	var rest_row := HBoxContainer.new()
	rest_row.add_theme_constant_override("separation", 10)
	rest_row.add_child(UIKit.make_label("Rest the crew until dawn:", 15, Color("#4a3722")))
	rest_row.add_child(UIKit.make_label("%d ◉" % (6 * maxi(1, GameState.crew_hired.size())), 15, Color("#8a5a1a")))
	var rest := UIKit.make_button("Sleep", func():
		var cost = GameState.crew_manager.rest_at_tavern()
		if cost > 0:
			AudioSys.play("door")
		refresh(), 110, 14)
	rest_row.add_child(rest)
	body.add_child(rest_row)

	# rumours (first of the day: free rumour)
	body.add_child(UIKit.make_label("Rumours", 16, Color("#8a5a1a")))
	var rumor_btn := UIKit.make_button("Buy a round, hear the talk (%d ◉)" % _rumor_cost(), func():
		_buy_rumor(), 380, 14)
	body.add_child(rumor_btn)

	# recruits
	body.add_child(UIKit.make_label("Souls looking for a berth", 16, Color("#8a5a1a")))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(800, 300)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list)

	var recruits: Array = GameState.crew_manager.available_at(island_id)
	if recruits.is_empty():
		list.add_child(UIKit.make_label("No new faces tonight — try another port.", 15, Color("#4a3722")))
	for c in recruits:
		var row := PanelContainer.new()
		row.add_theme_stylebox_override("panel", _parchment_row())
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 10)
		var name := UIKit.make_label("%s — %s" % [str(c.get("name", "")), str(GameState.crew_manager.role_label(str(c.get("role", ""))))], 15, Color("#2e2418"))
		name.custom_minimum_size = Vector2(300, 0)
		h.add_child(name)
		h.add_child(UIKit.make_label("skill %d" % int(c.get("skill", 0)), 13, Color("#4a3722")))
		h.add_child(UIKit.make_label("wage %d" % int(c.get("wage", 0)), 13, Color("#4a3722")))
		var bonus: Dictionary = c.get("bonus", {})
		var bparts: Array = []
		for k in bonus:
			bparts.append("+%d%% %s" % [int(float(bonus[k]) * 100), str(k).capitalize()])
		h.add_child(UIKit.make_label(", ".join(bparts), 12, Color("#3d6b3d")))
		var cost: int = int(c.get("cost", 0))
		h.add_child(UIKit.make_label("%d ◉" % cost, 14, Color("#8a5a1a")))
		var can = GameState.crew_manager.can_recruit_more()
		var hire := UIKit.make_button("Sign on" if can else "Berths full", func():
			if GameState.crew_manager.hire(str(c.get("id", "")), island_id):
				AudioSys.play("bell")
			refresh(), 120, 14)
		hire.disabled = not can
		h.add_child(hire)
		row.add_child(h)
		list.add_child(row)

	var quote := UIKit.rich(_crew_quote(), 14, Color("#4a3722"))
	quote.custom_minimum_size = Vector2(760, 40)
	body.add_child(quote)

func _parchment_row() -> StyleBox:
	var sb := UIKit._tex_rect("ui_panel_parchment")
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb

func _rumor_cost() -> int:
	return 25 if GameState.day != int(GameState.stats.get("rumor_day", -1)) else 0

func _buy_rumor() -> void:
	var cost := _rumor_cost()
	if cost > 0 and not GameState.spend_money(cost):
		return
	GameState.stats["rumor_day"] = GameState.day
	var pool: Array = GameState.quest_log.rumor_targets()
	if pool.is_empty():
		EventBus.say("Barkeep", "Just this: whales are thick in the Frostwake, and the Navy's edgy.")
		GameState.add_skill_xp("exploration", 4)
	else:
		var m: Dictionary = pool[randi() % pool.size()]
		GameState.maps_found[str(m.get("id", ""))] = true
		GameState.add_item(str(m.get("id", "")), 1)
		EventBus.say("Barkeep", str(m.get("rumour", m.get("desc", "They say there's treasure marked on this scrap..."))))
		EventBus.notify("You tuck away a map scrap: %s" % str(m.get("name", "map")), "good")
		GameState.quest_log.learn_rumor(str(m.get("id", "")), str(m.get("desc", "")))
	refresh()

func _crew_quote() -> String:
	if GameState.crew_hired.is_empty():
		return "\"Nobody's born with a rope in their hand, captain. You learn or you sink.\""
	var id: String = str(GameState.crew_hired[randi() % GameState.crew_hired.size()])
	var c = Data.get_crew(id)
	return "\"%s\"" % str(c.get("quote", c.get("desc", "")))
