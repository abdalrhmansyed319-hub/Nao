class_name HUD
extends Control
## HUD — persistent overlay: clock, money, hull, prompt, toasts, quests, dialogue.

var money_label: Label
var clock_label: Label
var day_label: Label
var weather_label: HBoxContainer
var region_label: Label
var hull_bar: Control
var hull_text: Label
var speed_bar: Control
var cargo_label: Label
var crew_label: Label
var prompt_label: Label
var title_label: Label
var toast_box: VBoxContainer
var quest_box: VBoxContainer
var dialog_panel: PanelContainer
var dialog_name: Label
var dialog_text: Label
var dialog_timer := 0.0
var anchor_label: Label
var oxygen_box: HBoxContainer

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_top_left()
	_build_bottom()
	_build_toasts()
	_build_quests()
	_build_dialog()

	EventBus.notification.connect(_on_notify)
	EventBus.dialogue_request.connect(_on_say)
	EventBus.interact_prompt.connect(_on_prompt)
	EventBus.hull_changed.connect(_on_hull)
	EventBus.money_changed.connect(_on_money)
	EventBus.mode_changed.connect(func(_m): _refresh_static())
	EventBus.dock_changed.connect(func(_d, _a): _refresh_static())
	EventBus.save_loaded.connect(func(_s): _refresh_all())
	_refresh_all()

func _build_top_left() -> void:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UIKit._tex_rect("ui_panel_dark"))
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	panel.add_child(v)

	money_label = UIKit.make_label("◉ 120", 18, Color("#ffd75e"))
	v.add_child(money_label)
	clock_label = UIKit.make_label("06:00", 15)
	v.add_child(clock_label)
	day_label = UIKit.make_label("Day 1 — Season of Wanderlust", 13, Color("#b9c7d4"))
	v.add_child(day_label)
	weather_label = UIKit.icon_label("weather_clear", "Clear", 13)
	v.add_child(weather_label)
	region_label = UIKit.make_label("The Emerald Shallows", 13, Color("#8fd6c4"))
	v.add_child(region_label)
	crew_label = UIKit.make_label("Crew 1/2 · Morale 70", 13, Color("#d8c9a8"))
	v.add_child(crew_label)

	panel.position = Vector2(12, 12)
	panel.size = Vector2(250, 150)
	add_child(panel)

	# title card (top center, fades)
	title_label = UIKit.make_label("", 20, Color("#ffe9a8"))
	title_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	title_label.position.y = 14
	title_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_label.modulate.a = 0.0
	add_child(title_label)

func _build_bottom() -> void:
	# hull + speed bottom left
	var bl := VBoxContainer.new()
	bl.position = Vector2(12, 600)
	bl.add_theme_constant_override("separation", 4)
	add_child(bl)
	var hull_row := HBoxContainer.new()
	hull_row.add_theme_constant_override("separation", 8)
	bl.add_child(hull_row)
	hull_bar = UIKit.framed_bar(100, 100, "ui_fill_red", 230, 18)
	hull_row.add_child(hull_bar)
	hull_text = UIKit.make_label("Hull 100/100", 13, Color("#ffd0b0"))
	hull_row.add_child(hull_text)
	speed_bar = UIKit.framed_bar(0, 240, "ui_fill_cyan", 230, 14)
	bl.add_child(speed_bar)
	cargo_label = UIKit.make_label("Hold 0/12", 13, Color("#c9d8e4"))
	bl.add_child(cargo_label)

	# anchor + oxygen indicators
	anchor_label = UIKit.make_label("⚓ ANCHOR DOWN", 14, Color("#ffd75e"))
	anchor_label.position = Vector2(12, 566)
	anchor_label.visible = false
	add_child(anchor_label)

	oxygen_box = HBoxContainer.new()
	oxygen_box.position = Vector2(500, 660)
	oxygen_box.visible = false
	var o2i := TextureRect.new()
	o2i.texture = Art.tex("hud_oxygen")
	o2i.custom_minimum_size = Vector2(20, 20)
	oxygen_box.add_child(o2i)
	var o2bar := UIKit.framed_bar(60, 60, "ui_fill_blue", 260, 16)
	oxygen_box.add_child(o2bar)
	oxygen_box.set_meta("bar", o2bar)
	add_child(oxygen_box)

	# interaction prompt bottom center
	prompt_label = UIKit.make_label("", 16, Color("#fff2c8"))
	prompt_label.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	prompt_label.position.y = -54
	prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt_label.size = Vector2(700, 30)
	prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(prompt_label)

func _build_toasts() -> void:
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	panel.position = Vector2(-220, 40)
	panel.custom_minimum_size = Vector2(440, 10)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", _clear_style())
	toast_box = VBoxContainer.new()
	toast_box.add_theme_constant_override("separation", 4)
	toast_box.alignment = BoxContainer.ALIGNMENT_BEGIN
	panel.add_child(toast_box)
	add_child(panel)

func _clear_style() -> StyleBoxEmpty:
	return StyleBoxEmpty.new()

func _build_quests() -> void:
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	panel.position = Vector2(-320, 12)
	panel.custom_minimum_size = Vector2(300, 60)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", UIKit._tex_rect("ui_panel_dark"))
	var h := UIKit.make_label("TALES", 13, Color("#ffd75e"))
	h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel.add_child(h)
	quest_box = VBoxContainer.new()
	quest_box.add_theme_constant_override("separation", 3)
	panel.add_child(quest_box)
	add_child(panel)
	EventBus.quest_started.connect(func(_q): _refresh_quests())
	EventBus.quest_completed.connect(func(_q): _refresh_quests())
	EventBus.quest_step.connect(func(_q, _s): _refresh_quests())

func _build_dialog() -> void:
	dialog_panel = PanelContainer.new()
	dialog_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	dialog_panel.position = Vector2(-330, -140)
	dialog_panel.custom_minimum_size = Vector2(660, 110)
	dialog_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dialog_panel.add_theme_stylebox_override("panel", UIKit._tex_rect("ui_dialog"))
	dialog_panel.visible = false
	var v := VBoxContainer.new()
	dialog_name = UIKit.make_label("", 14, Color("#ffd75e"))
	v.add_child(dialog_name)
	dialog_text = UIKit.make_label("", 15, Color("#2e2418"))
	dialog_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	dialog_text.custom_minimum_size = Vector2(600, 0)
	v.add_child(dialog_text)
	dialog_panel.add_child(v)
	add_child(dialog_panel)

# ------------------------------------------------------------------ updates

func _process(delta: float) -> void:
	if dialog_timer > 0.0:
		dialog_timer -= delta
		if dialog_timer <= 0.0:
			dialog_panel.visible = false
	# live clock etc.
	clock_label.text = TimeSys.clock_text()
	var region: Dictionary = Data.region_at(GameState.ship_pos)
	region_label.text = str(region.get("name", "Open Sea"))
	weather_label.get_child(1).text = TimeSys.get_weather(str(region.get("id", ""))).capitalize()
	weather_label.get_child(0).texture = Art.tex("weather_" + TimeSys.get_weather(str(region.get("id", ""))))
	UIKit.set_bar(hull_bar, GameState.ship_hp, GameState.max_hull())
	hull_text.text = "Hull %d/%d" % [int(GameState.ship_hp), int(GameState.max_hull())]
	var speed := 0.0
	var world = _find_world()
	if world != null and world.get("ship") != null:
		speed = world.ship.speed_now
	UIKit.set_bar(speed_bar, speed, 260.0)
	cargo_label.text = "Hold %d/%d" % [GameState.cargo_used(), GameState.cargo_capacity()]
	crew_label.text = "Crew %d/%d · Morale %d" % [GameState.crew_hired.size(), GameState.crew_manager.capacity_slots(), int(GameState.morale)]
	anchor_label.visible = world != null and world.get("anchor_down") == true and GameState.mode == "sail"
	if oxygen_box.visible:
		var ob = oxygen_box.get_meta("bar")
		if ob != null and world != null:
			UIKit.set_bar(ob, world.get("dive_oxygen"), world.get("dive_max_oxygen"))
	# fishing hud visibility handled by FishingHUD itself
	if int(Time.get_ticks_msec() / 1000) % 2 == 0:
		pass

func _find_world():
	var cs := get_tree().current_scene
	if cs != null:
		var w := cs.get_node_or_null("World")
		if w != null:
			return w
	return get_node_or_null("/root/Main/World")

func _refresh_static() -> void:
	pass

func _refresh_all() -> void:
	_on_money(GameState.money)
	_on_hull(GameState.ship_hp, GameState.max_hull())
	_refresh_quests()

func _on_notify(text: String, kind: String) -> void:
	var l := UIKit.make_label(text, 14)
	match kind:
		"good": l.add_theme_color_override("font_color", Color("#a8f0b4"))
		"bad": l.add_theme_color_override("font_color", Color("#ff9d8f"))
		"warn": l.add_theme_color_override("font_color", Color("#ffd75e"))
		_: l.add_theme_color_override("font_color", Color("#dfe9f2"))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_box.add_child(l)
	var tw := l.create_tween()
	tw.tween_interval(2.6)
	tw.tween_property(l, "modulate:a", 0.0, 0.8)
	tw.tween_callback(l.queue_free)
	while toast_box.get_child_count() > 5:
		var oldest := toast_box.get_child(0)
		toast_box.remove_child(oldest)
		oldest.queue_free()

func _on_say(who: String, text: String, _next = null) -> void:
	dialog_name.text = who
	dialog_text.text = text
	dialog_panel.visible = true
	dialog_timer = 5.0

func _on_prompt(text: String) -> void:
	prompt_label.text = text

func _on_money(amount: int) -> void:
	money_label.text = "◉ %d" % amount

func _on_hull(hp: float, max_hp: float) -> void:
	UIKit.set_bar(hull_bar, hp, max_hp)

func _refresh_quests() -> void:
	for c in quest_box.get_children():
		c.queue_free()
	var active = GameState.quest_log.active_quests()
	if active.is_empty():
		var l := UIKit.make_label("No tales in the journal.", 13, Color("#8fa3b5"))
		quest_box.add_child(l)
		return
	for entry in active.slice(0, 4):
		var step: Dictionary = entry["step"]
		var title := UIKit.make_label(str(entry["quest"].get("name", "")), 13, Color("#ffd75e"))
		quest_box.add_child(title)
		var text := str(step.get("text", ""))
		if int(entry.get("count", 1)) > 1:
			text += "  (%d/%d)" % [int(entry.get("progress", 0)), int(entry.get("count", 1))]
		var body := UIKit.make_label("• " + text, 12, Color("#cfe0ee"))
		body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		body.custom_minimum_size = Vector2(270, 0)
		quest_box.add_child(body)

func show_title_card(text: String) -> void:
	title_label.text = text
	title_label.modulate.a = 1.0
	var tw := title_label.create_tween()
	tw.tween_interval(2.4)
	tw.tween_property(title_label, "modulate:a", 0.0, 1.2)
