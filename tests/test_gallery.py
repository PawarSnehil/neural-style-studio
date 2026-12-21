"""Check every gallery path and recompute the numbers used in the write-up."""
import json
import math
import statistics
import unittest
from itertools import product
from pathlib import Path

from PIL import Image

DOCS = Path(__file__).resolve().parents[1] / "docs"
PHOTOS = ("fuji", "harbor", "tiger")
STYLES = ("night", "wave", "sunrise", "abstract")


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = (DOCS / "runs.js").read_text(encoding="utf-8").strip()
        cls.data = json.loads(script.removeprefix("const GALLERY = ").removesuffix(";"))
        cls.runs = cls.data["runs"]

    def test_complete_grid(self):
        keys = {f"{p}-{a}-{w}" for p, a, w in product(PHOTOS, STYLES, [1.5, 35])}
        self.assertEqual(set(self.runs), keys)
        self.assertEqual(self.data["steps"], [0, 4, 12, 28, 60, 120])
        for rows in self.runs.values():
            self.assertEqual([r["step"] for r in rows], self.data["steps"])

    def test_all_inputs_and_saved_images_decode(self):
        for key in PHOTOS + STYLES:
            with Image.open(DOCS / "media" / f"{key}.jpg") as image:
                image.load()
                self.assertEqual(image.mode, "RGB")
                self.assertEqual(image.width, 800)
                if key in PHOTOS:
                    self.assertEqual(image.height, 480)
        for run, rows in self.runs.items():
            for row in rows[1:]:
                path = DOCS / "renders" / run / f"{row['step']}.webp"
                with self.subTest(path=path), Image.open(path) as image:
                    image.load()
                    self.assertEqual(image.size, (800, 480))

    def test_objective_matches_every_record(self):
        for name, rows in self.runs.items():
            weight = float(name.rsplit("-", 1)[1])
            self.assertEqual(rows[0]["content"], 0)
            self.assertLess(rows[-1]["loss"], rows[0]["loss"])
            for r in rows:
                self.assertTrue(all(math.isfinite(x) and x >= 0 for x in r.values()))
                expected = r["content"] + weight * r["style"] + 0.35 * r["variation"]
                self.assertAlmostEqual(r["loss"], expected, delta=0.00003)

    def test_paired_comparison_and_reported_medians(self):
        for p, a in product(PHOTOS, STYLES):
            subtle = self.runs[f"{p}-{a}-1.5"]
            bold = self.runs[f"{p}-{a}-35"]
            self.assertAlmostEqual(subtle[0]["style"], bold[0]["style"], places=5)
            self.assertLess(bold[-1]["style"], subtle[-1]["style"])
            self.assertGreater(bold[-1]["content"], subtle[-1]["content"])
        for weight, style, content in [(1.5, 0.0876, 0.1799), (35, 0.0114, 0.8371)]:
            sample = [rows[-1] for k, rows in self.runs.items() if k.endswith(f"-{weight}")]
            for metric, expected in [("style", style), ("content", content)]:
                self.assertEqual(round(statistics.median(r[metric] for r in sample), 4), expected)
