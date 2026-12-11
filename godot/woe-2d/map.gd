extends Node2D
## Outdoor hex prototype: hidden source, visible cells, fog hints, close and full camera.
##
## Each authored neighbor of the current cell is a step. F toggles the full-map pullback.
## WOE_CAPTURE=1 saves the viewport shots and quits.

const TILE := Vector2i(84, 96)
const CLOSE_ZOOM := 4.0
const FOREST := Vector2i(0, 0)
const CLEARING := Vector2i(1, 0)
const ROCKY := Vector2i(2, 0)
const TERRAIN_SOURCE := 0
const FOG_SOURCE := 1

## Even row, so the western neighbor is one cell to the left.
const START := Vector2i(6, 2)
const WEST := TileSet.CELL_NEIGHBOR_LEFT_SIDE

## Pointy-top neighbors. A button and a key are offered only when the hidden map has that cell.
const DIRECTIONS: Array[Dictionary] = [
	{"label": "West", "neighbor": TileSet.CELL_NEIGHBOR_LEFT_SIDE, "key": KEY_A},
	{"label": "Northwest", "neighbor": TileSet.CELL_NEIGHBOR_TOP_LEFT_SIDE, "key": KEY_Q},
	{"label": "Northeast", "neighbor": TileSet.CELL_NEIGHBOR_TOP_RIGHT_SIDE, "key": KEY_E},
	{"label": "East", "neighbor": TileSet.CELL_NEIGHBOR_RIGHT_SIDE, "key": KEY_D},
	{"label": "Southwest", "neighbor": TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_SIDE, "key": KEY_Z},
	{"label": "Southeast", "neighbor": TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_SIDE, "key": KEY_C},
]

## A westward strip, plus the northwest and southwest cells beside the first step.
const AUTHORED: Array[Vector2i] = [
	Vector2i(6, 2),
	Vector2i(5, 2),
	Vector2i(4, 2),
	Vector2i(4, 1),
	Vector2i(4, 3),
	Vector2i(3, 2),
	Vector2i(2, 2),
	Vector2i(1, 2),
	Vector2i(0, 2),
	Vector2i(0, 1),
	Vector2i(0, 3),
]

@onready var source: TileMapLayer = $Source
@onready var shown: TileMapLayer = $Visible
@onready var hints: TileMapLayer = $Hints
@onready var avatar: Sprite2D = $Avatar
@onready var camera: Camera2D = $Avatar/Camera2D
@onready var map_button: Button = $UI/MapButton
@onready var status_label: Label = $UI/Status

var here := START
var full := false
var capturing := false
var direction_buttons: Array[Button] = []


func _ready() -> void:
	_build_map()
	_show_cell(here)
	_place_avatar()
	_build_directions()
	_apply_camera()
	map_button.pressed.connect(toggle_full)
	if OS.get_environment("WOE_CAPTURE") == "1":
		capturing = true
		camera.position_smoothing_enabled = false
		_run_capture()


func _unhandled_input(event: InputEvent) -> void:
	if capturing:
		return
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var key := event as InputEventKey
	if key.keycode == KEY_F:
		toggle_full()
		return
	for entry in DIRECTIONS:
		if key.keycode == int(entry["key"]):
			_step_toward(entry["neighbor"])
			return


func _step_toward(neighbor: TileSet.CellNeighbor) -> void:
	var nxt := source.get_neighbor_cell(here, neighbor)
	if source.get_cell_source_id(nxt) == -1:
		return
	here = nxt
	_show_cell(here)
	_place_avatar()
	_refresh_directions()
	_apply_camera()


func toggle_full() -> void:
	full = not full
	_apply_camera()


func _build_map() -> void:
	var tiles := _make_tileset()
	source.tile_set = tiles
	shown.tile_set = tiles
	hints.tile_set = tiles
	source.visible = false
	for cell in AUTHORED:
		source.set_cell(cell, TERRAIN_SOURCE, _atlas_for(cell))
	var tex := load("res://art/avatar.png") as Texture2D
	avatar.texture = tex
	avatar.centered = true
	avatar.offset = Vector2(0, -tex.get_height() / 2.0)
	avatar.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 8.0


func _make_tileset() -> TileSet:
	var tiles := TileSet.new()
	tiles.tile_shape = TileSet.TILE_SHAPE_HEXAGON
	tiles.tile_offset_axis = TileSet.TILE_OFFSET_AXIS_HORIZONTAL
	tiles.tile_layout = TileSet.TILE_LAYOUT_STACKED
	tiles.tile_size = TILE

	var terrain := TileSetAtlasSource.new()
	terrain.texture = load("res://art/terrain_sheet.png")
	terrain.texture_region_size = TILE
	terrain.margins = Vector2i.ZERO
	terrain.separation = Vector2i.ZERO
	terrain.use_texture_padding = true
	for column in 3:
		terrain.create_tile(Vector2i(column, 0))
	tiles.add_source(terrain, TERRAIN_SOURCE)

	var fog := TileSetAtlasSource.new()
	fog.texture = load("res://art/fog.png")
	fog.texture_region_size = TILE
	fog.margins = Vector2i.ZERO
	fog.separation = Vector2i.ZERO
	fog.use_texture_padding = true
	fog.create_tile(Vector2i.ZERO)
	tiles.add_source(fog, FOG_SOURCE)
	return tiles


func _atlas_for(cell: Vector2i) -> Vector2i:
	if cell == Vector2i(3, 2):
		return CLEARING
	if cell == Vector2i(1, 2):
		return ROCKY
	return FOREST


func _show_cell(cell: Vector2i) -> void:
	var src := source.get_cell_source_id(cell)
	if src == -1:
		return
	shown.set_cell(cell, src, source.get_cell_atlas_coords(cell), source.get_cell_alternative_tile(cell))
	_rebuild_hints()


func _rebuild_hints() -> void:
	hints.clear()
	if full and _pulls_back():
		return
	for neighbor in source.get_surrounding_cells(here):
		if source.get_cell_source_id(neighbor) == -1:
			continue
		if shown.get_cell_source_id(neighbor) != -1:
			continue
		hints.set_cell(neighbor, FOG_SOURCE, Vector2i.ZERO)


func _build_directions() -> void:
	for entry in DIRECTIONS:
		var button := Button.new()
		button.text = str(entry["label"])
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(_step_toward.bind(entry["neighbor"]))
		$UI.add_child(button)
		direction_buttons.append(button)
	_refresh_directions()


func _refresh_directions() -> void:
	var x := 16.0
	for i in DIRECTIONS.size():
		var nxt := source.get_neighbor_cell(here, DIRECTIONS[i]["neighbor"])
		var offered := source.get_cell_source_id(nxt) != -1
		var button := direction_buttons[i]
		button.visible = offered
		if not offered:
			continue
		button.position = Vector2(x, 16)
		button.size = Vector2(124, 36)
		x += 132.0


func _offered_labels() -> PackedStringArray:
	var labels := PackedStringArray()
	for i in DIRECTIONS.size():
		if direction_buttons[i].visible:
			labels.append(str(DIRECTIONS[i]["label"]))
	return labels


func _place_avatar() -> void:
	avatar.position = source.map_to_local(here)


func _apply_camera() -> void:
	var pull_back := full and _pulls_back()
	hints.visible = not pull_back
	_rebuild_hints()
	if pull_back:
		var bounds := _cell_bounds(shown)
		camera.zoom = Vector2.ONE * _fit_zoom(bounds)
		camera.global_position = bounds.get_center()
	else:
		camera.zoom = Vector2.ONE * CLOSE_ZOOM
		camera.position = Vector2.ZERO
	camera.position_smoothing_enabled = not capturing and not pull_back
	status_label.text = "Full map" if full else "Close view"
	map_button.text = "Close view" if full else "Full map"


func _pulls_back() -> bool:
	return _fit_zoom(_cell_bounds(shown)) < CLOSE_ZOOM - 0.05


func _cell_bounds(layer: TileMapLayer) -> Rect2:
	var cells := layer.get_used_cells()
	if cells.is_empty():
		return Rect2(avatar.position, Vector2(TILE))
	var min_point := Vector2(INF, INF)
	var max_point := Vector2(-INF, -INF)
	var half := Vector2(TILE) * 0.5
	for cell in cells:
		var center: Vector2 = layer.map_to_local(cell)
		min_point = min_point.min(center - half)
		max_point = max_point.max(center + half)
	return Rect2(min_point, max_point - min_point)


func _fit_zoom(bounds: Rect2) -> float:
	var view := get_viewport_rect().size
	if bounds.size.x < 1.0 or bounds.size.y < 1.0:
		return CLOSE_ZOOM
	return minf(view.x / bounds.size.x, view.y / bounds.size.y) * 0.88


func _run_capture() -> void:
	DisplayServer.window_set_size(Vector2i(1280, 720))
	await _shot("01-open-close.png")
	_step_toward(WEST)
	await _shot("02-one-step-close.png")
	toggle_full()
	await _shot("03-full-at-stand.png")
	toggle_full()
	for _i in 5:
		_step_toward(WEST)
	await _shot("04-later-close.png")
	toggle_full()
	await _shot("05-later-full.png")
	get_tree().quit()


func _shot(file_name: String) -> void:
	for _i in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var shots := ProjectSettings.globalize_path("res://shots")
	DirAccess.make_dir_recursive_absolute(shots)
	var path := shots.path_join(file_name)
	var err := image.save_png(path)
	image.save_png("user://".path_join(file_name))
	var mid := image.get_pixel(image.get_width() / 2, image.get_height() / 2)
	print("shot ", file_name, " ", image.get_size(), " err ", err, " mid ", mid, " here ", here, " full ", full, " offered ", _offered_labels(), " hints ", hints.get_used_cells(), " shown ", shown.get_used_cells())
