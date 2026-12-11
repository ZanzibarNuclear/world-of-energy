# World of Energy (2D)

This Godot 4 project is the 2D port of Zanzibar's World of Energy, the game live at [fun.atomicambitions.com](https://fun.atomicambitions.com).

Open this folder in Godot 4.7. The project uses the GL Compatibility renderer and starts at `main.tscn`, a 2D scene.

`godot/woe-prototype/` remains the earlier 3D prototype. Leave that project where it is. This folder is the 2D game.

## Outdoor map prototype

`main.tscn` is the pointy-top reveal from [doc/world-map.md](../../doc/world-map.md). A hidden source `TileMapLayer` holds the authored cells. The visible layer only gains cells. The hint layer draws one mist hex on each authored neighbor of the current cell that has not been entered. The stick figure is `art/avatar.png` (a mark on its left is west). The camera is a child of the figure.

The buttons along the top are the authored neighbors of the current cell. A direction with no cell on the hidden map is not offered. A west, D east, Q northwest, E northeast, Z southwest, C southeast. F, or Full map, toggles the pullback. With only a couple of cells revealed, the full map stays on the close framing. After a longer walk it frames the entered cells and hides the hints.

Capture the five viewport shots (opening close, one step close, full map at that stand, then close and full after several more steps) with:

```bash
WOE_CAPTURE=1 xvfb-run -a godot --path godot/woe-2d --quit-after 300
```

Do not pass `--headless`. That display does not draw the map. Shots land in `shots/` and in Godot's `user://` folder.
