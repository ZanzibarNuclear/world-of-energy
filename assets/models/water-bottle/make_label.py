"""Build the Bubbling Spring wrap label from the photo reference.

Full-circumference navy/silver stripes, cream wrap, and a front logo sized
to fit the mid-body panel (mountains, Bubbling Spring, water-drop emblem).
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageOps

WIDTH, HEIGHT = 4096, 1400
ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "reference.png"

# Narrow enough that the full logo reads on the cylindrical front without clipping.
FRONT_FRAC = 0.34
VERT_PAD = 0.03

# Full front logo from the studio photo (mountains / type / drop / waves).
REF_CROP = (0.34, 0.378, 0.66, 0.608)

NAVY = (16, 48, 102)
SILVER = (170, 178, 188)


def sample_cream(panel: Image.Image) -> tuple[int, int, int]:
    w, h = panel.size
    patch = panel.crop((int(w * 0.04), int(h * 0.04), int(w * 0.14), int(h * 0.14))).convert("RGB")
    total = [0, 0, 0]
    count = 0
    for r, g, b in patch.getdata():
        total[0] += r
        total[1] += g
        total[2] += b
        count += 1
    count = max(1, count)
    return total[0] // count, total[1] // count, total[2] // count


def extract_front_panel(reference: Path) -> Image.Image:
    photo = Image.open(reference).convert("RGB")
    w, h = photo.size
    l, t, r, b = REF_CROP
    panel = photo.crop((int(w * l), int(h * t), int(w * r), int(h * b)))
    panel = ImageOps.autocontrast(panel, cutoff=0.12)
    panel = ImageEnhance.Contrast(panel).enhance(1.35)
    panel = ImageEnhance.Color(panel).enhance(1.3)
    panel = ImageEnhance.Sharpness(panel).enhance(1.45)
    return panel


def draw_wrap_stripes(draw: ImageDraw.ImageDraw) -> tuple[int, int]:
    band = 78
    draw.rectangle((0, 0, WIDTH, band), fill=NAVY)
    draw.rectangle((0, int(band * 0.40), WIDTH, int(band * 0.60)), fill=SILVER)
    draw.rectangle((0, HEIGHT - band, WIDTH, HEIGHT), fill=NAVY)
    draw.rectangle(
        (0, HEIGHT - int(band * 0.60), WIDTH, HEIGHT - int(band * 0.40)),
        fill=SILVER,
    )
    return band + 6, HEIGHT - band - 6


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "textures" / "label.png"
    if not REFERENCE.exists():
        raise FileNotFoundError(f"Missing photo reference: {REFERENCE}")

    front = extract_front_panel(REFERENCE)
    cream = sample_cream(front)

    image = Image.new("RGB", (WIDTH, HEIGHT), cream)
    draw = ImageDraw.Draw(image)
    inner_top, inner_bottom = draw_wrap_stripes(draw)

    inner_h = inner_bottom - inner_top
    max_w = int(WIDTH * FRONT_FRAC)
    max_h = int(inner_h * (1.0 - 2 * VERT_PAD))

    aspect = front.width / max(1, front.height)
    fitted_h = max_h
    fitted_w = int(fitted_h * aspect)
    if fitted_w > max_w:
        fitted_w = max_w
        fitted_h = int(fitted_w / aspect)
    front = front.resize((fitted_w, fitted_h), Image.Resampling.LANCZOS)

    x0 = (WIDTH - fitted_w) // 2
    y0 = inner_top + (inner_h - fitted_h) // 2
    image.paste(front, (x0, y0))

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG")
    print(f"label {path} {WIDTH}x{HEIGHT} front={fitted_w}x{fitted_h} from {REFERENCE.name}")


if __name__ == "__main__":
    main()
