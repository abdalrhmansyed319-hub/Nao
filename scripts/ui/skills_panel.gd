class_name SkillsPanel
extends Control
## SkillsPanel — six skill lines, xp bars, perks, title & reputation.

var ui: UIRoot
var panel: PanelContainer

func setup(root: UIRoot) -> void:
	ui = root
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	panel = UIKit.make_panel("Skills & Standing", 760, 560, true)
	add_child(panel)

func on_open() -> void:
	refresh()

func refresh() -> void:
	var body := UIKit.body(panel)
	for c in body.get_children().slice(2):
		c.queue_free()

	var title_row := HBoxContainer.new()
	title_row.add_theme_constant_override("separation", 10)
	title_row.add_child(UIKit.make_label("Title:", 15, Color("#4a3722")))
	title_row.add_child(UIKit.make_label(GameState.title, 16, Color("#8a5a1a")))
	body.add_child(title_row)
	body.add_child(UIKit.make_label("Infamy %d · Fame %d · Respect %d" % [int(GameState.infamy), int(GameState.fame), int(GameState.respect)], 14, Color("#4a3722")))
	body.add_child(UIKit.make_label(GameState.reputation.describe().capitalize(), 13, Color("#4a3722")))

	for skill in GameState.progression.skills_list():
		var level: int = GameState.skill_level(skill)
		var xp: int = GameState.progression.xp(skill)
		var need: int = GameState.progression.xp_for_level(level)
		var row := VBoxContainer.new()
		row.add_theme_constant_override("separation", 2)
		var top := HBoxContainer.new()
		top.add_theme_constant_override("separation", 8)
		var name := UIKit.make_label("%s — Lv %d" % [GameState.progression.skill_name(skill), level], 15, Color("#2e2418"))
		name.custom_minimum_size = Vector2(230, 0)
		top.add_child(name)
		top.add_child(UIKit.make_label("%d / %d xp" % [xp, need], 13, Color("#4a3722")))
		row.add_child(top)
		var bar := UIKit.framed_bar(xp, need, "ui_fill_cyan", 620, 12)
		row.add_child(bar)
		var perk := UIKit.make_label("Lv %d: %s" % [level + 1, GameState.progression.perk_text(skill, level + 1)], 12, Color("#3d6b3d"))
		row.add_child(perk)
		body.add_child(row)

	var stats := UIKit.make_label("Catches %d · Kills %d · Voyages %d · Playtime %dm" % [
		GameState.catches, GameState.kills, GameState.voyages, int(GameState.play_seconds / 60.0)], 13, Color("#4a3722"))
	body.add_child(stats)

	var close := UIKit.make_button("Close [Esc]", func(): EventBus.panel_toggled.emit("skills", false), 130, 14)
	close.size_flags_horizontal = Control.SIZE_SHRINK_END
	body.add_child(close)
