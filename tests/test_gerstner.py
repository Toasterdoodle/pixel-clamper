import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "pixelate-image" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from gerstner import Regions, associate, smooth, to_lab, to_rgb
from pixelate import pixelate


class GerstnerTests(unittest.TestCase):
    def test_lab_primaries_and_round_trip(self):
        rgb = np.array([[255, 0, 0], [0, 0, 0], [255, 255, 255]], dtype=np.uint8)
        lab = to_lab(rgb)
        np.testing.assert_allclose(lab[0], [53.24, 80.09, 67.20], atol=.01)
        np.testing.assert_array_equal(to_rgb(lab, 1), rgb)

    def test_mass_constrained_association(self):
        palette = np.array([[0., 0., 0.], [3., 4., 0.]])
        p = associate(palette, palette, np.array([.25, .75]), 5.)
        np.testing.assert_allclose(p.sum(axis=1), 1)
        self.assertAlmostEqual(p[0, 0], 1 / (1 + 3 * np.exp(-1)))

    def test_positions_and_palette_affect_segmentation(self):
        positions = np.array([[[0., 0.], [10., 0.]]])
        np.testing.assert_allclose(smooth(positions)[0, :, 0], [4., 6.])
        image = Image.new("RGB", (10, 4), "red")
        image.paste("blue", (6, 0, 10, 4))
        regions = Regions(image, (2, 1))
        self.assertEqual(regions.labels[5], 1)
        regions.refine(regions.lab[[0, 9]])
        self.assertEqual(regions.labels[5], 0)

    def test_palette_growth_and_grid(self):
        source = Image.new("RGB", (13, 7), "red")
        source.paste("blue", (5, 0, 9, 7))
        source.paste("lime", (9, 0, 13, 7))
        for k in (1, 2, 3):
            small = pixelate(source, 3, True, "gerstner", colors=k)
            full = pixelate(source, 3, False, "gerstner", colors=k)
            self.assertEqual(small.size, (5, 3))
            self.assertEqual(len(small.getcolors()), k)
            expanded = small.resize((15, 9), Image.Resampling.NEAREST)
            self.assertEqual(full.tobytes(), expanded.crop((0, 0, 13, 7)).tobytes())

    def test_one_cell_and_transparency(self):
        source = Image.new("RGBA", (1, 4), (255, 0, 0, 0))
        self.assertIsNone(pixelate(source, 1, True, "gerstner").getbbox())
        source.putpixel((0, 0), (0, 255, 0, 255))
        small = pixelate(source, 10, True, "gerstner", saturation=1)
        self.assertEqual(small.getpixel((0, 0)), (0, 255, 0, 64))

    def test_cli_resolution_and_options(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.png"
            Image.new("RGB", (10, 20), "red").save(path)
            cmd = [sys.executable, "-B", str(SCRIPTS / "pixelate.py"), str(path)]
            subprocess.run(cmd + ["--method", "gerstner"], capture_output=True, check=True)
            self.assertTrue(path.with_name("test-pixelated-12px-gerstner-32c.png").is_file())
            subprocess.run(cmd + ["--method", "gerstner", "--colors", "3", "--long-side",
                                   "8", "--compact", "--saturation", "0"],
                           capture_output=True, check=True)
            with Image.open(path.with_name("test-pixelated-side8-gerstner-3c-compact.png")) as out:
                self.assertEqual(out.size, (4, 8))
                self.assertEqual(len(set(out.getpixel((0, 0)))), 1)
            for flags in [["--colors", "3"], ["--method", "gerstner", "--colors", "0"],
                          ["--method", "gerstner", "--long-side", "0"]]:
                self.assertEqual(subprocess.run(cmd + flags, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
