"""Paint the Tastee Tack turkey cranberry pouch.

The front is the meal label. The back is a nutrition panel for about one
third of an average day: roughly 670 calories, the matching share of
vitamins and minerals, and the protein that comes with that share.

Pixel aspect matches the pouch face in make_pouch.py (2048 x 2480).
Pillow's top-left origin is Blender's UV v=1, so the top of each image
is the top of the pouch. Run directly, or via make_pouch.py.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "textures"
FONT_DIR = ROOT / "fonts"

TW, TH = 2048, 2480

# Mesh width / corner / seal. Keep these in step with make_pouch.py.
MESH_W = 0.150
MESH_RAD = 0.016
MESH_SEAL = 0.012

LOBSTER = FONT_DIR / "Lobster-Regular.ttf"
SERIF = Path("/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf")
SANS = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
SANS_BOLD = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")

FOIL = np.array([206, 164, 96], np.float32)
IVORY = (246, 232, 204, 255)
IVORY_RGB = (246, 232, 204)
CREAM = (236, 224, 198, 255)
RED = (154, 40, 36, 255)
RED_DEEP = (112, 26, 24, 255)
TITLE = (132, 30, 26, 255)
TEAL = (46, 102, 100, 255)
TEAL_HI = (82, 142, 136, 255)
TEAL_DK = (26, 68, 70, 255)
GOLD = (196, 150, 78, 255)
GOLD_DIM = (154, 112, 58, 255)
PLATE = (22, 58, 60, 255)
BLACK = (16, 16, 16, 255)


def font(path, size):
    return ImageFont_truetype(path, size)


def ImageFont_truetype(path, size):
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


def star_points(cx, cy, r_out, r_in, n=8, rot=-math.pi / 2):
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
    sdf = outside + inside - radius
    return -sdf


def octave(height, width, cell, rng):
    sh = max(2, height // cell)
    sw = max(2, width // cell)
    noise = rng.random((sh, sw), dtype=np.float32)
    image = Image.fromarray((noise * 255).astype(np.uint8), "L")
    image = image.resize((width, height), Image.Resampling.BICUBIC)
    return np.asarray(image, dtype=np.float32) / 255.0


def foil_rgb(seed):
    rng = np.random.default_rng(seed)
    fine = octave(TH, TW, 10, rng)
    mid = octave(TH, TW, 28, rng)
    broad = octave(TH, TW, 70, rng)
    n = fine * 0.45 + mid * 0.35 + broad * 0.20
    ys = np.linspace(0, 1, TH, dtype=np.float32)[:, None]
    xs = np.linspace(-1, 1, TW, dtype=np.float32)[None, :]
    light = np.exp(-((xs * 0.85) ** 2 + (ys - 0.18) ** 2) / 0.55)
    tone = 0.90 + 0.16 * light + (n - 0.5) * 0.16
    rgb = np.clip(FOIL * tone[..., None], 0, 255)

    rad = MESH_RAD / MESH_W * TW
    seal = MESH_SEAL / MESH_W * TW
    dist = rounded_sdf(TW, TH, rad)
    band = (dist > 1.5) & (dist < seal)
    phase = np.sin(dist / seal * np.pi * 9.0)
    dark = band & (phase > 0.45)
    bright = band & (phase < -0.45)
    rgb[dark] *= 0.80
    rgb[bright] = np.clip(rgb[bright] + 16, 0, 255)
    lip = dist < seal * 0.28
    fall = np.clip(dist / (seal * 0.28), 0, 1)
    rgb[lip] *= (0.72 + 0.28 * fall[lip])[..., None]
    return np.clip(rgb, 0, 255).astype(np.uint8), dist, n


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


def center_text(draw, cx, top, text, face, fill, stroke=0, stroke_fill=None):
    bbox = draw.textbbox((0, 0), text, font=face, stroke_width=stroke)
    width = bbox[2] - bbox[0]
    x = cx - width / 2 - bbox[0]
    y = top - bbox[1]
    draw.text((x, y), text, font=face, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return bbox[3] - bbox[1]


def stripes(draw, y, inset):
    thickness = int(TH * 0.020)
    gap = int(TH * 0.009)
    x0 = int(TW * inset)
    x1 = TW - x0
    for band in (y, y + thickness + gap):
        draw.rectangle((x0, band, x1, band + thickness), fill=TEAL)
        draw.rectangle((x0, band + 4, x1, band + 8), fill=TEAL_HI)
        draw.rectangle((x0, band + thickness - 3, x1, band + thickness), fill=TEAL_DK)


def badge(overlay):
    mask = Image.new("L", (TW, TH), 0)
    draw = ImageDraw.Draw(mask)
    box = (int(TW * 0.195), int(TH * 0.078), int(TW * 0.805), int(TH * 0.332))
    radius = int(TW * 0.055)
    draw.rounded_rectangle(box, radius=radius, fill=255)
    cx = TW / 2
    bump_w = (box[2] - box[0]) * 0.42
    bump_h = (box[3] - box[1]) * 0.20
    draw.ellipse((cx - bump_w / 2, box[1] - bump_h * 0.72, cx + bump_w / 2, box[1] + bump_h * 0.55), fill=255)
    # Soften the step where the bump meets the shoulders.
    draw.ellipse((cx - bump_w * 0.62, box[1] - bump_h * 0.15, cx + bump_w * 0.62, box[1] + bump_h * 0.85), fill=255)

    outer = mask.filter(ImageFilter.MaxFilter(15))
    inner = mask.filter(ImageFilter.MinFilter(11))
    line = Image.eval(inner, lambda p: 255 if p > 200 else 0)
    line = ImageChops_subtract(line, line.filter(ImageFilter.MinFilter(7)))

    grad = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    pixels = np.zeros((TH, TW, 4), np.uint8)
    y0, y1 = box[1] - int(bump_h), box[3]
    for y in range(max(0, y0), min(TH, y1)):
        t = (y - y0) / max(1, (y1 - y0))
        red = int(176 - 50 * t)
        pixels[y, :, 0] = red
        pixels[y, :, 1] = int(48 - 16 * t)
        pixels[y, :, 2] = int(42 - 12 * t)
        pixels[y, :, 3] = 255
    grad = Image.fromarray(pixels, "RGBA")
    red_layer = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    red_layer.paste(grad, mask=mask)

    cream_edge = Image.new("RGBA", (TW, TH), IVORY)
    cream_edge.putalpha(outer)
    gold_line = Image.new("RGBA", (TW, TH), GOLD)
    gold_line.putalpha(line)

    shadow = Image.new("RGBA", (TW, TH), (40, 24, 16, 255))
    shadow.putalpha(outer.filter(ImageFilter.GaussianBlur(10)))
    shadow = ImageChops_shift(shadow, 0, 8)

    image = overlay
    image = Image.alpha_composite(image, shadow)
    image = Image.alpha_composite(image, cream_edge)
    image = Image.alpha_composite(image, red_layer)
    image = Image.alpha_composite(image, gold_line)
    return image, box


def ImageChops_subtract(a, b):
    from PIL import ImageChops

    return ImageChops.subtract(a, b)


def ImageChops_shift(image, dx, dy):
    from PIL import ImageChops

    return ImageChops.offset(image, dx, dy)


def wordmark(draw, cx, top, width):
    tastee = fit_font(LOBSTER, "Tastee", width, 250)
    tack = fit_font(LOBSTER, "Tack", width * 0.72, 220)
    star_r = int(TW * 0.028)
    draw_compass(draw, cx, top + star_r * 0.15, star_r, IVORY, GOLD, RED_DEEP)
    # Small wings beside the star.
    wing = star_r * 1.15
    for side in (-1, 1):
        x = cx + side * star_r * 1.7
        draw.line((x, top + 4, x + side * wing, top - star_r * 0.15), fill=IVORY, width=4)
        draw.line((x, top + star_r * 0.85, x + side * wing * 0.75, top + star_r * 0.55), fill=IVORY, width=3)
    y = top + star_r * 2 + 8
    h = center_text(draw, cx, y, "Tastee", tastee, IVORY, stroke=7, stroke_fill=RED_DEEP)
    center_text(draw, cx, y + h - 8, "Tack", tack, IVORY, stroke=7, stroke_fill=RED_DEEP)


def paste_sprite(base, sprite, cx, cy):
    x = int(cx - sprite.width / 2)
    y = int(cy - sprite.height / 2)
    return Image.alpha_composite(base, sprite_on(base.size, sprite, x, y))


def sprite_on(size, sprite, x, y):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    layer.paste(sprite, (x, y), sprite)
    return layer


def meat_slice(width, height, angle):
    """A slice of breast: browned skin along one edge, pale cut face, a fat line."""
    pad = 8
    w, h = int(width), int(height)
    image = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    box = (pad, pad, pad + w, pad + h)
    draw.ellipse(box, fill=(148, 86, 48, 255))
    inset = (pad + 3, pad + 2, pad + w - 2, pad + h - 5)
    draw.ellipse(inset, fill=(214, 170, 132, 255))
    face = (pad + int(w * 0.10), pad + int(h * 0.08), pad + int(w * 0.92), pad + int(h * 0.78))
    draw.ellipse(face, fill=(236, 214, 190, 255))
    draw.arc(face, 205, 340, fill=(250, 240, 226, 255), width=max(3, h // 14))
    draw.arc(
        (pad + int(w * 0.16), pad + int(h * 0.20), pad + int(w * 0.84), pad + int(h * 0.88)),
        18,
        150,
        fill=(186, 132, 96, 255),
        width=max(2, h // 18),
    )
    return image.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)


def crumb_field(cx, cy, rx, ry, count, seed):
    rng = np.random.default_rng(seed)
    specks = []
    made = 0
    while made < count:
        x = rng.normal(0, 0.42)
        y = rng.normal(0, 0.42)
        if x * x + y * y > 1:
            continue
        shade = int(rng.integers(-28, 30))
        color = (208 + shade, 154 + shade // 2, 54 + shade // 5, 255)
        radius = rng.uniform(rx * 0.07, rx * 0.16)
        specks.append((cx + x * rx, cy + y * ry, radius, color))
        made += 1
    return specks


def berry_cluster(cx, cy, spread, count, seed):
    rng = np.random.default_rng(seed)
    berries = []
    for i in range(count):
        ang = rng.random() * math.tau
        rad = spread * math.sqrt(rng.random()) * 0.95
        berries.append((cx + math.cos(ang) * rad * 1.15, cy + math.sin(ang) * rad * 0.85, rng.uniform(0.55, 1.0)))
    return berries


def parsley(x, y, scale):
    light = (78, 150, 70, 255)
    dark = (28, 86, 40, 255)
    leaves = [
        (0, 0, 28, 14, -35, light),
        (-16, 16, 24, 12, 25, dark),
        (-6, 28, 26, 12, -55, light),
        (-22, 36, 20, 10, 18, dark),
        (-8, 48, 22, 11, -15, light),
        (8, 18, 16, 9, 40, light),
    ]
    sprites = []
    for dx, dy, w, h, ang, color in leaves:
        sprite = Image.new("RGBA", (int(w * scale) + 8, int(h * scale) + 8), (0, 0, 0, 0))
        ImageDraw.Draw(sprite).ellipse((2, 2, sprite.width - 2, sprite.height - 2), fill=color)
        sprite = sprite.rotate(ang, expand=True, resample=Image.Resampling.BICUBIC)
        sprites.append((sprite, x + dx * scale, y + dy * scale))
    return sprites


def food_plate(base):
    cx, cy = TW * 0.50, TH * 0.678
    rw, rh = TW * 0.188, TH * 0.100
    draw = ImageDraw.Draw(base)
    draw.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=(28, 72, 74, 255))
    draw.ellipse((cx - rw * 0.90, cy - rh * 0.84, cx + rw * 0.90, cy + rh * 0.84), fill=GOLD)
    draw.ellipse((cx - rw * 0.82, cy - rh * 0.72, cx + rw * 0.82, cy + rh * 0.72), fill=PLATE)
    # Gold lugs where the reference hardware sits, on the rim.
    for side in (-1, 1):
        hx = cx + side * rw * 0.98
        draw.ellipse((hx - 22, cy - 22, hx + 22, cy + 22), fill=GOLD)
        draw.ellipse((hx - 9, cy - 9, hx + 9, cy + 9), fill=(92, 48, 28, 255))

    image = base
    # Gravy under the slices.
    gravy = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(gravy)
    gd.ellipse((cx - rw * 0.55, cy - rh * 0.05, cx + rw * 0.05, cy + rh * 0.58), fill=(122, 68, 32, 230))
    gd.ellipse((cx - rw * 0.22, cy + rh * 0.08, cx - rw * 0.02, cy + rh * 0.40), fill=(168, 104, 52, 230))
    image = Image.alpha_composite(image, gravy)

    slices = [
        (-rw * 0.30, -rh * 0.08, rw * 0.62, rh * 1.15, -32),
        (-rw * 0.12, -rh * 0.02, rw * 0.66, rh * 1.22, -16),
        (rw * 0.04, rh * 0.06, rw * 0.64, rh * 1.18, 2),
        (rw * 0.16, rh * 0.16, rw * 0.58, rh * 1.08, 16),
    ]
    for sx, sy, sw, sh, ang in slices:
        image = paste_sprite(image, meat_slice(sw, sh, ang), cx + sx, cy + sy)

    draw = ImageDraw.Draw(image)

    for px, py, radius, color in crumb_field(cx + rw * 0.36, cy - rh * 0.12, rw * 0.34, rh * 0.48, 70, seed=8):
        draw.ellipse((px - radius, py - radius * 0.82, px + radius, py + radius * 0.82), fill=color)
    for px, py, scale in berry_cluster(cx + rw * 0.30, cy + rh * 0.30, rw * 0.20, 16, seed=3):
        cr = rw * 0.055 * scale
        draw.ellipse((px - cr, py - cr, px + cr, py + cr), fill=(120, 18, 32, 255))
        draw.ellipse((px - cr * 0.72, py - cr * 0.72, px + cr * 0.55, py + cr * 0.55), fill=(168, 28, 42, 255))
        draw.ellipse((px - cr * 0.42, py - cr * 0.62, px - cr * 0.08, py - cr * 0.22), fill=(236, 150, 150, 255))

    for sprite, sx, sy in parsley(cx - rw * 0.50, cy - rh * 0.02, scale=1.35):
        image = paste_sprite(image, sprite, sx, sy)
    return image


def wing_marks(draw, cx, cy):
    span = int(TW * 0.062)
    for side in (-1, 1):
        x = cx + side * int(TW * 0.248)
        widths = (span, int(span * 0.72), int(span * 0.46))
        for i, length in enumerate(widths):
            y = cy - 22 + i * 14
            if side > 0:
                pts = [(x, y), (x + length, y - 5), (x + length, y + 3), (x, y + 6)]
            else:
                pts = [(x, y), (x - length, y - 5), (x - length, y + 3), (x, y + 6)]
            draw.polygon(pts, fill=TITLE)


def draw_front(foil):
    overlay = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    stripes(draw, int(TH * 0.205), 0.108)
    stripes(draw, int(TH * 0.785), 0.108)

    panel = (int(TW * 0.145), int(TH * 0.300), int(TW * 0.855), int(TH * 0.842))
    draw.rounded_rectangle(panel, radius=58, fill=CREAM)
    draw.rounded_rectangle(panel, radius=58, outline=RED_DEEP, width=9)
    inset = (panel[0] + 16, panel[1] + 16, panel[2] - 16, panel[3] - 16)
    draw.rounded_rectangle(inset, radius=46, outline=GOLD_DIM, width=4)

    overlay, _box = badge(overlay)
    draw = ImageDraw.Draw(overlay)
    wordmark(draw, TW / 2, int(TH * 0.098), int(TW * 0.46))

    title_w = int(TW * 0.62)
    lines = ["Turkey", "Cranberry", "Dinner"]
    faces = [fit_font(SERIF, line, title_w, 168) for line in lines]
    y = int(TH * 0.378)
    halo = (236, 224, 198, 255)
    for line, face in zip(lines, faces):
        h = center_text(draw, TW / 2, y, line, face, TITLE, stroke=7, stroke_fill=halo)
        y += int(h * 0.86)

    overlay = food_plate(overlay)
    draw = ImageDraw.Draw(overlay)
    wing_marks(draw, TW / 2, int(TH * 0.678))
    draw_compass(draw, TW / 2, int(TH * 0.828), int(TW * 0.034), GOLD, (120, 78, 36, 255), CREAM)
    return overlay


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


def draw_back():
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
    name = fit_font(SERIF, "Turkey Cranberry Dinner", x1 - x0, 54)
    h = center_text(draw, TW / 2, y, "Turkey Cranberry Dinner", name, TITLE)
    y += h + 6
    sub = font(SANS, 32)
    h = center_text(draw, TW / 2, y, "Complete dinner  ·  one third of the day", sub, (60, 48, 36, 255))
    y += h + 16
    y = rule(draw, x0, x1, y, 4, TEAL)

    facts = font(SANS_BOLD, 78)
    draw.text((x0, y), "Nutrition Facts", font=facts, fill=BLACK)
    y += 92
    serving = font(SANS_BOLD, 36)
    y = nutrition_row(draw, x0, x1, y, "Serving size", "1 pouch (310 g)", serving, bar=False)
    y += 4
    y = rule(draw, x0, x1, y, 14)
    small = font(SANS_BOLD, 32)
    draw.text((x0, y), "Amount per serving", font=small, fill=BLACK)
    y += 40
    cal_label = font(SANS_BOLD, 48)
    cal_num = font(SANS_BOLD, 108)
    draw.text((x0, y + 28), "Calories", font=cal_label, fill=BLACK)
    num_w = cal_num.getlength("670")
    draw.text((x1 - num_w, y), "670", font=cal_num, fill=BLACK)
    y += 120
    y = rule(draw, x0, x1, y, 8)

    dv = font(SANS_BOLD, 30)
    label = "% Daily Value*"
    draw.text((x1 - dv.getlength(label), y), label, font=dv, fill=BLACK)
    y += 42

    body = font(SANS, 34)
    bold = font(SANS_BOLD, 34)
    rows = [
        (bold, "Total Fat 24g", "31%", 0),
        (body, "Saturated Fat 6g", "30%", 28),
        (body, "Trans Fat 0g", "", 28),
        (bold, "Cholesterol 100mg", "33%", 0),
        (bold, "Sodium 760mg", "33%", 0),
        (bold, "Total Carbohydrate 95g", "35%", 0),
        (body, "Dietary Fiber 9g", "32%", 28),
        (body, "Total Sugars 20g", "", 28),
        (body, "Includes 10g Added Sugars", "20%", 56),
        (bold, "Protein 18g", "36%", 0),
    ]
    for face, left, right, indent in rows:
        heavy = face is bold and indent == 0
        y = nutrition_row(draw, x0, x1, y, left, right, face, indent=indent, bar=not heavy)
        if heavy:
            y = rule(draw, x0, x1, y - 6, 4)
    y = rule(draw, x0, x1, y, 12)

    micro = font(SANS, 30)
    pairs = [
        ("Vitamin D 7mcg 35%", "Vitamin A 300mcg 33%"),
        ("Calcium 430mg 33%", "Vitamin C 30mg 33%"),
        ("Iron 6mg 33%", "Vitamin B6 0.6mg 35%"),
        ("Potassium 1,550mg 33%", "Vitamin B12 0.8mcg 33%"),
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
    note_lines = wrap(
        draw,
        "* Percent Daily Values are based on a 2,000 calorie diet. "
        "One pouch is about one third of that day: the calories, protein, "
        "vitamins, and minerals listed here.",
        note,
        x1 - x0,
    )
    for line in note_lines:
        draw.text((x0, y), line, font=note, fill=BLACK)
        y += 32
    y += 10
    head = font(SANS_BOLD, 30)
    draw.text((x0, y), "Ingredients", font=head, fill=BLACK)
    y += 40
    ingredients = (
        "Cooked turkey, cornbread stuffing (enriched wheat flour, cornmeal, "
        "celery, onion, sage, salt, spice), cranberry sauce (cranberries, sugar), "
        "turkey gravy (turkey stock, cornstarch, salt, spice). Vitamins and minerals "
        "added: vitamin A palmitate, ascorbic acid, vitamin D3, pyridoxine, vitamin B12, "
        "calcium carbonate, ferric phosphate, potassium chloride."
    )
    ing_font = font(SANS, 28)
    for line in wrap(draw, ingredients, ing_font, x1 - x0):
        draw.text((x0, y), line, font=ing_font, fill=BLACK)
        y += 34
    y += 8
    contains = font(SANS_BOLD, 30)
    draw.text((x0, y), "Contains wheat.", font=contains, fill=BLACK)
    y += 46
    foot = font(SANS, 28)
    center_text(draw, TW / 2, y, "Net wt 310 g", foot, (50, 40, 32, 255))
    y += 40
    center_text(draw, TW / 2, y, "Store cool and dry.", foot, (50, 40, 32, 255))
    draw_compass(draw, TW / 2, panel[3] - 110, 36, GOLD_DIM, RED_DEEP, CREAM)
    if y > panel[3] - 160:
        print(f"warning: back copy ends at {y}, panel ends at {panel[3]}")
    return overlay


def maps_from_overlay(foil, overlay, noise, dist):
    color = Image.fromarray(foil, "RGB").convert("RGBA")
    color = Image.alpha_composite(color, overlay)
    rgb = np.asarray(color.convert("RGB"), dtype=np.uint8)
    alpha = np.asarray(overlay.split()[-1], dtype=np.uint8)
    ink = alpha > 24

    grain = (noise - 0.5) * 12
    painted = rgb.astype(np.float32)
    painted[ink] += grain[ink, None]
    rgb = np.clip(painted, 0, 255).astype(np.uint8)

    seal = MESH_SEAL / MESH_W * TW
    rough_foil = np.clip(52 + (noise - 0.5) * 46, 28, 110)
    # Ink is matte. A low roughness here turns the red into a pink highlight.
    rough = np.where(ink, 214, rough_foil).astype(np.uint8)
    metal = np.where(ink, 0, 255).astype(np.uint8)

    crinkle = (noise - noise.mean()) * (1.0 - 0.9 * (alpha.astype(np.float32) / 255.0))
    ridge = np.sin(dist / max(seal, 1) * np.pi * 9.0)
    band = ((dist > 2) & (dist < seal)).astype(np.float32)
    height = crinkle * 0.55 + ridge * band * (1.0 - ink.astype(np.float32)) * 0.85
    normal = height_to_normal(height, strength=3.2)
    return rgb, metal, rough, normal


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
    for key, path in paths.items():
        print(f"wrote {path}")
    return paths


def main():
    if not LOBSTER.exists():
        raise SystemExit(f"Missing wordmark font: {LOBSTER}")
    front_foil, dist, noise = foil_rgb(seed=4)
    front = draw_front(front_foil)
    save_set("front", *maps_from_overlay(front_foil, front, noise, dist))

    back_foil, dist_b, noise_b = foil_rgb(seed=11)
    back = draw_back()
    save_set("back", *maps_from_overlay(back_foil, back, noise_b, dist_b))


if __name__ == "__main__":
    main()
