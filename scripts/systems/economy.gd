extends RefCounted
## EconomySystem — per-port prices, supply/demand drift, buy/sell, trade XP.

var gs # GameState

# Region price identities: what is cheap / dear where.
const REGION_GOOD_FACTOR := {
	"emerald_shallows": {"timber": 0.75, "fish": 0.8, "iron": 1.35, "coal": 1.3, "spices": 1.15},
	"sapphire_reef": {"pearl": 0.7, "coral": 0.75, "salt": 0.8, "iron": 1.4, "timber": 1.3},
	"ashen_reach": {"iron": 0.65, "coal": 0.7, "timber": 1.45, "fruit": 1.5, "medicine": 1.3},
	"frostwake": {"whalebone": 0.7, "ambergris": 0.8, "rum": 1.3, "fruit": 1.7, "cloth": 1.3},
	"stormbelt": {"gunpowder": 0.8, "shot": 0.8, "rum": 0.85, "spices": 1.3, "medicine": 1.4},
	"abyssal_deep": {"relic": 0.75, "void": 0.7, "salt": 1.3, "food": 1.6},
}

const GENERAL_STOCK := ["salt", "hardtack", "fruit", "rope", "medicine", "cloth", "worm", "grub", "shiny"]
const BLACKMARKET_STOCK := ["gunpowder", "shot", "spices", "rum", "tobacco", "blood", "squid", "medicine"]
const AUCTION_EXTRA := ["timber", "iron", "coal", "tea", "sugar", "spices", "cloth", "gunpowder", "shot", "rum"]

func setup(state) -> void:
	gs = state

func _region_mult(port_id: String, good_id: String) -> float:
	var island = Data.get_island(port_id)
	var region: String = island.get("region", "emerald_shallows")
	var factors: Dictionary = REGION_GOOD_FACTOR.get(region, {})
	# category keys
	if good_id == "worm" or good_id == "grub" or good_id == "shiny" or good_id == "blood" or good_id == "squid":
		return 1.0
	if factors.has(good_id):
		return float(factors[good_id])
	if Data.is_fish(good_id):
		return float(factors.get("fish", 1.0))
	# category fallbacks
	var cat := str(Data.get_item(good_id).get("cat", ""))
	if cat == "luxury" and factors.has("spices"):
		return float(factors["spices"])
	return _hash_factor(port_id, good_id)

func _hash_factor(a: String, b: String) -> float:
	var h := hash(a + "|" + b)
	return 0.8 + float(abs(h % 41)) / 100.0   # 0.80 .. 1.20 stable

func price_of(good_id: String, port_id: String) -> int:
	var base := float(Data.item_value(good_id))
	var p := base * _region_mult(port_id, good_id)
	# dynamic supply/demand
	var bias_port: Dictionary = gs.price_bias.get(port_id, {})
	p *= float(bias_port.get(good_id, 1.0))
	# world event modifiers
	var region: String = Data.get_island(port_id).get("region", "")
	var mods: Dictionary = gs.region_mods.get(region, {})
	var m: Dictionary = mods.get(good_id, {})
	if m.has("mult") and int(m.get("until_day", 0)) >= GameState.day:
		p *= float(m["mult"])
	return maxi(1, int(round(p)))

func buy_price(good_id: String, port_id: String) -> int:
	var p := float(price_of(good_id, port_id))
	p *= 1.0 - _trader_discount()
	return maxi(1, int(round(p)))

func sell_price(good_id: String, port_id: String) -> int:
	var p := float(price_of(good_id, port_id))
	# fishmongers pay full value for fish; other goods take a spread
	if Data.is_fish(good_id):
		p *= 0.95 + _fish_demand(port_id)
	else:
		p *= 0.82
	p *= 1.0 + _trader_discount()
	return maxi(1, int(round(p)))

func _trader_discount() -> float:
	return clampf(gs.crew_manager.sum_bonus("trade"), 0.0, 0.3)

func _fish_demand(port_id: String) -> float:
	return float(_hash_factor(port_id, "fishdemand")) * 0.18   # 0.14 .. 0.22

func shop_for(port_id: String, kind: String) -> bool:
	return Data.get_island(port_id).get("shops", []).has(kind)

func stock_for(port_id: String, kind: String) -> Array:
	match kind:
		"general":
			var out := GENERAL_STOCK.duplicate()
			# basic equipment too
			for eid in ["rod_spruce", "rod_reed", "map_basic", "telescope", "lantern_oil", "cutlass", "harpoon"]:
				out.append(eid)
			return out
		"fishmonger":
			return []  # fishmonger only buys
		"blackmarket":
			return BLACKMARKET_STOCK.duplicate()
		"auction":
			var out := AUCTION_EXTRA.duplicate()
			out.append_array(GENERAL_STOCK)
			return out
	return []

func can_shop(port_id: String, kind: String) -> bool:
	return shop_for(port_id, kind)

func buy(good_id: String, qty: int, port_id: String, kind: String) -> bool:
	if qty <= 0 or not shop_for(port_id, kind):
		return false
	if kind == "fishmonger":
		EventBus.notify("The fishmonger only buys, friend.", "warn")
		return false
	# equipment?
	if Data.item_defs.has(good_id) and Data.item_defs[good_id].has("slot"):
		if not Data.item_defs[good_id].has("price"):
			return false
		var cost := int(Data.item_defs[good_id]["price"])
		if not gs.spend_money(cost):
			return false
		if not gs.add_item(good_id, 1):
			gs.add_money(cost)
			return false
		EventBus.notify("Bought %s." % Data.item_name(good_id), "good")
		AudioSys.play("buy")
		gs.add_skill_xp("trading", 4)
		_touch_bias(port_id, good_id, +0.02)
		return true
	# goods
	if Data.is_fish(good_id):
		return false
	if not _in_stock(port_id, kind, good_id):
		return false
	var unit := buy_price(good_id, port_id)
	var total := unit * qty
	if not gs.spend_money(total):
		return false
	if not gs.add_item(good_id, qty):
		gs.add_money(total)
		return false
	AudioSys.play("buy")
	EventBus.notify("Bought %d x %s for %d." % [qty, Data.item_name(good_id), total], "good")
	gs.add_skill_xp("trading", 2 + int(qty / 3))
	if Data.get_item(good_id).get("slot", "") == "rod" or bait_id_is_bait(good_id):
		gs.quest_log.on_event("buy_bait", {"item": good_id})
	_touch_bias(port_id, good_id, 0.015 * qty / maxf(1.0, qty * 0.3))
	return true

func sell(good_id: String, qty: int, port_id: String, kind: String) -> bool:
	if qty <= 0 or not shop_for(port_id, kind):
		return false
	if not gs.has_item(good_id, qty):
		return false
	# fishmonger takes fish (and pearls/treasures?), general takes goods, blackmarket fences anything at a premium
	var accepts := false
	match kind:
		"fishmonger":
			accepts = Data.is_fish(good_id)
		"general":
			accepts = Data.is_good(good_id) or Data.is_fish(good_id)
		"blackmarket":
			accepts = true
		"auction":
			accepts = true
	if not accepts:
		EventBus.notify("They don't trade in that here.", "warn")
		return false
	var unit := sell_price(good_id, port_id)
	var mult := 1.0
	if kind == "blackmarket" and _is_stolenish(good_id):
		mult = 1.35
	var total := int(round(unit * qty * mult))
	gs.remove_item(good_id, qty)
	gs.add_money(total)
	AudioSys.play("sell")
	EventBus.notify("Sold %d x %s for %d." % [qty, Data.item_name(good_id), total], "good")
	gs.add_skill_xp("trading", 2 + int(qty / 3))
	if Data.is_fish(good_id):
		gs.quest_log.on_event("sell_fish", {"fish": good_id})
	_touch_bias(port_id, good_id, -0.012 * mini(qty, 10))
	if Data.is_fish(good_id):
		EventBus.item_removed.emit(good_id, qty)
	return true

func bait_id_is_bait(id: String) -> bool:
	return Data.bait_by_id.has(id)

func _is_stolenish(id: String) -> bool:
	return id in ["coin_silver", "coin_gold", "relic_shard", "idol_bone", "crown_broken", "void_shard", "captains_log"]

func _in_stock(port_id: String, kind: String, good_id: String) -> bool:
	if Data.is_fish(good_id):
		return false
	return good_id in stock_for(port_id, kind)

func _touch_bias(port_id: String, good_id: String, delta: float) -> void:
	if not gs.price_bias.has(port_id):
		gs.price_bias[port_id] = {}
	var port: Dictionary = gs.price_bias[port_id]
	var cur: float = float(port.get(good_id, 1.0))
	port[good_id] = clampf(cur + delta, 0.55, 1.8)

func tick_daily() -> void:
	# supply/demand relaxes back toward 1.0 and events expire
	for port_id in gs.price_bias:
		var port: Dictionary = gs.price_bias[port_id]
		for good_id in port.keys():
			var v: float = float(port[good_id])
			v = lerpf(v, 1.0, 0.15)
			if absf(v - 1.0) < 0.01:
				port.erase(good_id)
			else:
				port[good_id] = v
	for region in gs.region_mods.keys():
		var mods: Dictionary = gs.region_mods[region]
		for good_id in mods.keys():
			if int(mods[good_id].get("until_day", 0)) < GameState.day:
				mods.erase(good_id)

func set_region_mod(region: String, good: String, mult: float, days: int) -> void:
	if not gs.region_mods.has(region):
		gs.region_mods[region] = {}
	gs.region_mods[region][good] = {"mult": mult, "until_day": GameState.day + days}

# cargo sell-all helper for fishmongers
func sell_all_fish(port_id: String) -> int:
	var total := 0
	var ids: Array = gs.inventory.keys()
	for id in ids:
		if Data.is_fish(id) and gs.count_item(id) > 0:
			var n: int = gs.count_item(id)
			if sell(id, n, port_id, "fishmonger"):
				total += 1
	return total
