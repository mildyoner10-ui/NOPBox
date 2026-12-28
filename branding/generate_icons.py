"""Generate NOPBox favicon (.ico) and apple touch-icon (PNG) into NetBox's project-static.

Geometry mirrors branding/icon_nopbox.svg (Pillow cannot render SVG, so the shapes
are redrawn here). Re-run after changing the brand colors or glyph:

    python branding/generate_icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent.parent / "netbox-src" / "netbox" / "project-static" / "img"

YELLOW = "#FFC400"
WHITE = "#FFFFFF"
SIZE = 512
CORNER_RADIUS = 112
LINE_WIDTH = 26
HUB = (256, 268)
HUB_RADIUS = 52
SATELLITE_RADIUS = 36
SATELLITES = [(256, 118), (126, 343), (386, 343)]


def render(size: int) -> Image.Image:
    k = size / SIZE
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=round(CORNER_RADIUS * k), fill=YELLOW)
    for satellite in SATELLITES:
        draw.line([HUB, satellite], fill=WHITE, width=max(1, round(LINE_WIDTH * k)))
    draw.ellipse(
        [HUB[0] - HUB_RADIUS * k, HUB[1] - HUB_RADIUS * k, HUB[0] + HUB_RADIUS * k, HUB[1] + HUB_RADIUS * k],
        fill=WHITE,
    )
    for cx, cy in SATELLITES:
        r = SATELLITE_RADIUS * k
        draw.ellipse([cx * k - r, cy * k - r, cx * k + r, cy * k + r], fill=WHITE)
    return img


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    master = render(SIZE)
    touch_icon = OUT_DIR / "nopbox_touch-icon-180.png"
    favicon = OUT_DIR / "nopbox.ico"
    master.resize((180, 180), Image.LANCZOS).save(touch_icon)
    master.save(favicon, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64)])
    print(f"wrote {favicon}")
    print(f"wrote {touch_icon}")


if __name__ == "__main__":
    main()