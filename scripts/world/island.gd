class_name Island
extends Node2D
## Island — procedurally assembles a distinct, walkable island from data + seed:
## terrain polygons, foam, docks, buildings, props, shops and NPC hooks.

const BIOME_STYLE := {
	"town":     {"grass": Color("#4f9a58"), "sand": Color("#e2d3a4"), "deep": Color("#7fb57f"), "trees": ["palm_m", "palm_s", "bush", "flower_red"]},
	"city":     {"grass": Color("#4a8f52"), "sand": Color("#ded0a0"), "deep": Color("#8fbf8f"), "trees": ["palm_l", "bush", "flower_yellow"]},
	"tropical": {"grass": Color("#3d9448"), "sand": Color("#efe0b0"), "deep": Color("#78b87f"), "trees": ["palm_l", "palm_m", "palm_s", "bush_flower", "grass"]},
	"jungle":   {"grass": Color("#2e7d3a"), "sand": Color("#d8c490"), "deep": Color("#5aa066"), "trees": ["jungle_tree", "jungle_tree2", "bamboo", "mushroom", "grass2"]},
	"beach":    {"grass": Color("#67a86b"), "sand": Color("#f2e6bc"), "deep": Color("#93c893"), "trees": ["palm_s", "palm_m", "shell_a", "grass", "flower_blue"]},
	"reef":     {"grass": Color("#5aa873"), "sand": Color("#ecdcac"), "deep": Color("#88c9a4"), "trees": ["palm_s", "bush", "coral_a", "coral_b", "shell_b"]},
	"volcanic": {"grass": Color("#5a5248"), "sand": Color("#43403f"), "deep": Color("#6e675e"), "trees": ["charred_tree", "lava_rock", "vent", "rock_black", "dead_tree"]},
	"arctic":   {"grass": Color("#c9d8e0"), "sand": Color("#dfe8ee"), "deep": Color("#e8f0f4"), "trees": ["pine_snow", "rock_snow", "ice_chunk", "pine"]},
	"pirate":   {"grass": Color("#3f6b4c"), "sand": Color("#b8a888"), "deep": Color("#67916f"), "trees": ["dead_tree", "palm_m", "bush", "rock_m"]},
	"ruins":    {"grass": Color("#5f7a58"), "sand": Color("#b0a890"), "deep": Color("#87a07e"), "trees": ["dead_tree", "rock_l", "bush", "grass2"]},
	"sunken":   {"grass": Color("#3f7a72"), "sand": Color("#88a89a"), "deep": Color("#5f9a90"), "trees": ["coral_a", "coral_c", "seaweed", "rock_m", "ruins"]},
}

var data: Dictionary = {}
var rng := RandomNumberGenerator.new()
var land_poly := PackedVector2Array()
var dock_poly := PackedVector2Array()
var dock_tip := Vector2.ZERO          # local: ship mooring point (water side)
var dock_start := Vector2.ZERO        # local: where dock meets land
var dock_angle := 0.0                 # world angle the dock faces
var walk_extra: Array = []            # extra walkable polys (dock)
var interactables: Array = []         # {pos, label, kind, data...}
var npc_spots: Array = []             # local positions for wandering NPCs
var shop_points: Dictionary = {}      # kind -> local pos
var has_body := true                  # false for dive-only islands
var size_r := 200.0

func build(island_data: Dictionary) -> void:
	data = island_data
	rng.seed = int(island_data.get("seed", 1))
	size_r = float(island_data.get("size", 500)) * 0.5
	var style: Dictionary = BIOME_STYLE.get(str(island_data.get("biome", "tropical")), BIOME_STYLE["tropical"])
	var dive_only := bool(island_data.get("dive_only", false))
	has_body = not dive_only

	# dock faces the world's island centroid so ships approach open water
	var centroid := Vector2.ZERO
	var n := 0
	for isl in Data.islands:
		if isl["id"] != island_data["id"]:
			centroid += Vector2(isl["pos"][0], isl["pos"][1])
			n += 1
	if n > 0:
		centroid /= n
		dock_angle = (centroid - Vector2(island_data["pos"][0], island_data["pos"][1])).angle()
	else:
		dock_angle = -PI / 2.0

	_make_shape()
	_draw_water_rings(style)
	_draw_terrain(style)
	_make_dock(style)
	_place_landmarks(style)
	_scatter_props(style)
	_register_interactables()
	_make_collision()
	if dive_only:
		modulate = Color(1, 1, 1, 0.9)
	z_index = 0

# ------------------------------------------------------------------ shape

func _make_shape() -> void:
	var points := 18
	var radii: Array = []
	for i in range(points):
		var a := TAU * i / points
		var noise_v := rng.randf_range(0.78, 1.18)
		# smoother neighbours
		radii.append(noise_v)
	var smoothed: Array = []
	for i in range(points):
		var prev: float = radii[(i - 1 + points) % points]
		var cur: float = radii[i]
		var nxt: float = radii[(i + 1) % points]
		smoothed.append((prev + cur * 2.0 + nxt) / 4.0)
	for i in range(points):
		var a := TAU * i / points
		var r := size_r * float(smoothed[i])
		# flatten the dock side a little so the quay sits nicely
		var da := absf(wrapf(a - dock_angle, -PI, PI))
		if da < 0.55:
			r = lerpf(r, size_r * 0.8, 1.0 - da / 0.55)
		land_poly.append(Vector2(cos(a), sin(a)) * r)

func _inset(poly: PackedVector2Array, factor: float) -> PackedVector2Array:
	var c := Vector2.ZERO
	for p in poly:
		c += p
	c /= poly.size()
	var out := PackedVector2Array()
	for p in poly:
		out.append(c + (p - c) * factor)
	return out

func _expand(poly: PackedVector2Array, px: float) -> PackedVector2Array:
	var c := Vector2.ZERO
	for p in poly:
		c += p
	c /= poly.size()
	var out := PackedVector2Array()
	for p in poly:
		var d := p - c
		out.append(p + d.normalized() * px)
	return out

# ------------------------------------------------------------------ visuals

func _draw_water_rings(style: Dictionary) -> void:
	if has_body:
		var shallow := Polygon2D.new()
		shallow.polygon = _expand(land_poly, size_r * 0.22 + 26.0)
		shallow.color = style["deep"]
		shallow.modulate = Color(1, 1, 1, 0.35)
		shallow.z_index = -4
		add_child(shallow)
	var foam := Polygon2D.new()
	foam.polygon = _expand(land_poly, 14.0)
	foam.color = Color(0.92, 0.98, 0.98)
	foam.modulate = Color(1, 1, 1, 0.75)
	foam.z_index = -3
	foam.name = "Foam"
	add_child(foam)

func _draw_terrain(style: Dictionary) -> void:
	var beach := Polygon2D.new()
	beach.name = "Beach"
	beach.polygon = land_poly
	beach.color = style["sand"]
	beach.z_index = -2
	add_child(beach)
	# beach texture dither
	var dither := Polygon2D.new()
	dither.polygon = _inset(land_poly, 0.94)
	dither.color = style["deep"].lerp(style["sand"], 0.5)
	dither.modulate = Color(1, 1, 1, 0.35)
	dither.z_index = -2
	add_child(dither)
	if size_r > 240.0 and not bool(data.get("dive_only", false)):
		var inner := Polygon2D.new()
		inner.name = "Inner"
		inner.polygon = _inset(land_poly, 0.80)
		inner.color = style["grass"]
		inner.z_index = -1
		add_child(inner)

func _make_dock(style: Dictionary) -> void:
	# find edge point at dock angle
	var dir := Vector2(cos(dock_angle), sin(dock_angle))
	var edge := Vector2.ZERO
	var best := -INF
	for p in land_poly:
		var proj := p.dot(dir)
		if proj > best:
			best = proj
			edge = p
	dock_start = edge * 0.96
	var dock_len := clampf(size_r * 0.5, 80.0, 150.0)
	var side := Vector2(-dir.y, dir.x)
	dock_tip = dock_start + dir * dock_len
	# walkable strip polygon (width 26)
	var w := 13.0
	dock_poly = PackedVector2Array([
		dock_start + side * w - dir * 8.0,
		dock_tip + side * w,
		dock_tip - side * w,
		dock_start - side * w - dir * 8.0,
	])
	if bool(data.get("dive_only", false)):
		return
	# visual planks along the dock
	var seg := 64.0
	var count := int(ceil(dock_len / seg))
	var container := Node2D.new()
	container.name = "DockVisual"
	container.z_index = 1
	add_child(container)
	for i in range(count):
		var t := float(i) * seg
		var pos := dock_start + dir * (t + seg * 0.5)
		var s := Art.spr("dock")
		s.position = pos
		s.rotation = dock_angle + PI / 2.0
		s.z_index = 1
		container.add_child(s)
	# end cap
	var end := Art.spr("dock_end")
	end.position = dock_start + dir * (dock_len + 6.0)
	end.rotation = dock_angle + PI / 2.0
	end.z_index = 2
	container.add_child(end)
	# bollards + lamp + rope
	for offset in [-10.0, 10.0]:
		var b := Art.spr("bollard")
		b.position = dock_start + dir * 20.0 + side * offset
		b.z_index = 3
		container.add_child(b)
	var lamp := Art.spr("lamp_post")
	lamp.position = dock_start + dir * 14.0 - side * 24.0
	lamp.z_index = 3
	lamp.name = "DockLamp"
	container.add_child(lamp)
	var rope := Art.spr("rope_coil")
	rope.position = dock_start + dir * 40.0 + side * 20.0
	rope.z_index = 3
	container.add_child(rope)

func _dock_corridor_blocked(local_pos: Vector2, radius: float) -> bool:
	var dir := Vector2(cos(dock_angle), sin(dock_angle))
	var along := local_pos.dot(dir)
	if along < 0.0:
		return false
	var lat := absf(local_pos.dot(Vector2(-dir.y, dir.x)))
	return lat < radius + 46.0 and along < size_r * 1.4

# ------------------------------------------------------------------ buildings

func _place_landmarks(style: Dictionary) -> void:
	if bool(data.get("dive_only", false)):
		_place_ruins_dive()
		return
	var biome: String = str(data.get("biome", "tropical"))
	var landmarks: Array = data.get("landmarks", [])
	var shops: Array = data.get("shops", [])
	var placed: Array = []           # local positions of big things
	var center := Vector2.ZERO

	# helper to find a free spot on a ring
	var ring_radius := size_r * 0.46
	var start_angle := dock_angle + PI   # opposite the dock

	# town buildings first (they need the best spots)
	if shops.has("shipyard") or landmarks.has("shipyard"):
		var p := _ring_pos(start_angle + 1.05, ring_radius * 1.12)
		_spawn_building("shipyard", p, 110.0, placed)
		shop_points["shipyard"] = p + Vector2(0, 18)
	if shops.has("tavern") or landmarks.has("market"):
		var p := _ring_pos(start_angle - 0.15, ring_radius * 0.9)
		_spawn_building("tavern", p, 70.0, placed)
		shop_points["tavern"] = p + Vector2(0, 24)
	if shops.has("fishmonger"):
		var p := _ring_pos(start_angle + 0.5, ring_radius * 0.75)
		_spawn_stall("stall", p, placed)
		shop_points["fishmonger"] = p
	if shops.has("general") or shops.has("blackmarket") or shops.has("auction"):
		var p := _ring_pos(start_angle - 0.7, ring_radius * 0.78)
		var sprite := "stall_blue" if shops.has("auction") else "stall"
		_spawn_stall(sprite, p, placed)
		if shops.has("general"):
			shop_points["general"] = p
		if shops.has("blackmarket"):
			shop_points["blackmarket"] = p
		if shops.has("auction"):
			shop_points["auction"] = p
	# harbormaster at dock head
	var hm_pos := dock_start - Vector2(cos(dock_angle), sin(dock_angle)) * 10.0 + Vector2(-sin(dock_angle), cos(dock_angle)) * 30.0
	shop_points["harbormaster"] = hm_pos
	npc_spots.append(hm_pos)

	# landmark structures
	if landmarks.has("lighthouse"):
		var p := _coast_pos(dock_angle + 0.9, 0.88)
		_spawn_building("lighthouse", p, 46.0, placed)
	if landmarks.has("fort"):
		var p := _ring_pos(start_angle + 2.2, ring_radius * 1.05)
		_spawn_building("fort", p, 90.0, placed)
	if landmarks.has("mine") or landmarks.has("forge"):
		var p := _ring_pos(start_angle - 1.7, ring_radius * 1.1)
		_spawn_building("mine" if landmarks.has("mine") else "forge", p, 66.0, placed)
	if landmarks.has("ruins") or landmarks.has("archive_ruins") or landmarks.has("sunken_hall"):
		var p := _ring_pos(start_angle + PI, ring_radius * 0.7)
		_spawn_building("ruins", p, 80.0, placed)
	if landmarks.has("bank"):
		var p := _ring_pos(start_angle - 1.15, ring_radius * 0.95)
		_spawn_building("bank", p, 66.0, placed)
	if landmarks.has("warehouse") or landmarks.has("hideout"):
		var p := _ring_pos(start_angle + 1.7, ring_radius * 0.95)
		_spawn_building("warehouse" if landmarks.has("warehouse") else "house_red", p, 74.0, placed)
	if landmarks.has("whaling_dock") or landmarks.has("snow_camp"):
		var p := _ring_pos(start_angle - 2.0, ring_radius * 0.8)
		_spawn_building("house_blue", p, 60.0, placed)
	if landmarks.has("divers_hut"):
		var p := _ring_pos(start_angle + 0.9, ring_radius * 0.7)
		_spawn_building("hut", p, 52.0, placed)
	if landmarks.has("obelisk"):
		var p := _ring_pos(start_angle + PI, ring_radius * 0.5)
		_spawn_building("obelisk", p, 40.0, placed)
	if landmarks.has("lookout") or data.get("capital", false):
		var p := _ring_pos(start_angle + 2.6, ring_radius * 0.85)
		_spawn_building("lookout" if landmarks.has("lookout") else "well", p, 44.0, placed)

	# generic houses fill the ring
	var house_sprites := ["house", "house_blue", "house_red", "hut"]
	var house_count := clampi(int(size_r / 60.0), 2, 7) + (2 if data.get("capital", false) else 0)
	for i in range(house_count):
		var a := start_angle + 0.9 + i * (TAU - 1.8) / maxf(1.0, house_count - 1) + rng.randf_range(-0.08, 0.08)
		var p := _ring_pos(a, ring_radius * rng.randf_range(0.92, 1.15))
		if _spot_free(p, 46.0, placed) and not _dock_corridor_blocked(p, 34.0):
			_spawn_building(house_sprites[rng.randi() % house_sprites.size()], p, 40.0, placed)

	# decorative clutter near buildings
	var clutter := ["barrel", "crate", "crate_fish", "rope_coil", "net_rack", "cart", "fish_rack", "pot_plant", "bench", "signpost", "well"]
	for i in range(clampi(int(size_r / 40.0), 3, 10)):
		var a := rng.randf() * TAU
		var p := _ring_pos(a, rng.randf_range(0.3, 0.75) * size_r)
		if _spot_free(p, 20.0, placed) and _point_in_poly(p, land_poly) and not _dock_corridor_blocked(p, 16.0):
			var s := Art.spr(clutter[rng.randi() % clutter.size()])
			s.position = p
			s.z_index = int(p.y) + 500
			s.add_to_group("island_prop")
			add_child(s)

func _place_ruins_dive() -> void:
	# underwater hall: broken arches + obelisks visible when diving
	var spots := ["ruins", "obelisk", "ruins", "chest"]
	for i in range(4):
		var a := rng.randf() * TAU
		var p := Vector2(cos(a), sin(a)) * size_r * rng.randf_range(0.2, 0.6)
		var sname: String = spots[i % spots.size()]
		var s := Art.spr(sname)
		s.position = p
		s.z_index = int(p.y) + 400
		s.modulate = Color(0.75, 0.9, 0.95, 0.9)
		add_child(s)

func _ring_pos(angle: float, radius: float) -> Vector2:
	return Vector2(cos(angle), sin(angle)) * radius

func _coast_pos(angle: float, factor: float) -> Vector2:
	return Vector2(cos(angle), sin(angle)) * size_r * factor

func _spot_free(p: Vector2, radius: float, placed: Array) -> bool:
	for entry in placed:
		if (entry[0] as Vector2).distance_to(p) < radius + float(entry[1]):
			return false
	return true

func _spawn_building(sprite_name: String, pos: Vector2, radius: float, placed: Array) -> void:
	var s := Art.spr(sprite_name)
	s.position = pos
	s.z_index = int(pos.y) + 400
	add_child(s)
	placed.append([pos, radius])
	# blocker on "building" layer 8
	var body := StaticBody2D.new()
	body.collision_layer = 8
	body.collision_mask = 0
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = radius * 0.7
	shape.shape = circle
	shape.position = pos + Vector2(0, 8)
	body.add_child(shape)
	add_child(body)
	npc_spots.append(pos + Vector2(radius * 0.8, 18))

func _spawn_stall(sprite_name: String, pos: Vector2, placed: Array) -> void:
	var s := Art.spr(sprite_name)
	s.position = pos
	s.z_index = int(pos.y) + 400
	add_child(s)
	placed.append([pos, 34.0])
	var body := StaticBody2D.new()
	body.collision_layer = 8
	body.collision_mask = 0
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 24.0
	shape.shape = circle
	shape.position = pos + Vector2(0, 6)
	body.add_child(shape)
	add_child(body)

# ------------------------------------------------------------------ props

func _scatter_props(style: Dictionary) -> void:
	var trees: Array = style.get("trees", ["palm_s", "bush"])
	var count := clampi(int(size_r / 14.0), 14, 70)
	var placed: Array = []
	var inner := _inset(land_poly, 0.78)
	for i in range(count):
		var a := rng.randf() * TAU
		var r := sqrt(rng.randf()) * size_r * 0.92
		var p := Vector2(cos(a), sin(a)) * r
		if not _point_in_poly(p, land_poly):
			continue
		if _dock_corridor_blocked(p, 10.0):
			continue
		# keep off building footprints
		var blocked := false
		for child in get_children():
			if child is StaticBody2D:
				for cs in child.get_children():
					if cs is CollisionShape2D and cs.shape is CircleShape2D:
						if (cs.position - p).length() < (cs.shape as CircleShape2D).radius + 26.0:
							blocked = true
		if blocked:
			continue
		var sprite_name: String = trees[rng.randi() % trees.size()]
		if sprite_name.begins_with("shell") or sprite_name.begins_with("flower"):
			if _point_in_poly(p, inner) and rng.randf() < 0.7:
				continue
		var s := Art.spr(sprite_name)
		s.position = p
		s.z_index = int(p.y) + 300
		s.rotation = rng.randf_range(-0.06, 0.06)
		add_child(s)
		placed.append([p, 10.0])
		# tree trunks get a soft blocker only for big trees
		if sprite_name in ["jungle_tree", "jungle_tree2", "palm_l", "pine_snow", "charred_tree"]:
			var body := StaticBody2D.new()
			body.collision_layer = 8
			body.collision_mask = 0
			var shape := CollisionShape2D.new()
			var circle := CircleShape2D.new()
			circle.radius = 10.0
			shape.shape = circle
			shape.position = p
			body.add_child(shape)
			add_child(body)

# ------------------------------------------------------------------ interaction

func _register_interactables() -> void:
	if bool(data.get("dive_only", false)):
		return
	for kind in shop_points:
		var local: Vector2 = shop_points[kind]
		var label := ""
		match kind:
			"fishmonger": label = "Fishmonger — sell your catch"
			"general": label = "General Store — buy & sell goods"
			"shipyard": label = "Shipyard — ships, upgrades & repair"
			"tavern": label = "Tavern — recruits, rumours & rest"
			"blackmarket": label = "Black Market — fence & powder"
			"auction": label = "Grand Auction — trade house"
			"harbormaster": label = "Harbormaster"
		if label == "":
			continue
		interactables.append({
			"pos": local, "label": label, "kind": kind,
			"island": str(data.get("id", "")),
		})
	# signpost with island lore near dock
	var sign_pos := dock_start + Vector2(-sin(dock_angle), cos(dock_angle)) * 34.0 + Vector2(cos(dock_angle), sin(dock_angle)) * -22.0
	interactables.append({"pos": sign_pos, "label": "Read the sign — %s" % str(data.get("name", "")), "kind": "sign", "island": str(data.get("id", ""))})

# ------------------------------------------------------------------ collision

func _make_collision() -> void:
	if not has_body:
		return
	var body := StaticBody2D.new()
	body.name = "IslandBody"
	body.collision_layer = 1
	body.collision_mask = 0
	var land_shape := CollisionPolygon2D.new()
	land_shape.polygon = land_poly
	body.add_child(land_shape)
	var dock_shape := CollisionPolygon2D.new()
	dock_shape.polygon = dock_poly
	body.add_child(dock_shape)
	add_child(body)

# ------------------------------------------------------------------ queries

func world_poly() -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in land_poly:
		out.append(to_global(p))
	return out

func world_dock_poly() -> PackedVector2Array:
	var out := PackedVector2Array()
	for p in dock_poly:
		out.append(to_global(p))
	return out

func world_dock_tip() -> Vector2:
	return to_global(dock_tip)

func world_dock_start() -> Vector2:
	return to_global(dock_start)

func is_walkable_world(world_pos: Vector2) -> bool:
	var local := to_local(world_pos)
	if _point_in_poly(local, land_poly):
		return true
	if dock_poly.size() >= 3 and _point_in_poly(local, dock_poly):
		return true
	return false

func dock_zone_contains(world_pos: Vector2, radius = 150.0) -> bool:
	return world_dock_tip().distance_to(world_pos) < radius or world_dock_start().distance_to(world_pos) < radius

func _point_in_poly(p: Vector2, poly: PackedVector2Array) -> bool:
	var inside := false
	var j := poly.size() - 1
	for i in range(poly.size()):
		var a := poly[i]
		var b := poly[j]
		if ((a.y > p.y) != (b.y > p.y)) and (p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x):
			inside = not inside
		j = i
	return inside

func shop_world_pos(kind: String) -> Vector2:
	if shop_points.has(kind):
		return to_global(shop_points[kind])
	return to_global(dock_start)
