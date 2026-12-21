extends RefCounted
## FishingSystem — species selection, bite odds, minigame math, catches.

var gs

const RARITY_WEIGHT := {"common": 60, "uncommon": 26, "rare": 10, "legendary": 4}
const TIME_PHASE := {"day": [6, 19], "night": [20, 5], "dawn": [5, 7]}

func setup(state) -> void:
	gs = state

func bait_matches(fish: Dictionary, bait: String) -> bool:
	var baits: Array = fish.get("baits", [])
	if baits.is_empty():
		return true
	return bait in baits or "none" in baits

func time_matches(fish: String) -> bool:
	var phase: String = fish
	var hour = TimeSys.get_hour()
	match phase:
		"any": return true
		"day": return hour >= 6 and hour < 19
		"night": return hour >= 20 or hour < 5
		"dawn": return hour >= 5 and hour < 7
	return true

func weather_matches(fish: Dictionary, weather: String) -> bool:
	var w: String = fish.get("weather", "any")
	if w == "any":
		return true
	if w == "storm":
		return weather == "storm"
	if w == "rain":
		return weather == "rain" or weather == "storm"
	if w == "fog":
		return weather == "fog"
	if w == "clear":
		return weather == "clear" or weather == "cloudy"
	return true

func roll_fish(pos: Vector2) -> Dictionary:
	## Pick which species bites right now. Returns {} if nothing bites.
	var region: Dictionary = Data.region_at(pos)
	var weather: String = TimeSys.get_weather(region["id"])
	var depth: String = region.get("depth", "shallow")
	var skill: int = gs.skill_level("fishing")
	var rod_power: float = _rod_power()
	var bait: String = gs.bait_id
	var season_mult: Dictionary = TimeSys.get_season().get("fish_bonus", {})

	var candidates: Array = []
	var total_weight := 0.0
	for f in Data.fish:
		var regions: Array = f.get("regions", [])
		if not regions.has(region["id"]):
			continue
		if int(f.get("skill", 1)) > skill + 6:
			continue
		var w := float(RARITY_WEIGHT.get(f["rarity"], 10))
		# depth preference
		var fdepth: String = f.get("depth", "any")
		if fdepth != "any" and fdepth != depth:
			if not (fdepth == "mid" and depth == "deep") and not (fdepth == "deep" and depth == "mid"):
				w *= 0.35
		# bait preference
		if bait_matches(f, bait):
			w *= 2.2
		else:
			w *= 0.45
		# time / weather
		if not time_matches(f.get("time", "any")):
			w *= 0.3
		if not weather_matches(f, weather):
			w *= 0.25
		# rarity soft-gate by skill
		match f["rarity"]:
			"rare":
				if skill < int(f.get("skill", 10)):
					w *= 0.25
			"legendary":
				if skill < int(f.get("skill", 20)) - 3:
					w *= 0.02
				else:
					w *= 0.5
		# season bonuses
		if season_mult.has("all"):
			w *= float(season_mult["all"])
		if season_mult.has(weather) and f["rarity"] in ["rare", "legendary"]:
			w *= float(season_mult[weather])
		if season_mult.has("night") and TimeSys.is_night():
			w *= float(season_mult["night"])
		# rod power nudges quality
		w *= 1.0 + (rod_power - 1.0) * 0.15 * (1.0 if f["rarity"] in ["rare", "legendary"] else 0.4)
		if w <= 0.0:
			continue
		candidates.append([f, w])
		total_weight += w
	if candidates.is_empty() or total_weight <= 0.0:
		return {}
	# also chance of no bite at all in bad conditions
	var empty_chance := 0.18
	if weather == "storm":
		empty_chance += 0.12
	if TimeSys.is_night() and skill < 4:
		empty_chance += 0.08
	empty_chance -= rod_power * 0.02
	if randf() < clampf(empty_chance, 0.02, 0.4):
		return {}
	var r := randf() * total_weight
	for c in candidates:
		r -= c[1]
		if r <= 0.0:
			return c[0]
	return candidates.back()[0]

func bite_delay() -> float:
	## seconds until a bite after casting
	var base := randf_range(2.5, 9.0)
	base *= 1.0 - clampf(gs.skill_level("fishing") * 0.02, 0.0, 0.4)
	base *= 1.0 - (_rod_power() - 1.0) * 0.12
	return maxf(1.2, base)

func _rod_power() -> float:
	var rod: String = gs.equipment.get("rod", "rod_spruce")
	var def = Data.get_item(rod)
	return float(def.get("power", 1.0))

func struggle_params(fish: Dictionary) -> Dictionary:
	## Minigame tuning for a hooked fish.
	var rarity: String = fish.get("rarity", "common")
	var size: float = randf_range(fish["size"][0], fish["size"][1])
	var size_norm := clampf((size - fish["size"][0]) / maxf(1.0, fish["size"][1] - fish["size"][0]), 0.0, 1.0)
	var stamina := 2.0 + size_norm * 3.0
	match rarity:
		"uncommon": stamina *= 1.4
		"rare": stamina *= 2.0
		"legendary": stamina *= 3.2
	stamina *= 1.0 / maxf(_rod_power(), 0.5)
	stamina *= 1.0 / (1.0 + gs.skill_level("fishing") * 0.03)
	var zone: float = 0.34 + _rod_power() * 0.05 + float(gs.skill_level("fishing")) * 0.004
	zone = clampf(zone - rarity_strength(rarity) * 0.03, 0.14, 0.5)
	return {
		"size": size,
		"stamina": maxf(1.2, stamina),
		"zone": clampf(zone, 0.12, 0.5),
		"speed": 0.55 + rarity_strength(rarity) * 0.25 + size_norm * 0.35,
		"escape_time": 6.0 + (2.0 - rarity_strength(rarity)),
	}

func rarity_strength(rarity: String) -> float:
	match rarity:
		"common": return 0.0
		"uncommon": return 1.0
		"rare": return 2.0
		"legendary": return 3.0
	return 0.0

func complete_catch(fish: Dictionary, size: float) -> void:
	var value := int(round(float(fish["value"]) * (0.75 + 0.5 * clampf((size - fish["size"][0]) / maxf(1.0, fish["size"][1] - fish["size"][0]), 0.0, 1.0))))
	if gs.add_item(fish["id"], 1):
		gs.catches += 1
		gs.stats["catches"] = gs.catches
		gs.encyclopedia.log_fish(fish["id"], size)
		EventBus.fish_caught.emit(fish["id"], size, value)
		gs.quest_log.on_event("catch_fish", {"fish": fish["id"]})
		gs.add_skill_xp("fishing", int(fish.get("xp", 5)))
		AudioSys.play("catch")
		EventBus.notify("Caught %s (%.1f cm)!" % [fish["name"], size], "good")
		# quest hooks
		gs.quest_log.on_event("catch_fish", {"fish": fish["id"]})
	else:
		EventBus.notify("Caught it — but the hold is full.", "warn")

# whaling support
func can_whale_hunt() -> bool:
	return gs.equipment.get("tool", "") in ["harpoon", "harpoon_heavy"]

func harpoon_power() -> float:
	var t: String = gs.equipment.get("tool", "")
	return float(Data.get_item(t).get("power", 1.0)) if Data.item_defs.has(t) else 1.0
