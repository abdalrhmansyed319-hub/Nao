extends RefCounted
## ReputationSystem — infamy, fame, respect + how the world reacts to them.

var gs

func setup(state) -> void:
	gs = state

func add_rep(inf: float, fam: float, res: float) -> void:
	gs.infamy = clampf(gs.infamy + inf, 0.0, 200.0)
	gs.fame = clampf(gs.fame + fam, 0.0, 200.0)
	gs.respect = clampf(gs.respect + res, 0.0, 200.0)
	EventBus.reputation_changed.emit(gs.infamy, gs.fame, gs.respect)
	progression_check()

func progression_check() -> void:
	var before: String = gs.title
	var title := "Unknown Sailor"
	if gs.infamy >= 100:
		title = "Scourge of the Shallows"
	elif gs.infamy >= 40:
		title = "Wanted: Dead or Afloat"
	elif gs.fame >= 100:
		title = "Living Legend"
	elif gs.fame >= 40:
		title = "Charted Horizon"
	elif gs.respect >= 60 and gs.skill_level("trading") >= 20:
		title = "Merchant Prince"
	elif gs.skill_level("fishing") >= 30:
		title = "Thousand-Cast Angler"
	elif gs.skill_level("diving") >= 30:
		title = "Deepwater Ghost"
	elif gs.fame >= 15:
		title = "Known Sailor"
	elif gs.infamy >= 15:
		title = "Petty Rogue"
	if title != gs.title:
		gs.title = title
		EventBus.title_changed.emit(title)
		EventBus.notify("The ports now call you: %s" % title, "good")

func navy_hostile() -> bool:
	return gs.infamy >= 60.0

func pirate_respect() -> float:
	## Pirates like a successful brigand; distrust soft merchants.
	return clampf(gs.infamy / 100.0, 0.0, 1.0)

func safe_port_price_mult() -> float:
	## Infamous sailors pay more in law-abiding ports, less in havens.
	if gs.infamy >= 60:
		return 1.12
	if gs.fame >= 60:
		return 0.95
	return 1.0

func describe() -> String:
	var parts: Array = []
	if gs.infamy >= 40:
		parts.append("feared")
	elif gs.infamy >= 15:
		parts.append("notorious")
	if gs.fame >= 40:
		parts.append("celebrated")
	elif gs.fame >= 15:
		parts.append("known")
	if gs.respect >= 40:
		parts.append("respected")
	elif gs.respect >= 15:
		parts.append("reliable")
	if parts.is_empty():
		return "an unremarkable soul"
	return "a " + " and ".join(parts) + " soul"

func on_enemy_sunk(faction: String) -> void:
	match faction:
		"pirate":
			add_rep(3, 2, 0)
		"merchant":
			add_rep(7, -4, -3)
		"navy":
			add_rep(12, 4, -8)
		"fishing":
			add_rep(5, -5, -4)

func on_merchant_saved() -> void:
	add_rep(-2, 8, 4)
