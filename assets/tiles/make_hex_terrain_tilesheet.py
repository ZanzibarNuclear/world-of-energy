#!/usr/bin/env python3
"""Generate a starter flat-top hex terrain tilesheet for the Godot TileSet pipeline.

Cell size is 96×84 (flat-top bounding box of a regular hex with width 96).
Regenerate: python3 make_hex_terrain_tilesheet.py
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

# Flat-top regular hex: width = 2R, height = √3 · R
CELL_W = 96
CELL_H = 84  # round(√3 * 48) ≈ 83.14 → 84 bounding box
HEX_R = CELL_W / 2.0  # 48

COLS = 3
ROWS = 2

# West Slope–inspired palette (programmer-art placeholders)
FOREST = (62, 118, 58)
FOREST_TREE = (34, 78, 36)
CLEARING = (168, 186, 92)
CLEARING_DRY = (186, 198, 118)
GORGE = (148, 132, 108)
GORGE_ROCK = (112, 100, 88)
GORGE_SHADOW = (92, 82, 72)
ROAD = (72, 72, 76)
STREAM = (64, 148, 210)
STREAM_LIGHT = (140, 200, 230)
FENCE = (212, 198, 158)
HEX_OUTLINE = (40, 40, 36, 90)

OUT = Path(__file__).with_name("hex-terrain-tilesheet.png")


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


def noise_fill(
    base: tuple[int, int, int],
    rng: random.Random,
    amp: int = 10,
    density: float = 0.35,
) -> Image.Image:
    """Solid fill with light grain, clipped later by hex mask."""
    img = Image.new("RGBA", (CELL_W, CELL_H), (*base, 255))
    px = img.load()
    assert px is not None
    for y in range(CELL_H):
        for x in range(CELL_W):
            if rng.random() > density:
                continue
            d = rng.randint(-amp, amp)
            r, g, b, a = px[x, y]
            px[x, y] = (
                max(0, min(255, r + d)),
                max(0, min(255, g + d)),
                max(0, min(255, b + d)),
                a,
            )
    return img


def apply_hex(img: Image.Image, mask: Image.Image) -> Image.Image:
    out = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    out.putalpha(mask)
    return out


def draw_outline(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img)
    cx, cy = CELL_W / 2.0, CELL_H / 2.0
    draw.polygon(hex_points(cx, cy, HEX_R - 1.0), outline=HEX_OUTLINE)


def draw_trees(draw: ImageDraw.ImageDraw, rng: random.Random) -> None:
    """Simple conifer triangles, West Slope style."""
    clusters = [
        (28, 32),
        (48, 28),
        (68, 34),
        (36, 48),
        (58, 50),
        (44, 58),
    ]
    for cx, cy in clusters:
        for _ in range(rng.randint(2, 4)):
            ox = rng.randint(-6, 6)
            oy = rng.randint(-5, 5)
            x, y = cx + ox, cy + oy
            h = rng.randint(10, 16)
            w = rng.randint(5, 8)
            trunk_h = 3
            draw.rectangle((x - 1, y + h // 2, x + 1, y + h // 2 + trunk_h), fill=(70, 52, 36, 220))
            draw.polygon(
                [(x, y - h // 2), (x - w, y + h // 2), (x + w, y + h // 2)],
                fill=(*FOREST_TREE, 240),
            )


def tile_forest(mask: Image.Image) -> Image.Image:
    rng = random.Random(11)
    img = noise_fill(FOREST, rng, amp=8, density=0.4)
    draw = ImageDraw.Draw(img)
    draw_trees(draw, rng)
    draw_outline(img)
    return apply_hex(img, mask)


def tile_clearing(mask: Image.Image) -> Image.Image:
    rng = random.Random(22)
    img = noise_fill(CLEARING, rng, amp=7, density=0.3)
    draw = ImageDraw.Draw(img)
    # Sparse dry patches
    for _ in range(8):
        x = rng.randint(20, CELL_W - 24)
        y = rng.randint(22, CELL_H - 26)
        r = rng.randint(2, 5)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(*CLEARING_DRY, 160))
    # One lone scrub triangle
    draw.polygon([(62, 40), (57, 52), (67, 52)], fill=(*FOREST_TREE, 180))
    draw_outline(img)
    return apply_hex(img, mask)


def tile_gorge(mask: Image.Image) -> Image.Image:
    rng = random.Random(33)
    img = noise_fill(GORGE, rng, amp=9, density=0.45)
    draw = ImageDraw.Draw(img)
    # Rock blobs
    rocks = [(30, 30, 8), (50, 26, 6), (68, 36, 7), (36, 52, 5), (58, 54, 9), (44, 40, 4)]
    for x, y, r in rocks:
        shade = GORGE_ROCK if rng.random() > 0.4 else GORGE_SHADOW
        draw.ellipse((x - r, y - r // 2, x + r, y + r // 2), fill=(*shade, 230))
    # Stream cut through gorge (baked hint; full stream is also an overlay)
    draw.line([(18, 28), (40, 42), (56, 48), (78, 58)], fill=(*STREAM, 200), width=3)
    draw_outline(img)
    return apply_hex(img, mask)


def empty_hex_canvas() -> Image.Image:
    return Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))


def clip_to_hex(img: Image.Image, mask: Image.Image) -> Image.Image:
    alpha = img.split()[3]
    clipped = Image.new("L", (CELL_W, CELL_H), 0)
    clipped.paste(alpha, mask=mask)
    out = img.copy()
    out.putalpha(clipped)
    return out


def tile_road(mask: Image.Image) -> Image.Image:
    """Vertical road through hex center — overlay-friendly (transparent ground)."""
    img = empty_hex_canvas()
    draw = ImageDraw.Draw(img)
    # Flat-top: vertical axis is short diameter (point-to-point via flat sides?);
    # for map roads often N–S through center. Draw N–S band.
    cx = CELL_W // 2
    draw.line([(cx, 6), (cx, CELL_H - 7)], fill=(*ROAD, 255), width=10)
    # Soft edge
    draw.line([(cx - 5, 6), (cx - 5, CELL_H - 7)], fill=(50, 50, 54, 120), width=1)
    draw.line([(cx + 5, 6), (cx + 5, CELL_H - 7)], fill=(50, 50, 54, 120), width=1)
    return clip_to_hex(img, mask)


def tile_stream(mask: Image.Image) -> Image.Image:
    """Diagonal stream with flow chevrons — overlay-friendly."""
    img = empty_hex_canvas()
    draw = ImageDraw.Draw(img)
    path = [(12, 24), (32, 36), (48, 42), (64, 50), (84, 60)]
    draw.line(path, fill=(*STREAM, 255), width=5)
    draw.line(path, fill=(*STREAM_LIGHT, 180), width=2)
    # Flow chevrons
    for t in (0.35, 0.55, 0.75):
        i = int(t * (len(path) - 1))
        x, y = path[i]
        draw.polygon([(x + 4, y - 1), (x - 2, y - 5), (x - 2, y + 3)], fill=(255, 255, 255, 200))
    return clip_to_hex(img, mask)


def tile_fence(mask: Image.Image) -> Image.Image:
    """Dashed fence along a NW–SE chord — overlay-friendly."""
    img = empty_hex_canvas()
    draw = ImageDraw.Draw(img)
    # Dashed segments
    segments = [
        (20, 22, 32, 28),
        (36, 30, 48, 36),
        (52, 38, 64, 44),
        (68, 46, 80, 52),
    ]
    for x0, y0, x1, y1 in segments:
        draw.line([(x0, y0), (x1, y1)], fill=(*FENCE, 255), width=3)
        # Post ticks
        mx, my = (x0 + x1) // 2, (y0 + y1) // 2
        draw.line([(mx, my - 3), (mx, my + 3)], fill=(*FENCE, 255), width=2)
    return clip_to_hex(img, mask)


def build_atlas() -> Image.Image:
    mask = make_hex_mask()
    tiles = [
        tile_forest(mask),
        tile_clearing(mask),
        tile_gorge(mask),
        tile_road(mask),
        tile_stream(mask),
        tile_fence(mask),
    ]
    atlas = Image.new("RGBA", (CELL_W * COLS, CELL_H * ROWS), (0, 0, 0, 0))
    for i, tile in enumerate(tiles):
        col, row = i % COLS, i // COLS
        atlas.paste(tile, (col * CELL_W, row * CELL_H), tile)
    return atlas


def main() -> None:
    atlas = build_atlas()
    # PNG is stored as 8-bit RGBA; treat as sRGB (no exotic color space).
    atlas.save(OUT, format="PNG", optimize=True)
    print(f"Wrote {OUT} ({atlas.size[0]}×{atlas.size[1]}, cells {CELL_W}×{CELL_H})")


if __name__ == "__main__":
    main()
