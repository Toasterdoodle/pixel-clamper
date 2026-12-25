---
name: pixelate-image
description: Pixelate a whole still image locally using square blocks of a specified size. Use for Gerstner pixelated abstraction, limited-palette pixel art, mosaics, palette-preserving downsampling, or restoring integer-upscaled pixel art to its native grid.
---

# Pixelate Image

Run the bundled script with Python 3 and Pillow 11+. Resolve the script relative to this file and use absolute image paths. If system Python lacks Pillow, try `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3`.

```sh
python3 scripts/pixelate.py "/path/photo.jpg" --block-size 12
```

Use the requested positive integer in source pixels per side. If unspecified, use 12 px. Larger blocks hide more detail. The three fixed-grid methods sample partial squares at the right and bottom edges separately.

- Use `--method average` (default) for ordinary mosaics. It can introduce new colors.
- For an aligned N× pixel-replicated upscale, use `--method nearest --block-size N --compact` to recover the original grid. This samples each block's center. If the factor is unknown, establish it before claiming exact recovery.
- Use `--method mode` for noisy blocks with repeated colors. It selects the most frequent exact color including alpha, breaking ties in reading order.
- Prefer PNG for palette preservation. Nearest and mode select existing colors, but JPEG encoding can introduce new ones.

## Gerstner pixelated abstraction

For adaptive pixel art from a photo or illustration, use `--method gerstner` with NumPy and Pillow. This implements the automated method in [Timothy Gerstner’s thesis, Chapter 4](https://cragl.cs.gmu.edu/pixelate/gerstner_thesis.pdf). It learns new colors and adjusts region boundaries. Use nearest for exact pixel recovery.

```sh
python3 scripts/pixelate.py "/path/photo.jpg" --method gerstner --long-side 48 --colors 32 --compact
```

- Use `--long-side` for an aspect-preserving target grid or `--block-size` for a block scale. Choose one. The default is 12 px blocks.
- `--colors` is an upper bound from 1 to 256 (default 32). `--saturation` scales Lab chroma (default 1.1, neutral 1). Use PNG for the limited palette. Report the palette limit with the result.
- Use `--compact` for a native sprite. Omit it for a full-resolution preview. Large sources and dense grids take more time and memory.

## Output

- Default output is a full-size PNG beside the input. Use `-o PATH` for a different destination or format (.png, .webp, .jpg, .jpeg). JPEG flattens transparency onto white.
- Use `--compact` for one output pixel per block. Omit it for a full-size mosaic.
- Choose a fresh output name if the destination already exists. Generate variations from the original.
- Return the output link, method, block size and dimensions. For sensitive information, explain that pixelation can leave details guessable.
