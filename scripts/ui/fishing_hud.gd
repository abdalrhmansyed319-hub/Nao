class_name FishingHUD
extends Control
## FishingHUD — struggle minigame overlay: zone bar, cursor, progress, timer.

var active := false
var progress := 0.0
var escape := 1.0
var escape_max := 10.0
var cursor := 0.0
var zone := Vector2(0.3, 0.6)
var fish_name := ""
var rarity := "common"
var phase := "idle"
var hint := ""

func setup(_ui: UIRoot) -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func _ready() -> void:
	EventBus.fishing_phase.connect(_on_phase)

func _on_phase(ph: String, data: Dictionary) -> void:
	phase = ph
	match ph:
		"idle":
			active = false
			hint = ""
		"casting":
			active = true
			hint = "Casting..."
		"waiting":
			active = true
			hint = "Waiting for a bite... [F] reel in"
		"struggle_start":
			active = true
			fish_name = str(data.get("fish", ""))
			hint = "FISH ON — [SPACE]/[F] keep the marker in the green!"
		"struggle":
			active = true
			progress = float(data.get("progress", 0))
			escape = float(data.get("escape", 0))
			escape_max = maxf(escape_max, escape)
			cursor = float(data.get("cursor", 0))
			zone = data.get("zone", Vector2(0.3, 0.6))
			fish_name = str(data.get("fish", fish_name))
			rarity = str(data.get("rarity", "common"))
		"caught":
			active = true
			hint = "Landed %s!" % str(data.get("fish", ""))
			progress = 100.0
		"reel", "empty":
			active = false
	visible = active
	queue_redraw()

func _process(_delta: float) -> void:
	if active:
		queue_redraw()

func _draw() -> void:
	if not active:
		return
	var w := 560.0
	var h := 92.0
	var x := (1280.0 - w) / 2.0
	var y := 560.0
	# backing
	draw_rect(Rect2(x - 10, y - 30, w + 20, h + 40), Color(0.04, 0.07, 0.1, 0.82), true)
	draw_rect(Rect2(x - 10, y - 30, w + 20, h + 40), Color(0.55, 0.75, 0.75, 0.5), false, 2.0)

	# zone + progress bar (top)
	var bar := Rect2(x, y, w, 26)
	draw_rect(bar, Color(0.1, 0.14, 0.18), true)
	# zone highlight
	var zx := bar.position.x + zone.x * bar.size.x
	var zw := (zone.y - zone.x) * bar.size.x
	draw_rect(Rect2(zx, bar.position.y, zw, bar.size.y), Color(0.2, 0.6, 0.32, 0.85), true)
	# cursor marker
	var cx := bar.position.x + cursor * bar.size.x
	draw_rect(Rect2(cx - 3, bar.position.y - 4, 6, bar.size.y + 8), Color(1, 1, 1, 0.95), true)
	# fill (progress)
	draw_rect(Rect2(bar.position.x, bar.position.y + bar.size.y - 6, bar.size.x * (progress / 100.0), 6), Color("#ffd75e"), true)
	draw_rect(bar, Color(0.75, 0.85, 0.85, 0.6), false, 1.0)

	# escape timer bar
	var ey := y + 34
	var esc_frac := clampf(escape / maxf(escape_max, 0.01), 0.0, 1.0)
	draw_rect(Rect2(x, ey, w, 10), Color(0.1, 0.12, 0.16), true)
	draw_rect(Rect2(x, ey, w * esc_frac, 10), Color(0.75, 0.3, 0.24), true)

	# text
	var font := ThemeDB.fallback_font
	draw_string(font, Vector2(x, ey + 34), hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("#fff2c8"))
	if fish_name != "":
		draw_string(font, Vector2(x + w - 180, y - 8), "%s (%s)" % [fish_name, rarity], HORIZONTAL_ALIGNMENT_RIGHT, 180, 14, Color("#8fd6c4"))
	draw_string(font, Vector2(x, y - 8), "STRUGGLE", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#ffd75e"))
