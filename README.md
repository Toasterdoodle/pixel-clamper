# Pixel Clamper

Turn a still image into a mosaic with the `$pixelate-image` Codex skill. Choose a block size in pixels and the script fills each square with its average color. Processing runs locally and leaves the original file untouched.

## Before and after

| Original | 4 px blocks |
| :---: | :---: |
| ![Sunset over a mountain lake framed by pine trees](docs/examples/sunset.png) | ![At 4 px, the trees and reflections still show fine detail](docs/examples/sunset-pixelated-4px.png) |
| **12 px blocks · default** | **32 px blocks** |
| ![At 12 px, the sun and mountains have stepped outlines](docs/examples/sunset-pixelated-12px.png) | ![At 32 px, the landscape becomes an abstract grid of colors](docs/examples/sunset-pixelated-32px.png) |

All four images are 576 × 384 pixels. At 12 px per block, the scene has 48 blocks across. At 32 px, it has just 18. For a similar look on a larger photo, increase the block size in proportion to the width.

## Install in Codex

1. Paste this prompt into Codex.

   > Use $skill-installer with the Git method (`--method git`) to install https://github.com/Toasterdoodle/pixel-clamper/tree/main/pixelate-image

2. Restart Codex to load the skill.
3. Attach a still image or give Codex a local file path and try one of the prompts below.

The script requires Python 3 with Pillow 11 or newer. If your Python environment already has Pillow, you can check its version with `python3 -c "import PIL; print(PIL.__version__)"`. If needed, follow the virtual environment setup below and tell Codex to use that environment's Python.

## Use it in Codex

- **Quick start** — “$pixelate-image Pixelate this photo with 12 px blocks.”
- **Compare sizes** — “$pixelate-image Make three PNGs from sunset.png using 4, 12, and 32 px blocks.”
- **Make a sprite** — “$pixelate-image Use 12 px blocks and export one pixel per block as sprite.png.”

By default, the script saves a full-size PNG beside the source, such as `sunset-pixelated-12px.png`. It refuses to overwrite existing files.

## Run from the command line

You can also use the script directly. On macOS or Linux, clone the repository and set up a Python environment.

```sh
git clone https://github.com/Toasterdoodle/pixel-clamper.git
cd pixel-clamper
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "Pillow>=11"
```

Recreate the 12 px example from the included illustration.

```sh
python pixelate-image/scripts/pixelate.py docs/examples/sunset.png --block-size 12 -o mosaic.png
```

Export the same grid as a **48 × 32** sprite.

```sh
python pixelate-image/scripts/pixelate.py docs/examples/sunset.png -b 12 --compact -o sprite.png
```

| Option | Effect |
| --- | --- |
| `-b`, `--block-size` | Square side length in source pixels. Accepts positive integers and defaults to 12. |
| `-o`, `--output` | Choose a new PNG, WebP, or JPEG path. PNG and WebP support transparency. JPEG uses a white background. |
| `--compact` | Save one pixel per block, including partial blocks at the right and bottom edges. |

Pixelation can leave sensitive details guessable. Use opaque redaction for information that must stay private.
