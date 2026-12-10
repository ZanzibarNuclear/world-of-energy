#!/usr/bin/env python3
"""Generate WoE flat-top hex pack (Kenney-style layout, Part I outdoor style).

Writes Terrain / Decor / Structures / Overlays loose PNGs plus Spritesheets.
Regenerate:  cd assets/hex && python3 make_pack.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
TERRAIN_DIR = ROOT / "PNG" / "Terrain"
DECOR_DIR = ROOT / "PNG" / "Decor"
STRUCT_DIR = ROOT / "PNG" / "Structures"
OVERLAY_DIR = ROOT / "PNG" / "Overlays"
SHEET_DIR = ROOT / "Spritesheets"

CELL_W = 96
CELL_H = 84
HEX_R = CELL_W / 2.0

# Part I outdoor palette (legend + map samples)
FOREST = (0x5A, 0x7D, 0x5A)
CLEARING = (0x95, 0xAD, 0x75)
ROCKY_GORGE = (0x9D, 0x94, 0x7E)
TREE = (0x3B, 0x5D, 0x3D)
TREE_DARK = (0x2A, 0x44, 0x2C)
TRUNK = (0x5A, 0x42, 0x2E)
ROCK = (0x8A, 0x7E, 0x6C)
ROCK_DARK = (0x6E, 0x64, 0x56)
STREAM = (0x5B, 0x8D, 0xC7)
STREAM_LIGHT = (0x8A, 0xB4, 0xD8)
ROAD = (0x6C, 0x6F, 0x75)
DRIVEWAY = (0x8A, 0x7A, 0x62)
# Part I fence / chain-link (map sample ~#c6b99d)
FENCE = (0xC6, 0xB9, 0x9D)
FENCE_DARK = (0xA8, 0x9A, 0x7E)
BUILDING = (0x89, 0x84, 0x79)
BUILDING_ROOF = (0x6A, 0x66, 0x5C)
BRIDGE = (0x6A, 0x4A, 0x2E)
HOLE = (0x5A, 0x4A, 0x38)

TERRAIN: list[tuple[str, tuple[int, int, int]]] = [
    ("forest", FOREST),
    ("clearing", CLEARING),
    ("rocky_gorge", ROCKY_GORGE),
]


def hex_points(cx: float, cy: float, r: float = HEX_R) -> list[tuple[float, float]]:
    return [
        (cx + r * math.cos(math.radians(60 * i)), cy + r * math.sin(math.radians(60 * i)))
        for i in range(6)
    ]


def make_hex_mask(w: int = CELL_W, h: int = CELL_H) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.polygon(hex_points(w / 2.0, h / 2.0, min(w, h * 2 / math.sqrt(3)) / 2.0 - 0.5), fill=255)
    # Prefer exact flat-top for standard cell
    if w == CELL_W and h == CELL_H:
        mask = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(mask)
        draw.polygon(hex_points(w / 2.0, h / 2.0, HEX_R - 0.5), fill=255)
    return mask


def solid_hex(color: tuple[int, int, int], mask: Image.Image) -> Image.Image:
    img = Image.new("RGBA", (CELL_W, CELL_H), (*color, 255))
    out = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    out.putalpha(mask)
    return out


def blank(w: int, h: int) -> Image.Image:
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def clip_hex(img: Image.Image, mask: Image.Image | None = None) -> Image.Image:
    mask = mask or make_hex_mask()
    a = img.split()[3]
    clipped = Image.new("L", img.size, 0)
    clipped.paste(a, mask=mask)
    out = img.copy()
    out.putalpha(clipped)
    return out


def rgba(c: tuple[int, int, int], a: int = 255) -> tuple[int, int, int, int]:
    return (*c, a)


# --- Decor -----------------------------------------------------------------

def draw_pine(draw: ImageDraw.ImageDraw, x: float, y: float, h: float, scale: float = 1.0) -> None:
    """Simple conifer: triangle canopy + short trunk. (x,y) = canopy tip."""
    w = 5.5 * scale * (h / 14.0)
    trunk_h = max(2, int(3 * scale))
    # trunk
    draw.rectangle(
        (x - 1 * scale, y + h * 0.55, x + 1 * scale, y + h * 0.55 + trunk_h),
        fill=rgba(TRUNK),
    )
    # canopy (one triangle — Part I map style)
    draw.polygon(
        [
            (x, y),
            (x - w, y + h * 0.7),
            (x + w, y + h * 0.7),
        ],
        fill=rgba(TREE),
    )
    # slightly darker tip band
    draw.polygon(
        [
            (x, y),
            (x - w * 0.55, y + h * 0.4),
            (x + w * 0.55, y + h * 0.4),
        ],
        fill=rgba(TREE_DARK),
    )


def make_pine(name: str, height: int, scale: float) -> tuple[str, Image.Image]:
    pad = 4
    w = int(18 * scale) + pad * 2
    h = height + pad * 2 + 4
    img = blank(w, h)
    draw = ImageDraw.Draw(img)
    draw_pine(draw, w / 2, pad, height, scale)
    return name, img


def make_pine_cluster(name: str, offsets: list[tuple[float, float, float, float]]) -> tuple[str, Image.Image]:
    """offsets: (ox, oy, height, scale) relative to canvas center-ish."""
    # Estimate bounds
    xs, ys = [], []
    for ox, oy, hh, sc in offsets:
        w = 6 * sc * (hh / 14)
        xs += [ox - w, ox + w]
        ys += [oy, oy + hh + 4]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    pad = 4
    img = blank(int(max_x - min_x) + pad * 2, int(max_y - min_y) + pad * 2)
    draw = ImageDraw.Draw(img)
    # draw back-to-front by y
    for ox, oy, hh, sc in sorted(offsets, key=lambda t: t[1]):
        draw_pine(draw, ox - min_x + pad, oy - min_y + pad, hh, sc)
    return name, img


def make_rocks(name: str, blobs: list[tuple[float, float, float, float, tuple[int, int, int]]]) -> tuple[str, Image.Image]:
    """blobs: (cx, cy, rx, ry, color)"""
    xs = [c[0] - c[2] for c in blobs] + [c[0] + c[2] for c in blobs]
    ys = [c[1] - c[3] for c in blobs] + [c[1] + c[3] for c in blobs]
    pad = 3
    img = blank(int(max(xs) - min(xs)) + pad * 2, int(max(ys) - min(ys)) + pad * 2)
    draw = ImageDraw.Draw(img)
    ox, oy = min(xs) - pad, min(ys) - pad
    for cx, cy, rx, ry, color in blobs:
        draw.ellipse(
            (cx - rx - ox, cy - ry - oy, cx + rx - ox, cy + ry - oy),
            fill=rgba(color),
        )
    return name, img


def build_decor() -> list[tuple[str, Image.Image]]:
    items: list[tuple[str, Image.Image]] = []
    items.append(make_pine("pine_small", 12, 0.85))
    items.append(make_pine("pine_medium", 16, 1.0))
    items.append(make_pine("pine_tall", 22, 1.15))
    items.append(
        make_pine_cluster(
            "pine_cluster_3",
            [(-8, 4, 14, 0.9), (0, 0, 18, 1.05), (9, 6, 13, 0.85)],
        )
    )
    items.append(
        make_pine_cluster(
            "pine_cluster_5",
            [
                (-14, 8, 12, 0.8),
                (-5, 2, 16, 1.0),
                (4, 0, 20, 1.15),
                (12, 6, 14, 0.9),
                (0, 12, 11, 0.75),
            ],
        )
    )
    items.append(
        make_rocks(
            "rocks_small",
            [(8, 8, 7, 4, ROCK), (16, 10, 5, 3, ROCK_DARK)],
        )
    )
    items.append(
        make_rocks(
            "rocks_cluster",
            [
                (12, 10, 9, 5, ROCK),
                (22, 12, 7, 4, ROCK_DARK),
                (8, 16, 6, 3.5, ROCK_DARK),
                (18, 18, 8, 4, ROCK),
                (28, 16, 5, 3, ROCK),
            ],
        )
    )
    items.append(
        make_rocks(
            "rocks_gorge",
            [
                (14, 12, 11, 6, ROCK_DARK),
                (28, 10, 8, 5, ROCK),
                (20, 20, 10, 5, ROCK),
                (8, 18, 6, 4, ROCK_DARK),
                (34, 18, 7, 4, ROCK_DARK),
                (24, 26, 9, 4, ROCK),
            ],
        )
    )
    return items


# --- Structures ------------------------------------------------------------

def make_shack() -> tuple[str, Image.Image]:
    img = blank(28, 22)
    d = ImageDraw.Draw(img)
    # body
    d.rectangle((4, 8, 24, 20), fill=rgba(BUILDING))
    # roof
    d.polygon([(2, 10), (14, 2), (26, 10)], fill=rgba(BUILDING_ROOF))
    # door
    d.rectangle((12, 12, 16, 20), fill=rgba((60, 56, 50)))
    return "shack", img


def make_building_l() -> tuple[str, Image.Image]:
    img = blank(40, 32)
    d = ImageDraw.Draw(img)
    # L footprint (top-down Part I style)
    d.rectangle((4, 4, 28, 16), fill=rgba(BUILDING))
    d.rectangle((4, 4, 16, 28), fill=rgba(BUILDING))
    # roof edge hint
    d.rectangle((4, 4, 28, 7), fill=rgba(BUILDING_ROOF))
    d.rectangle((4, 4, 7, 28), fill=rgba(BUILDING_ROOF))
    return "building_l", img


def make_bridge() -> tuple[str, Image.Image]:
    img = blank(36, 20)
    d = ImageDraw.Draw(img)
    # simple arch
    d.arc((4, 2, 32, 28), start=200, end=340, fill=rgba(BRIDGE), width=3)
    # deck
    d.line([(6, 12), (30, 12)], fill=rgba(BRIDGE), width=3)
    return "bridge", img


def make_ford() -> tuple[str, Image.Image]:
    img = blank(36, 24)
    d = ImageDraw.Draw(img)
    # water oval
    d.ellipse((2, 4, 34, 20), fill=rgba(STREAM))
    # stepping stones
    for cx, cy, r in [(10, 12, 3), (18, 11, 3.5), (26, 13, 3)]:
        d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=rgba(ROCK))
    return "ford", img


def draw_chainlink_panel(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    half_w: float = 4.0,
) -> None:
    """Fill a rectangle along (x0,y0)-(x1,y1) with continuous chain-link mesh (same fence material)."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    px, py = -uy, ux  # perpendicular

    # Outer rails (continuous)
    for sign in (-1.0, 1.0):
        draw.line(
            [
                (x0 + px * half_w * sign, y0 + py * half_w * sign),
                (x1 + px * half_w * sign, y1 + py * half_w * sign),
            ],
            fill=rgba(FENCE),
            width=1,
        )

    # Diamond / X mesh — continuous, no segment gaps
    step = 3.5
    t = 0.0
    while t <= length:
        cx = x0 + ux * t
        cy = y0 + uy * t
        # short diagonals across the band
        draw.line(
            [
                (cx + px * half_w, cy + py * half_w),
                (cx - px * half_w + ux * step * 0.5, cy - py * half_w + uy * step * 0.5),
            ],
            fill=rgba(FENCE),
            width=1,
        )
        draw.line(
            [
                (cx - px * half_w, cy - py * half_w),
                (cx + px * half_w + ux * step * 0.5, cy + py * half_w + uy * step * 0.5),
            ],
            fill=rgba(FENCE_DARK),
            width=1,
        )
        t += step


def make_gate(open_gate: bool) -> tuple[str, Image.Image]:
    """Sideways roller gate — same chain-link material as the fence (no brown posts)."""
    name = "gate_open" if open_gate else "gate_closed"
    img = blank(48, 22)
    d = ImageDraw.Draw(img)
    # Fence run left / right of the roadway gap
    draw_chainlink_panel(d, 2, 11, 14, 11, half_w=4.0)
    draw_chainlink_panel(d, 34, 11, 46, 11, half_w=4.0)
    if open_gate:
        # Panel rolled sideways to the right, stacked on the fence line
        draw_chainlink_panel(d, 30, 11, 44, 11, half_w=5.0)
        # thin roller track hint
        d.line([(14, 16), (34, 16)], fill=rgba(FENCE_DARK, 160), width=1)
    else:
        # Panel closed across the gap
        draw_chainlink_panel(d, 14, 11, 34, 11, half_w=5.0)
    return name, img


def build_structures() -> list[tuple[str, Image.Image]]:
    return [
        make_shack(),
        make_building_l(),
        make_bridge(),
        make_ford(),
        make_gate(False),
        make_gate(True),
    ]


# --- Overlays (hex-cell sized, transparent ground — line art ONLY) ---------

def overlay_road_ns(mask: Image.Image) -> Image.Image:
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    cx = CELL_W // 2
    d.line([(cx, 4), (cx, CELL_H - 5)], fill=rgba(ROAD), width=10)
    return clip_hex(img, mask)


def overlay_road_diag(mask: Image.Image) -> Image.Image:
    """NW–SE road through flat-top hex."""
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    d.line([(14, 18), (82, 66)], fill=rgba(ROAD), width=9)
    return clip_hex(img, mask)


def overlay_driveway(mask: Image.Image) -> Image.Image:
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    d.line([(48, 10), (48, 40), (70, 68)], fill=rgba(DRIVEWAY), width=6)
    return clip_hex(img, mask)


def overlay_stream_diag(mask: Image.Image, flow: bool = True) -> Image.Image:
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    path = [(12, 22), (32, 34), (48, 42), (64, 52), (84, 62)]
    d.line(path, fill=rgba(STREAM), width=5)
    d.line(path, fill=rgba(STREAM_LIGHT, 180), width=2)
    if flow:
        for t in (0.35, 0.55, 0.75):
            i = int(t * (len(path) - 1))
            x, y = path[i]
            d.polygon([(x + 4, y - 1), (x - 2, y - 5), (x - 2, y + 3)], fill=rgba((255, 255, 255), 200))
    return clip_hex(img, mask)


def overlay_stream_ns(mask: Image.Image) -> Image.Image:
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    path = [(44, 6), (48, 28), (46, 50), (50, 78)]
    d.line(path, fill=rgba(STREAM), width=5)
    d.line(path, fill=rgba(STREAM_LIGHT, 160), width=2)
    return clip_hex(img, mask)


def overlay_fence(mask: Image.Image) -> Image.Image:
    """Continuous chain-link fence (no dashed gaps). Transparent outside the mesh."""
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    # One continuous NW–SE run
    draw_chainlink_panel(d, 14, 18, 82, 56, half_w=4.0)
    return clip_hex(img, mask)


def overlay_fence_break(mask: Image.Image) -> Image.Image:
    """Continuous chain-link with a hole/gap in the middle (Part I 'hole')."""
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    draw_chainlink_panel(d, 12, 16, 38, 30, half_w=4.0)
    draw_chainlink_panel(d, 58, 40, 84, 54, half_w=4.0)
    # Hole marker (legend-style)
    d.line([(46, 30), (46, 40)], fill=rgba(HOLE), width=2)
    d.line([(42, 33), (50, 33)], fill=rgba(HOLE), width=2)
    d.line([(42, 37), (50, 37)], fill=rgba(HOLE), width=2)
    return clip_hex(img, mask)


def build_overlays(mask: Image.Image) -> list[tuple[str, Image.Image]]:
    return [
        ("road_ns", overlay_road_ns(mask)),
        ("road_diag", overlay_road_diag(mask)),
        ("driveway", overlay_driveway(mask)),
        ("stream_diag", overlay_stream_diag(mask, flow=True)),
        ("stream_ns", overlay_stream_ns(mask)),
        ("fence", overlay_fence(mask)),
        ("fence_break", overlay_fence_break(mask)),
    ]


# --- Spritesheet packing ---------------------------------------------------

def pack_sheet(
    name: str,
    items: list[tuple[str, Image.Image]],
    cell: tuple[int, int] | None = None,
    cols: int | None = None,
) -> None:
    """Pack items into a spritesheet. If cell is set, each frame is that size (centered)."""
    if not items:
        return
    if cell:
        cw, ch = cell
        frames_imgs: list[Image.Image] = []
        for _n, im in items:
            canvas = blank(cw, ch)
            x = (cw - im.size[0]) // 2
            y = (ch - im.size[1]) // 2
            canvas.paste(im, (x, y), im)
            frames_imgs.append(canvas)
        max_w, max_h = cw, ch
    else:
        max_w = max(im.size[0] for _, im in items)
        max_h = max(im.size[1] for _, im in items)
        frames_imgs = []
        for _n, im in items:
            canvas = blank(max_w, max_h)
            x = (max_w - im.size[0]) // 2
            y = (max_h - im.size[1]) // 2
            canvas.paste(im, (x, y), im)
            frames_imgs.append(canvas)

    n = len(frames_imgs)
    cols = cols or min(n, 4 if cell else 4)
    rows = math.ceil(n / cols)
    atlas = blank(max_w * cols, max_h * rows)
    frames_meta: list[dict] = []
    for i, ((fname, _orig), canvas) in enumerate(zip(items, frames_imgs)):
        col, row = i % cols, i // cols
        x, y = col * max_w, row * max_h
        atlas.paste(canvas, (x, y), canvas)
        frames_meta.append(
            {
                "name": fname,
                "filename": f"{fname}.png",
                "x": x,
                "y": y,
                "width": max_w,
                "height": max_h,
            }
        )

    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    png_path = SHEET_DIR / f"{name}.png"
    atlas.save(png_path, format="PNG", optimize=True)

    meta = {
        "image": f"{name}.png",
        "orientation": "flat-top",
        "frame_width": max_w,
        "frame_height": max_h,
        "columns": cols,
        "rows": rows,
        "frames": frames_meta,
    }
    if cell == (CELL_W, CELL_H):
        meta["godot"] = {
            "tile_shape": "Hexagon",
            "tile_offset_axis": "Vertical",
            "tile_size": [CELL_W, CELL_H],
        }
        meta["cell_width"] = CELL_W
        meta["cell_height"] = CELL_H

    (SHEET_DIR / f"{name}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# {name} name map",
        "",
        f"Image: `{name}.png` ({atlas.size[0]}×{atlas.size[1]})",
        f"Frame: **{max_w}×{max_h}**",
        "",
        "| Index | Name | Region (x, y, w, h) |",
        "| --- | --- | --- |",
    ]
    for i, f in enumerate(frames_meta):
        lines.append(
            f"| {i} | `{f['name']}` | {f['x']}, {f['y']}, {f['width']}, {f['height']} |"
        )
    lines.append("")
    (SHEET_DIR / f"{name}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote Spritesheets/{name}.png ({atlas.size[0]}×{atlas.size[1]}, {n} frames)")


def save_loose(directory: Path, items: list[tuple[str, Image.Image]]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    # Remove old stub-only READMEs' sibling PNGs we own; keep regenerating named set
    for name, img in items:
        path = directory / f"{name}.png"
        img.save(path, format="PNG", optimize=True)
        print(f"Wrote {path.relative_to(ROOT)} ({img.size[0]}×{img.size[1]})")


def build_pack_preview(
    terrain: list[tuple[str, Image.Image]],
    decor: list[tuple[str, Image.Image]],
    structures: list[tuple[str, Image.Image]],
    overlays: list[tuple[str, Image.Image]],
) -> Image.Image:
    """Preview: terrain · overlays as transparent stamps (no baked fill) · decor/structures."""
    pad = 8
    bg = (24, 28, 26, 255)
    # Row 1: solid terrain
    row1_w = CELL_W * len(terrain) + pad * (len(terrain) + 1)
    # Row 2: overlays ONLY (transparent line art — do not composite onto terrain)
    row2_w = CELL_W * len(overlays) + pad * (len(overlays) + 1)
    # Row 3: decor + structures
    props = decor + structures
    prop_h = max(im.size[1] for _, im in props) + pad * 2
    prop_w = sum(im.size[0] for _, im in props) + pad * (len(props) + 1)

    width = max(row1_w, row2_w, prop_w, 288)
    height = pad + CELL_H + pad + CELL_H + pad + prop_h + pad
    preview = Image.new("RGBA", (width, height), bg)

    x = pad
    y = pad
    for _, im in terrain:
        preview.paste(im, (x, y), im)
        x += CELL_W + pad

    x = pad
    y = pad + CELL_H + pad
    for _, im in overlays:
        preview.paste(im, (x, y), im)
        x += CELL_W + pad

    x = pad
    y = pad + CELL_H + pad + CELL_H + pad
    for _, im in props:
        py = y + (prop_h - pad * 2 - im.size[1]) // 2
        preview.paste(im, (x, py), im)
        x += im.size[0] + pad

    return preview


def main() -> None:
    mask = make_hex_mask()

    # Terrain
    terrain_items = [(name, solid_hex(color, mask)) for name, color in TERRAIN]
    save_loose(TERRAIN_DIR, terrain_items)
    pack_sheet("terrain_sheet", terrain_items, cell=(CELL_W, CELL_H), cols=3)

    # Decor
    decor_items = build_decor()
    save_loose(DECOR_DIR, decor_items)
    pack_sheet("decor_sheet", decor_items, cols=4)

    # Structures
    struct_items = build_structures()
    save_loose(STRUCT_DIR, struct_items)
    pack_sheet("structures_sheet", struct_items, cols=3)

    # Overlays
    overlay_items = build_overlays(mask)
    save_loose(OVERLAY_DIR, overlay_items)
    pack_sheet("overlays_sheet", overlay_items, cell=(CELL_W, CELL_H), cols=4)

    # Previews for project store (caller may copy)
    preview = build_pack_preview(terrain_items, decor_items, struct_items, overlay_items)
    preview_path = SHEET_DIR / "pack_preview.png"
    preview.save(preview_path, format="PNG", optimize=True)
    print(f"Wrote {preview_path.relative_to(ROOT)} ({preview.size[0]}×{preview.size[1]})")


if __name__ == "__main__":
    main()
