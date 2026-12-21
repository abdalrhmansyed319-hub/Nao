class_name ShipyardPanel
extends Control
## ShipyardPanel — repair, upgrades, ship purchase & sale.

var ui: UIRoot
var island_id := ""
var panel: PanelContainer
var body: VBoxContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("Shipyard", 900, 580)
	add_child(panel)

func set_payload(payload: Dictionary) -> void:
	island_id = str(payload.get("island", ""))
	_rebuild()
	refresh()

func _rebuild() -> void:
	body = UIKit.body(panel)
	while body.get_child_count() > 2:
		var extra := body.get_child(body.get_child_count() - 1)
		body.remove_child(extra)
		extra.queue_free()
	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("shipyard", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)

func refresh() -> void:
	if body == null:
		return
	for c in body.get_children():
		if c is Button and str(c.text).begins_with("Close"):
			continue
		c.queue_free()

	var ship_def = GameState.get_ship_def()
	var head := UIKit.make_label("%s — %s" % [str(ship_def.get("name", GameState.ship_id)), str(ship_def.get("class", ""))], 17, Color("#ffe9a8"))
	body.add_child(head)
	var stats := UIKit.make_label(
		"Hull %d/%d   Speed %d   Turn %d   Cannons %d   Cargo %d/%d" % [
			int(GameState.ship_hp), int(GameState.max_hull()),
			int(GameState.ship_stat("speed")), int(GameState.ship_stat("turn") * 55),
			int(ship_def.get("cannons", 0)), GameState.cargo_used(), GameState.cargo_capacity()],
		14, Color("#cfe0ee"))
	body.add_child(stats)

	# repair
	var repair_cost = GameState.repair_full_cost()
	var repair_row := HBoxContainer.new()
	repair_row.add_theme_constant_override("separation", 10)
	repair_row.add_child(UIKit.make_label("Full repair:", 15))
	repair_row.add_child(UIKit.make_label("%d ◉" % repair_cost, 15, Color("#ffd75e")))
	var repair_btn := UIKit.make_button("Repair", func():
		var missing: float = GameState.max_hull() - GameState.ship_hp
		if missing <= 0.5:
			EventBus.notify("The hull is sound.", "info")
			return
		if GameState.repair(missing) > 0:
			AudioSys.play("repair")
			EventBus.notify("Patched, caulked and blessed.", "good")
		refresh(), 130, 14)
	repair_row.add_child(repair_btn)
	body.add_child(repair_row)

	# upgrades
	body.add_child(UIKit.make_label("Upgrades", 16, Color("#ffd75e")))
	for up in Data.upgrades:
		var tier: int = GameState.ship_upgrades.get(up["id"], 0)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var label := UIKit.make_label("%s  [%d/3]" % [str(up.get("name", up["id"])), tier], 15)
		label.custom_minimum_size = Vector2(240, 0)
		row.add_child(label)
		if tier < up["tiers"].size():
			var cost: int = int(up["tiers"][tier]["cost"])
			row.add_child(UIKit.make_label("cost %d ◉" % cost, 14, Color("#ffd75e")))
			var buy := UIKit.make_button("Install", func():
				_buy_upgrade(str(up["id"])), 120, 14)
			row.add_child(buy)
		else:
			row.add_child(UIKit.make_label("fully fitted", 14, Color("#a8f0b4")))
		body.add_child(row)

	# owned fleet
	if not GameState.fleet.is_empty():
		body.add_child(UIKit.make_label("Your fleet", 16, Color("#8fd6c4")))
		for fid in GameState.fleet:
			var fdef := Data.get_ship(str(fid))
			if fdef.is_empty():
				continue
			var frow := HBoxContainer.new()
			frow.add_theme_constant_override("separation", 8)
			var fname := UIKit.make_label("%s — hull %d · speed %d · cannons %d" % [
				str(fdef.get("name", fid)), int(fdef.get("hull", 0)),
				int(fdef.get("speed", 0)), int(fdef.get("cannons", 0))], 13)
			fname.custom_minimum_size = Vector2(500, 0)
			frow.add_child(fname)
			var take := UIKit.make_button("Take command", func():
				_set_command(str(fid)), 160, 13)
			frow.add_child(take)
			body.add_child(frow)

	# ships for sale
	body.add_child(UIKit.make_label("Ships", 16, Color("#ffd75e")))
	var ship_scroll := ScrollContainer.new()
	ship_scroll.custom_minimum_size = Vector2(840, 190)
	ship_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(ship_scroll)
	var ship_list := VBoxContainer.new()
	ship_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ship_scroll.add_child(ship_list)
	for sdef in Data.ships:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		var name := UIKit.make_label("%s (%s)  hull %d  speed %d  cannons %d  cargo %d" % [
			str(sdef.get("name", "")), str(sdef.get("class", "")),
			int(sdef.get("hull", 0)), int(sdef.get("speed", 0)),
			int(sdef.get("cannons", 0)), int(sdef.get("cargo", 0))], 13)
		name.custom_minimum_size = Vector2(520, 0)
		row.add_child(name)
		if str(sdef.get("id", "")) == GameState.ship_id:
			row.add_child(UIKit.make_label("— your command", 13, Color("#8fd6c4")))
		else:
			var price: int = int(sdef.get("price", 0))
			row.add_child(UIKit.make_label("%d ◉" % price, 13, Color("#ffd75e")))
			var buy := UIKit.make_button("Buy", func():
				_buy_ship(str(sdef.get("id", ""))), 90, 13)
			row.add_child(buy)
		ship_list.add_child(row)

func _buy_upgrade(up_id: String) -> void:
	var tier: int = GameState.ship_upgrades.get(up_id, 0)
	var up = Data.upgrades_by_id(up_id)
	if up.is_empty() or tier >= up["tiers"].size():
		return
	var cost: int = int(up["tiers"][tier]["cost"])
	if not GameState.spend_money(cost):
		return
	GameState.ship_upgrades[up_id] = tier + 1
	AudioSys.play("repair")
	EventBus.notify("%s installed (tier %d)." % [str(up.get("name", up_id)), tier + 1], "good")
	# refresh ship hull ceiling
	GameState.ship_hp = minf(GameState.ship_hp + 30.0, GameState.max_hull())
	EventBus.hull_changed.emit(GameState.ship_hp, GameState.max_hull())
	refresh()

func _set_command(ship_id: String) -> void:
	## Swap active ship with one from the fleet (at a shipyard).
	if ship_id == GameState.ship_id or not GameState.fleet.has(ship_id):
		return
	GameState.fleet.erase(ship_id)
	GameState.fleet.append(GameState.ship_id)
	GameState.ship_id = ship_id
	GameState.ship_upgrades = {}
	GameState.ship_hp = float(GameState.max_hull())
	AudioSys.play("bell")
	EventBus.notify("New command: %s!" % str(Data.get_ship(ship_id).get("name", ship_id)), "good")
	EventBus.hull_changed.emit(GameState.ship_hp, GameState.max_hull())
	var w := ui.get_world()
	if w != null and w.ship != null:
		w.ship.ship_id = ship_id
		w.ship.hull = int(GameState.ship_hp)
		w.ship.max_hull = int(GameState.max_hull())
		w.ship._build_visual()
	refresh()

func _buy_ship(ship_id: String) -> void:
	var sdef = Data.get_ship(ship_id)
	if sdef.is_empty():
		return
	var price: int = int(sdef.get("price", 0))
	if GameState.fleet.has(ship_id) or GameState.ship_id == ship_id:
		return
	if not GameState.spend_money(price):
		return
	# trade-in: previous ship sells for half
	var old = GameState.get_ship_def()
	var old_price := int(old.get("price", 0)) / 2
	if old_price > 0:
		GameState.add_money(old_price)
		GameState.fleet.append(GameState.ship_id)
	GameState.ship_id = ship_id
	GameState.ship_upgrades = {}
	GameState.ship_hp = float(GameState.max_hull())
	AudioSys.play("bell")
	EventBus.notify("New command: %s!" % str(sdef.get("name", ship_id)), "good")
	EventBus.hull_changed.emit(GameState.ship_hp, GameState.max_hull())
	var world := ui.get_world()
	if world != null and world.ship != null:
		world.ship.ship_id = ship_id
		world.ship.hull = int(GameState.ship_hp)
		world.ship.max_hull = int(GameState.max_hull())
		world.ship._build_visual()
	refresh()
