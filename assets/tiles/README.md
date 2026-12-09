# Hex terrain tilesheet (starter)

Placeholder flat-top hex atlas for learning the Godot 4 TileSet pipeline. Not final art.

## File

- `hex-terrain-tilesheet.png` — RGBA, sRGB, transparent outside each hex silhouette
- `make_hex_terrain_tilesheet.py` — regenerates the PNG (Pillow)

## Geometry

| Property | Value |
| --- | --- |
| Orientation | **Flat-top** |
| Cell size (bounding box) | **96 × 84** px |
| Atlas layout | 3 columns × 2 rows (288 × 168) |
| Padding | None between cells — each tile occupies a full 96×84 grid slot |

For a regular flat-top hex, width `W = 96` ⇒ radius `R = 48`, height `√3 · R ≈ 83.14`, rounded up to a **84**-tall cell so Godot auto-create tiles lines up on an integer grid.

## Tile order (left → right, top → bottom)

| Index | Grid | Name | Notes |
| --- | --- | --- | --- |
| 0 | (0, 0) | Forest | Opaque base — medium green + conifer clusters |
| 1 | (1, 0) | Clearing | Opaque base — light yellow-green |
| 2 | (2, 0) | Gorge | Opaque base — tan rock + stream cut |
| 3 | (0, 1) | Road | Overlay — vertical grey band, transparent ground |
| 4 | (1, 1) | Stream | Overlay — blue path + flow chevrons |
| 5 | (2, 1) | Fence | Overlay — dashed cream posts |

Row 0 = terrain bases. Row 1 = overlay-friendly cells for a second TileMap layer (or painted features).

## Godot TileSet tip

1. Import the PNG (Keep Compressed / Lossless as you prefer; Filter off for crisp pixels).
2. Create a **TileSet** → **Add Atlas** → select this texture.
3. In the atlas tile shape settings:
   - **Tile Shape:** Hexagon
   - **Tile Offset Axis:** **Vertical** (flat-top / “pointy sides”)
   - **Tile Size:** `96 × 84`
4. Use **Create Tiles Automatically** (or paint regions) — cells are grid-aligned so auto-create should pick all six.
5. Put bases on one TileMap layer and road / stream / fence overlays on another so overlays sit on transparent ground.

West Slope reference map (project media): flat-top terrain colors and linear features inspired this sheet’s programmer-art look.
