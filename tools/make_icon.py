"""Draw assets/ztool.ico. Only needed when changing the logo (requires Pillow)."""
from pathlib import Path

from PIL import Image, ImageDraw

SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "ztool.ico"


def draw(size: int) -> Image.Image:
    scale = 8
    s = size * scale
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((0, 0, s - 1, s - 1), radius=s * 0.2, fill="#2f5d8a")
    points = [
        (0.22, 0.20), (0.78, 0.20), (0.78, 0.35), (0.45, 0.65),
        (0.78, 0.65), (0.78, 0.80), (0.22, 0.80), (0.22, 0.65),
        (0.55, 0.35), (0.22, 0.35),
    ]
    pen.polygon([(x * s, y * s) for x, y in points], fill="white")
    return image.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    images = [draw(size) for size in SIZES]
    images[-1].save(
        OUTPUT, sizes=[(size, size) for size in SIZES], append_images=images[:-1]
    )
