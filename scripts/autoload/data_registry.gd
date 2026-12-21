extends Node
## Data — loads every JSON content file once and answers lookups for all systems.

const DATA_DIR := "res://data/"

var regions: Dictionary = {}
var seasons: Array = []
var islands: Array = []
var dive_sites: Array = []
var fish: Array = []
var baits: Array = []
var goods: Array = []
var equipment: Array = []
var treasure_maps: Array = []
var ships: Array = []
var upgrades: Array = []
var repair_cost_per_hp: int = 2
var crew: Array = []
var crew_roles: Dictionary = {}
var wage_day: int = 7
var morale_start: int = 70
var events: Array = []
var event_results: Dictionary = {}
var monsters: Array = []
var whales: Array = []
var whaling: Dictionary = {}
var quests: Array = []
var titles: Array = []

# fast lookup dicts
var fish_by_id: Dictionary = {}
var item_defs: Dictionary = {}      # id -> def (goods + equipment + maps)
var ship_by_id: Dictionary = {}
var island_by_id: Dictionary = {}
var crew_by_id: Dictionary = {}
var bait_by_id: Dictionary = {}

func _ready() -> void:
	_load_all()

func _load_all() -> void:
	var regions_doc := _json("regions.json")
	regions = {}
	for r in regions_doc.get("regions", []):
		regions[r["id"]] = r
	seasons = regions_doc.get("seasons", [])

	var islands_doc := _json("islands.json")
	islands = islands_doc.get("islands", [])
	dive_sites = islands_doc.get("dive_sites", [])
	for i in islands:
		island_by_id[i["id"]] = i

	var fish_doc := _json("fish.json")
	fish = fish_doc.get("fish", [])
	baits = fish_doc.get("baits", [])
	for f in fish:
		fish_by_id[f["id"]] = f
	for b in baits:
		bait_by_id[b["id"]] = b
		item_defs[b["id"]] = {"id": b["id"], "name": b.get("name", b["id"]), "base": b.get("price", 4),
			"cat": "bait", "desc": b.get("desc", "Fish food.")}

	var items_doc := _json("items.json")
	goods = items_doc.get("goods", [])
	equipment = items_doc.get("equipment", [])
	treasure_maps = items_doc.get("treasure_maps", [])
	for g in goods:
		item_defs[g["id"]] = g
	for e in equipment:
		item_defs[e["id"]] = e
	for m in treasure_maps:
		item_defs[m["id"]] = m

	var ships_doc := _json("ships.json")
	ships = ships_doc.get("ships", [])
	upgrades = ships_doc.get("upgrades", [])
	repair_cost_per_hp = ships_doc.get("repair_cost_per_hp", 2)
	for s in ships:
		ship_by_id[s["id"]] = s

	var crew_doc := _json("crew.json")
	crew = crew_doc.get("crew", [])
	crew_roles = crew_doc.get("roles", {})
	wage_day = crew_doc.get("wage_day", 7)
	morale_start = crew_doc.get("morale_start", 70)
	for c in crew:
		crew_by_id[c["id"]] = c

	var events_doc := _json("events.json")
	events = events_doc.get("events", [])
	event_results = events_doc.get("event_results", {})

	var monsters_doc := _json("monsters.json")
	monsters = monsters_doc.get("monsters", [])
	whales = monsters_doc.get("whales", [])
	whaling = monsters_doc.get("whaling", {})

	var quests_doc := _json("quests.json")
	quests = quests_doc.get("quests", [])
	titles = quests_doc.get("titles", [])

func _json(fname: String) -> Dictionary:
	var path := DATA_DIR + fname
	if not FileAccess.file_exists(path):
		push_error("Data file missing: " + path)
		return {}
	var txt := FileAccess.get_file_as_string(path)
	var parsed = JSON.parse_string(txt)
	if parsed == null:
		push_error("JSON parse failed: " + path)
		return {}
	return parsed

# ------------------------------------------------------------------ lookups

func get_region(region_id: String) -> Dictionary:
	return regions.get(region_id, {})

func get_island(island_id: String) -> Dictionary:
	return island_by_id.get(island_id, {})

func get_fish(fish_id: String) -> Dictionary:
	return fish_by_id.get(fish_id, {})

func get_ship(ship_id: String) -> Dictionary:
	return ship_by_id.get(ship_id, {})

func get_item(item_id: String) -> Dictionary:
	return item_defs.get(item_id, {})

func get_bait(bait_id: String) -> Dictionary:
	return bait_by_id.get(bait_id, {})

func get_crew(crew_id: String) -> Dictionary:
	return crew_by_id.get(crew_id, {})

func upgrades_by_id(up_id: String) -> Dictionary:
	for u in upgrades:
		if u["id"] == up_id:
			return u
	return {}

func get_monster(monster_id: String) -> Dictionary:
	for m in monsters:
		if m["id"] == monster_id:
			return m
	return {}

func get_quest(quest_id: String) -> Dictionary:
	for q in quests:
		if q["id"] == quest_id:
			return q
	return {}

func region_at(pos: Vector2) -> Dictionary:
	# nearest region center weighted by radius; falls back to closest overall
	var best: Dictionary = {}
	var best_score := INF
	for rid in regions:
		var r: Dictionary = regions[rid]
		var c: Array = r["center"]
		var d := Vector2(pos.x - c[0], pos.y - c[1]).length()
		var radius: float = r["radius"]
		var score: float = d / maxf(radius, 1.0)
		if score < best_score:
			best_score = score
			best = r
	return best

func region_colors_at(pos: Vector2) -> Dictionary:
	# blended deep/shallow/foam colors of the two nearest regions (smooth borders)
	var scored: Array = []
	for rid in regions:
		var r: Dictionary = regions[rid]
		var c: Array = r["center"]
		var d := Vector2(pos.x - c[0], pos.y - c[1]).length()
		scored.append([d, r])
	scored.sort_custom(func(a, b): return a[0] < b[0])
	var r1: Dictionary = scored[0][1]
	if scored.size() == 1:
		return r1
	var r2: Dictionary = scored[1][1]
	var d1: float = scored[0][0]
	var d2: float = scored[1][0]
	var t := clampf(d1 / maxf(d1 + d2, 1.0), 0.0, 1.0)  # t=0 -> fully r1
	return {
		"deep": _lerp_col(r1["water_deep"], r2["water_deep"], t),
		"shallow": _lerp_col(r1["water_shallow"], r2["water_shallow"], t),
		"foam": _lerp_col(r1["foam"], r2["foam"], t),
		"danger": lerpf(r1["danger"], r2["danger"], t),
		"id": r1["id"] if t < 0.5 else r2["id"],
	}

func _lerp_col(a: Array, b: Array, t: float) -> Array:
	return [lerpf(a[0], b[0], t), lerpf(a[1], b[1], t), lerpf(a[2], b[2], t)]

func is_fish(id: String) -> bool:
	return fish_by_id.has(id)

func is_good(id: String) -> bool:
	for g in goods:
		if g["id"] == id:
			return true
	return false

func item_name(id: String) -> String:
	if fish_by_id.has(id):
		return fish_by_id[id]["name"]
	if item_defs.has(id):
		return item_defs[id]["name"]
	return id

func item_desc(id: String) -> String:
	if fish_by_id.has(id):
		return fish_by_id[id]["desc"]
	if item_defs.has(id):
		return item_defs[id].get("desc", "")
	return ""

func item_value(id: String) -> int:
	if fish_by_id.has(id):
		return fish_by_id[id]["value"]
	if item_defs.has(id):
		return item_defs[id].get("base", item_defs[id].get("price", 1))
	return 1
