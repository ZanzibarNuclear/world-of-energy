"""Draw the Bubbling Spring wrap label.

The image is the full circumference. The emblem sits in the center, which
the bottle mesh maps to the front. Pillow's top-left origin matches Blender's
UV v=1 at the top of the image, so the top band is the top of the label.
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 4096, 1168

FONT_CANDIDATES = [
    "/usr/share/fonts/noto/NotoSerif-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
]


def pick_font():
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    raise FileNotFoundError("No serif font found for the label texture.")


FONT = pick_font()

CREAM = (244, 238, 228)
NAVY = (16, 48, 102)
NAVY_DEEP = (8, 28, 64)
GOLD = (186, 164, 126)
MOUNTAIN = (24, 64, 124)
SNOW = (232, 240, 247)
DROP = (110, 190, 220)
DROP_DEEP = (32, 98, 160)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("textures") / "label.png"
    image = Image.new("RGB", (WIDTH, HEIGHT), CREAM)
    draw = ImageDraw.Draw(image)
    cx = WIDTH // 2

    band = 58
    draw.rectangle((0, 0, WIDTH, band), fill=NAVY)
    draw.rectangle((0, HEIGHT - band, WIDTH, HEIGHT), fill=NAVY)
    draw.rectangle((0, band, WIDTH, band + 12), fill=GOLD)
    draw.rectangle((0, HEIGHT - band - 12, WIDTH, HEIGHT - band), fill=GOLD)
    draw.rectangle((0, band + 12, WIDTH, band + 18), fill=NAVY)
    draw.rectangle((0, HEIGHT - band - 18, WIDTH, HEIGHT - band - 12), fill=NAVY)

    left, right = cx - 900, cx + 900
    top, bottom = 96, HEIGHT - 96
    draw.rounded_rectangle((left, top, right, bottom), radius=36, outline=NAVY, width=12)
    draw.rounded_rectangle((left + 22, top + 22, right - 22, bottom - 22), radius=24, outline=GOLD, width=5)

    title = ImageFont.truetype(FONT, 156)
    spring = ImageFont.truetype(FONT, 176)
    small = ImageFont.truetype(FONT, 64)

    def centered(text, y, font, fill, at=cx):
        box = draw.textbbox((0, 0), text, font=font)
        draw.text((at - (box[2] - box[0]) / 2, y), text, font=font, fill=fill)

    # Arch, then the range, clipped so it stays inside the frame.
    draw.arc((cx - 440, 128, cx + 440, 460), 206, 334, fill=NAVY, width=7)
    peaks = [
        (cx - 370, 400),
        (cx - 310, 290),
        (cx - 245, 340),
        (cx - 160, 225),
        (cx - 50, 180),
        (cx + 28, 245),
        (cx + 118, 190),
        (cx + 200, 305),
        (cx + 280, 255),
        (cx + 370, 400),
    ]
    draw.polygon(peaks, fill=MOUNTAIN)
    ridge = [
        (cx - 340, 345),
        (cx - 310, 290),
        (cx - 275, 322),
        (cx - 160, 225),
        (cx - 105, 275),
        (cx - 50, 180),
        (cx - 8, 235),
        (cx + 65, 208),
        (cx + 118, 190),
        (cx + 165, 248),
        (cx + 215, 292),
    ]
    draw.line(ridge, fill=SNOW, width=8, joint="curve")

    centered("Bubbling", 430, title, NAVY_DEEP)
    centered("Spring", 600, spring, NAVY)

    def wave(y, amplitude, color, width):
        left_pts = []
        right_pts = []
        for i in range(70):
            t = i / 69
            envelope = math.sin(math.pi * t) ** 0.8
            yy = y + math.sin(t * math.tau * 2.0) * amplitude * envelope
            left_pts.append((cx - 30 - t * 430, yy))
            right_pts.append((cx + 30 + t * 430, yy))
        draw.line(left_pts, fill=color, width=width, joint="curve")
        draw.line(right_pts, fill=color, width=width, joint="curve")

    wave(820, 15, NAVY, 7)
    wave(842, 11, GOLD, 4)

    circle_y = 955
    radius = 58
    draw.ellipse((cx - radius, circle_y - radius, cx + radius, circle_y + radius), outline=NAVY, width=6)
    drop = [
        (cx, circle_y - 40),
        (cx + 22, circle_y - 2),
        (cx + 20, circle_y + 18),
        (cx, circle_y + 32),
        (cx - 20, circle_y + 18),
        (cx - 22, circle_y - 2),
    ]
    draw.polygon(drop, fill=DROP, outline=DROP_DEEP)
    draw.ellipse((cx - 8, circle_y, cx + 6, circle_y + 14), fill=(226, 244, 250))
    for bx, by, br in (
        (cx - 130, circle_y - 16, 9),
        (cx + 138, circle_y + 6, 12),
        (cx + 104, circle_y - 30, 6),
        (cx - 168, circle_y + 18, 5),
    ):
        draw.ellipse((bx - br, by - br, bx + br, by + br), outline=NAVY, width=3)

    # A small wordmark on the side, clear of the back seam at u=0.
    centered("Bubbling Spring", HEIGHT // 2 - 36, small, NAVY, at=int(WIDTH * 0.17))

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "PNG")
    print(f"label {path} {WIDTH}x{HEIGHT}")


if __name__ == "__main__":
    main()
