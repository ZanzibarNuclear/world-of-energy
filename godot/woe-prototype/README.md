# WoE Prototype (Godot)

Thin 2D flat-top hex map of West Slope for engine evaluation.

## Run

```bash
godot --path godot/woe-prototype
# or open godot/woe-prototype/project.godot in Godot 4.7+
```

## Controls

- Click an adjacent hex to move the avatar
- WASD / arrows for cardinal neighbors
- Q E Z C for diagonal hex neighbors
- Movement is neighbor-only (no pathfinding / AStar yet)

## Layout

- `data/west_slope_map.json` — data-driven terrain, overlays, POIs, start hex
- `scripts/hex_art.gd` — procedural beta tile art
- `scripts/west_slope_map.gd` — TileMapLayer setup + input
- `scenes/west_slope.tscn` — main scene (terrain / overlays / markers layers)
