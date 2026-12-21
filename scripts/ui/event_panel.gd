class_name EventPanel
extends Control
## EventPanel — presents dynamic world events with meaningful choices.

var ui: UIRoot
var panel: PanelContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("On the Wind", 680, 420, true)
	add_child(panel)

func set_payload(_payload: Dictionary) -> void:
	refresh()

func on_open() -> void:
	AudioSys.play("notify", -6.0)

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children().slice(2):
		c.queue_free()

	var ev: Dictionary = GameState.event_director.pending_event()
	if ev.is_empty():
		EventBus.panel_toggled.emit("event", false)
		return

	var type_label := UIKit.make_label(str(ev.get("type", "")).to_upper(), 13, Color("#8a5a1a"))
	type_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(type_label)
	var text := UIKit.rich(str(ev.get("text", "")), 16, Color("#2e2418"))
	text.custom_minimum_size = Vector2(620, 90)
	body.add_child(text)

	var choices: Array = ev.get("choices", [])
	for i in range(choices.size()):
		var choice: Dictionary = choices[i]
		var label: String = str(choice.get("label", "?"))
		if choice.has("cost") and choice["cost"].has("money"):
			label += "  (%d ◉)" % int(choice["cost"]["money"])
		var idx := i
		var b := UIKit.make_button(label, func():
			GameState.event_director.choose(idx)
			EventBus.panel_toggled.emit("event", false), 560, 15)
		body.add_child(b)

func _unhandled_input(event: InputEvent) -> void:
	# keyboard shortcuts 1-3 for choices
	if not visible:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var k: int = (event as InputEventKey).keycode
		if k >= KEY_1 and k <= KEY_9:
			var idx := int(k) - int(KEY_1)
			var ev: Dictionary = GameState.event_director.pending_event()
			if idx < ev.get("choices", []).size():
				GameState.event_director.choose(idx)
				EventBus.panel_toggled.emit("event", false)
				get_viewport().set_input_as_handled()
