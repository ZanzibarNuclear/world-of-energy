"""Paint the Tastee Tack pioneer breakfast pouch.

Front matches the meal label: red Tastee Tack shield, serif title,
COMPLETE MEAL rule, and three side cards (Griddle Cakes / Eggs / Bacon).
Back is a nutrition panel for about one third of an average day.

Pixel aspect matches the pouch face in make_pouch.py (2048 x 2480).
"""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "textures"
FONT_DIR = ROOT / "fonts"

TW, TH = 2048, 2480

MESH_W = 0.150
MESH_RAD = 0.016
MESH_SEAL = 0.012

LOBSTER = FONT_DIR / "Lobster-Regular.ttf"
SERIF = Path("/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf")
SANS = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
SANS_BOLD = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")

FOIL = np.array([206, 164, 96], np.float32)
IVORY = (246, 232, 204, 255)
CREAM = (236, 224, 198, 255)
RED = (154, 40, 36, 255)
RED_DEEP = (112, 26, 24, 255)
TITLE = (132, 30, 26, 255)
TEAL = (46, 102, 100, 255)
TEAL_HI = (82, 142, 136, 255)
TEAL_DK = (26, 68, 70, 255)
GOLD = (196, 150, 78, 255)
GOLD_DIM = (154, 112, 58, 255)
BLACK = (16, 16, 16, 255)
CARD_ORANGE = (186, 112, 42, 255)
CARD_YELLOW = (196, 150, 48, 255)
CARD_RED = (148, 42, 38, 255)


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


def ImageChops_subtract(a, b):
    from PIL import ImageChops

    return ImageChops.subtract(a, b)


def ImageChops_shift(image, dx, dy):
    from PIL import ImageChops

    return ImageChops.offset(image, dx, dy)


def stripes(draw, y, inset):
    thickness = int(TH * 0.018)
    x0 = int(TW * inset)
    x1 = TW - x0
    draw.rectangle((x0, y, x1, y + thickness), fill=TEAL)
    draw.rectangle((x0, y + 3, x1, y + 7), fill=TEAL_HI)
    draw.rectangle((x0, y + thickness - 3, x1, y + thickness), fill=TEAL_DK)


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
    draw.ellipse((cx - bump_w * 0.62, box[1] - bump_h * 0.15, cx + bump_w * 0.62, box[1] + bump_h * 0.85), fill=255)

    outer = mask.filter(ImageFilter.MaxFilter(15))
    inner = mask.filter(ImageFilter.MinFilter(11))
    line = Image.eval(inner, lambda p: 255 if p > 200 else 0)
    line = ImageChops_subtract(line, line.filter(ImageFilter.MinFilter(7)))

    pixels = np.zeros((TH, TW, 4), np.uint8)
    y0, y1 = box[1] - int(bump_h), box[3]
    for y in range(max(0, y0), min(TH, y1)):
        t = (y - y0) / max(1, (y1 - y0))
        pixels[y, :, 0] = int(176 - 50 * t)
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


def wordmark(draw, cx, top, width):
    tastee = fit_font(LOBSTER, "Tastee", width, 250)
    tack = fit_font(LOBSTER, "Tack", width * 0.72, 220)
    star_r = int(TW * 0.028)
    draw_compass(draw, cx, top + star_r * 0.15, star_r, IVORY, GOLD, RED_DEEP)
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
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(sprite, (x, y), sprite)
    return Image.alpha_composite(base, layer)


def cakes_art(size):
    s = int(size)
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    # Stack of pancakes
    layers = [
        (0.52, 0.72, 0.38, 0.12, (186, 128, 58, 255)),
        (0.50, 0.60, 0.36, 0.11, (214, 158, 78, 255)),
        (0.48, 0.48, 0.34, 0.11, (232, 178, 96, 255)),
    ]
    for cx, cy, rx, ry, fill in layers:
        d.ellipse((s * (cx - rx), s * (cy - ry), s * (cx + rx), s * (cy + ry)), fill=fill, outline=(140, 86, 32, 255))
    # Syrup drip
    d.ellipse((s * 0.30, s * 0.40, s * 0.70, s * 0.55), fill=(140, 72, 24, 230))
    d.ellipse((s * 0.46, s * 0.50, s * 0.58, s * 0.78), fill=(120, 58, 18, 230))
    # Butter pat
    d.rounded_rectangle((s * 0.42, s * 0.34, s * 0.58, s * 0.44), radius=4, fill=(255, 230, 120, 255))
    return image


def eggs_art(size):
    s = int(size)
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    # White
    d.ellipse((s * 0.16, s * 0.28, s * 0.84, s * 0.82), fill=(248, 244, 232, 255), outline=(210, 200, 180, 255), width=3)
    d.ellipse((s * 0.22, s * 0.34, s * 0.70, s * 0.72), fill=(255, 252, 245, 255))
    # Yolk
    d.ellipse((s * 0.38, s * 0.42, s * 0.66, s * 0.68), fill=(236, 168, 36, 255))
    d.ellipse((s * 0.44, s * 0.46, s * 0.58, s * 0.58), fill=(255, 210, 90, 255))
    return image


def bacon_art(size):
    s = int(size)
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)

    def strip(y0, lean):
        pts = [
            (s * (0.16 + lean), s * y0),
            (s * (0.84 - lean * 0.2), s * (y0 + 0.02)),
            (s * (0.86 - lean * 0.2), s * (y0 + 0.16)),
            (s * (0.18 + lean), s * (y0 + 0.18)),
        ]
        d.polygon(pts, fill=(176, 54, 42, 255), outline=(110, 28, 22, 255))
        # Fat streaks
        for t in (0.04, 0.09, 0.13):
            d.line(
                [(s * (0.22 + lean), s * (y0 + t)), (s * (0.78 - lean * 0.2), s * (y0 + t + 0.01))],
                fill=(236, 198, 150, 255),
                width=max(3, s // 40),
            )

    strip(0.28, 0.02)
    strip(0.52, -0.02)
    return image


def side_card(base, cx, cy, width, height, fill, art, caption):
    draw = ImageDraw.Draw(base)
    box = (cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2)
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=GOLD, width=4)
    art_size = int(min(width, height) * 0.58)
    sprite = art(art_size)
    base = paste_sprite(base, sprite, cx, cy - height * 0.10)
    draw = ImageDraw.Draw(base)
    face = fit_font(SERIF, caption, int(width * 0.90), 30)
    center_text(draw, cx, cy + height * 0.28, caption, face, IVORY, stroke=2, stroke_fill=RED_DEEP)
    return base


def complete_rule(draw, y, text):
    face = fit_font(SANS_BOLD, text, int(TW * 0.42), 42)
    cx = TW / 2
    bbox = draw.textbbox((0, 0), text, font=face)
    tw = bbox[2] - bbox[0]
    gap = 18
    line_w = int(TW * 0.10)
    x0 = cx - tw / 2 - gap - line_w
    x1 = cx + tw / 2 + gap
    for i in range(3):
        yy = y + 10 + i * 10
        draw.rectangle((x0, yy, x0 + line_w, yy + 4), fill=TITLE)
        draw.rectangle((x1, yy, x1 + line_w, yy + 4), fill=TITLE)
    center_text(draw, cx, y, text, face, TEAL)


def draw_front(foil):
    overlay = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    stripes(draw, int(TH * 0.205), 0.108)
    stripes(draw, int(TH * 0.205) + int(TH * 0.028), 0.108)

    panel = (int(TW * 0.145), int(TH * 0.300), int(TW * 0.855), int(TH * 0.900))
    draw.rounded_rectangle(panel, radius=58, fill=CREAM)
    draw.rounded_rectangle(panel, radius=58, outline=RED_DEEP, width=9)
    inset = (panel[0] + 16, panel[1] + 16, panel[2] - 16, panel[3] - 16)
    draw.rounded_rectangle(inset, radius=46, outline=GOLD_DIM, width=4)

    overlay, _box = badge(overlay)
    draw = ImageDraw.Draw(overlay)
    wordmark(draw, TW / 2, int(TH * 0.098), int(TW * 0.46))

    title_w = int(TW * 0.70)
    lines = ["Pioneer", "Breakfast"]
    faces = [fit_font(SERIF, line, title_w, 150) for line in lines]
    y = int(TH * 0.378)
    halo = (236, 224, 198, 255)
    for line, face in zip(lines, faces):
        h = center_text(draw, TW / 2, y, line, face, TITLE, stroke=7, stroke_fill=halo)
        y += int(h * 0.90)

    complete_rule(draw, int(TH * 0.545), "COMPLETE MEAL")

    card_y = TH * 0.700
    card_w, card_h = TW * 0.195, TH * 0.22
    gap = TW * 0.022
    total = 3 * card_w + 2 * gap
    start = TW / 2 - total / 2 + card_w / 2
    cards = [
        (cakes_art, "Griddle Cakes", CARD_ORANGE),
        (eggs_art, "Eggs", CARD_YELLOW),
        (bacon_art, "Bacon", CARD_RED),
    ]
    for i, (art, caption, fill) in enumerate(cards):
        cx = start + i * (card_w + gap)
        overlay = side_card(overlay, cx, card_y, card_w, card_h, fill, art, caption)

    draw = ImageDraw.Draw(overlay)
    draw_compass(draw, TW / 2, int(TH * 0.860), int(TW * 0.034), GOLD, TEAL_DK, CREAM)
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
    name = fit_font(SERIF, "Pioneer Breakfast", x1 - x0, 54)
    h = center_text(draw, TW / 2, y, "Pioneer Breakfast", name, TITLE)
    y += h + 6
    sub = font(SANS, 32)
    h = center_text(draw, TW / 2, y, "Complete meal  ·  one third of the day", sub, (60, 48, 36, 255))
    y += h + 16
    y = rule(draw, x0, x1, y, 4, TEAL)

    facts = font(SANS_BOLD, 78)
    draw.text((x0, y), "Nutrition Facts", font=facts, fill=BLACK)
    y += 92
    serving = font(SANS_BOLD, 36)
    y = nutrition_row(draw, x0, x1, y, "Serving size", "1 pouch (300 g)", serving, bar=False)
    y += 4
    y = rule(draw, x0, x1, y, 14)
    small = font(SANS_BOLD, 32)
    draw.text((x0, y), "Amount per serving", font=small, fill=BLACK)
    y += 40
    cal_label = font(SANS_BOLD, 48)
    cal_num = font(SANS_BOLD, 108)
    draw.text((x0, y + 28), "Calories", font=cal_label, fill=BLACK)
    num_w = cal_num.getlength("680")
    draw.text((x1 - num_w, y), "680", font=cal_num, fill=BLACK)
    y += 120
    y = rule(draw, x0, x1, y, 8)

    dv = font(SANS_BOLD, 30)
    label = "% Daily Value*"
    draw.text((x1 - dv.getlength(label), y), label, font=dv, fill=BLACK)
    y += 42

    body = font(SANS, 34)
    bold = font(SANS_BOLD, 34)
    rows = [
        (bold, "Total Fat 30g", "38%", 0),
        (body, "Saturated Fat 10g", "50%", 28),
        (body, "Trans Fat 0g", "", 28),
        (bold, "Cholesterol 220mg", "73%", 0),
        (bold, "Sodium 780mg", "34%", 0),
        (bold, "Total Carbohydrate 72g", "26%", 0),
        (body, "Dietary Fiber 4g", "14%", 28),
        (body, "Total Sugars 14g", "", 28),
        (body, "Includes 6g Added Sugars", "12%", 56),
        (bold, "Protein 24g", "48%", 0),
    ]
    for face, left, right, indent in rows:
        heavy = face is bold and indent == 0
        y = nutrition_row(draw, x0, x1, y, left, right, face, indent=indent, bar=not heavy)
        if heavy:
            y = rule(draw, x0, x1, y - 6, 4)
    y = rule(draw, x0, x1, y, 12)

    micro = font(SANS, 30)
    pairs = [
        ("Vitamin D 8mcg 40%", "Vitamin A 260mcg 29%"),
        ("Calcium 220mg 17%", "Vitamin C 12mg 13%"),
        ("Iron 5mg 28%", "Vitamin B6 0.5mg 29%"),
        ("Potassium 720mg 15%", "Vitamin B12 1.0mcg 42%"),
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
        "Griddle cakes (enriched wheat flour, buttermilk, baking powder, salt, "
        "sugar), scrambled eggs, smoked bacon, maple syrup. Vitamins and minerals "
        "added: vitamin A palmitate, ascorbic acid, vitamin D3, pyridoxine, vitamin B12, "
        "calcium carbonate, ferric phosphate, potassium chloride."
    )
    ing_font = font(SANS, 28)
    for line in wrap(draw, ingredients, ing_font, x1 - x0):
        draw.text((x0, y), line, font=ing_font, fill=BLACK)
        y += 34
    y += 8
    contains = font(SANS_BOLD, 30)
    draw.text((x0, y), "Contains wheat, milk, eggs.", font=contains, fill=BLACK)
    y += 46
    foot = font(SANS, 28)
    center_text(draw, TW / 2, y, "Net wt 300 g", foot, (50, 40, 32, 255))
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
    front_foil, dist, noise = foil_rgb(seed=13)
    front = draw_front(front_foil)
    save_set("front", *maps_from_overlay(front_foil, front, noise, dist))

    back_foil, dist_b, noise_b = foil_rgb(seed=23)
    back = draw_back()
    save_set("back", *maps_from_overlay(back_foil, back, noise_b, dist_b))


if __name__ == "__main__":
    main()
