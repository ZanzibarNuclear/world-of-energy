#!/usr/bin/env python3
"""Stick figure for the outdoor-map prototype. Feet sit on the bottom edge.

A mark on the left side of the head is the west side. Godot flips the sprite
horizontally when the figure turns east. This is not a tilesheet cell.
"""

from pathlib import Path

from PIL import Image, ImageDraw

INK = (28, 32, 34, 255)
MARK = (196, 122, 64, 255)
W, H = 36, 44


def main() -> None:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Head, then a mark on the viewer's left (west when the sprite is unflipped).
    draw.ellipse((11, 2, 25, 16), outline=INK, width=2)
    draw.ellipse((8, 7, 13, 12), fill=MARK)
    # Body, horizontal arms, two legs. Feet land on the last row.
    draw.line((18, 16, 18, 28), fill=INK, width=2)
    draw.line((6, 22, 30, 22), fill=INK, width=2)
    draw.line((18, 28, 10, 43), fill=INK, width=2)
    draw.line((18, 28, 26, 43), fill=INK, width=2)
    out = Path(__file__).resolve().parent / "avatar.png"
    img.save(out, format="PNG")
    print(out, img.size)


if __name__ == "__main__":
    main()
