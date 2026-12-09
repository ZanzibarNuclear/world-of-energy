# Hex terrain tilesheet (starter)

Placeholder flat-top hex atlas for learning the Godot 4 TileSet pipeline. Not final art.

Base terrain only — solid fills matching the Part I outdoor map legend. Trees, boulders, roads, streams, fences, and buildings are **not** baked in; those belong on later overlay layers.

## File

- `hex-terrain-tilesheet.png` — RGBA, sRGB, transparent outside each hex silhouette
- `make_hex_terrain_tilesheet.py` — regenerates the PNG (Pillow)

## Geometry

| Property | Value |
| --- | --- |
| Orientation | **Flat-top** |
| Cell size (bounding box) | **96 × 84** px |
| Atlas layout | 3 columns × 1 row (288 × 84) |
| Padding | None between cells — each tile occupies a full 96×84 grid slot |

For a regular flat-top hex, width `W = 96` ⇒ radius `R = 48`, height `√3 · R ≈ 83.14`, rounded up to a **84**-tall cell so Godot auto-create tiles lines up on an integer grid.

## Tile order (left → right)

| Index | Grid | Name | Fill |
| --- | --- | --- | --- |
| 0 | (0, 0) | Forest | `#5a7d5a` |
| 1 | (1, 0) | Clearing | `#95ad75` |
| 2 | (2, 0) | Rocky Gorge | `#9d947e` |

Colors sampled from Part I outdoor map legend swatches (`part-i-outdoor` refs).

## Layering (planned; not in this sheet)

1. **Base** — these three solid terrain tiles (this atlas).
2. **Overlays later** — paths / roads / streams / fences on a separate layer.
3. **Props later** — trees, boulders, buildings as separate sprites or overlay tiles.

## Godot TileSet tip

1. Import the PNG (Keep Compressed / Lossless as you prefer; Filter off for crisp pixels).
2. Create a **TileSet** → **Add Atlas** → select this texture.
3. In the atlas tile shape settings:
   - **Tile Shape:** Hexagon
   - **Tile Offset Axis:** **Vertical** (flat-top / “pointy sides”)
   - **Tile Size:** `96 × 84`
4. Use **Create Tiles Automatically** (or paint regions) — cells are grid-aligned so auto-create should pick all three.
