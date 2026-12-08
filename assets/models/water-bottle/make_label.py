"""Build the Bubbling Spring wrap label from the photo reference.

The wrap is the full circumference. The front is a tight crop of the
logo panel from reference.png so the 3D bottle matches the real artwork.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

WIDTH, HEIGHT = 4096, 1168
ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "reference.png"

# Front art width on the wrap (centered). Large enough that the logo reads
# clearly and the cream sides don't dominate the view.
FRONT_FRAC = 0.58

# Tight crop of the logo panel in reference.png (fractions of W/H).
# Mountains → Bubbling Spring → waves → droplet emblem.
REF_CROP = (0.355, 0.405, 0.645, 0.575)

NAVY = (16, 48, 102)
SILVER = (168, 176, 186)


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
    # Pull the navy logo out of the milky photo lighting.
    panel = ImageOps.autocontrast(panel, cutoff=0.2)
    panel = ImageEnhance.Contrast(panel).enhance(1.25)
    panel = ImageEnhance.Color(panel).enhance(1.2)
    panel = ImageEnhance.Sharpness(panel).enhance(1.35)
    return panel


def draw_bands(draw: ImageDraw.ImageDraw) -> tuple[int, int]:
    band = 56
    draw.rectangle((0, 0, WIDTH, band), fill=NAVY)
    draw.rectangle((0, HEIGHT - band, WIDTH, HEIGHT), fill=NAVY)
    draw.rectangle((0, band, WIDTH, band + 10), fill=SILVER)
    draw.rectangle((0, HEIGHT - band - 10, WIDTH, HEIGHT - band), fill=SILVER)
    draw.rectangle((0, band + 10, WIDTH, band + 16), fill=NAVY)
    draw.rectangle((0, HEIGHT - band - 16, WIDTH, HEIGHT - band - 10), fill=NAVY)
    return band + 16, HEIGHT - band - 16


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "textures" / "label.png"
    if not REFERENCE.exists():
        raise FileNotFoundError(f"Missing photo reference: {REFERENCE}")

    front = extract_front_panel(REFERENCE)
    cream = sample_cream(front)

    image = Image.new("RGB", (WIDTH, HEIGHT), cream)
    draw = ImageDraw.Draw(image)
    inner_top, inner_bottom = draw_bands(draw)

    target_h = inner_bottom - inner_top
    front_slot_w = int(WIDTH * FRONT_FRAC)
    # Fill the front slot: cover the band height, allow width up to FRONT_FRAC.
    aspect = front.width / max(1, front.height)
    fitted_h = target_h
    fitted_w = int(fitted_h * aspect)
    if fitted_w < front_slot_w:
        # Stretch to the slot width so the logo owns the front of the bottle.
        fitted_w = front_slot_w
        fitted_h = target_h
    elif fitted_w > front_slot_w:
        fitted_w = front_slot_w
        fitted_h = target_h
    front = front.resize((fitted_w, fitted_h), Image.Resampling.LANCZOS)

    x0 = (WIDTH - fitted_w) // 2
    y0 = inner_top + (target_h - fitted_h) // 2
    image.paste(front, (x0, y0))

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG")
    print(f"label {path} {WIDTH}x{HEIGHT} front={fitted_w}x{fitted_h} from {REFERENCE.name}")


if __name__ == "__main__":
    main()
