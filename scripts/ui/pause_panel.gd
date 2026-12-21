class_name PausePanel
extends Control
## PausePanel — resume, save slots, volume, quit.

var ui: UIRoot
var panel: PanelContainer
var slot_box: VBoxContainer
var vol_slider: HSlider

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	panel = UIKit.make_panel("Anchored", 520, 560)
	add_child(panel)

func on_open() -> void:
	get_tree().paused = true
	AudioSys.play("bell", -6.0)
	_refresh_slots()

func _exit_tree() -> void:
	get_tree().paused = false

func _refresh_slots() -> void:
	if slot_box == null:
		return
	for c in slot_box.get_children():
		c.queue_free()
	for slot in range(SaveManager.SLOTS):
		var info: Dictionary = SaveManager.slot_info(slot)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var label_text := "Slot %d — empty" % (slot + 1)
		if not info.is_empty():
			label_text = "Slot %d — Day %s · %s · %d ◉" % [slot + 1, str(info.get("day", "?")), str(info.get("clock", "")), int(info.get("money", 0))]
		var l := UIKit.make_label(label_text, 14)
		l.custom_minimum_size = Vector2(300, 0)
		row.add_child(l)
		row.add_child(UIKit.make_button("Save", func(): SaveManager.save_game(slot); _refresh_slots(), 90, 13))
		row.add_child(UIKit.make_button("Load", func():
			if SaveManager.load_game(slot):
				get_tree().paused = false
				ui.close_current(), 90, 13))
		slot_box.add_child(row)

func refresh() -> void:
	if panel == null:
		return
	var body := UIKit.body(panel)
	if body.get_child_count() > 2:
		# rebuild once
		for c in body.get_children().slice(2):
			c.queue_free()
		_build()

func _build() -> void:
	var body := UIKit.body(panel)

	var resume := UIKit.make_button("Resume", func(): get_tree().paused = false; ui.close_current(), 300, 17)
	body.add_child(resume)

	body.add_child(UIKit.make_label("Voyages", 15, Color("#8fd6c4")))
	slot_box = VBoxContainer.new()
	slot_box.add_theme_constant_override("separation", 6)
	body.add_child(slot_box)
	_refresh_slots()

	body.add_child(UIKit.make_label("Sea volume", 15, Color("#8fd6c4")))
	vol_slider = HSlider.new()
	vol_slider.min_value = 0.0
	vol_slider.max_value = 1.0
	vol_slider.step = 0.05
	vol_slider.value = AudioSys.master_volume
	vol_slider.custom_minimum_size = Vector2(300, 24)
	vol_slider.value_changed.connect(func(v): AudioSys.set_master_volume(v))
	body.add_child(vol_slider)

	var hint := UIKit.rich("F5 quicksave · F9 also saves · I hold · M chart · J journal · L field book · K skills · P ship · C crew", 13, Color("#8fa3b5"))
	body.add_child(hint)

	var quit := UIKit.make_button("Quit to Sea (exit game)", func(): get_tree().quit(), 300, 15)
	body.add_child(quit)

func _ready() -> void:
	# initial build when first created
	call_deferred("_build")
