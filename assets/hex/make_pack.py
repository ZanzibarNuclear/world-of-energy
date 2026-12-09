#!/usr/bin/env python3
"""Generate WoE flat-top hex pack assets (Kenney-style layout, Part I palette).

Writes:
  PNG/Terrain/{forest,clearing,rocky_gorge}.png
  Spritesheets/terrain_sheet.png
  Spritesheets/terrain_sheet.json
  Spritesheets/terrain_sheet.md

Regenerate from assets/hex/:  python3 make_pack.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
TERRAIN_DIR = ROOT / "PNG" / "Terrain"
SHEET_DIR = ROOT / "Spritesheets"

# Flat-top regular hex: width = 2R, height = √3 · R
CELL_W = 96
CELL_H = 84  # round(√3 * 48) ≈ 83.14 → 84 bounding box
HEX_R = CELL_W / 2.0  # 48

# Part I outdoor map legend swatches
TILES: list[tuple[str, tuple[int, int, int]]] = [
    ("forest", (0x5A, 0x7D, 0x5A)),  # #5a7d5a
    ("clearing", (0x95, 0xAD, 0x75)),  # #95ad75
    ("rocky_gorge", (0x9D, 0x94, 0x7E)),  # #9d947e
]


def hex_points(cx: float, cy: float, r: float = HEX_R) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for i in range(6):
        angle = math.radians(60 * i)
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def make_hex_mask() -> Image.Image:
    mask = Image.new("L", (CELL_W, CELL_H), 0)
    draw = ImageDraw.Draw(mask)
    cx, cy = CELL_W / 2.0, CELL_H / 2.0
    draw.polygon(hex_points(cx, cy, HEX_R - 0.5), fill=255)
    return mask


def solid_hex(color: tuple[int, int, int], mask: Image.Image) -> Image.Image:
    img = Image.new("RGBA", (CELL_W, CELL_H), (*color, 255))
    out = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    out.putalpha(mask)
    return out


def main() -> None:
    TERRAIN_DIR.mkdir(parents=True, exist_ok=True)
    SHEET_DIR.mkdir(parents=True, exist_ok=True)

    mask = make_hex_mask()
    frames: list[dict] = []
    cols = len(TILES)
    atlas = Image.new("RGBA", (CELL_W * cols, CELL_H), (0, 0, 0, 0))

    for i, (name, color) in enumerate(TILES):
        tile = solid_hex(color, mask)
        loose = TERRAIN_DIR / f"{name}.png"
        tile.save(loose, format="PNG", optimize=True)

        x = i * CELL_W
        atlas.paste(tile, (x, 0), tile)
        frames.append(
            {
                "name": name,
                "filename": f"{name}.png",
                "x": x,
                "y": 0,
                "width": CELL_W,
                "height": CELL_H,
                "color": f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}",
            }
        )
        print(f"Wrote {loose.relative_to(ROOT)}  {color}")

    sheet_png = SHEET_DIR / "terrain_sheet.png"
    atlas.save(sheet_png, format="PNG", optimize=True)

    meta = {
        "image": "terrain_sheet.png",
        "orientation": "flat-top",
        "cell_width": CELL_W,
        "cell_height": CELL_H,
        "columns": cols,
        "rows": 1,
        "godot": {
            "tile_shape": "Hexagon",
            "tile_offset_axis": "Vertical",
            "tile_size": [CELL_W, CELL_H],
        },
        "frames": frames,
    }
    sheet_json = SHEET_DIR / "terrain_sheet.json"
    sheet_json.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# terrain_sheet name map",
        "",
        f"Image: `terrain_sheet.png` ({CELL_W * cols}×{CELL_H})",
        f"Cell: **{CELL_W}×{CELL_H}** flat-top · Godot Hexagon + Vertical offset axis",
        "",
        "| Index | Name | Color | Region (x, y, w, h) |",
        "| --- | --- | --- | --- |",
    ]
    for i, f in enumerate(frames):
        lines.append(
            f"| {i} | `{f['name']}` | `{f['color']}` | "
            f"{f['x']}, {f['y']}, {f['width']}, {f['height']} |"
        )
    lines.append("")
    (SHEET_DIR / "terrain_sheet.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"Wrote {sheet_png.relative_to(ROOT)} ({atlas.size[0]}×{atlas.size[1]})")
    print(f"Wrote {sheet_json.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
