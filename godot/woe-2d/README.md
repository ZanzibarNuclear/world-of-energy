# World of Energy (2D)

This Godot 4 project is the 2D port of Zanzibar's World of Energy, the game live at [fun.atomicambitions.com](https://fun.atomicambitions.com).

Open this folder in Godot 4.7. The project uses the GL Compatibility renderer. Play runs `main.tscn`. To compare the other reveal, open `fog_layer.tscn` and choose Play Scene (F6), or run that scene from the shell as below.

`godot/woe-prototype/` remains the earlier 3D prototype. Leave that project where it is. This folder is the 2D game.

## Hidden source, visible copy, hints

`main.tscn` is the pointy-top reveal from [doc/world-map.md](../../doc/world-map.md), and it is the scene the project runs. A hidden source `TileMapLayer` holds the authored outdoor cells. The visible layer only gains cells. The hint layer draws one mist hex on each authored neighbor of the current cell that has not been entered. The stick figure is `art/avatar.png`. The camera is a child of the figure.

The buttons along the top are the authored neighbors of the current cell. A direction with no cell on the hidden map is not offered. A west, D east, Q northwest, E northeast, Z southwest, C southeast. F, or Full map, toggles the pullback. With only a couple of cells revealed, the full map stays on the close framing. After a longer walk it frames the entered cells and hides the hints.

Capture the five viewport shots (opening close, one step close, full map at that stand, then close and full after several more steps) with:

```bash
WOE_CAPTURE=1 xvfb-run -a godot --path godot/woe-2d --quit-after 300
```

Do not pass `--headless`. That display does not draw the map. Shots land in `shots/` and in Godot's `user://` folder.

## Fog layer

`fog_layer.tscn` is a separate scene so the two reveals can be compared. The patch is painted on the nodes, so the editor shows it. Terrain holds the start cell and its six neighbors (`hex_tileset.tres`: Hexagon, Horizontal, Stacked, 84×96, art from `art/terrain_sheet.png`). Fog holds the same cells (`art/fog.png`) and draws on top. The eye icon on Fog shows the terrain underneath. `main.tscn` still builds its cells in script, so those layers are empty until you press Play.

The painted terrain stays in place while the scene runs. The figure is already standing on the center cell, so that cell's fog is removed at the start. Each step removes the fog on the cell you enter and leaves it off. Cells the figure has not entered stay fogged.

```bash
godot --path godot/woe-2d res://fog_layer.tscn
```

Capture the opening, the view after one step west, and the view after a second step northeast with:

```bash
WOE_CAPTURE=1 xvfb-run -a godot --path godot/woe-2d res://fog_layer.tscn --quit-after 300
```

Shots land in `shots/fog-layer-01-open.png`, `shots/fog-layer-02-one-step.png`, and `shots/fog-layer-03-two-steps.png`.
