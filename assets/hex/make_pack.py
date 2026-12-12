#!/usr/bin/env python3
"""Generate the WoE pointy-top hex pack (Kenney-style layout, Part I outdoor style).

Terrain and fog are redrawn with a vertex at the top. Existing flat-top PNGs
are not rotated. Decor and structure sprites are not hexes; this script still
emits them so one command rebuilds the pack.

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

# Pointy-top cell: 84 flat-to-flat, 96 point-to-point. Radius to the top vertex is 48.
# Godot Horizontal hexagon uses this tile size. Do not rotate the old 96×84 flats.
CELL_W = 84
CELL_H = 96
HEX_R = CELL_H / 2.0
# Overlay paths were sketched in the old flat cell. Scale them into this one.
DESIGN_W = 96.0
DESIGN_H = 84.0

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
# Part I fence / chain-link — light mesh (compound fence on outdoor map)
FENCE = (0xD4, 0xCB, 0xB4)  # #d4cbb4
FENCE_DARK = (0xB8, 0xAE, 0x96)  # #b8ae96
BUILDING = (0x89, 0x84, 0x79)
BUILDING_ROOF = (0x6A, 0x66, 0x5C)
BRIDGE = (0x6A, 0x4A, 0x2E)
HOLE = (0x7A, 0x78, 0x70)  # neutral grey ticks — not brown posts/gate

TERRAIN: list[tuple[str, tuple[int, int, int]]] = [
    ("forest", FOREST),
    ("clearing", CLEARING),
    ("rocky_gorge", ROCKY_GORGE),
]


def hex_points(cx: float, cy: float, r: float = HEX_R) -> list[tuple[float, float]]:
    """Pointy-top hex, vertex on top, matching Godot's Horizontal hexagon.

    The beta starts at 60*i-30 degrees (a vertex at the top). Godot's tile
    polygon is that same shape stretched to the tile rectangle, with shoulders
    a quarter of the way down each side. `r` is the point-to-center radius the
    plan names (48); the vertices sit on the cell edges so neighboring tiles meet.
    """
    del r
    # Full tile edges. A one-pixel inset (right/bottom at size-1) leaves
    # texels inside Godot's polygon transparent, and linear filtering blends
    # those into the clear color as a dark seam between neighbors.
    left, right = cx - CELL_W / 2.0, cx + CELL_W / 2.0
    top, bot = cy - CELL_H / 2.0, cy + CELL_H / 2.0
    mid_x = (left + right) / 2.0
    mid_y = (top + bot) / 2.0
    shoulder = (bot - top) / 4.0
    return [
        (mid_x, top),
        (left, mid_y - shoulder),
        (left, mid_y + shoulder),
        (mid_x, bot),
        (right, mid_y + shoulder),
        (right, mid_y - shoulder),
    ]


def _bleed(points: list[tuple[float, float]], pixels: float) -> list[tuple[float, float]]:
    """Push the outline out so a shared edge samples color, not transparency."""
    cx = sum(x for x, _y in points) / len(points)
    cy = sum(y for _x, y in points) / len(points)
    grown: list[tuple[float, float]] = []
    for x, y in points:
        dx, dy = x - cx, y - cy
        length = math.hypot(dx, dy) or 1.0
        grown.append((x + dx / length * pixels, y + dy / length * pixels))
    return grown


def make_hex_mask(w: int = CELL_W, h: int = CELL_H) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.polygon(_bleed(hex_points(w / 2.0, h / 2.0), 1.5), fill=255)
    return mask


def dp(x: float, y: float) -> tuple[float, float]:
    """Map a point from the old flat-cell sketch into the pointy cell."""
    return (x * CELL_W / DESIGN_W, y * CELL_H / DESIGN_H)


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


# Soft white-gray cloud on a 24px checkerboard (144 / 153). The tile uses the mist, not the board.
FOG_REFERENCE = ROOT / "fog-reference.png"
CHECKER_SIZE = 24
CHECKER_DARK = 144
CHECKER_LIGHT = 153


def make_fog(mask: Image.Image) -> Image.Image:
    """Soft white-gray mist clipped to the pointy hex. Rectangle corners stay clear."""
    src = Image.open(FOG_REFERENCE).convert("RGB")
    width, height = src.size
    recovered = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    source_px = src.load()
    out_px = recovered.load()
    for y in range(height):
        for x in range(width):
            checker = CHECKER_DARK if ((x // CHECKER_SIZE) + (y // CHECKER_SIZE)) % 2 == 0 else CHECKER_LIGHT
            value = sum(source_px[x, y]) / 3.0
            alpha = int(round(max(0.0, min(1.0, (value - checker) / (255.0 - checker))) * 255))
            if alpha <= 6:
                continue
            tone = min(255, 228 + int(27 * (alpha / 255.0)))
            out_px[x, y] = (tone, tone, min(255, tone + 2), alpha)
    # The top of the reference is empty board. Keep the cloudy band and cover the cell.
    cloudy = recovered.crop((0, CHECKER_SIZE * 2, width, height))
    scale = max(CELL_W / cloudy.size[0], CELL_H / cloudy.size[1])
    scaled = cloudy.resize(
        (int(cloudy.size[0] * scale) + 1, int(cloudy.size[1] * scale) + 1),
        Image.Resampling.LANCZOS,
    )
    left = (scaled.size[0] - CELL_W) // 2
    top = (scaled.size[1] - CELL_H) // 2
    mist = scaled.crop((left, top, left + CELL_W, top + CELL_H))
    return clip_hex(mist, mask)


def assert_hex_corners(img: Image.Image, label: str) -> None:
    corners = (
        (0, 0),
        (CELL_W - 1, 0),
        (0, CELL_H - 1),
        (CELL_W - 1, CELL_H - 1),
    )
    for x, y in corners:
        alpha = img.getpixel((x, y))[3]
        if alpha != 0:
            raise SystemExit(f"{label} corner ({x},{y}) is not clear (alpha {alpha})")
    if img.getpixel((CELL_W // 2, CELL_H // 2))[3] == 0:
        raise SystemExit(f"{label} center is empty")
    if img.getpixel((CELL_W // 2, 1))[3] == 0:
        raise SystemExit(f"{label} has no top vertex")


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


def make_chainlink_strip(length: int, band: int = 11) -> Image.Image:
    """Continuous top-down chain-link: readable diamond lattice between rails. No segment gaps."""
    length = max(length, band + 2)
    img = blank(length, band)
    d = ImageDraw.Draw(img)
    # Soft mesh fill so the band reads as fabric, not post-and-rail
    d.rectangle((0, 1, length - 1, band - 2), fill=rgba(FENCE, 55))
    # Continuous rails
    d.line([(0, 0), (length - 1, 0)], fill=rgba(FENCE), width=1)
    d.line([(0, band - 1), (length - 1, band - 1)], fill=rgba(FENCE), width=1)
    # Diamond lattice — larger cell so diamonds stay readable after rotation
    cell = 4
    inner = band - 2
    for x in range(-inner, length + inner, cell):
        # \ diagonals
        d.line([(x, 1), (x + inner, band - 2)], fill=rgba(FENCE), width=1)
        # / diagonals
        d.line([(x + inner, 1), (x, band - 2)], fill=rgba(FENCE_DARK), width=1)
    return img


def paste_strip_along(
    canvas: Image.Image,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    band: int = 11,
) -> None:
    """Paste a continuous chain-link strip from (x0,y0) to (x1,y1)."""
    dx, dy = x1 - x0, y1 - y0
    length = int(round(math.hypot(dx, dy)))
    if length < 2:
        return
    strip = make_chainlink_strip(length + 1, band)
    angle = -math.degrees(math.atan2(dy, dx))
    # NEAREST keeps diamond lattice crisp (bilinear turned mesh into dots)
    rotated = strip.rotate(angle, expand=True, resample=Image.Resampling.NEAREST)
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    px = int(round(mx - rotated.size[0] / 2.0))
    py = int(round(my - rotated.size[1] / 2.0))
    canvas.alpha_composite(rotated, (px, py))


def make_gate(open_gate: bool) -> tuple[str, Image.Image]:
    """Chain-link roller gate: same mesh as fence. Closed covers the road; open slides onto the right stub."""
    name = "gate_open" if open_gate else "gate_closed"
    panel_w, panel_h = 28, 12
    panel = make_chainlink_strip(panel_w, panel_h)
    # left fence stub | road gap | right fence stub — panel slides sideways
    w, h = 72, 24
    img = blank(w, h)
    d = ImageDraw.Draw(img)
    road_x0, road_x1 = 26, 46
    d.rectangle((road_x0, 2, road_x1, h - 3), fill=rgba(ROAD))
    img.alpha_composite(make_chainlink_strip(22, panel_h), (2, 6))
    img.alpha_composite(make_chainlink_strip(22, panel_h), (48, 6))
    if open_gate:
        img.alpha_composite(panel, (42, 6))  # slid aside onto right fence
    else:
        img.alpha_composite(panel, (22, 6))  # covers road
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
    """NW–SE road through the pointy hex."""
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    d.line([dp(14, 18), dp(82, 66)], fill=rgba(ROAD), width=9)
    return clip_hex(img, mask)


def overlay_driveway(mask: Image.Image) -> Image.Image:
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    d.line([dp(48, 10), dp(48, 40), dp(70, 68)], fill=rgba(DRIVEWAY), width=6)
    return clip_hex(img, mask)


def overlay_stream_diag(mask: Image.Image, flow: bool = True) -> Image.Image:
    img = blank(CELL_W, CELL_H)
    d = ImageDraw.Draw(img)
    path = [dp(x, y) for x, y in ((12, 22), (32, 34), (48, 42), (64, 52), (84, 62))]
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
    path = [dp(x, y) for x, y in ((44, 6), (48, 28), (46, 50), (50, 78))]
    d.line(path, fill=rgba(STREAM), width=5)
    d.line(path, fill=rgba(STREAM_LIGHT, 160), width=2)
    return clip_hex(img, mask)


def overlay_fence(mask: Image.Image) -> Image.Image:
    """Continuous chain-link (diagonal stamp). Transparent — mesh only, no terrain fill."""
    img = blank(CELL_W, CELL_H)
    paste_strip_along(img, *dp(12, 22), *dp(84, 58), band=11)
    return clip_hex(img, mask)


def overlay_fence_ew(mask: Image.Image) -> Image.Image:
    """Horizontal continuous chain-link (Part I compound fence runs)."""
    img = blank(CELL_W, CELL_H)
    paste_strip_along(img, 8, CELL_H // 2, CELL_W - 8, CELL_H // 2, band=11)
    return clip_hex(img, mask)


def overlay_fence_ns(mask: Image.Image) -> Image.Image:
    """Vertical continuous chain-link."""
    img = blank(CELL_W, CELL_H)
    paste_strip_along(img, CELL_W // 2, 6, CELL_W // 2, CELL_H - 6, band=11)
    return clip_hex(img, mask)


def overlay_fence_break(mask: Image.Image) -> Image.Image:
    """Continuous chain-link with a hole/gap (Part I 'hole') — mesh stops, no brown posts."""
    img = blank(CELL_W, CELL_H)
    paste_strip_along(img, *dp(10, 20), *dp(38, 34), band=11)
    paste_strip_along(img, *dp(58, 44), *dp(86, 58), band=11)
    d = ImageDraw.Draw(img)
    # Hole marker (legend-style ticks), not fence posts
    d.line([dp(46, 32), dp(46, 42)], fill=rgba(HOLE), width=2)
    d.line([dp(42, 35), dp(50, 35)], fill=rgba(HOLE), width=2)
    d.line([dp(42, 39), dp(50, 39)], fill=rgba(HOLE), width=2)
    return clip_hex(img, mask)


def build_overlays(mask: Image.Image) -> list[tuple[str, Image.Image]]:
    return [
        ("road_ns", overlay_road_ns(mask)),
        ("road_diag", overlay_road_diag(mask)),
        ("driveway", overlay_driveway(mask)),
        ("stream_diag", overlay_stream_diag(mask, flow=True)),
        ("stream_ns", overlay_stream_ns(mask)),
        ("fence", overlay_fence(mask)),
        ("fence_ew", overlay_fence_ew(mask)),
        ("fence_ns", overlay_fence_ns(mask)),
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
        "orientation": "pointy-top" if cell == (CELL_W, CELL_H) else "sprite",
        "frame_width": max_w,
        "frame_height": max_h,
        "columns": cols,
        "rows": rows,
        "frames": frames_meta,
    }
    if cell == (CELL_W, CELL_H):
        meta["godot"] = {
            "tile_shape": "Hexagon",
            "tile_offset_axis": "Horizontal",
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
    """Preview from current assets: terrain · overlay stamps · gate demo · decor/structures."""
    pad = 8
    bg = (24, 28, 26, 255)
    row1_w = CELL_W * len(terrain) + pad * (len(terrain) + 1)
    row2_w = CELL_W * len(overlays) + pad * (len(overlays) + 1)

    # Gate demo: forest + road + fence_ew + closed vs open (so roller is obvious)
    by_name = {n: im for n, im in overlays}
    forest = terrain[0][1]
    road = by_name.get("road_ns")
    fence_ew = by_name.get("fence_ew")
    gates = [(n, im) for n, im in structures if n.startswith("gate_")]
    other_structs = [(n, im) for n, im in structures if not n.startswith("gate_")]

    def gate_demo(gate: Image.Image) -> Image.Image:
        cell = forest.copy()
        if road is not None:
            cell.alpha_composite(road)
        if fence_ew is not None:
            cell.alpha_composite(fence_ew)
        gx = (CELL_W - gate.size[0]) // 2
        gy = (CELL_H - gate.size[1]) // 2
        cell.alpha_composite(gate, (gx, gy))
        return cell

    demo_cells = [gate_demo(im) for _n, im in gates]
    demo_h = CELL_H if demo_cells else 0
    demo_w = (CELL_W + pad) * max(len(demo_cells), 1) + pad

    props = decor + other_structs
    prop_h = max(im.size[1] for _, im in props) + pad * 2
    prop_w = sum(im.size[0] for _, im in props) + pad * (len(props) + 1)

    width = max(row1_w, row2_w, demo_w, prop_w, 288)
    height = pad + CELL_H + pad + CELL_H + pad + demo_h + (pad if demo_h else 0) + prop_h + pad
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

    y = pad + CELL_H + pad + CELL_H + pad
    if demo_cells:
        x = pad
        for cell in demo_cells:
            preview.paste(cell, (x, y), cell)
            x += CELL_W + pad
        y += demo_h + pad

    x = pad
    for _, im in props:
        py = y + (prop_h - pad * 2 - im.size[1]) // 2
        preview.paste(im, (x, py), im)
        x += im.size[0] + pad

    return preview


def main() -> None:
    mask = make_hex_mask()

    # Terrain
    terrain_items = [(name, solid_hex(color, mask)) for name, color in TERRAIN]
    for name, img in terrain_items:
        assert_hex_corners(img, name)
    save_loose(TERRAIN_DIR, terrain_items)
    pack_sheet("terrain_sheet", terrain_items, cell=(CELL_W, CELL_H), cols=3)

    fog_dir = ROOT / "PNG" / "Fog"
    fog = make_fog(mask)
    assert_hex_corners(fog, "fog")
    save_loose(fog_dir, [("fog", fog)])
    pack_sheet("fog_sheet", [("fog", fog)], cell=(CELL_W, CELL_H), cols=1)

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
