"""Numerical checks on tiny tensors. No network, GPU or pretrained weights."""
import tempfile
import unittest
from pathlib import Path

import torch
from PIL import Image
from torch import nn

from transfer import (as_image, gram, load_features, optimize, read_rgb,
                      relative_error, variation)


class FeatureTests(unittest.TestCase):
    def test_gram_is_per_sample_and_averages_over_pixels(self):
        x = torch.tensor([[[[1., 3.]], [[2., 4.]]]])
        double = torch.cat([x, x * 2])
        expected = torch.tensor([[5., 7.], [7., 10.]])
        torch.testing.assert_close(gram(double), torch.stack([expected, 4 * expected]))

    def test_permuting_pixels_preserves_style_but_changes_content(self):
        x = torch.arange(24.).reshape(1, 3, 2, 4)
        shuffled = x.flip(-1)
        torch.testing.assert_close(gram(x), gram(shuffled))
        self.assertGreater(relative_error(x, shuffled).item(), 0)

    def test_identical_and_zero_targets_are_finite(self):
        zeros = torch.zeros(1, 3, 2, 2)
        self.assertEqual(relative_error(zeros, zeros).item(), 0)
        self.assertTrue(torch.isfinite(relative_error(zeros + 1, zeros)))

    def test_variation_detects_both_axes(self):
        x = torch.zeros(1, 3, 2, 3)
        self.assertEqual(variation(x).item(), 0)
        x[:, :, 0] = 1
        self.assertEqual(variation(x).item(), 0.5)
        self.assertEqual(variation(x.transpose(2, 3)).item(), 0.5)

    def test_rgb_and_aspect_ratio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gray.png"
            Image.new("L", (30, 20), 128).save(path)
            data = read_rgb(path, "cpu", 60)
            self.assertEqual(tuple(data.shape), (1, 3, 40, 60))
            self.assertEqual(as_image(data).getpixel((0, 0)), (128, 128, 128))

    def test_wrong_model_file_rejected_before_deserialization(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "weights.pth"
            path.write_bytes(b"not the official model")
            with self.assertRaises(ValueError):
                load_features("cpu", path)

    def test_optimizer_updates_only_the_generated_pixels(self):
        # Keep the same feature tap indices but use identities for a quick CPU test.
        model = nn.Sequential(*[nn.Identity() for _ in range(30)])
        photo = torch.full((1, 3, 6, 8), 0.6)
        art = torch.full((1, 3, 5, 7), 0.8)
        frames = list(optimize(model, photo, art, 35, 8, (0, 4, 8)))
        self.assertEqual([r["step"] for r, _ in frames], [0, 4, 8])
        self.assertEqual(frames[0][0]["content"], 0)
        torch.testing.assert_close(frames[0][1], photo)
        self.assertTrue(torch.all(photo == 0.6))
        self.assertTrue(torch.all(art == 0.8))
        self.assertLess(frames[-1][0]["style"], frames[0][0]["style"])
        for _, frame in frames:
            self.assertTrue(torch.all((0 <= frame) & (frame <= 1)))
            self.assertFalse(frame.requires_grad)

    def test_invalid_weight_steps_and_checkpoints(self):
        for weight, steps, points in [(0, 1, [0]), (2, 0, [0]), (1, 2, [3])]:
            with self.subTest(weight=weight, steps=steps), self.assertRaises(ValueError):
                next(optimize(None, None, None, weight, steps, points))
