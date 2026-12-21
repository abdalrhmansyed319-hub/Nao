extends Node
## GameState — the single source of truth for the player's pirate life.
## Composes the simulation subsystems (economy, fishing, progression, ...).

const Systems := {
	"economy": preload("res://scripts/systems/economy.gd"),
	"fishing": preload("res://scripts/systems/fishing.gd"),
	"progression": preload("res://scripts/systems/progression.gd"),
	"reputation": preload("res://scripts/systems/reputation.gd"),
	"crew_manager": preload("res://scripts/systems/crew_manager.gd"),
	"encyclopedia": preload("res://scripts/systems/encyclopedia.gd"),
	"quest_log": preload("res://scripts/systems/quest_log.gd"),
	"event_director": preload("res://scripts/systems/event_director.gd"),
	"diving": preload("res://scripts/systems/diving.gd"),
}

var economy # EconomySystem
var fishing # FishingSystem
var progression # ProgressionSystem
var reputation # ReputationSystem
var crew_manager # CrewSystem
var encyclopedia # EncyclopediaSystem
var quest_log # QuestSystem
var event_director # EventsDirector
var diving # DivingSystem

# ------------------------------------------------------------------ core
var money: int = 120
var inventory: Dictionary = {}          # item_id -> count
var equipment: Dictionary = {}          # slot -> item_id ("rod","tool","weapon","nav")
var bait_id: String = "worm"
var selected_map: String = ""           # active treasure map item id

var ship_id: String = "skiff"
var ship_hp: float = 45.0
var ship_upgrades: Dictionary = {}      # upgrade_id -> tier (1..3)
var ship_pos := Vector2(3200, 6650)
var ship_heading := -PI / 2.0
var docked_at: String = ""              # island id or ""
var sail_trim: float = 0.6
var anchored := false

var prizes: Array = []                  # captured ship ids awaiting sale
var fleet: Array = []                   # owned ship ids beyond the active one

# crew
var crew_hired: Array = []              # crew ids
var morale: float = 70.0
var last_wage_day: int = 0

# progression
var skills: Dictionary = {}             # skill -> {xp:int, level:int}
var infamy: float = 0.0
var fame: float = 0.0
var respect: float = 0.0
var title: String = "Unknown Sailor"

# encyclopedia / discovery
var fish_logged: Dictionary = {}        # fish_id -> {count, biggest}
var creatures_logged: Dictionary = {}   # creature_id -> true
var locations_discovered: Dictionary = {}  # island_id -> true
var monsters_slain: Dictionary = {}
var stats: Dictionary = {}

# quests / lore
var quests_active: Dictionary = {}      # quest_id -> {step_idx}
var quests_done: Dictionary = {}
var rumors_heard: Array = []
var treasures_dug: Array = []
var maps_found: Dictionary = {}         # map item id -> true

# world dynamics (survive save/load)
var price_bias: Dictionary = {}         # port_id -> {good_id: factor}
var region_mods: Dictionary = {}        # region_id -> {good_id: {mult, until_day}}
var event_cooldowns: Dictionary = {}    # event_id -> earliest day
var dug_spots: Array = []               # dig positions already dug
var dive_state: Dictionary = {}         # site_id -> {looted:bool}
var day: int = 1
var mode: String = "sail"
var play_seconds: float = 0.0
var kills: int = 0
var catches: int = 0
var voyages: int = 0

func _ready() -> void:
	economy = Systems["economy"].new()
	fishing = Systems["fishing"].new()
	progression = Systems["progression"].new()
	reputation = Systems["reputation"].new()
	crew_manager = Systems["crew_manager"].new()
	encyclopedia = Systems["encyclopedia"].new()
	quest_log = Systems["quest_log"].new()
	event_director = Systems["event_director"].new()
	diving = Systems["diving"].new()
	for sys in [economy, fishing, progression, reputation, crew_manager,
			encyclopedia, quest_log, event_director, diving]:
		sys.setup(self)
	_new_game_init()

func _new_game_init() -> void:
	for sk in progression.skills_list():
		skills[sk] = {"xp": 0, "level": 0}
	if inventory.is_empty():
		inventory = {"worm": 6, "hardtack": 4}
		equipment = {"rod": "rod_spruce"}
		ship_hp = float(get_ship_def()["hull"])
		locations_discovered["port_mercy"] = true
		quest_log.start_quest("first_voyage")

# ------------------------------------------------------------------ items / money

func add_money(amount: int) -> void:
	money = maxi(0, money + amount)
	EventBus.money_changed.emit(money)

func spend_money(amount: int) -> bool:
	if money < amount:
		EventBus.notify("Not enough coin (%d needed)." % amount, "warn")
		return false
	money -= amount
	EventBus.money_changed.emit(money)
	return true

func count_item(item_id: String) -> int:
	return inventory.get(item_id, 0)

func has_item(item_id: String, count = 1) -> bool:
	return count_item(item_id) >= count

func add_item(item_id: String, count = 1) -> bool:
	var cap := cargo_capacity()
	var used := cargo_used()
	if used + count > cap and _is_cargo(item_id):
		EventBus.notify("Hold is full (%d/%d)." % [used, cap], "warn")
		return false
	inventory[item_id] = count_item(item_id) + count
	EventBus.item_added.emit(item_id, count)
	EventBus.inventory_changed.emit()
	EventBus.capacity_changed.emit(cargo_used(), cargo_capacity())
	return true

func remove_item(item_id: String, count = 1) -> bool:
	if count_item(item_id) < count:
		return false
	inventory[item_id] = count_item(item_id) - count
	if inventory[item_id] <= 0:
		inventory.erase(item_id)
	EventBus.item_removed.emit(item_id, count)
	EventBus.inventory_changed.emit()
	EventBus.capacity_changed.emit(cargo_used(), cargo_capacity())
	return true

func _is_cargo(item_id: String) -> bool:
	# maps and equipped tools are pocket items, not cargo
	if item_id.begins_with("map_"):
		return false
	if item_id in equipment.values():
		return false
	return true

func cargo_capacity() -> int:
	var def := get_ship_def()
	var cap: int = def.get("cargo", 10)
	for up in ["storage"]:
		var tier: int = ship_upgrades.get(up, 0)
		if tier > 0:
			cap += Data.upgrades_by_id(up)["tiers"][tier - 1]["effects"]["cargo"]
	return cap

func cargo_used() -> int:
	var n := 0
	for id in inventory:
		if _is_cargo(id):
			n += inventory[id]
	return n

func get_ship_def() -> Dictionary:
	return Data.get_ship(ship_id)

# ------------------------------------------------------------------ ship stats

func ship_stat(stat: String) -> float:
	## Aggregated ship number after upgrades + crew bonuses.
	var def := get_ship_def()
	var base: float = float(def.get(stat, 0.0))
	if stat == "damage":
		base = float(def.get("cannons", 0)) * 7.0
	for up in Data.upgrades:
		var slot: String = up["slot"]
		var tier: int = ship_upgrades.get(up["id"], 0)
		if tier > 0 and up["tiers"][tier - 1]["effects"].has(stat):
			base += float(up["tiers"][tier - 1]["effects"][stat])
	# crew bonuses
	var mult := 1.0
	if stat == "speed":
		mult += crew_manager.sum_bonus("wind") + _upg_effect("navigation", "wind")
	elif stat == "turn":
		mult += crew_manager.sum_bonus("turn")
	elif stat == "damage":
		mult += crew_manager.sum_bonus("damage") + _upg_effect("cannons", "damage")
	elif stat == "hull":
		mult += crew_manager.sum_bonus("hull")
	return base * mult if stat in ["speed", "turn", "damage", "hull"] else base

func _upg_effect(up_id: String, effect: String) -> float:
	var tier: int = ship_upgrades.get(up_id, 0)
	if tier <= 0:
		return 0.0
	var effects: Dictionary = Data.upgrades_by_id(up_id)["tiers"][tier - 1]["effects"]
	return float(effects.get(effect, 0.0))

func max_hull() -> float:
	return ship_stat("hull")

func hull_frac() -> float:
	return clampf(ship_hp / maxf(max_hull(), 1.0), 0.0, 1.0)

func damage_ship(amount: float) -> void:
	var armor := _upg_effect("armor", "armor")
	amount *= (1.0 - clampf(armor, 0.0, 0.8))
	ship_hp = maxf(0.0, ship_hp - amount)
	EventBus.hull_changed.emit(ship_hp, max_hull())
	if ship_hp <= 0.0:
		_ship_sunk()

func _ship_sunk() -> void:
	EventBus.notify("Your ship has gone down! You wake on a raft, poorer but alive.", "bad")
	reputation.add_rep(-5, -10, -5)
	money = int(money * 0.6)
	var lost := []
	for id in inventory:
		lost.append(id)
	for id in lost:
		inventory[id] = int(inventory[id] * 0.5)
		if inventory[id] <= 0:
			inventory.erase(id)
	ship_id = "skiff"
	ship_upgrades = {}
	ship_hp = float(get_ship_def()["hull"])
	ship_pos = Vector2(3300, 6500)
	docked_at = "port_mercy"
	anchored = false
	EventBus.hull_changed.emit(ship_hp, max_hull())
	EventBus.inventory_changed.emit()

func repair_full_cost() -> int:
	return int(ceil((max_hull() - ship_hp) * Data.repair_cost_per_hp))

func repair(amount_hp: float) -> int:
	var cost := int(ceil(amount_hp * Data.repair_cost_per_hp))
	if not spend_money(cost):
		return 0
	ship_hp = minf(max_hull(), ship_hp + amount_hp)
	EventBus.hull_changed.emit(ship_hp, max_hull())
	return cost

# ------------------------------------------------------------------ progression helpers

func add_skill_xp(skill: String, amount: int) -> void:
	progression.add_xp(skill, amount)

func skill_level(skill: String) -> int:
	return int(skills.get(skill, {}).get("level", 0))

func add_rep(inf: float, fam: float, res: float) -> void:
	reputation.add_rep(inf, fam, res)

# ------------------------------------------------------------------ serialization

func to_dict() -> Dictionary:
	return {
		"version": 1,
		"money": money,
		"inventory": inventory.duplicate(true),
		"equipment": equipment.duplicate(true),
		"bait_id": bait_id,
		"selected_map": selected_map,
		"ship_id": ship_id,
		"ship_hp": ship_hp,
		"ship_upgrades": ship_upgrades.duplicate(true),
		"ship_pos": [ship_pos.x, ship_pos.y],
		"ship_heading": ship_heading,
		"docked_at": docked_at,
		"sail_trim": sail_trim,
		"anchored": anchored,
		"prizes": prizes.duplicate(true),
		"fleet": fleet.duplicate(true),
		"crew_hired": crew_hired.duplicate(true),
		"morale": morale,
		"last_wage_day": last_wage_day,
		"skills": skills.duplicate(true),
		"infamy": infamy, "fame": fame, "respect": respect, "title": title,
		"fish_logged": fish_logged.duplicate(true),
		"creatures_logged": creatures_logged.duplicate(true),
		"locations_discovered": locations_discovered.duplicate(true),
		"monsters_slain": monsters_slain.duplicate(true),
		"stats": stats.duplicate(true),
		"quests_active": quests_active.duplicate(true),
		"quests_done": quests_done.duplicate(true),
		"rumors_heard": rumors_heard.duplicate(true),
		"treasures_dug": treasures_dug.duplicate(true),
		"maps_found": maps_found.duplicate(true),
		"price_bias": price_bias.duplicate(true),
		"region_mods": region_mods.duplicate(true),
		"event_cooldowns": event_cooldowns.duplicate(true),
		"dug_spots": dug_spots.duplicate(true),
		"dive_state": dive_state.duplicate(true),
		"day": day,
		"mode": mode,
		"play_seconds": play_seconds,
		"kills": kills,
		"catches": catches,
		"voyages": voyages,
		"time": TimeSys.to_dict(),
	}

func from_dict(d: Dictionary) -> void:
	money = int(d.get("money", 0))
	inventory = _dict_of(d.get("inventory", {}))
	equipment = _dict_of(d.get("equipment", {}))
	bait_id = d.get("bait_id", "worm")
	selected_map = d.get("selected_map", "")
	ship_id = d.get("ship_id", "skiff")
	ship_hp = float(d.get("ship_hp", 45))
	ship_upgrades = _dict_of(d.get("ship_upgrades", {}))
	var sp: Array = d.get("ship_pos", [3200, 6650])
	ship_pos = Vector2(sp[0], sp[1])
	ship_heading = float(d.get("ship_heading", -PI / 2))
	docked_at = d.get("docked_at", "")
	sail_trim = float(d.get("sail_trim", 0.6))
	anchored = bool(d.get("anchored", false))
	prizes = (d.get("prizes", []) as Array).duplicate(true)
	fleet = (d.get("fleet", []) as Array).duplicate(true)
	crew_hired = (d.get("crew_hired", []) as Array).duplicate(true)
	morale = float(d.get("morale", 70))
	last_wage_day = int(d.get("last_wage_day", 0))
	skills = _dict_of(d.get("skills", {}))
	for sk in progression.skills_list():
		if not skills.has(sk):
			skills[sk] = {"xp": 0, "level": 0}
	infamy = float(d.get("infamy", 0))
	fame = float(d.get("fame", 0))
	respect = float(d.get("respect", 0))
	title = d.get("title", "Unknown Sailor")
	fish_logged = _dict_of(d.get("fish_logged", {}))
	creatures_logged = _dict_of(d.get("creatures_logged", {}))
	locations_discovered = _dict_of(d.get("locations_discovered", {}))
	monsters_slain = _dict_of(d.get("monsters_slain", {}))
	stats = _dict_of(d.get("stats", {}))
	quests_active = _dict_of(d.get("quests_active", {}))
	quests_done = _dict_of(d.get("quests_done", {}))
	rumors_heard = (d.get("rumors_heard", []) as Array).duplicate(true)
	treasures_dug = (d.get("treasures_dug", []) as Array).duplicate(true)
	maps_found = _dict_of(d.get("maps_found", {}))
	price_bias = _dict_of(d.get("price_bias", {}))
	region_mods = _dict_of(d.get("region_mods", {}))
	event_cooldowns = _dict_of(d.get("event_cooldowns", {}))
	dug_spots = (d.get("dug_spots", []) as Array).duplicate(true)
	dive_state = _dict_of(d.get("dive_state", {}))
	day = int(d.get("day", 1))
	mode = d.get("mode", "sail")
	play_seconds = float(d.get("play_seconds", 0))
	kills = int(d.get("kills", 0))
	catches = int(d.get("catches", 0))
	voyages = int(d.get("voyages", 0))
	if d.has("time"):
		TimeSys.from_dict(d["time"])
	EventBus.money_changed.emit(money)
	EventBus.inventory_changed.emit()
	EventBus.hull_changed.emit(ship_hp, max_hull())
	EventBus.reputation_changed.emit(infamy, fame, respect)
	EventBus.capacity_changed.emit(cargo_used(), cargo_capacity())

func _dict_of(v) -> Dictionary:
	return v if v is Dictionary else {}
