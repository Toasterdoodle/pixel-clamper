#!/usr/bin/env python3
"""Sample square blocks of a still image as a mosaic or compact grid."""
import argparse
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps


def sample_grid(image, size, method):
    if method == "average":
        # Pillow weights colors by opacity and handles partial edge blocks.
        return image.reduce((min(size, image.width), min(size, image.height)))
    if method not in ("nearest", "mode"):
        raise ValueError(f"unknown sampling method: {method}")

    xs = range(0, image.width, size)
    ys = range(0, image.height, size)
    grid = Image.new(image.mode, (len(xs), len(ys)))
    pixels, cells = image.load(), grid.load()
    for row, top in enumerate(ys):
        bottom = min(top + size, image.height)
        for col, left in enumerate(xs):
            right = min(left + size, image.width)
            if method == "nearest":
                color = pixels[(left + right) // 2, (top + bottom) // 2]
            else:
                # Count whole colors, including alpha. Ties follow scan order.
                counts = Counter(pixels[x, y] for y in range(top, bottom)
                                 for x in range(left, right))
                color = counts.most_common(1)[0][0]
            cells[col, row] = color
    return grid


def pixelate(image, size, compact, method="average"):
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    image.info.clear()
    if size == 1:
        return image

    grid = sample_grid(image, size, method)
    if compact:
        return grid

    # Map output coordinates to cells without stretching partial blocks.
    scale = 1 / min(size, max(image.size))
    return grid.transform(image.size, Image.Transform.AFFINE,
                          (scale, 0, 0, 0, scale, 0), Image.Resampling.NEAREST)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("-b", "--block-size", type=int, default=12,
                        help="square side in pixels (default 12)")
    parser.add_argument("-o", "--output", type=Path, help="new PNG, WebP or JPEG path")
    parser.add_argument("--compact", action="store_true", help="one pixel per block")
    parser.add_argument("--method", choices=("average", "nearest", "mode"), default="average",
                        help="average color (default), center pixel, or most frequent color")
    args = parser.parse_args()
    if args.block_size < 1:
        parser.error("block size must be a positive integer")
    suffix = "" if args.method == "average" else f"-{args.method}"
    if args.compact:
        suffix += "-compact"
    output = args.output or args.input.with_name(
        f"{args.input.stem}-pixelated-{args.block_size}px{suffix}.png")
    fmt = {".png": "PNG", ".webp": "WEBP", ".jpg": "JPEG",
           ".jpeg": "JPEG"}.get(output.suffix.lower())
    if not fmt:
        parser.error("choose a .png, .webp, .jpg or .jpeg output")
    try:
        with Image.open(args.input) as source:
            if getattr(source, "n_frames", 1) != 1:
                parser.error("supply a still image or extract a single frame first")
            result = pixelate(source, args.block_size, args.compact, args.method)
        if fmt == "JPEG" and result.mode == "RGBA":
            background = Image.new("RGB", result.size, "white")
            background.paste(result, mask=result.getchannel("A"))
            result = background
        options = {"JPEG": {"quality": 95, "subsampling": 0}, "WEBP": {"lossless": True}}
        with output.open("xb") as file:
            result.save(file, format=fmt, **options.get(fmt, {}))
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))
    print(f"{output.absolute()} ({result.width} × {result.height}, {args.block_size} px blocks)")


if __name__ == "__main__":
    main()
