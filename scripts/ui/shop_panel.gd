class_name ShopPanel
extends Control
## ShopPanel — buy/sell lists for general, fishmonger, black market, auction.

var ui: UIRoot
var kind := "general"
var island_id := ""
var panel: PanelContainer
var list_box: VBoxContainer
var mode := "buy"          # buy | sell
var mode_label: Label
var money_label: Label

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("Shop", 860, 560)
	panel.visible = false
	add_child(panel)

func set_payload(payload: Dictionary) -> void:
	kind = str(payload.get("kind", "general"))
	island_id = str(payload.get("island", ""))
	var titles := {
		"fishmonger": "Fishmonger", "general": "General Store",
		"blackmarket": "Black Market", "auction": "Grand Auction",
	}
	_rebuild()
	refresh()

func _rebuild() -> void:
	for c in panel.get_child(0).get_children() if false else []:
		pass
	var body := UIKit.body(panel)
	# clear old content below title/divider (keep first 2)
	while body.get_child_count() > 2:
		var extra := body.get_child(body.get_child_count() - 1)
		body.remove_child(extra)
		extra.queue_free()

	money_label = UIKit.make_label("", 16, Color("#ffd75e"))
	body.add_child(money_label)
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 10)
	var b_buy := UIKit.make_button("Buy", func(): mode = "buy"; _rebuild(); refresh(), 120, 15)
	var b_sell := UIKit.make_button("Sell", func(): mode = "sell"; _rebuild(); refresh(), 120, 15)
	tabs.add_child(b_buy)
	tabs.add_child(b_sell)
	mode_label = UIKit.make_label("", 15, Color("#8fd6c4"))
	mode_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tabs.add_child(mode_label)
	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("shop", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	tabs.add_child(close)
	body.add_child(tabs)

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(800, 380)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	list_box = VBoxContainer.new()
	list_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_box.add_theme_constant_override("separation", 6)
	scroll.add_child(list_box)

func refresh() -> void:
	if panel == null:
		return
	money_label.text = "Your coin: %d" % GameState.money
	mode_label.text = "— %s —" % ("Buy" if mode == "buy" else "Sell")
	if list_box == null:
		return
	for c in list_box.get_children():
		c.queue_free()

	if mode == "buy":
		var stock: Array = GameState.economy.stock_for(island_id, kind)
		if kind == "fishmonger":
			var l := UIKit.make_label("The fishmonger only buys what you catch.", 15)
			list_box.add_child(l)
		for id in stock:
			_add_row(id, true)
		# equipment at general/auction
		if kind in ["general", "auction", "blackmarket"]:
			for eid in ["rod_reed", "rod_blackwood", "harpoon", "diving_bell", "telescope", "compass_fine", "map_basic", "lantern_oil", "cutlass", "pistol"]:
				if Data.item_defs.has(eid) and Data.item_defs[eid].has("price"):
					if kind == "blackmarket" and not Data.item_defs[eid].get("slot", "") in ["weapon", "nav", "tool"]:
						continue
					_add_row(eid, true, true)
	else:
		var any := false
		for id in GameState.inventory.keys():
			if GameState.count_item(id) <= 0:
				continue
			if Data.is_fish(id) or Data.is_good(id):
				_add_row(id, false)
				any = true
		if not any:
			var l := UIKit.make_label("Nothing in the hold to sell.", 15)
			list_box.add_child(l)

func _add_row(id: String, is_buy: bool, is_equipment = false) -> void:
	var row := PanelContainer.new()
	row.add_theme_stylebox_override("panel", UIKit._tex_rect("ui_panel_dark"))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	var icon := TextureRect.new()
	icon.texture = Art.tex(_icon_for(id))
	icon.custom_minimum_size = Vector2(30, 30)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	h.add_child(icon)
	var names := UIKit.make_label("%s%s" % [Data.item_name(id), "  (equipped-ready)" if is_equipment else ""], 15)
	names.custom_minimum_size = Vector2(250, 0)
	h.add_child(names)
	var price := 0
	if is_buy:
		price = GameState.economy.buy_price(id, island_id) if not is_equipment else int(Data.item_defs[id].get("price", 0))
	else:
		price = GameState.economy.sell_price(id, island_id)
	var price_label := UIKit.make_label("%d ◉" % price, 15, Color("#ffd75e" if is_buy else "#a8f0b4"))
	price_label.custom_minimum_size = Vector2(90, 0)
	h.add_child(price_label)
	var count = GameState.count_item(id)
	var count_label := UIKit.make_label("x%d" % count if not is_buy else "", 14, Color("#b9c7d4"))
	count_label.custom_minimum_size = Vector2(70, 0)
	h.add_child(count_label)
	var action := UIKit.make_button("Buy" if is_buy else "Sell", func():
		_transact(id, is_buy, is_equipment), 90, 14)
	h.add_child(action)
	if not is_buy:
		var all := UIKit.make_button("All", func():
			_transact(id, false, false, 999), 70, 14)
		h.add_child(all)
	row.add_child(h)
	list_box.add_child(row)

func _icon_for(id: String) -> String:
	if Art.has("fish_" + id):
		return "fish_" + id
	if Art.has("item_" + id):
		return "item_" + id
	return "hud_coin"

func _transact(id: String, is_buy: bool, is_equipment = false, qty = 1) -> void:
	if is_buy:
		if is_equipment:
			var cost := int(Data.item_defs[id].get("price", 0))
			if not GameState.spend_money(cost):
				return
			if not GameState.add_item(id, 1):
				GameState.add_money(cost)
				return
			AudioSys.play("buy")
			EventBus.notify("Bought %s." % Data.item_name(id), "good")
		else:
			GameState.economy.buy(id, qty, island_id, kind)
	else:
		if qty > 1:
			qty = GameState.count_item(id)
		GameState.economy.sell(id, qty, island_id, kind)
	refresh()
