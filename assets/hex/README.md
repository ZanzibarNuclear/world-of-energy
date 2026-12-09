# WoE hex pack (Part I outdoor)

Kenney Hexagon Pack–style folder layout for World of Energy outdoor hexes. **Our art and geometry**, not Kenney’s files.

| Kenney (reference only) | This pack |
| --- | --- |
| Pointy-top hexes (~120×140) | **Flat-top** hexes **96×84** |
| Terrain often bakes props into the tile | **Solid terrain** + separate decor / overlays / structures |
| `PNG/Tiles/Terrain/…`, `PNG/Objects/`, `Spritesheets/` | `PNG/Terrain/`, `PNG/Decor/`, `PNG/Structures/`, `PNG/Overlays/`, `Spritesheets/` |

## Layout

```
assets/hex/
  README.md
  make_pack.py
  PNG/
    Terrain/       solid base hexes
    Decor/         pines, rock clusters (loose sprites)
    Structures/    shack, L-building, bridge, ford, gates
    Overlays/      road / driveway / stream / fence (96×84 hex cells)
  Spritesheets/
    terrain_sheet.{png,json,md}
    decor_sheet.{png,json,md}
    structures_sheet.{png,json,md}
    overlays_sheet.{png,json,md}
    pack_preview.png
```

## Terrain (solid only)

| File | Fill |
| --- | --- |
| `forest.png` | `#5a7d5a` |
| `clearing.png` | `#95ad75` |
| `rocky_gorge.png` | `#9d947e` |

## Decor

| File | Notes |
| --- | --- |
| `pine_small` / `pine_medium` / `pine_tall` | Single conifers |
| `pine_cluster_3` / `pine_cluster_5` | Map-style clusters |
| `rocks_small` / `rocks_cluster` / `rocks_gorge` | Boulder groups |

Natural sizes, transparent PNGs — place as Sprite2D / markers on top of terrain.

## Structures

| File | Notes |
| --- | --- |
| `shack` | Small shed |
| `building_l` | L-shaped clearing building (top-down) |
| `bridge` | Arch over stream |
| `ford` | Stones in water oval |
| `gate_closed` / `gate_open` | Gate posts + leaf |

## Overlays (hex-cell 96×84)

| File | Notes |
| --- | --- |
| `road_ns` / `road_diag` | Grey road bands |
| `driveway` | Thinner tan branch |
| `stream_diag` / `stream_ns` | Blue path (+ flow marks on diag) |
| `fence` / `fence_break` | Dashed cream fence; break = hole marker |

Transparent outside the hex silhouette for TileMap overlay layers.

## Layering rule

1. **Base** — `PNG/Terrain/` (or `terrain_sheet`)
2. **Overlays** — `PNG/Overlays/` (roads, streams, fences)
3. **Decor / structures** — loose sprites from `Decor/` and `Structures/`

Never bake trees or paths into terrain fills.

## Geometry & Godot

- Orientation: **flat-top**
- Cell size: **96 × 84**
- TileSet: **Hexagon**, **Vertical** offset axis, tile size `96 × 84`
- Terrain + overlays import as hex atlases; decor/structures as individual textures or atlas frames

## Regenerate

```bash
cd assets/hex && python3 make_pack.py
```

Requires Pillow. Flat geometric art matching Part I outdoor legend — draft placeholder quality.
