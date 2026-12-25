#!/usr/bin/env python3
"""Sample square blocks of a still image as a mosaic or compact grid."""
import argparse
import math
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


def pixelate(image, size, compact, method="average", *, colors=32, saturation=1.1,
             long_side=None):
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    image.info.clear()
    if method == "gerstner":
        try:
            from gerstner import abstract
        except ModuleNotFoundError as error:
            if error.name != "numpy":
                raise
            raise ValueError("Gerstner sampling requires NumPy. Run python -m pip install numpy") from error
        if long_side is not None:
            if not 1 <= long_side <= max(image.size):
                raise ValueError("long side must be between 1 and the longest input dimension")
            dims = tuple(max(1, round(d * long_side / max(image.size))) for d in image.size)
        else:
            dims = tuple((d + size - 1) // size for d in image.size)
        grid = abstract(image, dims, colors, saturation)
        if long_side is not None and not compact:
            return grid.resize(image.size, Image.Resampling.NEAREST)
    elif size == 1:
        return image
    else:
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
    resolution = parser.add_mutually_exclusive_group()
    resolution.add_argument("-b", "--block-size", type=int, default=12,
                            help="square side in pixels (default 12)")
    resolution.add_argument("--long-side", type=int, help="Gerstner grid's longest side in pixels")
    parser.add_argument("-o", "--output", type=Path, help="new PNG, WebP or JPEG path")
    parser.add_argument("--compact", action="store_true", help="one pixel per block")
    parser.add_argument("--method", choices=("average", "nearest", "mode", "gerstner"),
                        default="average", help="sampling method (default average)")
    parser.add_argument("--colors", type=int, help="Gerstner palette limit (default 32)")
    parser.add_argument("--saturation", type=float, help="Gerstner Lab chroma multiplier (default 1.1)")
    args = parser.parse_args()
    if args.block_size < 1:
        parser.error("block size must be a positive integer")
    if args.method != "gerstner" and any(x is not None for x in
                                        (args.long_side, args.colors, args.saturation)):
        parser.error("--long-side, --colors and --saturation require --method gerstner")
    if args.colors is None:
        args.colors = 32
    if args.saturation is None:
        args.saturation = 1.1
    if args.colors < 1 or args.colors > 256:
        parser.error("colors must be between 1 and 256")
    if not math.isfinite(args.saturation) or not 0 <= args.saturation <= 10:
        parser.error("saturation must be between 0 and 10")
    scale = f"{args.block_size}px" if args.long_side is None else f"side{args.long_side}"
    suffix = "" if args.method == "average" else f"-{args.method}"
    if args.method == "gerstner":
        suffix += f"-{args.colors}c"
    if args.compact:
        suffix += "-compact"
    output = args.output or args.input.with_name(
        f"{args.input.stem}-pixelated-{scale}{suffix}.png")
    fmt = {".png": "PNG", ".webp": "WEBP", ".jpg": "JPEG",
           ".jpeg": "JPEG"}.get(output.suffix.lower())
    if not fmt:
        parser.error("choose a .png, .webp, .jpg or .jpeg output")
    try:
        with Image.open(args.input) as source:
            if getattr(source, "n_frames", 1) != 1:
                parser.error("supply a still image or extract a single frame first")
            result = pixelate(source, args.block_size, args.compact, args.method,
                              colors=args.colors, saturation=args.saturation, long_side=args.long_side)
        if fmt == "JPEG" and result.mode == "RGBA":
            background = Image.new("RGB", result.size, "white")
            background.paste(result, mask=result.getchannel("A"))
            result = background
        options = {"JPEG": {"quality": 95, "subsampling": 0}, "WEBP": {"lossless": True}}
        with output.open("xb") as file:
            result.save(file, format=fmt, **options.get(fmt, {}))
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))
    print(f"{output.absolute()} ({result.width} × {result.height}, {args.method}, {scale})")


if __name__ == "__main__":
    main()
