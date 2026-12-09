#!/usr/bin/env python3
"""Generate a starter flat-top hex terrain tilesheet for the Godot TileSet pipeline.

Three solid-color base cells only (forest / clearing / rocky gorge).
Cell size is 96×84 (flat-top bounding box of a regular hex with width 96).
Regenerate: python3 make_hex_terrain_tilesheet.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

# Flat-top regular hex: width = 2R, height = √3 · R
CELL_W = 96
CELL_H = 84  # round(√3 * 48) ≈ 83.14 → 84 bounding box
HEX_R = CELL_W / 2.0  # 48

COLS = 3
ROWS = 1

# Part I outdoor map legend swatches (sampled from part-i-outdoor refs)
FOREST = (0x5A, 0x7D, 0x5A)  # #5a7d5a
CLEARING = (0x95, 0xAD, 0x75)  # #95ad75
ROCKY_GORGE = (0x9D, 0x94, 0x7E)  # #9d947e

OUT = Path(__file__).with_name("hex-terrain-tilesheet.png")

TILES: list[tuple[str, tuple[int, int, int]]] = [
    ("forest", FOREST),
    ("clearing", CLEARING),
    ("rocky_gorge", ROCKY_GORGE),
]


def hex_points(cx: float, cy: float, r: float = HEX_R) -> list[tuple[float, float]]:
    """Flat-top hex vertices (angles 0°, 60°, …)."""
    pts: list[tuple[float, float]] = []
    for i in range(6):
        angle = math.radians(60 * i)
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def make_hex_mask() -> Image.Image:
    mask = Image.new("L", (CELL_W, CELL_H), 0)
    draw = ImageDraw.Draw(mask)
    cx, cy = CELL_W / 2.0, CELL_H / 2.0
    # Shrink 0.5px so anti-aliased edge stays inside the cell
    draw.polygon(hex_points(cx, cy, HEX_R - 0.5), fill=255)
    return mask


def solid_hex(color: tuple[int, int, int], mask: Image.Image) -> Image.Image:
    """Opaque solid fill clipped to the hex silhouette; transparent outside."""
    img = Image.new("RGBA", (CELL_W, CELL_H), (*color, 255))
    out = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    out.putalpha(mask)
    return out


def build_atlas() -> Image.Image:
    mask = make_hex_mask()
    atlas = Image.new("RGBA", (CELL_W * COLS, CELL_H * ROWS), (0, 0, 0, 0))
    for i, (_name, color) in enumerate(TILES):
        col, row = i % COLS, i // COLS
        tile = solid_hex(color, mask)
        atlas.paste(tile, (col * CELL_W, row * CELL_H), tile)
    return atlas


def main() -> None:
    atlas = build_atlas()
    # PNG is stored as 8-bit RGBA; treat as sRGB (no exotic color space).
    atlas.save(OUT, format="PNG", optimize=True)
    colors = ", ".join(f"{n}=#{c[0]:02x}{c[1]:02x}{c[2]:02x}" for n, c in TILES)
    print(f"Wrote {OUT} ({atlas.size[0]}×{atlas.size[1]}, cells {CELL_W}×{CELL_H})")
    print(f"Colors: {colors}")


if __name__ == "__main__":
    main()
