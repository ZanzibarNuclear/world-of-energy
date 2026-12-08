extends Node2D
## Thin West Slope hex prototype: TileMapLayer terrain/overlays/markers + neighbor moves.

const HexArt = preload("res://scripts/hex_art.gd")
const MAP_PATH := "res://data/west_slope_map.json"

const TERRAIN_IDS := { "forest": 0, "rocky": 1, "clearing": 2 }
const OVERLAY_IDS := { "road": 0, "driveway": 1, "stream": 2, "fence": 3 }
const MARKER_IDS := {
	"avatar": 0,
	"select": 1,
	"bridge": 2,
	"gate": 3,
	"ford": 4,
	"building": 5,
}

@onready var camera: Camera2D = $Camera2D
@onready var terrain_layer: TileMapLayer = $Terrain
@onready var overlay_layer: TileMapLayer = $Overlays
@onready var marker_layer: TileMapLayer = $Markers
@onready var hud: Label = $CanvasLayer/HUD

var _walkable: Dictionary = {} # Vector2i -> true
var _poi_cells: Dictionary = {} # Vector2i -> atlas x id
var _avatar_cell: Vector2i = Vector2i.ZERO
var _map_name: String = "West Slope"


func _ready() -> void:
	_setup_tilesets()
	_load_and_paint_map()
	_center_camera()
	_update_hud()
	print("West Slope hex map ready. Click a neighbor hex or use WASD/arrows.")


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var local := terrain_layer.to_local(get_global_mouse_position())
		var cell := terrain_layer.local_to_map(local)
		_try_move_to(cell)
	elif event is InputEventKey and event.pressed and not event.echo:
		var dir := _key_to_dir(event.keycode)
		if dir != Vector2.ZERO:
			_try_move_dir(dir)


func _key_to_dir(keycode: Key) -> Vector2:
	match keycode:
		KEY_W, KEY_UP:
			return Vector2(0, -1)
		KEY_S, KEY_DOWN:
			return Vector2(0, 1)
		KEY_A, KEY_LEFT:
			return Vector2(-1, 0)
		KEY_D, KEY_RIGHT:
			return Vector2(1, 0)
		KEY_Q:
			return Vector2(-1, -1).normalized()
		KEY_E:
			return Vector2(1, -1).normalized()
		KEY_Z:
			return Vector2(-1, 1).normalized()
		KEY_C:
			return Vector2(1, 1).normalized()
		_:
			return Vector2.ZERO


func _try_move_dir(dir: Vector2) -> void:
	var origin := terrain_layer.map_to_local(_avatar_cell)
	var best_cell := Vector2i(_avatar_cell)
	var best_dot := -2.0
	for neighbor in terrain_layer.get_surrounding_cells(_avatar_cell):
		if not _walkable.has(neighbor):
			continue
		var delta := (terrain_layer.map_to_local(neighbor) - origin).normalized()
		var score := delta.dot(dir.normalized())
		if score > best_dot:
			best_dot = score
			best_cell = neighbor
	if best_dot > 0.25:
		_try_move_to(best_cell)
	else:
		_flash_hud("No neighbor that way")


func _try_move_to(cell: Vector2i) -> void:
	if cell == _avatar_cell:
		return
	if not _walkable.has(cell):
		_flash_hud("Off-map")
		return
	var neighbors := terrain_layer.get_surrounding_cells(_avatar_cell)
	if cell not in neighbors:
		_flash_hud("Only adjacent hexes")
		return
	_place_avatar(cell)
	_update_hud()


func _setup_tilesets() -> void:
	terrain_layer.tile_set = _make_tileset(HexArt.make_terrain_atlas(), 3)
	overlay_layer.tile_set = _make_tileset(HexArt.make_overlay_atlas(), 4)
	marker_layer.tile_set = _make_tileset(HexArt.make_marker_atlas(), 6)


func _make_tileset(texture: Texture2D, tile_count: int) -> TileSet:
	var tileset := TileSet.new()
	tileset.tile_shape = TileSet.TILE_SHAPE_HEXAGON
	tileset.tile_layout = TileSet.TILE_LAYOUT_STACKED
	# Vertical offset axis => flat-top hexes in Godot 4.
	tileset.tile_offset_axis = TileSet.TILE_OFFSET_AXIS_VERTICAL
	tileset.tile_size = Vector2i(HexArt.HEX_W, HexArt.HEX_H)

	var source := TileSetAtlasSource.new()
	source.texture = texture
	source.texture_region_size = Vector2i(HexArt.HEX_W, HexArt.HEX_H)
	for i in tile_count:
		source.create_tile(Vector2i(i, 0))
	tileset.add_source(source, 0)
	return tileset


func _load_and_paint_map() -> void:
	var file := FileAccess.open(MAP_PATH, FileAccess.READ)
	if file == null:
		push_error("Missing map data: %s" % MAP_PATH)
		return
	var data: Dictionary = JSON.parse_string(file.get_as_text())
	_map_name = str(data.get("name", "West Slope"))

	for cell_data in data.get("cells", []):
		var cell := Vector2i(int(cell_data["q"]), int(cell_data["r"]))
		var terrain: String = cell_data["terrain"]
		var atlas_id: int = TERRAIN_IDS.get(terrain, 0)
		terrain_layer.set_cell(cell, 0, Vector2i(atlas_id, 0))
		_walkable[cell] = true

	for overlay in data.get("overlays", []):
		var cell := Vector2i(int(overlay["q"]), int(overlay["r"]))
		var kind: String = overlay["kind"]
		if not OVERLAY_IDS.has(kind):
			continue
		overlay_layer.set_cell(cell, 0, Vector2i(OVERLAY_IDS[kind], 0))

	for poi in data.get("pois", []):
		var cell := Vector2i(int(poi["q"]), int(poi["r"]))
		var kind: String = poi["kind"]
		if not MARKER_IDS.has(kind):
			continue
		_poi_cells[cell] = MARKER_IDS[kind]
		marker_layer.set_cell(cell, 0, Vector2i(MARKER_IDS[kind], 0))

	var start: Dictionary = data.get("start", { "q": 0, "r": 0 })
	_place_avatar(Vector2i(int(start["q"]), int(start["r"])))


func _place_avatar(cell: Vector2i) -> void:
	if _walkable.has(_avatar_cell):
		_restore_marker(_avatar_cell)
	_avatar_cell = cell
	marker_layer.set_cell(cell, 0, Vector2i(MARKER_IDS["avatar"], 0))
	var world := terrain_layer.map_to_local(cell)
	camera.position = terrain_layer.to_global(world)


func _restore_marker(cell: Vector2i) -> void:
	if _poi_cells.has(cell):
		marker_layer.set_cell(cell, 0, Vector2i(_poi_cells[cell], 0))
	else:
		marker_layer.erase_cell(cell)


func _center_camera() -> void:
	camera.zoom = Vector2(1.1, 1.1)
	var world := terrain_layer.map_to_local(_avatar_cell)
	camera.position = terrain_layer.to_global(world)


func _update_hud() -> void:
	hud.text = "%s  |  hex (%d, %d)  |  click neighbor / WASD / QEZC" % [
		_map_name, _avatar_cell.x, _avatar_cell.y
	]


func _flash_hud(msg: String) -> void:
	hud.text = msg
	get_tree().create_timer(0.7).timeout.connect(_update_hud)
