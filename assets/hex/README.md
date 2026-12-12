# WoE hex pack (Part I outdoor)

Kenney Hexagon Pack–style folder layout for World of Energy outdoor hexes. **Our art and geometry**, not Kenney’s files.

Usable draft for trying the Godot TileSet / Sprite pipeline. Flat geometric placeholders matching Part I outdoor colors.

| Kenney (reference only) | This pack |
| --- | --- |
| Pointy-top hexes (~120×140) | **Pointy-top** hexes **84×96** (redrawn, not rotated) |
| Terrain often bakes props into the tile | **Solid terrain** + separate decor / overlays / structures |
| `PNG/Tiles/Terrain/…`, `PNG/Objects/`, `Spritesheets/` | `PNG/Terrain/`, `PNG/Decor/`, `PNG/Structures/`, `PNG/Overlays/`, `Spritesheets/` |

## Layout

```
assets/hex/
  README.md
  make_pack.py
  PNG/
    Terrain/       solid base hexes only
    Fog/           one mist hex, clear rectangle corners
    Decor/         pines, rock clusters (loose sprites)
    Structures/    shack, L-building, bridge, ford, roller gates
    Overlays/      road / driveway / stream / fence — transparent stamps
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

`PNG/Fog/fog.png` is a separate atlas tile: soft white-gray mist inside the pointy hex, transparent outside it. The four corners of the 84×96 rectangle are clear. `fog-reference.png` is the cloud the tile is taken from.

## Overlays — transparent stamps (no terrain fill)

Road, driveway, stream, and fence PNGs are **line/path art only** on a transparent background (hex-clipped 84×96). Draw them on top of solid terrain hexes. They are **not** full terrain tiles. Paths sketched on the old flat cell are scaled into this one; the PNGs are not rotated.

| File | Notes |
| --- | --- |
| `road_ns` / `road_diag` | Grey road bands |
| `driveway` | Thinner tan branch |
| `stream_diag` / `stream_ns` | Blue path (+ flow marks on diag) |
| `fence` / `fence_ew` / `fence_ns` | Continuous diamond chain-link mesh (`#d4cbb4`) — not dashed, not posts |
| `fence_break` | Continuous mesh with hole/gap marker (no brown posts) |

**Godot note:** These overlays are usable **stamps / sprites** for now. Continuous multi-hex path styling (autotile / terrain connections that join cleanly across cells) may still come later.

## Decor

| File | Notes |
| --- | --- |
| `pine_small` / `pine_medium` / `pine_tall` | Single conifers |
| `pine_cluster_3` / `pine_cluster_5` | Map-style clusters |
| `rocks_small` / `rocks_cluster` / `rocks_gorge` | Boulder groups |

## Structures

| File | Notes |
| --- | --- |
| `shack` | Small shed |
| `building_l` | L-shaped clearing building (top-down) |
| `bridge` | Arch over stream |
| `ford` | Stones in water oval |
| `gate_closed` / `gate_open` | **One chain-link panel** (same mesh as fence); open = slid aside on the road |

## Layering rule

1. **Base** — `PNG/Terrain/` (or `terrain_sheet`)
2. **Overlays** — transparent stamps from `PNG/Overlays/`
3. **Decor / structures** — loose sprites from `Decor/` and `Structures/`

Never bake trees, roads, or fences into terrain fills.

## Geometry & Godot

- Orientation: **pointy-top** (vertex at the top, north still up)
- Cell size: **84 × 96** (flat-to-flat × point-to-point), radius 48
- TileSet: **Hexagon**, **Horizontal** offset axis, **Stacked** layout, tile size `84 × 96`
- Terrain as hex atlas; overlays as a second TileMap layer or Sprite2D stamps; decor/structures as individual textures

## Regenerate

```bash
cd assets/hex && python3 make_pack.py
```

Requires Pillow.
