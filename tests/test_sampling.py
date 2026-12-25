import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "pixelate-image" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from pixelate import pixelate


class SamplingTests(unittest.TestCase):
    def test_noisy_center(self):
        block = Image.new("RGB", (3, 3), "red")
        block.putpixel((1, 1), (0, 0, 255))
        self.assertEqual(pixelate(block, 3, True).getpixel((0, 0)), (227, 0, 28))
        for method, expected in [("nearest", (0, 0, 255)), ("mode", (255, 0, 0))]:
            self.assertEqual(pixelate(block, 3, True, method).getpixel((0, 0)), expected)

    def test_integer_upscale_round_trip(self):
        sprite = Image.new("RGBA", (2, 2))
        sprite.putdata([(10, 5, 9, 0), (10, 5, 9, 112), (8, 99, 10, 255), (9, 0, 0, 1)])
        for factor in (2, 3, 4):
            large = sprite.resize((factor * 2, factor * 2), Image.Resampling.NEAREST)
            for method in ("nearest", "mode"):
                for compact, expected in [(True, sprite), (False, large)]:
                    result = pixelate(large, factor, compact, method)
                    self.assertEqual(result.size, expected.size)
                    self.assertEqual(result.tobytes(), expected.tobytes())

    def test_partial_edges_and_ties(self):
        source = Image.new("RGB", (5, 3))
        source.putdata([(i, 0, 0) for i in range(15)])
        for method, reds in [("nearest", [6, 8, 9, 11, 13, 14]),
                             ("mode", [0, 2, 4, 10, 12, 14])]:
            grid = pixelate(source, 2, True, method)
            self.assertEqual(grid.size, (3, 2))
            self.assertEqual(list(grid.getchannel("R").tobytes()), reds)
            full = pixelate(source, 2, False, method)
            for y in range(3):
                for x in range(5):
                    self.assertEqual(full.getpixel((x, y)), grid.getpixel((x // 2, y // 2)))

    def test_cli_default_and_distinct_names(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.png"
            Image.new("RGB", (24, 24), "red").save(path)
            for method in ("", "nearest", "mode"):
                args = ["--method", method] if method else []
                subprocess.run([sys.executable, str(SCRIPTS / "pixelate.py"), str(path),
                                "--compact", *args], check=True, capture_output=True)
                suffix = "-" + method if method else ""
                with Image.open(path.with_name(f"input-pixelated-12px{suffix}-compact.png")) as out:
                    self.assertEqual(out.size, (2, 2))


if __name__ == "__main__":
    unittest.main()
