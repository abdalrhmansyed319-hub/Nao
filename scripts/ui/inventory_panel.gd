class_name InventoryPanel
extends Control
## InventoryPanel — cargo hold grid, equipment slots, bait selection.

var ui: UIRoot
var panel: PanelContainer
var body: VBoxContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("Hold & Kit", 820, 560)
	add_child(panel)
	EventBus.inventory_changed.connect(_maybe_refresh)
	EventBus.equipment_changed.connect(func(_s, _i): _maybe_refresh())

func _maybe_refresh() -> void:
	if visible:
		refresh()

func on_open() -> void:
	refresh()

func refresh() -> void:
	body = UIKit.body(panel)
	while body.get_child_count() > 2:
		var extra := body.get_child(body.get_child_count() - 1)
		body.remove_child(extra)
		extra.queue_free()

	var head := UIKit.make_label("Hold: %d / %d   ·   Coin: %d" % [GameState.cargo_used(), GameState.cargo_capacity(), GameState.money], 15, Color("#ffd75e"))
	body.add_child(head)

	# equipment row
	body.add_child(UIKit.make_label("Equipped", 15, Color("#8fd6c4")))
	var eq_row := HBoxContainer.new()
	eq_row.add_theme_constant_override("separation", 14)
	for slot in ["rod", "tool", "weapon", "nav"]:
		var box := VBoxContainer.new()
		box.add_theme_constant_override("separation", 2)
		var current: String = str(GameState.equipment.get(slot, ""))
		var icon_name := "hud_fish" if slot == "rod" else "hud_oxygen" if slot == "tool" else "hud_map" if slot == "nav" else "hud_sword"
		if current != "" and Art.has("item_" + current):
			icon_name = "item_" + current
		var s := UIKit.slot(icon_name, -1, "%s: %s" % [slot, Data.item_name(current) if current != "" else "empty"])
		s.gui_input.connect(_on_slot_input.bind(slot))
		box.add_child(s)
		var lbl := UIKit.make_label("%s\n%s" % [slot.capitalize(), Data.item_name(current) if current != "" else "—"], 11, Color("#cfe0ee"))
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		box.add_child(lbl)
		eq_row.add_child(box)
	# bait selector
	var bait_box := VBoxContainer.new()
	bait_box.add_theme_constant_override("separation", 2)
	var bait_icon := "item_" + GameState.bait_id if Art.has("item_" + GameState.bait_id) else "hud_fish"
	bait_box.add_child(UIKit.slot(bait_icon, GameState.count_item(GameState.bait_id), "Bait"))
	var bait_row := HBoxContainer.new()
	for b in Data.baits:
		var bbtn := UIKit.make_button(str(b.get("name", "")), func():
			if GameState.count_item(str(b.get("id", ""))) > 0:
				GameState.bait_id = str(b.get("id", ""))
				EventBus.equipment_changed.emit("bait", GameState.bait_id)
				refresh(), 78, 11)
		bbtn.disabled = GameState.count_item(str(b.get("id", ""))) <= 0
		bait_row.add_child(bbtn)
	bait_box.add_child(bait_row)
	bait_box.add_child(UIKit.make_label("Bait: %s" % Data.item_name(GameState.bait_id), 11, Color("#cfe0ee")))
	eq_row.add_child(bait_box)
	body.add_child(eq_row)

	body.add_child(UIKit.make_label("Cargo", 15, Color("#8fd6c4")))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(760, 330)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = 12
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	scroll.add_child(grid)

	var ids: Array = GameState.inventory.keys()
	ids.sort()
	for id in ids:
		var count: int = GameState.count_item(id)
		if count <= 0:
			continue
		var icon := _icon_for(id)
		var slot_c := UIKit.slot(icon, count, "%s — %s" % [Data.item_name(id), Data.item_desc(id)])
		grid.add_child(slot_c)

	if ids.is_empty():
		body.add_child(UIKit.make_label("The hold echoes. Go catch something.", 14, Color("#8fa3b5")))

	# sell/drop hint
	body.add_child(UIKit.make_label("Tip: fish and goods sell at port shops. [M] map · [J] journal", 13, Color("#8fa3b5")))

	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("inventory", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)

func _icon_for(id: String) -> String:
	if Art.has("fish_" + id):
		return "fish_" + id
	if Art.has("item_" + id):
		return "item_" + id
	return "hud_coin"

func _on_slot_input(event: InputEvent, slot: String) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_cycle_equipment(slot)

func _cycle_equipment(slot: String) -> void:
	# gather owned equipment for this slot
	var owned: Array = []
	for id in GameState.inventory:
		var def: Dictionary = Data.get_item(id)
		if def.get("slot", "") == slot and GameState.count_item(id) > 0:
			owned.append(id)
	if owned.is_empty():
		EventBus.notify("No %s in your kit." % slot, "info")
		return
	var cur: String = str(GameState.equipment.get(slot, ""))
	var idx := owned.find(cur)
	var next_id: String = str(owned[(idx + 1) % owned.size()])
	GameState.equipment[slot] = next_id
	EventBus.equipment_changed.emit(slot, next_id)
	AudioSys.play("click", -8.0)
	EventBus.notify("Equipped %s." % Data.item_name(next_id), "good")
	refresh()
