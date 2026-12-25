#!/usr/bin/env python3
"""Create an averaged square mosaic from a still image."""
import argparse
from pathlib import Path

from PIL import Image, ImageOps


def pixelate(image, size, compact):
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    image.info.clear()
    if size == 1:
        return image

    # Reduce handles partial edge blocks and weights color by opacity.
    grid = image.reduce((min(size, image.width), min(size, image.height)))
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
    args = parser.parse_args()
    if args.block_size < 1:
        parser.error("block size must be a positive integer")
    suffix = "-compact" if args.compact else ""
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
            result = pixelate(source, args.block_size, args.compact)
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
