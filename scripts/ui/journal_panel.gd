class_name JournalPanel
extends Control
## JournalPanel — active tales, finished tales, rumour scraps, dig maps.

var ui: UIRoot
var panel: PanelContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("Captain's Journal", 800, 560, true)
	add_child(panel)

func on_open() -> void:
	refresh()

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children().slice(2):
		c.queue_free()

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(740, 430)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 8)
	scroll.add_child(list)

	var active = GameState.quest_log.active_quests()
	if active.is_empty():
		list.add_child(UIKit.make_label("No active tales. Ask at harbormasters and taverns.", 15, Color("#4a3722")))
	for entry in active:
		var q: Dictionary = entry["quest"]
		list.add_child(UIKit.make_label("%s  (%s)" % [str(q.get("name", "")), str(q.get("type", ""))], 16, Color("#8a5a1a")))
		if q.has("intro"):
			list.add_child(UIKit.rich(str(q.get("intro", "")), 13, Color("#4a3722")))
		var idx := 0
		for step in q["steps"]:
			var done := idx < int(entry["idx"])
			var now: bool = idx == int(entry["idx"])
			var prefix := "✓ " if done else ("→ " if now else "  ")
			var color := Color("#3d6b3d") if done else (Color("#2e2418") if now else Color("#8a8070"))
			var text: String = str(step.get("text", ""))
			if now and int(step.get("count", 1)) > 1:
				text += "  (%d/%d)" % [int(entry.get("progress", 0)), int(step.get("count", 1))]
			var l := UIKit.make_label(prefix + text, 14, color)
			list.add_child(l)
			idx += 1
		list.add_child(UIKit.make_label("reward: %s" % _reward_text(q), 12, Color("#8a5a1a")))
		list.add_child(UIKit.make_label("", 8))

	var done_ids: Array = GameState.quests_done.keys()
	if not done_ids.is_empty():
		list.add_child(UIKit.make_label("Tales already told", 15, Color("#8a5a1a")))
		for qid in done_ids:
			list.add_child(UIKit.make_label("✓ " + GameState.quest_log.quest_text(str(qid)), 13, Color("#3d6b3d")))

	if not GameState.rumors_heard.is_empty():
		list.add_child(UIKit.make_label("Rumour scraps", 15, Color("#8a5a1a")))
		for r in GameState.rumors_heard:
			list.add_child(UIKit.rich("• %s" % str(r.get("text", str(r))), 13, Color("#4a3722")))

	var maps: Array = []
	for id in GameState.maps_found:
		if not GameState.treasures_dug.has(str(id)):
			maps.append(str(id))
	if not maps.is_empty():
		list.add_child(UIKit.make_label("Treasure maps (dig on the marked shore)", 15, Color("#8a5a1a")))
		for id in maps:
			list.add_child(UIKit.make_label("✦ " + Data.item_name(id), 13, Color("#8a5a1a")))

	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("journal", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)

func _reward_text(q: Dictionary) -> String:
	var r: Dictionary = q.get("reward", {})
	var parts: Array = []
	if r.has("money"):
		parts.append("%d ◉" % int(r["money"]))
	if r.has("item"):
		parts.append(Data.item_name(str(r["item"])))
	if r.has("xp"):
		for sk in r["xp"]:
			parts.append("%s +%d" % [str(sk).capitalize(), int(r["xp"][sk])])
	return ", ".join(parts) if parts else "glory"
