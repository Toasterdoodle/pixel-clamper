---
name: pixelate-image
description: Pixelate a whole still image locally using square blocks of a specified size. Use for a mosaic effect, retro pixelation, or a reduced image with one pixel per block.
---

# Pixelate Image

Run the bundled script with Python 3 and Pillow. Resolve the script relative to this file and use absolute image paths. If system Python lacks Pillow, try `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3`.

```sh
python3 scripts/pixelate.py "/path/photo.jpg" --block-size 12
```

Use the requested positive integer in source pixels per side. If unspecified, use 12 px. Larger blocks hide more detail. Each square gets its average color, including partial squares along the right and bottom edges.

- Default output is a full-size PNG beside the input. Use `-o PATH` for a different destination or format (.png, .webp, .jpg, .jpeg). JPEG flattens transparency onto white.
- Use `--compact` only when the user wants one output pixel per block.
- Choose a fresh output name if the destination already exists. Generate variations from the original.
- Return the output link, block size and dimensions. For sensitive information, explain that pixelation can leave details guessable.
