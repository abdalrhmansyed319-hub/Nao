extends RefCounted
## CrewSystem — hiring, roles, daily wages, morale and derived crew bonuses.

var gs

func setup(state) -> void:
	gs = state

func roster() -> Array:
	var out: Array = []
	for id in gs.crew_hired:
		out.append(Data.get_crew(id))
	return out

func available_at(port_id: String) -> Array:
	## Recruits hang out in taverns of their hometown (or anywhere at a premium).
	var out: Array = []
	for c in Data.crew:
		if gs.crew_hired.has(c["id"]):
			continue
		var cost := int(c.get("recruit_cost", 100))
		if c.get("hometown", "") != port_id:
			cost = int(cost * 1.5)
		var entry: Dictionary = c.duplicate(true)
		entry["cost"] = cost
		out.append(entry)
	return out

func hire(crew_id: String, port_id: String) -> bool:
	var c = Data.get_crew(crew_id)
	if c.is_empty() or gs.crew_hired.has(crew_id):
		return false
	if not Data.get_island(port_id).get("shops", []).has("tavern"):
		return false
	var cost := int(c.get("recruit_cost", 100))
	if c.get("hometown", "") != port_id:
		cost = int(cost * 1.5)
	if not gs.spend_money(cost):
		return false
	gs.crew_hired.append(crew_id)
	AudioSys.play("buy")
	EventBus.notify("%s signs on as %s." % [c["name"], role_label(c["role"])], "good")
	gs.add_skill_xp("exploration", 5)
	return true

func dismiss(crew_id: String) -> bool:
	if not gs.crew_hired.has(crew_id):
		return false
	gs.crew_hired.erase(crew_id)
	EventBus.notify("%s walks the plank of your employ (no hard feelings)." % Data.get_crew(crew_id).get("name", crew_id), "info")
	return true

func role_label(role: String) -> String:
	return Data.crew_roles.get(role, {}).get("label", role)

func count_role(role: String) -> int:
	var n := 0
	for c in roster():
		if c["role"] == role:
			n += 1
	return n

func sum_bonus(field: String) -> float:
	## Sum of multiplicative crew bonuses for a derived stat.
	var total := 0.0
	for c in roster():
		var b: Dictionary = c.get("bonus", {})
		if b.has(field):
			total += float(b[field])
	return total

func capacity_slots() -> int:
	## How many hands the current ship can carry (plus captain).
	return int(gs.get_ship_def().get("crew_max", 2))

func can_recruit_more() -> bool:
	return gs.crew_hired.size() < capacity_slots()

func daily_wage() -> int:
	var total := 0
	for c in roster():
		total += int(c.get("wage", 10))
	var mult := 1.0 + sum_bonus("wages")
	total = int(round(total * mult))
	return maxi(0, total)

func settle_day(day: int) -> void:
	if gs.last_wage_day >= day:
		return
	gs.last_wage_day = day
	var wage := daily_wage()
	var food_needed := maxi(0, gs.crew_hired.size() - 1)   # captain doesn't eat your stores
	# eat food first
	var eaten := 0
	for food in ["cooked_fish", "fruit", "hardtack"]:
		while eaten < food_needed and gs.has_item(food):
			gs.remove_item(food, 1)
			eaten += 1
	if wage > 0:
		if gs.money >= wage:
			gs.add_money(-wage)
			EventBus.notify("Crew wages paid: %d." % wage, "info")
			gs.morale = clampf(gs.morale + 4.0 + sum_bonus("morale") * 10.0, 0.0, 100.0)
		else:
			EventBus.notify("You couldn't afford wages (%d)." % wage, "bad")
			gs.morale = clampf(gs.morale - 18.0, 0.0, 100.0)
	else:
		gs.morale = clampf(gs.morale + 2.0, 0.0, 100.0)
	if eaten < food_needed:
		gs.morale = clampf(gs.morale - (food_needed - eaten) * 4.0, 0.0, 100.0)
		if food_needed - eaten > 0:
			EventBus.notify("The crew dined on hardtack and glares.", "warn")
	if gs.morale < 15.0 and randf() < 0.4:
		EventBus.notify("Whispers of mutiny slither below decks.", "bad")
		gs.add_rep(-2, -2, -3)
	EventBus.hull_changed.emit(gs.ship_hp, gs.max_hull())

func morale_mult() -> float:
	## Efficiency multiplier from morale (0.75 .. 1.1).
	return clampf(0.75 + gs.morale / 100.0 * 0.35, 0.6, 1.1)

func rest_at_tavern() -> int:
	var cost := 6 * maxi(1, gs.crew_hired.size())
	if gs.docked_at == "" or not gs.spend_money(cost):
		return 0
	gs.morale = clampf(gs.morale + 25.0, 0.0, 100.0)
	# wait until morning
	var hour = TimeSys.get_hour()
	if hour >= 20 or hour < 6:
		TimeSys.advance_minutes(TimeSys.time_until(6))
	EventBus.notify("The crew sleeps off the sea. Morale restored.", "good")
	AudioSys.play("tavern_loop" if false else "bell", -6.0)
	return cost
