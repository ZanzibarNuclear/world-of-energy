extends Node2D
## Terrain and fog are painted on this scene, so the editor shows the whole patch.
## The eye icon on Fog shows the terrain underneath.
##
## Play removes the fog on the cell the figure already occupies, then on each cell
## entered after that. The cell stays clear. Neighbors not yet entered stay fogged.
## A west, D east, Q northwest, E northeast, Z southwest, C southeast.
## WOE_CAPTURE=1 saves the viewport shots and quits.

## Same neighbor keys as main.tscn.
const DIRECTIONS: Array[Dictionary] = [
	{"label": "West", "neighbor": TileSet.CELL_NEIGHBOR_LEFT_SIDE, "key": KEY_A},
	{"label": "Northwest", "neighbor": TileSet.CELL_NEIGHBOR_TOP_LEFT_SIDE, "key": KEY_Q},
	{"label": "Northeast", "neighbor": TileSet.CELL_NEIGHBOR_TOP_RIGHT_SIDE, "key": KEY_E},
	{"label": "East", "neighbor": TileSet.CELL_NEIGHBOR_RIGHT_SIDE, "key": KEY_D},
	{"label": "Southwest", "neighbor": TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_SIDE, "key": KEY_Z},
	{"label": "Southeast", "neighbor": TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_SIDE, "key": KEY_C},
]

@export var start := Vector2i(0, 0)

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
	# The editor still shows fog on this cell. Play lifts it because the figure is already here.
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
