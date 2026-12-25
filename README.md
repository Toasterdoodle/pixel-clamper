# Pixel Clamper

The `$pixelate-image` Codex skill processes still images. Choose a block size and sampling method to make a mosaic or recover the native grid of an upscaled sprite. Processing runs locally and leaves the original file untouched.

## Before and after

| Original | 4 px blocks |
| :---: | :---: |
| ![Sunset over a mountain lake framed by pine trees](docs/examples/sunset.png) | ![At 4 px, the trees and reflections still show fine detail](docs/examples/sunset-pixelated-4px.png) |
| **12 px blocks · default** | **32 px blocks** |
| ![At 12 px, the sun and mountains have stepped outlines](docs/examples/sunset-pixelated-12px.png) | ![At 32 px, the landscape becomes an abstract grid of colors](docs/examples/sunset-pixelated-32px.png) |

The examples use the default `average` method. All four images are 576 × 384 pixels. At 12 px per block, the scene has 48 blocks across. At 32 px, it has just 18. For a similar look on a larger photo, increase the block size in proportion to the width.

## Choose a sampling method

| Method | How each block gets its color | Best for |
| --- | --- | --- |
| `average` (default) | Blends the colors, weighting them by opacity | Photos and smooth mosaics |
| `nearest` | Picks the center pixel, favoring the lower right for even dimensions | Reversing an integer upscale |
| `mode` | Picks the most frequent exact color, including alpha. Ties go to the first color encountered in reading order. | Pixel art with stray pixels |

### Same sprite, three sampling methods

Each method samples the same 288 × 288 mushroom sprite in **12 × 12 px blocks**. All three outputs show the resulting 24 × 24 grid at the original image size.

| Original | `average` | `nearest` | `mode` |
| :---: | :---: | :---: | :---: |
| ![Red mushroom with a speckled cap under tiny stars](docs/examples/mushroom.png) | ![Blended cap shading and dim stars](docs/examples/mushroom-average.png) | ![Bright square stars and white highlights in the eyes](docs/examples/mushroom-nearest.png) | ![Solid bands of cap color and only four yellow stars](docs/examples/mushroom-mode.png) |

Look at the tiny stars. `average` blends them into the dark sky. `nearest` turns each star at a block’s center into a bright square. `mode` keeps only the four larger stars where yellow covers most of the block.

**To recover a 4× upscale**, use 4 px blocks, `nearest`, and `--compact`. A 128 × 128 image becomes 32 × 32. Exact recovery requires an aligned grid where each original pixel was copied into a solid 4 × 4 square. If the upscale was smoothed or saved as JPEG, the original colors may already be lost.

Use PNG to keep sampled colors intact. Both `nearest` and `mode` select existing colors. JPEG compression can introduce new ones.

## Gerstner pixelated abstraction

Use `--method gerstner` to turn a photo or illustration into pixel art with a limited palette. The algorithm adjusts the boundaries of the regions it samples as it learns the colors. It can create new colors, so use `nearest` for exact sprite recovery.

### Gerstner palette comparison

Only the palette limit changes here. All five previews use the [same sunset](docs/examples/sunset.png), **12 px blocks** (a 48 × 32 grid), and 1.1× saturation.

| 4 colors | 8 colors | 16 colors | 32 colors | 64 colors · default |
| :---: | :---: | :---: | :---: | :---: |
| ![Four-color sunset with broad silhouettes](docs/examples/sunset-gerstner-4c.png) | ![Eight-color sunset with separate mountain layers](docs/examples/sunset-gerstner-8c.png) | ![Sixteen-color sunset with bands of light on the lake](docs/examples/sunset-gerstner-16c.png) | ![Sunset with a 32-color limit and finer shading in the sky and water](docs/examples/sunset-gerstner-32c.png) | ![Sunset with a 64-color limit and subtle shading in the mountains and lake](docs/examples/sunset-gerstner-64c.png) |

The palette limit is a maximum. This sunset uses 30 distinct RGB colors at the 32-color setting and 56 at the 64-color setting. Look at the reflection below the sun. As the palette grows, more shades separate the bright water from the shoreline. Some edges also move because Gerstner optimizes the regions and the palette together.

> $pixelate-image Use Gerstner on sunset.png with 12 px blocks. Make five PNGs with palette limits of 4, 8, 16, 32, and 64 colors.

To reproduce the comparison from the repository root, run the following commands. Add `--compact` to export 48 × 32 sprites.

```sh
python -m pip install numpy
for colors in 4 8 16 32 64; do
  python pixelate-image/scripts/pixelate.py docs/examples/sunset.png \
    --method gerstner --block-size 12 --colors "$colors" -o "sunset-${colors}c.png"
done
```

| Gerstner option | Effect |
| --- | --- |
| `--long-side` | Set the longer grid dimension and round the shorter one to preserve aspect ratio. Use this in place of `--block-size`. |
| `--colors` | Limit the RGB palette to 1–256 colors. The default is **64**. Some images use fewer colors. |
| `--saturation` | Multiply Lab chroma by 0–10. The default is 1.1. Use 1 for no boost or 0 for grayscale. |

This iterative method uses more time and memory than fixed-grid sampling. Start with a modest source image and a grid around 48 pixels across. The RGB limit applies before file encoding. Alpha is averaged separately, so a transparent PNG can have more distinct RGBA values.

<details>
<summary>Algorithm and implementation choices</summary>

This is an independent implementation of Chapter 4 of Timothy Gerstner’s [*Pixelated Abstraction* (Rutgers, 2013)](https://cragl.cs.gmu.edu/pixelate/gerstner_thesis.pdf). It alternates modified SLIC segmentation with mass-constrained deterministic annealing in CIELAB. Each region uses its current palette color for segmentation. The algorithm smooths positions toward four neighbors by 40%, filters region colors bilaterally, and splits palette entries along principal axes as the temperature falls. It cools by a factor of 0.7 to a final temperature of 1.

Implementation choices include a local 3 × 3 candidate grid, spatial weight 10, a 3 × 3 bilateral filter with spatial and color standard deviations of 1 and 10, and a 40-iteration limit per temperature. Paired colors start at ±0.4 Lab units, split above 1 unit of separation, and converge below 0.05 total palette movement. Transparent inputs use opacity-weighted colors. The interactive tools in Chapter 6 are outside this automated mode.

</details>

## Install in Codex

1. Paste this prompt into Codex.

   > Use $skill-installer with the Git method (`--method git`) to install https://github.com/Toasterdoodle/pixel-clamper/tree/main/pixelate-image

2. Restart Codex to load the skill.
3. Attach a still image or give Codex a local file path and try one of the prompts below.

The script requires Python 3 with Pillow 11 or newer. Gerstner also requires NumPy. If your Python environment already has Pillow, you can check its version with `python3 -c "import PIL; print(PIL.__version__)"`. If needed, follow the virtual environment setup below and tell Codex to use that environment's Python.

## Use it in Codex

- **Quick start** — “$pixelate-image Pixelate this photo with 12 px blocks.”
- **Compare sizes** — “$pixelate-image Make three PNGs from sunset.png using 4, 12, and 32 px blocks.”
- **Restore pixel art** — “$pixelate-image Undo the 4× upscale of hero.png using nearest neighbor. Save the native grid as hero-original.png.”
- **Clean up stray pixels** — “$pixelate-image Use mode sampling on 3 × 3 blocks of noisy.png and save one pixel per block.”
- **Make a sprite** — “$pixelate-image Use 12 px blocks and export one pixel per block as sprite.png.”

By default, the script saves a full-size PNG beside the source, such as `sunset-pixelated-12px.png`. It refuses to overwrite existing files.

## Run from the command line

You can also use the script directly. On macOS or Linux, clone the repository and set up a Python environment.

```sh
git clone https://github.com/Toasterdoodle/pixel-clamper.git
cd pixel-clamper
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "Pillow>=11" numpy
```

Recreate the 12 px example from the included illustration.

```sh
python pixelate-image/scripts/pixelate.py docs/examples/sunset.png --method average --block-size 12 -o mosaic.png
```

Export the same grid as a **48 × 32** sprite.

```sh
python pixelate-image/scripts/pixelate.py docs/examples/sunset.png -b 12 --compact -o sprite.png
```

For your own upscaled sprites, substitute your filenames and scale factors below.

```sh
# Restore a clean 4× upscale.
python pixelate-image/scripts/pixelate.py hero.png -b 4 --method nearest --compact -o hero-original.png

# Reduce a noisy 3× upscale using the most common color in each block.
python pixelate-image/scripts/pixelate.py noisy.png -b 3 --method mode --compact -o cleaned.png
```

Omit `--compact` to keep the full image dimensions with any method. When you omit `-o`, non-default methods get distinct filenames such as `hero-pixelated-4px-nearest-compact.png`.

| Option | Effect |
| --- | --- |
| `--method` | Choose `average` (default), `nearest`, `mode`, or `gerstner`. |
| `-b`, `--block-size` | Square side length in source pixels. Accepts positive integers and defaults to 12. |
| `-o`, `--output` | Choose a new PNG, WebP, or JPEG path. PNG and WebP support transparency. JPEG uses a white background. |
| `--compact` | Save one pixel per grid cell. Fixed-grid methods include partial edge blocks. |

Pixelation can leave sensitive details guessable. Use opaque redaction for information that must stay private.
