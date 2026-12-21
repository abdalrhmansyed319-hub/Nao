class_name Art
extends RefCounted
## Art — runtime texture loader with caching. Loads raw PNGs so the project
## runs identically in the editor, in headless tests, and in exports.

static var _cache: Dictionary = {}

static func has(sprite_name: String) -> bool:
	return FileAccess.file_exists("res://assets/sprites/%s.png" % sprite_name)

static func tex(sprite_name: String) -> Texture2D:
	if _cache.has(sprite_name):
		return _cache[sprite_name]
	var path := "res://assets/sprites/%s.png" % sprite_name
	var img := Image.new()
	var err := OK
	if FileAccess.file_exists(path):
		err = img.load(path)
	var tex: Texture2D
	if err != OK or img.is_empty():
		push_warning("Art missing: " + path)
		img = _placeholder()
		tex = ImageTexture.create_from_image(img)
	else:
		img.convert(Image.FORMAT_RGBA8)
		tex = ImageTexture.create_from_image(img)
	_cache[sprite_name] = tex
	return tex

static func _placeholder() -> Image:
	var img := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	img.fill(Color(1, 0, 1))
	return img

static func spr(sprite_name: String, centered = true) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex(sprite_name)
	s.centered = centered
	if centered:
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	return s

static func frame_count(tex_: Texture2D, cell_w: int) -> int:
	if tex_ == null or cell_w <= 0:
		return 1
	return maxi(1, int(tex_.get_width() / cell_w))
