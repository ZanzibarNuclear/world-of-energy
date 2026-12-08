"""Build Tastee Tack pouch textures from the photo reference.

Front color is the reference pouch remapped into the mesh UV rectangle
(2048 x 2480) so label pixels land on the foil face. Metal / roughness /
normals are derived from that photo plus seal ridges. The back keeps a
simple nutrition panel over foil sampled from the photo (no back photo).

Prefers assets/reference-artifacts/items/{artifact}; falls back to local reference.png.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "textures"
ARTIFACTS = ROOT.parents[1] / "reference-artifacts" / "items" / "tastee-tack-turkey-cranberry-dinner.png"
LOCAL_REF = ROOT / "reference.png"
REFERENCE = ARTIFACTS if ARTIFACTS.exists() else LOCAL_REF
FONT_DIR = ROOT / "fonts"

TW, TH = 2048, 2480
MESH_W = 0.150
MESH_RAD = 0.016
MESH_SEAL = 0.012

LOBSTER = FONT_DIR / "Lobster-Regular.ttf"
SERIF = Path("/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf")
SANS = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
SANS_BOLD = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")

MEAL_NAME = "Turkey Cranberry Dinner"
SERVING = "1 pouch (310 g)"
CALORIES = "670"
NET_WT = "Net wt 310 g"
CONTAINS = "Contains wheat."
INGREDIENTS = (
    "Cooked turkey, cornbread stuffing (enriched wheat flour, cornmeal, "
    "celery, onion, sage, salt, spice), cranberry sauce (cranberries, sugar), "
    "turkey gravy (turkey stock, cornstarch, salt, spice). Vitamins and minerals "
    "added: vitamin A palmitate, ascorbic acid, vitamin D3, pyridoxine, vitamin B12, "
    "calcium carbonate, ferric phosphate, potassium chloride."
)
NUTRI_ROWS = [
    ("bold", "Total Fat 24g", "31%", 0),
    ("body", "Saturated Fat 6g", "30%", 28),
    ("body", "Trans Fat 0g", "", 28),
    ("bold", "Cholesterol 100mg", "33%", 0),
    ("bold", "Sodium 760mg", "33%", 0),
    ("bold", "Total Carbohydrate 95g", "35%", 0),
    ("body", "Dietary Fiber 9g", "32%", 28),
    ("body", "Total Sugars 20g", "", 28),
    ("body", "Includes 10g Added Sugars", "20%", 56),
    ("bold", "Protein 18g", "36%", 0),
]

RED = (154, 40, 36, 255)
RED_DEEP = (112, 26, 24, 255)
TITLE = (132, 30, 26, 255)
TEAL = (46, 102, 100, 255)
GOLD = (196, 150, 78, 255)
GOLD_DIM = (154, 112, 58, 255)
CREAM = (236, 224, 198, 255)
BLACK = (16, 16, 16, 255)
IVORY = (246, 232, 204, 255)


def font(path, size):
    from PIL import ImageFont

    return ImageFont.truetype(str(path), size)


def fit_font(path, text, max_w, start):
    size = start
    while size > 18:
        face = font(path, size)
        if face.getlength(text) <= max_w:
            return face
        size -= 2
    return font(path, max(size, 18))


def center_text(draw, cx, top, text, face, fill, stroke=0, stroke_fill=None):
    bbox = draw.textbbox((0, 0), text, font=face, stroke_width=stroke)
    width = bbox[2] - bbox[0]
    x = cx - width / 2 - bbox[0]
    y = top - bbox[1]
    draw.text((x, y), text, font=face, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return bbox[3] - bbox[1]


def star_points(cx, cy, r_out, r_in, n=4, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        ang = rot + i * math.pi / n
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    return pts


def draw_compass(draw, cx, cy, r, fill, accent, center):
    draw.polygon(star_points(cx, cy, r * 0.72, r * 0.30, n=4, rot=math.pi / 4), fill=accent)
    draw.polygon(star_points(cx, cy, r, r * 0.34, n=4), fill=fill)
    draw.ellipse((cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22), fill=center)
    draw.ellipse((cx - r * 0.10, cy - r * 0.10, cx + r * 0.10, cy + r * 0.10), fill=accent)


def rounded_sdf(width, height, radius):
    ys, xs = np.mgrid[0:height, 0:width]
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    px = np.abs(xs - cx) - ((width / 2) - radius)
    py = np.abs(ys - cy) - ((height / 2) - radius)
    outside = np.hypot(np.maximum(px, 0), np.maximum(py, 0))
    inside = np.minimum(np.maximum(px, py), 0.0)
    return -(outside + inside - radius)


def height_to_normal(height, strength):
    gy, gx = np.gradient(height.astype(np.float32))
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= length
    ny /= length
    nz /= length
    rgb = np.stack((nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5), axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def sample_foil_rgb(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Average champagne foil from the outer seal band."""
    h, w = alpha.shape
    ys, xs = np.where(alpha > 128)
    if len(xs) == 0:
        return np.array([206, 164, 96], np.float32)
    y0, y1 = ys.min(), ys.max()
    x0, x1 = xs.min(), xs.max()
    band = max(4, int(0.04 * (x1 - x0)))
    mask = np.zeros_like(alpha, dtype=bool)
    mask[y0 : y0 + band, x0:x1] = alpha[y0 : y0 + band, x0:x1] > 128
    mask[y1 - band : y1 + 1, x0:x1] = alpha[y1 - band : y1 + 1, x0:x1] > 128
    mask[y0:y1, x0 : x0 + band] = alpha[y0:y1, x0 : x0 + band] > 128
    mask[y0:y1, x1 - band : x1 + 1] = alpha[y0:y1, x1 - band : x1 + 1] > 128
    # Drop very dark / very bright specular blowouts.
    lum = rgb.mean(axis=2)
    mask &= (lum > 60) & (lum < 230)
    if mask.sum() < 50:
        return rgb[alpha > 128].mean(axis=0).astype(np.float32)
    return rgb[mask].mean(axis=0).astype(np.float32)


def photo_to_uv(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Crop the pouch silhouette and resize into the UV rectangle.

    Returns front RGB uint8 (TW,TH), foil RGB float, and a soft label mask.
    """
    photo = Image.open(path).convert("RGBA")
    arr = np.asarray(photo)
    alpha = arr[:, :, 3]
    rgb = arr[:, :, :3].astype(np.float32)
    mask = alpha > 128
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise RuntimeError(f"No opaque pouch pixels in {path}")
    # Trim a couple of soft-alpha fringe pixels.
    pad = 2
    x0 = max(0, int(xs.min()) + pad)
    y0 = max(0, int(ys.min()) + pad)
    x1 = min(arr.shape[1] - 1, int(xs.max()) - pad)
    y1 = min(arr.shape[0] - 1, int(ys.max()) - pad)
    crop_rgba = photo.crop((x0, y0, x1 + 1, y1 + 1))
    foil = sample_foil_rgb(rgb, alpha)

    # Composite onto foil so corner / notch holes don't go black after resize.
    base = Image.new("RGB", crop_rgba.size, tuple(int(c) for c in foil))
    base.paste(crop_rgba, mask=crop_rgba.split()[-1])
    uv = base.resize((TW, TH), Image.Resampling.LANCZOS)
    front = np.asarray(uv, dtype=np.uint8)

    # Label mask: pixels that diverge from foil (printed sticker).
    foil_img = foil.reshape(1, 1, 3)
    dist = np.linalg.norm(front.astype(np.float32) - foil_img, axis=2)
    # Soft mask; cream/red/teal art sits well above foil noise.
    label = np.clip((dist - 28.0) / 50.0, 0.0, 1.0)
    # Keep the outer seal mostly metallic even if the photo is mottled.
    dist_sdf = rounded_sdf(TW, TH, MESH_RAD / MESH_W * TW)
    seal = MESH_SEAL / MESH_W * TW
    on_seal = dist_sdf < seal * 1.05
    label = np.where(on_seal, label * 0.15, label)
    return front, foil, label.astype(np.float32)


def maps_from_photo(front: np.ndarray, foil: np.ndarray, label: np.ndarray):
    rad = MESH_RAD / MESH_W * TW
    seal = MESH_SEAL / MESH_W * TW
    dist = rounded_sdf(TW, TH, rad)

    # Mild foil shading from the photo itself (already in front).
    rgb = front.copy()

    metal = np.clip(255.0 * (1.0 - label), 0, 255).astype(np.uint8)
    rough = np.clip(48 + label * 170, 0, 255).astype(np.uint8)

    gray = front.mean(axis=2).astype(np.float32)
    # Invert so bright specular lobes read as raised foil.
    height = (gray.mean() - gray) / 255.0
    height *= 1.0 - 0.75 * label
    ridge = np.sin(dist / max(seal, 1) * np.pi * 9.0)
    band = ((dist > 2) & (dist < seal)).astype(np.float32)
    height = height * 0.65 + ridge * band * (1.0 - label) * 0.9
    normal = height_to_normal(height, strength=3.4)
    return rgb, metal, rough, normal, dist


def rule(draw, x0, x1, y, weight, color=BLACK):
    draw.rectangle((x0, y, x1, y + weight), fill=color)
    return y + weight + 8


def wrap(draw, text, face, max_w):
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if face.getlength(trial) <= max_w:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def nutrition_row(draw, x0, x1, y, left, right, face, indent=0, bar=True):
    draw.text((x0 + indent, y), left, font=face, fill=BLACK)
    if right:
        width = face.getlength(right)
        draw.text((x1 - width, y), right, font=face, fill=BLACK)
    bbox = face.getbbox("Ag")
    height = bbox[3] - bbox[1]
    y2 = y + height + 8
    if bar:
        draw.line((x0, y2, x1, y2), fill=(40, 40, 40, 255), width=2)
        y2 += 6
    return y2


def draw_back_overlay():
    overlay = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    panel = (int(TW * 0.11), int(TH * 0.055), int(TW * 0.89), int(TH * 0.945))
    draw.rounded_rectangle(panel, radius=36, fill=(244, 236, 220, 255))
    draw.rounded_rectangle(panel, radius=36, outline=RED_DEEP, width=8)
    x0 = panel[0] + 48
    x1 = panel[2] - 48
    y = panel[1] + 36

    mark = fit_font(LOBSTER, "Tastee Tack", x1 - x0, 92)
    h = center_text(draw, TW / 2, y, "Tastee Tack", mark, RED)
    y += h + 8
    name = fit_font(SERIF, MEAL_NAME, x1 - x0, 54)
    h = center_text(draw, TW / 2, y, MEAL_NAME, name, TITLE)
    y += h + 6
    sub = font(SANS, 32)
    h = center_text(draw, TW / 2, y, "Complete meal  ·  one third of the day", sub, (60, 48, 36, 255))
    y += h + 16
    y = rule(draw, x0, x1, y, 4, TEAL)

    facts = font(SANS_BOLD, 78)
    draw.text((x0, y), "Nutrition Facts", font=facts, fill=BLACK)
    y += 92
    serving = font(SANS_BOLD, 36)
    y = nutrition_row(draw, x0, x1, y, "Serving size", SERVING, serving, bar=False)
    y += 4
    y = rule(draw, x0, x1, y, 14)
    small = font(SANS_BOLD, 32)
    draw.text((x0, y), "Amount per serving", font=small, fill=BLACK)
    y += 40
    cal_label = font(SANS_BOLD, 48)
    cal_num = font(SANS_BOLD, 108)
    draw.text((x0, y + 28), "Calories", font=cal_label, fill=BLACK)
    num_w = cal_num.getlength(CALORIES)
    draw.text((x1 - num_w, y), CALORIES, font=cal_num, fill=BLACK)
    y += 120
    y = rule(draw, x0, x1, y, 8)

    dv = font(SANS_BOLD, 30)
    label = "% Daily Value*"
    draw.text((x1 - dv.getlength(label), y), label, font=dv, fill=BLACK)
    y += 42

    body = font(SANS, 34)
    bold = font(SANS_BOLD, 34)
    for kind, left, right, indent in NUTRI_ROWS:
        face = bold if kind == "bold" else body
        heavy = kind == "bold" and indent == 0
        y = nutrition_row(draw, x0, x1, y, left, right, face, indent=indent, bar=not heavy)
        if heavy:
            y = rule(draw, x0, x1, y - 6, 4)
    y = rule(draw, x0, x1, y, 12)

    micro = font(SANS, 30)
    pairs = [
        ("Vitamin D 6mcg 30%", "Vitamin A 280mcg 31%"),
        ("Calcium 260mg 20%", "Vitamin C 28mg 31%"),
        ("Iron 5mg 28%", "Vitamin B6 0.5mg 29%"),
        ("Potassium 980mg 21%", "Vitamin E 8mg 53%"),
    ]
    mid = (x0 + x1) / 2 + 20
    for left, right in pairs:
        draw.text((x0, y), left, font=micro, fill=BLACK)
        draw.text((mid, y), right, font=micro, fill=BLACK)
        y += 40
        draw.line((x0, y, x1, y), fill=(40, 40, 40, 255), width=2)
        y += 8
    y += 8
    note = font(SANS, 26)
    for line in wrap(
        draw,
        "* Percent Daily Values are based on a 2,000 calorie diet. "
        "One pouch is about one third of that day.",
        note,
        x1 - x0,
    ):
        draw.text((x0, y), line, font=note, fill=BLACK)
        y += 32
    y += 10
    head = font(SANS_BOLD, 30)
    draw.text((x0, y), "Ingredients", font=head, fill=BLACK)
    y += 40
    ing_font = font(SANS, 28)
    for line in wrap(draw, INGREDIENTS, ing_font, x1 - x0):
        draw.text((x0, y), line, font=ing_font, fill=BLACK)
        y += 34
    y += 8
    contains = font(SANS_BOLD, 30)
    draw.text((x0, y), CONTAINS, font=contains, fill=BLACK)
    y += 46
    foot = font(SANS, 28)
    center_text(draw, TW / 2, y, NET_WT, foot, (50, 40, 32, 255))
    y += 40
    center_text(draw, TW / 2, y, "Store cool and dry.", foot, (50, 40, 32, 255))
    draw_compass(draw, TW / 2, panel[3] - 110, 36, GOLD_DIM, RED_DEEP, CREAM)
    return overlay


def foil_back_rgb(foil: np.ndarray, seed: int = 11) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)

    def octave(cell):
        sh = max(2, TH // cell)
        sw = max(2, TW // cell)
        noise = rng.random((sh, sw), dtype=np.float32)
        image = Image.fromarray((noise * 255).astype(np.uint8), "L")
        image = image.resize((TW, TH), Image.Resampling.BICUBIC)
        return np.asarray(image, dtype=np.float32) / 255.0

    n = octave(10) * 0.45 + octave(28) * 0.35 + octave(70) * 0.20
    tone = 0.92 + (n - 0.5) * 0.14
    rgb = np.clip(foil.reshape(1, 1, 3) * tone[..., None], 0, 255).astype(np.uint8)
    dist = rounded_sdf(TW, TH, MESH_RAD / MESH_W * TW)
    return rgb, dist, n


def save_set(name, rgb, metal, rough, normal):
    TEX.mkdir(parents=True, exist_ok=True)
    paths = {
        "color": TEX / f"{name}-color.png",
        "metal": TEX / f"{name}-metal.png",
        "rough": TEX / f"{name}-rough.png",
        "normal": TEX / f"{name}-normal.png",
    }
    Image.fromarray(rgb, "RGB").save(paths["color"], optimize=True)
    Image.fromarray(metal, "L").save(paths["metal"], optimize=True)
    Image.fromarray(rough, "L").save(paths["rough"], optimize=True)
    Image.fromarray(normal, "RGB").save(paths["normal"], optimize=True)
    for path in paths.values():
        print(f"wrote {path}")


def main():
    if not REFERENCE.exists():
        raise SystemExit(f"Missing photo reference: {REFERENCE}")
    if not LOBSTER.exists():
        raise SystemExit(f"Missing wordmark font: {LOBSTER}")

    front, foil, label = photo_to_uv(REFERENCE)
    rgb, metal, rough, normal, _dist = maps_from_photo(front, foil, label)
    save_set("front", rgb, metal, rough, normal)

    back_rgb, dist_b, noise_b = foil_back_rgb(foil, seed=19)
    overlay = draw_back_overlay()
    color = Image.fromarray(back_rgb, "RGB").convert("RGBA")
    color = Image.alpha_composite(color, overlay)
    back = np.asarray(color.convert("RGB"), dtype=np.uint8)
    alpha = np.asarray(overlay.split()[-1], dtype=np.uint8)
    ink = alpha > 24
    metal_b = np.where(ink, 0, 255).astype(np.uint8)
    rough_b = np.where(ink, 214, np.clip(52 + (noise_b - 0.5) * 46, 28, 110)).astype(np.uint8)
    seal = MESH_SEAL / MESH_W * TW
    crinkle = (noise_b - noise_b.mean()) * (1.0 - 0.9 * (alpha.astype(np.float32) / 255.0))
    ridge = np.sin(dist_b / max(seal, 1) * np.pi * 9.0)
    band = ((dist_b > 2) & (dist_b < seal)).astype(np.float32)
    height = crinkle * 0.55 + ridge * band * (1.0 - ink.astype(np.float32)) * 0.85
    normal_b = height_to_normal(height, strength=3.2)
    save_set("back", back, metal_b, rough_b, normal_b)
    print(f"front mapped from {REFERENCE.name} foil={tuple(int(c) for c in foil)}")


if __name__ == "__main__":
    main()
