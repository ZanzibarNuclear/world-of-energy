# WoE hex pack (Part I outdoor)

Kenney Hexagon Pack–style folder layout for World of Energy outdoor hexes. **Our art and geometry**, not Kenney’s files.

| Kenney (reference only) | This pack |
| --- | --- |
| Pointy-top hexes (~120×140) | **Flat-top** hexes **96×84** |
| Terrain variants often bake props into the tile | **Solid terrain only** — decor / paths / buildings stay separate |
| `PNG/Tiles/Terrain/…`, `PNG/Objects/`, `Spritesheets/` | `PNG/Terrain/`, `PNG/Decor/`, `PNG/Structures/`, `PNG/Overlays/`, `Spritesheets/` |

Do **not** copy Kenney artwork into this repo. Organization is the borrow; style is Part I outdoor.

## Layout

```
assets/hex/
  README.md                 ← this file
  make_pack.py              ← regenerates terrain PNGs + spritesheet
  PNG/
    Terrain/                ← solid base hexes (loose)
    Decor/                  ← trees, boulders later (stub)
    Structures/             ← buildings later (stub)
    Overlays/               ← road / stream / fence later (stub)
  Spritesheets/
    terrain_sheet.png       ← 3×1 atlas for Godot TileSet
    terrain_sheet.json      ← name → region map (Godot-friendly)
    terrain_sheet.md        ← human-readable name map
```

## Terrain bases (now)

| File | Fill | Role |
| --- | --- | --- |
| `PNG/Terrain/forest.png` | `#5a7d5a` | Forest |
| `PNG/Terrain/clearing.png` | `#95ad75` | Clearing |
| `PNG/Terrain/rocky_gorge.png` | `#9d947e` | Rocky Gorge |

Colors from Part I outdoor map legend swatches. Transparent outside each hex silhouette.

## Layering rule

1. **Base** — solid terrain hex from `PNG/Terrain/` (or the spritesheet atlas).
2. **Overlays** — roads, streams, fences from `PNG/Overlays/` (later).
3. **Decor / structures** — trees, boulders, buildings from `PNG/Decor/` and `PNG/Structures/` (later).

Never bake trees or paths into the terrain fill tiles.

## Geometry & Godot

- Orientation: **flat-top**
- Cell size: **96 × 84** (bounding box; `R = 48`, height `√3·R ≈ 83.14` → 84)
- TileSet: **Hexagon** shape, **Vertical** offset axis, tile size `96 × 84`
- Import atlas `Spritesheets/terrain_sheet.png` and use **Create Tiles Automatically**, or load loose PNGs as individual textures

## Regenerate

```bash
cd assets/hex && python3 make_pack.py
```

Requires Pillow.
