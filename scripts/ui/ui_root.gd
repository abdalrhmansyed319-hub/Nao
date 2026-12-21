class_name UIRoot
extends Control
## UIRoot — builds every panel, routes hotkeys, keeps HUD fed.

var world: World = null
var hud: HUD
var panels: Dictionary = {}
var current: String = ""
var title_overlay: Control
var started := false

const PANEL_SCRIPTS := {
	"inventory": preload("res://scripts/ui/inventory_panel.gd"),
	"map": preload("res://scripts/ui/map_panel.gd"),
	"journal": preload("res://scripts/ui/journal_panel.gd"),
	"encyclopedia": preload("res://scripts/ui/encyclopedia_panel.gd"),
	"skills": preload("res://scripts/ui/skills_panel.gd"),
	"crew": preload("res://scripts/ui/crew_panel.gd"),
	"ship": preload("res://scripts/ui/ship_panel.gd"),
	"shop": preload("res://scripts/ui/shop_panel.gd"),
	"shipyard": preload("res://scripts/ui/shipyard_panel.gd"),
	"tavern": preload("res://scripts/ui/tavern_panel.gd"),
	"pause": preload("res://scripts/ui/pause_panel.gd"),
	"event": preload("res://scripts/ui/event_panel.gd"),
	"fishing": preload("res://scripts/ui/fishing_hud.gd"),
}

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_ALWAYS
	name = "UI"
	var f: Font = UIKit.ensure_fonts()
	if f != null:
		var th := Theme.new()
		th.default_font = f
		th.default_font_size = 16
		theme = th

	hud = HUD.new()
	add_child(hud)

	for id in PANEL_SCRIPTS:
		var p: Control = PANEL_SCRIPTS[id].new()
		p.visible = false
		p.name = "panel_" + id
		add_child(p)
		panels[id] = p
		if p.has_method("setup"):
			p.call("setup", self)

	# fishing hud is always-present overlay, not a modal
	if panels.has("fishing"):
		panels["fishing"].visible = true

	EventBus.panel_toggled.connect(_on_panel_toggled)
	EventBus.shop_opened.connect(_on_shop_opened)
	EventBus.event_choice.connect(_on_event_choice)
	EventBus.save_loaded.connect(func(_s): _refresh_all())
	EventBus.title_changed.connect(func(t): hud.show_title_card(t))

	if not OS.has_feature("headless"):
		_show_title()

func _show_title() -> void:
	title_overlay = Control.new()
	title_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	title_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := TextureRect.new()
	bg.texture = Art.tex("ui_map_bg")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.stretch_mode = TextureRect.STRETCH_SCALE
	title_overlay.add_child(bg)
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.05, 0.1, 0.72)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	title_overlay.add_child(dim)
	var logo := TextureRect.new()
	logo.texture = Art.tex("ui_logo")
	logo.custom_minimum_size = Vector2(560, 160)
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.set_anchors_preset(Control.PRESET_CENTER_TOP)
	logo.position = Vector2(-280, 90)
	title_overlay.add_child(logo)
	var sub := UIKit.make_label("A pirate life simulation of winds, wrecks and whale-song", 16, Color("#cfe0ee"))
	sub.set_anchors_preset(Control.PRESET_CENTER_TOP)
	sub.position = Vector2(-300, 268)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.custom_minimum_size = Vector2(600, 24)
	title_overlay.add_child(sub)

	var btn_box := VBoxContainer.new()
	btn_box.set_anchors_preset(Control.PRESET_CENTER)
	btn_box.position = Vector2(-130, 40)
	btn_box.add_theme_constant_override("separation", 12)
	btn_box.add_child(UIKit.make_button("Set Sail — New Voyage", func():
		_start_game(), 260, 18))
	if SaveManager.has_save(0):
		btn_box.add_child(UIKit.make_button("Continue — Slot 1", func():
			SaveManager.load_game(0)
			_start_game(), 260, 18))
	btn_box.add_child(UIKit.make_button("Quit", func(): get_tree().quit(), 260, 18))
	title_overlay.add_child(btn_box)
	add_child(title_overlay)

func _start_game() -> void:
	if started:
		return
	started = true
	if title_overlay != null:
		title_overlay.queue_free()
	hud.show_title_card("THE AGE OF THE ENDLESS SEA")

func _unhandled_input(event: InputEvent) -> void:
	if not started and title_overlay != null:
		return
	if event.is_action_pressed("panel_inventory"):
		toggle("inventory")
	elif event.is_action_pressed("panel_map"):
		toggle("map")
	elif event.is_action_pressed("panel_journal"):
		toggle("journal")
	elif event.is_action_pressed("panel_encyclopedia"):
		toggle("encyclopedia")
	elif event.is_action_pressed("panel_skills"):
		toggle("skills")
	elif event.is_action_pressed("panel_ship"):
		toggle("ship")
	elif event.is_action_pressed("panel_crew"):
		toggle("crew")
	elif event.is_action_pressed("pause_menu"):
		toggle("pause")
	elif event.is_action_pressed("quicksave") or event.is_action_pressed("quicksave_alt"):
		SaveManager.save_game(0)
	elif event.is_action_pressed("ui_cancel"):
		if current != "":
			close_current()
		elif fisher_open():
			pass

func fisher_open() -> bool:
	return false

func toggle(id: String) -> void:
	if current == id:
		close_current()
	else:
		open(id)

func open(id: String, payload = {}) -> void:
	close_current()
	if not panels.has(id):
		return
	var p: Control = panels[id]
	if p.has_method("set_payload"):
		p.call("set_payload", payload)
	elif p.has_method("refresh"):
		p.call("refresh")
	p.visible = true
	current = id
	if p.has_method("on_open"):
		p.call("on_open")
	AudioSys.play("click", -10.0)

func close_current() -> void:
	if current == "":
		return
	if panels.has(current):
		(panels[current] as Control).visible = false
	AudioSys.play("click", -14.0)
	current = ""

func is_open(id: String) -> bool:
	return current == id

func _on_panel_toggled(id: String, open_flag: bool) -> void:
	if open_flag:
		open(id)
	elif current == id:
		close_current()

func _on_shop_opened(kind: String, island_id: String) -> void:
	match kind:
		"shipyard":
			open("shipyard", {"island": island_id})
		"tavern":
			open("tavern", {"island": island_id})
		"harbormaster", "sign":
			pass
		_:
			open("shop", {"kind": kind, "island": island_id})

func _on_event_choice(event_id: String, result: String) -> void:
	if result == "presented" and event_id != "spawn_combat":
		open("event", {"event_id": event_id})

func _refresh_all() -> void:
	if current != "" and panels.has(current) and panels[current].has_method("refresh"):
		panels[current].call("refresh")

func get_world() -> World:
	return world
