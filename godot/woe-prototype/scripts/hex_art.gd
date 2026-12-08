extends RefCounted
## Procedural flat-top hex tile art for the thin West Slope prototype.

const HEX_W := 96
const HEX_H := 84
const HEX_RADIUS := 46.0

const COLORS := {
	"forest": Color("4B6344"),
	"rocky": Color("A89675"),
	"clearing": Color("8EA36D"),
	"road": Color("707070"),
	"driveway": Color("8B7E6A"),
	"stream": Color("3B91FF"),
	"fence": Color("C4B08A"),
	"outline": Color("2A3326"),
	"tree": Color("2F452C"),
	"rock": Color("7A6A55"),
	"avatar": Color("1A1A1A"),
	"select": Color("F5D76E"),
	"bridge": Color("8B5A2B"),
	"gate": Color("6B4423"),
	"ford": Color("5A8FBF"),
	"building": Color("6E6E6E"),
	"empty": Color(0, 0, 0, 0),
}


static func make_terrain_atlas() -> ImageTexture:
	# 3 terrain tiles side by side: forest | rocky | clearing
	var img := Image.create(HEX_W * 3, HEX_H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	_paint_hex_tile(img, 0, "forest", true)
	_paint_hex_tile(img, 1, "rocky", true)
	_paint_hex_tile(img, 2, "clearing", false)
	return ImageTexture.create_from_image(img)


static func make_overlay_atlas() -> ImageTexture:
	# road | driveway | stream | fence
	var img := Image.create(HEX_W * 4, HEX_H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	_paint_overlay(img, 0, "road")
	_paint_overlay(img, 1, "driveway")
	_paint_overlay(img, 2, "stream")
	_paint_overlay(img, 3, "fence")
	return ImageTexture.create_from_image(img)


static func make_marker_atlas() -> ImageTexture:
	# avatar | select | bridge | gate | ford | building
	var img := Image.create(HEX_W * 6, HEX_H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	_paint_avatar(img, 0)
	_paint_select(img, 1)
	_paint_poi(img, 2, "bridge")
	_paint_poi(img, 3, "gate")
	_paint_poi(img, 4, "ford")
	_paint_poi(img, 5, "building")
	return ImageTexture.create_from_image(img)


static func _paint_hex_tile(img: Image, index: int, terrain: String, with_detail: bool) -> void:
	var ox := index * HEX_W
	var center := Vector2(ox + HEX_W * 0.5, HEX_H * 0.5)
	_fill_hex(img, center, HEX_RADIUS, COLORS[terrain])
	_stroke_hex(img, center, HEX_RADIUS, COLORS["outline"], 2)
	if terrain == "forest" and with_detail:
		_draw_tree(img, center + Vector2(-14, -6))
		_draw_tree(img, center + Vector2(10, -10))
		_draw_tree(img, center + Vector2(-2, 12))
	elif terrain == "rocky" and with_detail:
		_draw_rock(img, center + Vector2(-12, 4))
		_draw_rock(img, center + Vector2(8, -8))
		_draw_tree(img, center + Vector2(14, 10))


static func _paint_overlay(img: Image, index: int, kind: String) -> void:
	var ox := index * HEX_W
	var center := Vector2(ox + HEX_W * 0.5, HEX_H * 0.5)
	match kind:
		"road":
			_fill_rect_centered(img, center, Vector2(18, 70), COLORS["road"])
		"driveway":
			_fill_rect_centered(img, center, Vector2(10, 54), COLORS["driveway"])
		"stream":
			_fill_rect_centered(img, center + Vector2(-6, 0), Vector2(10, 64), COLORS["stream"])
			# flow chevrons
			for y_off in [-18, 0, 18]:
				_draw_chevron(img, center + Vector2(-6, y_off), Color(0.9, 0.95, 1.0, 1.0))
		"fence":
			for i in 5:
				var y := center.y - 28 + i * 14
				_fill_rect_centered(img, Vector2(center.x + 18, y), Vector2(16, 4), COLORS["fence"])


static func _paint_avatar(img: Image, index: int) -> void:
	var ox := index * HEX_W
	var c := Vector2(ox + HEX_W * 0.5, HEX_H * 0.5)
	# stick figure
	_fill_circle(img, c + Vector2(0, -14), 5, COLORS["avatar"])
	_fill_rect_centered(img, c + Vector2(0, 0), Vector2(4, 18), COLORS["avatar"])
	_fill_rect_centered(img, c + Vector2(0, -2), Vector2(16, 3), COLORS["avatar"])
	_fill_rect_centered(img, c + Vector2(-5, 14), Vector2(3, 12), COLORS["avatar"])
	_fill_rect_centered(img, c + Vector2(5, 14), Vector2(3, 12), COLORS["avatar"])


static func _paint_select(img: Image, index: int) -> void:
	var ox := index * HEX_W
	var center := Vector2(ox + HEX_W * 0.5, HEX_H * 0.5)
	_stroke_hex(img, center, HEX_RADIUS - 2, COLORS["select"], 4)


static func _paint_poi(img: Image, index: int, kind: String) -> void:
	var ox := index * HEX_W
	var c := Vector2(ox + HEX_W * 0.5, HEX_H * 0.5)
	match kind:
		"bridge":
			_fill_rect_centered(img, c, Vector2(28, 8), COLORS["bridge"])
			_fill_rect_centered(img, c + Vector2(-12, 0), Vector2(4, 16), COLORS["bridge"])
			_fill_rect_centered(img, c + Vector2(12, 0), Vector2(4, 16), COLORS["bridge"])
		"gate":
			_fill_rect_centered(img, c, Vector2(26, 6), COLORS["gate"])
			_fill_rect_centered(img, c + Vector2(-8, 0), Vector2(3, 14), COLORS["gate"])
			_fill_rect_centered(img, c + Vector2(8, 0), Vector2(3, 14), COLORS["gate"])
		"ford":
			_fill_circle(img, c, 14, COLORS["ford"])
			_fill_circle(img, c + Vector2(-6, 2), 3, COLORS["rock"])
			_fill_circle(img, c + Vector2(2, -3), 3, COLORS["rock"])
			_fill_circle(img, c + Vector2(6, 4), 3, COLORS["rock"])
		"building":
			_fill_rect_centered(img, c, Vector2(22, 16), COLORS["building"])
			_fill_rect_centered(img, c + Vector2(0, -10), Vector2(26, 6), COLORS["building"].darkened(0.15))


static func _hex_points(center: Vector2, radius: float) -> PackedVector2Array:
	var pts: PackedVector2Array = []
	for i in 6:
		var angle := deg_to_rad(60.0 * float(i)) # flat-top
		pts.append(center + Vector2(cos(angle), sin(angle)) * radius)
	return pts


static func _point_in_flat_hex(p: Vector2, center: Vector2, radius: float) -> bool:
	var local := p - center
	var x := absf(local.x) / radius
	var y := absf(local.y) / radius
	if x > 1.0:
		return false
	# flat-top hex: |x| + |y|/sqrt(3) <= 1, with |y| <= sqrt(3)/2
	return y <= (sqrt(3.0) / 2.0) and (x * 0.5 + y / sqrt(3.0)) <= 1.0


static func _fill_hex(img: Image, center: Vector2, radius: float, color: Color) -> void:
	var min_x := int(center.x - radius) - 1
	var max_x := int(center.x + radius) + 1
	var min_y := int(center.y - radius * 0.9) - 1
	var max_y := int(center.y + radius * 0.9) + 1
	for y in range(mini(max_y, img.get_height() - 1), maxi(min_y, 0) - 1, -1):
		for x in range(maxi(min_x, 0), mini(max_x, img.get_width())):
			if _point_in_flat_hex(Vector2(x + 0.5, y + 0.5), center, radius):
				img.set_pixel(x, y, color)


static func _stroke_hex(img: Image, center: Vector2, radius: float, color: Color, thickness: int) -> void:
	var pts := _hex_points(center, radius)
	for i in pts.size():
		var a := pts[i]
		var b := pts[(i + 1) % pts.size()]
		_draw_line(img, a, b, color, thickness)


static func _draw_line(img: Image, a: Vector2, b: Vector2, color: Color, thickness: int) -> void:
	var steps := int(a.distance_to(b)) + 1
	for i in steps + 1:
		var p := a.lerp(b, float(i) / float(steps))
		for ox in range(-thickness + 1, thickness):
			for oy in range(-thickness + 1, thickness):
				var x := int(p.x) + ox
				var y := int(p.y) + oy
				if x >= 0 and y >= 0 and x < img.get_width() and y < img.get_height():
					img.set_pixel(x, y, color)


static func _fill_rect_centered(img: Image, center: Vector2, size: Vector2, color: Color) -> void:
	var x0 := int(center.x - size.x * 0.5)
	var y0 := int(center.y - size.y * 0.5)
	var x1 := int(center.x + size.x * 0.5)
	var y1 := int(center.y + size.y * 0.5)
	for y in range(maxi(y0, 0), mini(y1, img.get_height())):
		for x in range(maxi(x0, 0), mini(x1, img.get_width())):
			img.set_pixel(x, y, color)


static func _fill_circle(img: Image, center: Vector2, radius: float, color: Color) -> void:
	var r2 := radius * radius
	for y in range(int(center.y - radius) - 1, int(center.y + radius) + 2):
		for x in range(int(center.x - radius) - 1, int(center.x + radius) + 2):
			if x < 0 or y < 0 or x >= img.get_width() or y >= img.get_height():
				continue
			var d := Vector2(x + 0.5, y + 0.5) - center
			if d.length_squared() <= r2:
				img.set_pixel(x, y, color)


static func _draw_tree(img: Image, pos: Vector2) -> void:
	# simple pine: triangle + trunk
	_fill_rect_centered(img, pos + Vector2(0, 6), Vector2(3, 6), COLORS["rock"])
	for i in 3:
		var y := pos.y - 8 + i * 5
		var w := 6.0 + i * 4.0
		_fill_rect_centered(img, Vector2(pos.x, y), Vector2(w, 5), COLORS["tree"])


static func _draw_rock(img: Image, pos: Vector2) -> void:
	_fill_circle(img, pos, 6, COLORS["rock"])
	_fill_circle(img, pos + Vector2(5, 2), 4, COLORS["rock"].lightened(0.1))


static func _draw_chevron(img: Image, pos: Vector2, color: Color) -> void:
	_draw_line(img, pos + Vector2(-4, -3), pos + Vector2(0, 2), color, 2)
	_draw_line(img, pos + Vector2(0, 2), pos + Vector2(4, -3), color, 2)
