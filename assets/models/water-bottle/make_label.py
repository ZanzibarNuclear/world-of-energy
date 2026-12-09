"""Build the Bubbling Spring wrap label from the photo reference.

Prefers assets/reference-artifacts/items/bubbling-spring-water.png, then
falls back to local reference.png. The front of the cylindrical wrap is
mostly exact photo pixels (mountains, type, drop, navy bands, condensation);
cream + navy/silver stripes sampled from the photo fill the rest of the
circumference so the wrap closes cleanly.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

WIDTH, HEIGHT = 4096, 1400
ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT.parents[1] / "reference-artifacts" / "items" / "bubbling-spring-water.png"
LOCAL_REF = ROOT / "reference.png"
REFERENCE = ARTIFACT if ARTIFACT.exists() else LOCAL_REF

# Fraction of the wrap circumference that shows the photo front panel.
FRONT_FRAC = 0.42
VERT_PAD = 0.015

# Full label band on the studio photo, including navy top/bottom stripes.
# Tuned so mountains + Bubbling Spring + drop + both border bands are inside.
REF_CROP = (0.355, 0.352, 0.645, 0.628)


def sample_rgb(image: Image.Image, box: tuple[float, float, float, float]) -> tuple[int, int, int]:
    w, h = image.size
    l, t, r, b = box
    patch = image.crop((int(w * l), int(h * t), int(w * r), int(h * b))).convert("RGB")
    arr = np.asarray(patch, dtype=np.float32)
    mean = arr.reshape(-1, 3).mean(axis=0)
    return tuple(int(np.clip(c, 0, 255)) for c in mean)


def extract_front_panel(reference: Path) -> Image.Image:
    """Crop the front label from the photo with light cleanup only."""
    photo = Image.open(reference).convert("RGBA")
    w, h = photo.size
    l, t, r, b = REF_CROP
    panel = photo.crop((int(w * l), int(h * t), int(w * r), int(h * b)))

    # Composite onto cream so soft edges don't go black.
    cream = sample_cream(photo.convert("RGB"))
    base = Image.new("RGB", panel.size, cream)
    if panel.mode == "RGBA":
        base.paste(panel, mask=panel.split()[-1])
    else:
        base.paste(panel.convert("RGB"))

    # Mild cylindrical edge stretch: bottle front is compressed near left/right.
    base = _soften_cylinder_edges(base)

    # Keep photo fidelity — only a light punch so type stays readable in Eevee.
    base = ImageOps.autocontrast(base, cutoff=0.04)
    base = ImageEnhance.Contrast(base).enhance(1.08)
    base = ImageEnhance.Color(base).enhance(1.06)
    base = ImageEnhance.Sharpness(base).enhance(1.12)
    return base


def _soften_cylinder_edges(panel: Image.Image) -> Image.Image:
    """Slightly expand horizontal mid-tones so edge foreshortening is less harsh."""
    arr = np.asarray(panel, dtype=np.float32)
    h, w, _ = arr.shape
    xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)
    # Remap u' = asin(u)/asin(1) style stretch near edges.
    limit = 0.92
    src = np.clip(xs, -limit, limit)
    # Destination sampling: pull edge pixels from farther in.
    map_x = (np.sin(src * (np.pi / 2)) / np.sin(limit * (np.pi / 2))) * 0.5 + 0.5
    map_x = np.clip(map_x * (w - 1), 0, w - 1)
    out = np.zeros_like(arr)
    x0 = np.floor(map_x).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    t = (map_x - x0).reshape(1, w, 1)
    left = arr[:, x0]
    right = arr[:, x1]
    out = left * (1.0 - t) + right * t
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def stripe_colors(photo: Image.Image) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """Sample navy + silver from the photo label borders."""
    # Prefer darker blue pixels in the border band (avoid bright condensation).
    arr = np.asarray(photo.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    y0, y1 = int(h * 0.395), int(h * 0.412)
    x0, x1 = int(w * 0.40), int(w * 0.60)
    patch = arr[y0:y1, x0:x1]
    lum = patch.mean(axis=2)
    navy_mask = (lum < 140) & (patch[:, :, 2] > patch[:, :, 0] + 15)
    silver_mask = (lum > 165) & (lum < 210)
    if navy_mask.sum() > 20:
        navy = tuple(int(c) for c in patch[navy_mask].mean(axis=0))
    else:
        navy = (16, 48, 102)
    if silver_mask.sum() > 20:
        silver = tuple(int(c) for c in patch[silver_mask].mean(axis=0))
    else:
        silver = (170, 178, 188)
    return navy, silver


def sample_cream(photo: Image.Image) -> tuple[int, int, int]:
    """Bright cream from the label face (skip condensation-darkened patches)."""
    arr = np.asarray(photo.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    patch = arr[int(h * 0.48) : int(h * 0.56), int(w * 0.42) : int(w * 0.58)]
    lum = patch.mean(axis=2)
    mask = lum > 190
    if mask.sum() < 50:
        return (236, 228, 214)
    return tuple(int(c) for c in patch[mask].mean(axis=0))


def draw_wrap_stripes(
    draw: ImageDraw.ImageDraw,
    navy: tuple[int, int, int],
    silver: tuple[int, int, int],
) -> tuple[int, int]:
    band = 86
    draw.rectangle((0, 0, WIDTH, band), fill=navy)
    draw.rectangle((0, int(band * 0.38), WIDTH, int(band * 0.62)), fill=silver)
    draw.rectangle((0, HEIGHT - band, WIDTH, HEIGHT), fill=navy)
    draw.rectangle(
        (0, HEIGHT - int(band * 0.62), WIDTH, HEIGHT - int(band * 0.38)),
        fill=silver,
    )
    return band + 4, HEIGHT - band - 4


def soft_edge_mask(width: int, height: int, feather: int) -> Image.Image:
    """Horizontal feather so the photo front blends into the cream wrap sides."""
    mask = Image.new("L", (width, height), 255)
    if feather <= 0:
        return mask
    px = mask.load()
    for x in range(feather):
        a = int(255 * (x / feather))
        for y in range(height):
            px[x, y] = a
            px[width - 1 - x, y] = a
    return mask


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "textures" / "label.png"
    if not REFERENCE.exists():
        raise FileNotFoundError(f"Missing photo reference: {REFERENCE}")

    # Keep a local copy next to the blend for side-by-side editing.
    if ARTIFACT.exists():
        LOCAL_REF.write_bytes(ARTIFACT.read_bytes())

    photo = Image.open(REFERENCE).convert("RGB")
    front = extract_front_panel(REFERENCE)
    cream = sample_cream(photo)
    navy, silver = stripe_colors(photo)

    image = Image.new("RGB", (WIDTH, HEIGHT), cream)
    draw = ImageDraw.Draw(image)
    inner_top, inner_bottom = draw_wrap_stripes(draw, navy, silver)

    # Soft bubble wash on the wrap sides (sampled motif from the photo cream).
    bubbles = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bubbles)
    rng = np.random.default_rng(7)
    for _ in range(90):
        x = int(rng.integers(0, WIDTH))
        y = int(rng.integers(inner_top + 20, inner_bottom - 20))
        r = int(rng.integers(6, 28))
        bd.ellipse((x - r, y - r, x + r, y + r), outline=(140, 180, 210, 40), width=2)
    image = Image.alpha_composite(image.convert("RGBA"), bubbles).convert("RGB")

    inner_h = inner_bottom - inner_top
    max_w = int(WIDTH * FRONT_FRAC)
    max_h = int(inner_h * (1.0 - 2 * VERT_PAD))

    aspect = front.width / max(1, front.height)
    fitted_h = max_h
    fitted_w = int(fitted_h * aspect)
    if fitted_w > max_w:
        fitted_w = max_w
        fitted_h = int(fitted_w / aspect)
    # Prefer filling the full wrap height so navy bands in the photo align with UV edges.
    if fitted_h < max_h * 0.98:
        fitted_h = max_h
        fitted_w = min(max_w, int(fitted_h * aspect))
    front = front.resize((fitted_w, fitted_h), Image.Resampling.LANCZOS)

    x0 = (WIDTH - fitted_w) // 2
    y0 = inner_top + (inner_h - fitted_h) // 2
    feather = max(8, fitted_w // 28)
    mask = soft_edge_mask(fitted_w, fitted_h, feather)
    image.paste(front, (x0, y0), mask)

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG")
    print(
        f"label {path} {WIDTH}x{HEIGHT} front={fitted_w}x{fitted_h} "
        f"from {REFERENCE.name} cream={cream} navy={navy} silver={silver}"
    )


if __name__ == "__main__":
    main()
