extends Node
## SaveManager — JSON save slots in user://saves.

const SAVE_DIR := "user://saves/"
const SLOTS := 3

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)

func _slot_path(slot: int) -> String:
	return SAVE_DIR + "slot_%d.json" % slot

func has_save(slot: int) -> bool:
	return FileAccess.file_exists(_slot_path(slot))

func save_game(slot: int) -> bool:
	var data = GameState.to_dict()
	data["meta"] = {
		"day": GameState.day,
		"money": GameState.money,
		"clock": TimeSys.clock_text(),
		"ship": GameState.ship_id,
		"saved_at": Time.get_datetime_string_from_system(false, true),
	}
	var f := FileAccess.open(_slot_path(slot), FileAccess.WRITE)
	if f == null:
		EventBus.notify("Could not write save (slot %d)." % slot, "bad")
		return false
	f.store_string(JSON.stringify(data))
	f.close()
	EventBus.notify("Game saved to slot %d." % slot, "good")
	return true

func load_game(slot: int) -> bool:
	if not has_save(slot):
		EventBus.notify("Slot %d is empty." % slot, "warn")
		return false
	var f := FileAccess.open(_slot_path(slot), FileAccess.READ)
	if f == null:
		return false
	var txt := f.get_as_text()
	f.close()
	var parsed = JSON.parse_string(txt)
	if not (parsed is Dictionary):
		EventBus.notify("Save file is corrupted.", "bad")
		return false
	GameState.from_dict(parsed)
	EventBus.save_loaded.emit(slot)
	EventBus.notify("Game loaded from slot %d." % slot, "good")
	return true

func slot_info(slot: int) -> Dictionary:
	if not has_save(slot):
		return {}
	var f := FileAccess.open(_slot_path(slot), FileAccess.READ)
	if f == null:
		return {}
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if parsed is Dictionary and parsed.has("meta"):
		return parsed["meta"]
	return {}

func delete_save(slot: int) -> void:
	if has_save(slot):
		DirAccess.remove_absolute(_slot_path(slot))
