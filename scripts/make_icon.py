"""Draw the Alnitak icon (the HUD sphere in miniature) as .ico and .png.

    python scripts/make_icon.py

Writes src/alnitak/assets/alnitak.ico (16-256 px, for Windows) and alnitak.png (256 px, for the
window icon on Linux and macOS). Needs Pillow; the app itself does not.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

BG, AMBER, DEEP, HOT = (4, 7, 13, 255), (255, 182, 46), (107, 71, 8), (255, 240, 200)
OUT = Path(__file__).resolve().parent.parent / "src" / "alnitak" / "assets"


def ellipse_points(cx, cy, rx, ry, tilt, steps=180):
    points = []
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        points.append((cx + x * math.cos(tilt) - y * math.sin(tilt),
                       cy + x * math.sin(tilt) + y * math.cos(tilt)))
    return points


def draw(size=1024):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, r = size / 2, size * 0.47
    d.ellipse((c - r, c - r, c + r, c + r), fill=BG)

    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    w = max(2, size // 90)
    R = size * 0.25
    for k in range(5):  # meridians of the sphere
        rx = R * abs(math.cos(math.pi * k / 5))
        g.ellipse((c - rx, c - R, c + rx, c + R), outline=AMBER + (255,), width=w)
    for frac in (-0.6, -0.3, 0.0, 0.3, 0.6):  # parallels
        y, half = c + R * frac, R * math.sqrt(1 - frac * frac)
        g.ellipse((c - half, y - half * 0.18, c + half, y + half * 0.18), outline=AMBER + (210,),
                  width=w)
    for rx, ry, tilt in ((0.43, 0.16, 0.5), (0.43, 0.14, -0.7)):  # orbits
        g.line(ellipse_points(c, c, size * rx, size * ry, tilt), fill=AMBER + (230,), width=w)
    ring = size * 0.44
    g.arc((c - ring, c - ring, c + ring, c + ring), 200, 320, fill=AMBER + (255,), width=w * 2)
    g.arc((c - ring, c - ring, c + ring, c + ring), 20, 110, fill=DEEP + (255,), width=w * 2)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(size / 80)))
    img.alpha_composite(glow)

    for radius, color in ((0.11, DEEP), (0.075, AMBER), (0.04, HOT)):  # the core
        rr = size * radius
        d2 = ImageDraw.Draw(img)
        d2.ellipse((c - rr, c - rr, c + rr, c + rr), fill=color + (255,))
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw()
    sizes = [(s, s) for s in (16, 24, 32, 48, 64, 128, 256)]
    big.resize((256, 256), Image.LANCZOS).save(OUT / "alnitak.ico", sizes=sizes)
    big.resize((256, 256), Image.LANCZOS).save(OUT / "alnitak.png")
    print("wrote", OUT / "alnitak.ico", "and", OUT / "alnitak.png")


if __name__ == "__main__":
    main()
