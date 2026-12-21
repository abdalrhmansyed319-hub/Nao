class_name UIKit
extends RefCounted
## UIKit — shared static builders so every panel looks like one game.

static var font: Font = null
static var _fonts_tried := false

static func ensure_fonts() -> Font:
	if _fonts_tried:
		return font
	_fonts_tried = true
	var path := "res://assets/fonts/ui_regular.ttf"
	if FileAccess.file_exists(path):
		var ff := FontFile.new()
		ff.load_dynamic_font(path)
		font = ff
	return font

static func _tex_rect(tex_name: String) -> StyleBoxTexture:
	var sb := StyleBoxTexture.new()
	sb.texture = Art.tex(tex_name)
	sb.texture_margin_left = 14
	sb.texture_margin_right = 14
	sb.texture_margin_top = 14
	sb.texture_margin_bottom = 14
	sb.content_margin_left = 18
	sb.content_margin_right = 18
	sb.content_margin_top = 14
	sb.content_margin_bottom = 16
	return sb

static func make_panel(title: String, width = 720.0, height = 520.0, parchment = false) -> PanelContainer:
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(width, height)
	p.add_theme_stylebox_override("panel", _tex_rect("ui_panel_parchment" if parchment else "ui_panel_wood"))
	p.visible = false
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	if title != "":
		var vbox := VBoxContainer.new()
		vbox.name = "Body"
		var t := Label.new()
		t.text = title
		t.add_theme_font_size_override("font_size", 22)
		t.add_theme_color_override("font_color", Color("#f6e6c4") if not parchment else Color("#4a3722"))
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		vbox.add_child(t)
		var div := TextureRect.new()
		div.texture = Art.tex("ui_divider")
		div.stretch_mode = TextureRect.STRETCH_TILE
		div.custom_minimum_size = Vector2(0, 6)
		vbox.add_child(div)
		p.add_child(vbox)
	else:
		var body := VBoxContainer.new()
		body.name = "Body"
		p.add_child(body)
	return p

static func body(panel: PanelContainer) -> VBoxContainer:
	return panel.get_node("Body") as VBoxContainer

static func make_button(text: String, cb: Callable, width = 240.0, font_size = 16) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(width, 40)
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", font_size)
	b.add_theme_color_override("font_color", Color("#f6e6c4"))
	b.add_theme_color_override("font_hover_color", Color("#ffffff"))
	b.add_theme_color_override("font_pressed_color", Color("#ffe9a8"))
	b.add_theme_stylebox_override("normal", _btn_style("ui_btn_normal"))
	b.add_theme_stylebox_override("hover", _btn_style("ui_btn_hover"))
	b.add_theme_stylebox_override("pressed", _btn_style("ui_btn_pressed"))
	b.add_theme_stylebox_override("disabled", _btn_style("ui_btn_normal", Color(0.55, 0.55, 0.55, 0.7)))
	if cb.is_valid():
		b.pressed.connect(cb)
	return b

static func _btn_style(tex_name: String, mod = Color.WHITE) -> StyleBoxTexture:
	var sb := _tex_rect(tex_name)
	sb.modulate_color = mod
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb

static func make_label(text: String, size = 15, color = Color("#e8dcc0")) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l

static func rich(text: String, size = 15, color = Color("#e8dcc0")) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.add_theme_font_size_override("normal_font_size", size)
	r.add_theme_color_override("default_color", color)
	r.text = text
	return r

static func icon_label(icon: String, text: String, size = 15) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 6)
	var i := TextureRect.new()
	i.texture = Art.tex(icon)
	i.custom_minimum_size = Vector2(20, 20)
	i.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	i.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	h.add_child(i)
	var l := make_label(text, size)
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(l)
	return h

static func hbar(current: float, maxv: float, fill_tex = "ui_fill_green", width = 220.0, height = 16.0) -> TextureProgressBar:
	var bar := TextureProgressBar.new()
	bar.custom_minimum_size = Vector2(width, height)
	bar.texture_under = Art.tex("ui_bar_frame")
	bar.texture_progress = Art.tex(fill_tex)
	bar.nine_patch_stretch = true
	bar.max_value = maxf(maxv, 0.001)
	bar.value = clampf(current, 0.0, maxf(maxv, 0.001))
	# frame drawn behind
	var wrap := TextureProgressBar.new()
	return bar

static func framed_bar(current: float, maxv: float, fill_tex = "ui_fill_green", width = 240.0, height = 18.0) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(width, height)
	var frame := TextureRect.new()
	frame.texture = Art.tex("ui_bar_frame")
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.stretch_mode = TextureRect.STRETCH_SCALE
	var fill := TextureProgressBar.new()
	fill.set_anchors_preset(Control.PRESET_FULL_RECT)
	fill.texture_progress = Art.tex(fill_tex)
	fill.max_value = maxf(maxv, 0.001)
	fill.value = clampf(current, 0.0, maxf(maxv, 0.001))
	fill.nine_patch_stretch = true
	c.add_child(fill)
	c.add_child(frame)
	c.set_meta("bar", fill)
	return c

static func set_bar(c: Control, current: float, maxv: float) -> void:
	var fill = c.get_meta("bar", null)
	if fill != null:
		(fill as TextureProgressBar).max_value = maxf(maxv, 0.001)
		(fill as TextureProgressBar).value = clampf(current, 0.0, maxf(maxv, 0.001))

static func slot(icon_name: String, count = -1, tooltip = "") -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(44, 44)
	var bg := TextureRect.new()
	bg.texture = Art.tex("ui_slot")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.stretch_mode = TextureRect.STRETCH_SCALE
	c.add_child(bg)
	if icon_name != "" and Art.has(icon_name):
		var i := TextureRect.new()
		i.texture = Art.tex(icon_name)
		i.set_anchors_preset(Control.PRESET_FULL_RECT)
		i.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		i.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		i.offset_left = 6
		i.offset_top = 6
		i.offset_right = -6
		i.offset_bottom = -6
		c.add_child(i)
	if count >= 0:
		var l := make_label(str(count), 12, Color.WHITE)
		l.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		c.add_child(l)
	if tooltip != "":
		c.tooltip_text = tooltip
		c.mouse_filter = Control.MOUSE_FILTER_PASS
	return c

static func close_button(panel: PanelContainer) -> Button:
	var b := make_button("Close [Esc]", func(): EventBus.panel_toggled.emit(_panel_id(panel), false), 150, 14)
	return b

static var _panel_ids := {}

static func register_id(panel: PanelContainer, id: String) -> void:
	_panel_ids[panel.get_instance_id()] = id

static func _panel_id(panel: PanelContainer) -> String:
	return str(_panel_ids.get(panel.get_instance_id(), "pause"))
