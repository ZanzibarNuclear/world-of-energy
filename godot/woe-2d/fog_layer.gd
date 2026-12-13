extends Node2D
## Fog-layer reveal: terrain is already painted, and a fog layer covers every cell.
##
## Walking onto a cell erases that cell's fog. The cell stays clear. Neighbors the
## figure has not entered stay fogged. A west, D east, Q northwest, E northeast,
## Z southwest, C southeast. WOE_CAPTURE=1 saves the viewport shots and quits.

const FOREST := Vector2i(0, 0)
const TERRAIN_SOURCE := 0
const FOG_SOURCE := 1

## Same neighbor keys as main.tscn.
const DIRECTIONS: Array[Dictionary] = [
	{"label": "West", "neighbor": TileSet.CELL_NEIGHBOR_LEFT_SIDE, "key": KEY_A},
	{"label": "Northwest", "neighbor": TileSet.CELL_NEIGHBOR_TOP_LEFT_SIDE, "key": KEY_Q},
	{"label": "Northeast", "neighbor": TileSet.CELL_NEIGHBOR_TOP_RIGHT_SIDE, "key": KEY_E},
	{"label": "East", "neighbor": TileSet.CELL_NEIGHBOR_RIGHT_SIDE, "key": KEY_D},
	{"label": "Southwest", "neighbor": TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_SIDE, "key": KEY_Z},
	{"label": "Southeast", "neighbor": TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_SIDE, "key": KEY_C},
]

@export_group("Art")
@export var terrain_sheet: Texture2D
@export var fog_texture: Texture2D
@export var tile_size := Vector2i(84, 96)
@export var terrain_columns := 3

@export_group("Map")
@export var start := Vector2i(0, 0)
## Small authored patch. Empty means start plus its six neighbors.
@export var patch: Array[Vector2i] = []
## Terrain-sheet atlas coord for each patch cell, in the same order. (0, 0) is forest.
@export var patch_atlas: Array[Vector2i] = []

@onready var terrain: TileMapLayer = $Terrain
@onready var fog: TileMapLayer = $Fog
@onready var avatar: Sprite2D = $Avatar
@onready var camera: Camera2D = $Avatar/Camera2D
@onready var status_label: Label = $UI/Status

var here := Vector2i.ZERO
var capturing := false
var direction_buttons: Array[Button] = []


func _ready() -> void:
	here = start
	_build_map()
	_hide_fog(here)
	_place_avatar()
	_build_directions()
	_refresh_status()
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
	for entry in DIRECTIONS:
		if key.keycode == int(entry["key"]):
			_step_toward(entry["neighbor"])
			return


func _step_toward(neighbor: TileSet.CellNeighbor) -> void:
	var nxt := terrain.get_neighbor_cell(here, neighbor)
	if terrain.get_cell_source_id(nxt) == -1:
		return
	here = nxt
	_hide_fog(here)
	_place_avatar()
	_refresh_directions()
	_refresh_status()


func _build_map() -> void:
	var tiles := _make_tileset()
	terrain.tile_set = tiles
	fog.tile_set = tiles
	# Same seam overlap as the main reveal. Linear filtering would blend the
	# clear rectangle corners into a dark line between cells.
	terrain.material = _edge_material(float(terrain_columns))
	fog.material = _edge_material(1.0)
	var cells := _patch_cells()
	for index in cells.size():
		var cell: Vector2i = cells[index]
		terrain.set_cell(cell, TERRAIN_SOURCE, _atlas_for(index))
		fog.set_cell(cell, FOG_SOURCE, Vector2i.ZERO)


func _patch_cells() -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	if patch.is_empty():
		cells.append(start)
		for entry in DIRECTIONS:
			cells.append(terrain.get_neighbor_cell(start, entry["neighbor"]))
		return cells
	cells.assign(patch)
	if not cells.has(start):
		push_warning("Fog-layer start is outside the patch; adding it as forest.")
		cells.append(start)
	return cells


func _atlas_for(index: int) -> Vector2i:
	if index < patch_atlas.size():
		return patch_atlas[index]
	return FOREST


func _make_tileset() -> TileSet:
	var tiles := TileSet.new()
	tiles.tile_shape = TileSet.TILE_SHAPE_HEXAGON
	tiles.tile_offset_axis = TileSet.TILE_OFFSET_AXIS_HORIZONTAL
	tiles.tile_layout = TileSet.TILE_LAYOUT_STACKED
	tiles.tile_size = tile_size

	var terrain_source := TileSetAtlasSource.new()
	terrain_source.texture = terrain_sheet
	terrain_source.texture_region_size = tile_size
	terrain_source.margins = Vector2i.ZERO
	terrain_source.separation = Vector2i.ZERO
	terrain_source.use_texture_padding = true
	for column in terrain_columns:
		terrain_source.create_tile(Vector2i(column, 0))
	tiles.add_source(terrain_source, TERRAIN_SOURCE)

	var fog_source := TileSetAtlasSource.new()
	fog_source.texture = fog_texture
	fog_source.texture_region_size = tile_size
	fog_source.margins = Vector2i.ZERO
	fog_source.separation = Vector2i.ZERO
	fog_source.use_texture_padding = true
	fog_source.create_tile(Vector2i.ZERO)
	tiles.add_source(fog_source, FOG_SOURCE)
	return tiles


func _edge_material(columns: float) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load("res://hex_edge.gdshader")
	material.set_shader_parameter("columns", columns)
	material.set_shader_parameter("tile_size", Vector2(tile_size))
	return material


## TileMapLayer has no per-cell hide flag. Erasing the fog cell leaves it undrawn.
func _hide_fog(cell: Vector2i) -> void:
	fog.erase_cell(cell)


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
		var nxt := terrain.get_neighbor_cell(here, DIRECTIONS[i]["neighbor"])
		var offered := terrain.get_cell_source_id(nxt) != -1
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
	avatar.position = terrain.map_to_local(here)


func _refresh_status() -> void:
	var covered := fog.get_used_cells().size()
	var clear := terrain.get_used_cells().size() - covered
	status_label.text = "Fog layer — %d clear, %d fog" % [clear, covered]


func _run_capture() -> void:
	DisplayServer.window_set_size(Vector2i(1280, 720))
	await _shot("fog-layer-01-open.png")
	_step_toward(TileSet.CELL_NEIGHBOR_LEFT_SIDE)
	await _shot("fog-layer-02-one-step.png")
	_step_toward(TileSet.CELL_NEIGHBOR_TOP_RIGHT_SIDE)
	await _shot("fog-layer-03-two-steps.png")
	var covered := fog.get_used_cells().size()
	_step_toward(TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_SIDE)
	print("revisit fog stayed ", fog.get_used_cells().size() == covered, " covered ", fog.get_used_cells().size(), " here ", here)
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
	var tiles := terrain.tile_set
	print(
		"shot ", file_name,
		" ", image.get_size(),
		" err ", err,
		" mid ", mid,
		" here ", here,
		" zoom ", camera.zoom.x,
		" shape ", tiles.tile_shape,
		" axis ", tiles.tile_offset_axis,
		" layout ", tiles.tile_layout,
		" tile ", tiles.tile_size,
		" offered ", _offered_labels(),
		" fog ", fog.get_used_cells(),
		" terrain ", terrain.get_used_cells(),
	)
