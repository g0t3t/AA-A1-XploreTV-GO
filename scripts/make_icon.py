#!/usr/bin/env python3
"""Generate AA A1 XploreTV GO launcher icons from the source image.

The source image is the official A1 Xplore TV GO launcher artwork with a small
AA badge added by the maintainer. The script trims any transparent border, adds
a safe margin, and writes the adaptive and legacy icons.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "overlay" / "source-icon.png"
RES = ROOT / "overlay" / "res"

LEGACY_CONTENT_RATIO = 1.0
LEGACY_CORNER_RATIO = 0.22
ADAPTIVE_CONTENT_RATIO = 0.694  # 300 px in a 432 px foreground
MONO_WHITE_THRESHOLD = 235


def load_content() -> Image.Image:
    with Image.open(SOURCE) as source:
        image = source.convert("RGBA")
    box = image.getchannel("A").getbbox()
    if box is None:
        raise SystemExit(f"{SOURCE} has no visible pixels")
    return image.crop(box)


def fit(content: Image.Image, canvas_size: int, content_size: int) -> Image.Image:
    scale = min(content_size / content.width, content_size / content.height)
    target = (
        max(1, round(content.width * scale)),
        max(1, round(content.height * scale)),
    )
    scaled = content.resize(target, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    x = (canvas_size - scaled.width) // 2
    y = (canvas_size - scaled.height) // 2
    canvas.alpha_composite(scaled, (x, y))
    return canvas


def legacy(size: int) -> Image.Image:
    content = fit(load_content(), size, int(size * LEGACY_CONTENT_RATIO))
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        (0, 0, size - 1, size - 1),
        radius=max(1, round(size * LEGACY_CORNER_RATIO)),
        fill=255,
    )
    result = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    result.paste(content, (0, 0), mask)
    return result


def adaptive_foreground(size: int = 432) -> Image.Image:
    return fit(load_content(), size, int(size * ADAPTIVE_CONTENT_RATIO))


def monochrome(size: int = 432) -> Image.Image:
    content = load_content()
    white = Image.new("RGBA", content.size, (0, 0, 0, 0))
    source_pixels = content.load()
    target_pixels = white.load()
    for y in range(content.height):
        for x in range(content.width):
            red, green, blue, alpha = source_pixels[x, y]
            if alpha and not (
                red > MONO_WHITE_THRESHOLD
                and green > MONO_WHITE_THRESHOLD
                and blue > MONO_WHITE_THRESHOLD
            ):
                target_pixels[x, y] = (255, 255, 255, 255)
    return fit(white, size, int(size * ADAPTIVE_CONTENT_RATIO))


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"Source icon not found: {SOURCE}")

    (RES / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
    adaptive_foreground().save(RES / "drawable-nodpi" / "ic_launcher_foreground.png")
    monochrome().save(RES / "drawable-nodpi" / "ic_launcher_monochrome.png")

    sizes = {
        "mdpi": 48,
        "hdpi": 72,
        "xhdpi": 96,
        "xxhdpi": 144,
        "xxxhdpi": 192,
    }
    for density, pixels in sizes.items():
        folder = RES / f"mipmap-{density}"
        folder.mkdir(parents=True, exist_ok=True)
        legacy(pixels).save(folder / "ic_launcher.webp", "WEBP", quality=95, method=6)

    legacy(512).save(ROOT / "overlay" / "icon-preview.png")
    print(f"Generated icons from {SOURCE}")


if __name__ == "__main__":
    main()
