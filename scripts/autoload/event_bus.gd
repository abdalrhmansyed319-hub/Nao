extends Node
## EventBus — global signal hub. Systems talk to each other without hard references.

# time / world
signal time_changed(day: int, hour: int, minute: int)
signal phase_changed(is_night: bool)
signal season_changed(season_id: String)
signal weather_changed(region_id: String, weather: String)
signal wind_changed(dir: Vector2, strength: float)

# player / economy
signal money_changed(money: int)
signal inventory_changed
signal item_added(item_id: String, count: int)
signal item_removed(item_id: String, count: int)
signal capacity_changed(used: int, cap: int)
signal equipment_changed(slot: String, item_id: String)

# progression
signal skill_xp(skill: String, amount: int, total_xp: int)
signal skill_leveled(skill: String, level: int)
signal reputation_changed(infamy: float, fame: float, respect: float)
signal title_changed(title: String)

# gameplay
signal mode_changed(mode: String)
signal ship_docked(island_id: String)
signal ship_undocked
signal hull_changed(hp: float, max_hp: float)
signal ship_hit(damage: float, component: String)
signal enemy_defeated(ship_name: String, reward_money: int)
signal prize_captured(ship_name: String)
signal fish_caught(fish_id: String, size: float, value: int)
signal creature_registered(entry_kind: String, entry_id: String)
signal location_discovered(island_id: String)
signal dive_started(site_id: String)
signal dive_finished(site_id: String, loot: Array)
signal treasure_dug(treasure_id: String)
signal monster_slain(monster_id: String)

# quests / events
signal quest_started(quest_id: String)
signal quest_step(quest_id: String, step_id: String)
signal quest_completed(quest_id: String)
signal rumor_learned(rumor_id: String)
signal event_choice(event_id: String, result: String)
signal notification(text: String, kind: String)

# world hooks
signal dock_changed(island_id: String, docked: bool)
signal wake_spawned(pos: Vector2, speed: float)
signal shop_opened(kind: String, island_id: String)
signal monster_defeated(monster_id: String)
signal enemy_fired(ship: Node)

# ui
signal panel_toggled(panel_id: String, open: bool)
signal interact_prompt(text: String)
signal dialogue_request(speaker: String, text: String, next)
signal fishing_phase(phase: String, data: Dictionary)
signal save_loaded(slot: int)

func notify(text: String, kind = "info") -> void:
	notification.emit(text, kind)

func prompt(text: String) -> void:
	interact_prompt.emit(text)

func say(speaker: String, text: String, next = Callable()) -> void:
	dialogue_request.emit(speaker, text, next)
