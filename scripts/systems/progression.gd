extends RefCounted
## ProgressionSystem — six skill lines with levels, perks and derived bonuses.

const SKILLS := {
	"sailing": {"name": "Sailing", "icon": "sail", "desc": "Wind reading, trim work and helm control."},
	"fishing": {"name": "Fishing", "icon": "fish", "desc": "Patience, feel for the bite, and strong arms."},
	"combat": {"name": "Combat", "icon": "sword", "desc": "Gunnery, boarding and surviving broadsides."},
	"trading": {"name": "Trading", "icon": "coin", "desc": "Reading markets before they read you."},
	"diving": {"name": "Diving", "icon": "oxygen", "desc": "Lungs, nerve, and knowing when to ascend."},
	"exploration": {"name": "Exploration", "icon": "map", "desc": "Charts, ruins, rumours and horizons."},
}

var gs

func setup(state) -> void:
	gs = state

func skills_list() -> Array:
	return SKILLS.keys()

func skill_name(skill: String) -> String:
	return SKILLS.get(skill, {}).get("name", skill)

func xp_for_level(level: int) -> int:
	return 50 + level * 45 + int(level * level * 4)

func add_xp(skill: String, amount: int) -> void:
	if amount <= 0:
		return
	if not gs.skills.has(skill):
		gs.skills[skill] = {"xp": 0, "level": 0}
	var entry: Dictionary = gs.skills[skill]
	entry["xp"] = int(entry["xp"]) + amount
	EventBus.skill_xp.emit(skill, amount, int(entry["xp"]))
	var leveled := false
	while int(entry["level"]) < 50 and int(entry["xp"]) >= xp_for_level(int(entry["level"])):
		entry["xp"] = int(entry["xp"]) - xp_for_level(int(entry["level"]))
		entry["level"] = int(entry["level"]) + 1
		leveled = true
		EventBus.skill_leveled.emit(skill, int(entry["level"]))
		EventBus.notify("%s reached level %d." % [skill_name(skill), int(entry["level"])], "good")
		AudioSys.play("discovery", -6.0)
	if leveled:
		_check_title()

func level(skill: String) -> int:
	return int(gs.skills.get(skill, {}).get("level", 0))

func xp(skill: String) -> int:
	return int(gs.skills.get(skill, {}).get("xp", 0))

func perk_text(skill: String, level: int) -> String:
	match skill:
		"fishing":
			var texts := ["", "Wider struggle zone", "Bites come faster", "Rare fish notice your bait",
				"Stronger line (less stamina drain)", "The sea gifts you better sizes"]
			return texts[mini(level, texts.size() - 1)]
		"sailing":
			var texts := ["", "Crisper turns", "Better trim response", "Wind reads earlier",
				"Faster through gales", "The hull hums with speed"]
			return texts[mini(level, texts.size() - 1)]
		"combat":
			var texts := ["", "Reload drills", "Aim for the waterline", "Board without panic",
				"Repel boarders", "Broadside thunder"]
			return texts[mini(level, texts.size() - 1)]
		"trading":
			var texts := ["", "Haggled a little", "Know the spread", "Friends in warehouses",
				"Credit on your word", "Market whisperer"]
			return texts[mini(level, texts.size() - 1)]
		"diving":
			var texts := ["", "Longer breaths", "Steady hands below", "Deeper comfort",
				"Pressure is a rumour", "A creature of the deep"]
			return texts[mini(level, texts.size() - 1)]
		"exploration":
			var texts := ["", "Reads old charts", "Spots coves", "Finds hidden landings",
				"Remembers every horizon", "Living atlas"]
			return texts[mini(level, texts.size() - 1)]
	return ""

func apply_passives() -> void:
	## Called occasionally to bake level bonuses into derived stats.
	# Fishing level already read live by FishingSystem; exploration grants
	# map range via World; diving reads level in DivingSystem.
	pass

func _check_title() -> void:
	var new_title: String = gs.title
	var best := -1.0
	for t in Data.titles:
		var score := -1.0
		if t.has("infamy") and gs.infamy >= float(t["infamy"]):
			score = gs.infamy
		if t.has("fame") and gs.fame >= float(t["fame"]):
			score = maxf(score, gs.fame + 0.5)
		if t.has("trade") and level("trading") >= int(t["trade"]):
			score = maxf(score, gs.respect + 0.1)
		if t.has("fishing") and level("fishing") >= int(t["fishing"]):
			score = maxf(score, gs.fame + 0.2)
		if t.has("diving") and level("diving") >= int(t["diving"]):
			score = maxf(score, gs.fame + 0.3)
		if score > best:
			best = score
			new_title = t["name"]
	if new_title != gs.title and best >= 0.0:
		gs.title = new_title
		EventBus.title_changed.emit(new_title)
		EventBus.notify("You are now known as: %s" % new_title, "good")
