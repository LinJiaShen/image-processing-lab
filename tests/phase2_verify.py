"""Numerical and ISP assertions for Phase II."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from lab import Kernel, linearize, srgb
from study_oracle import oracle

KERNEL = Kernel(sys.argv.pop(1))


def run(image, weights, fmt, variant="golden", **kwargs):
    return KERNEL.run("study", image, *weights.shape, *fmt, variant,
                      *weights.flat, **kwargs)


class PhaseTwo(unittest.TestCase):
    def test_fixed(self):
        rng = np.random.default_rng(42)
        for image in (rng.random((2, 3)), rng.random((7, 9))):
            for border in ("zero", "replicate", "reflect"):
                for weights in (np.array([[2., 3., -2.]]),
                                np.array([[0., 1., 0.], [1., -4., 1.], [0., 1., 0.]])):
                    for fmt in ((8, 6, 2, 8, 10, "nearest", "tap"),
                                (10, 8, 4, 64, 12, "truncate", "end"),
                                (12, 24, 16, 64, 64, "nearest", "tap")):
                        expected, _, stats = oracle(image.tolist(), weights.tolist(), fmt, border)
                        for variant in ("golden", "interior", "proof", "silent"):
                            actual, evidence = run(image, weights, fmt, variant, border=border)
                            np.testing.assert_array_equal(np.rint(actual * (2 ** fmt[0] - 1)), expected)
                            if variant != "silent":
                                self.assertEqual(evidence["study"], stats)

    def test_bounds(self):
        weights = np.array([[2., 2., -1.5]])
        size = (1, 3)
        fmt = (8, 8, 1, 64, 11, "nearest", "tap")
        _, clipped = run(np.ones(size), weights, fmt, border="zero")
        self.assertGreater(clipped["study"]["accumulators"], 0)
        end = (*fmt[:-1], "end")
        y, _ = run(np.ones(size), weights, fmt, border="zero")
        z, _ = run(np.ones(size), weights, end, border="zero")
        self.assertLess(y[0, 1], z[0, 1])
        for bad in ((7, *fmt[1:]), (*fmt[:3], 65, *fmt[4:]), (*fmt[:4], 1, *fmt[5:])):
            with self.assertRaises(ValueError):
                run(np.ones(size), weights, bad)
        tie = np.array([[1 / 255, 3 / 255]])
        y, _ = run(tie, np.array([[.5]]), (8, 4, 1, 16, 16, "nearest", "tap"))
        np.testing.assert_array_equal(np.rint(y * 255), [[1, 2]])

    def test_stream(self):
        rng = np.random.default_rng(151)
        for shape in ((1, 1), (2, 4), (6, 8), (13, 15)):
            for kh, kw in ((1, 1), (3, 3), (7, 5)):
                image = rng.normal(size=shape)
                weights = rng.normal(size=(kh, kw))
                for border in ("zero", "replicate", "reflect"):
                    args = (kh, kw, *weights.flat)
                    expected, _ = KERNEL.run("correlate", image, *args, border=border)
                    actual, _ = KERNEL.run("stream", image, *args, border=border)
                    np.testing.assert_array_equal(actual, expected)

    def test_transfer_and_isolation(self):
        np.testing.assert_allclose(srgb(np.array([0., .001, .18, 1.])),
                                   [0., .01292, .4613561295, 1.], atol=1e-10)
        ramp = np.linspace(0, 1, 1001)
        np.testing.assert_allclose(linearize(srgb(ramp)), ramp, atol=1e-12)
        raw = np.tile([[64., 1064.], [1064., 2064.]], (3, 3))
        normalized, _ = KERNEL.run("black", raw, 64, 2064)
        rgb, _ = KERNEL.run("bilinear", normalized, "RGGB")
        np.testing.assert_array_equal(rgb, np.broadcast_to([0., .5, 1.], rgb.shape))
        gamma, _ = KERNEL.run("gamma", rgb, .5)
        np.testing.assert_allclose(gamma, np.sqrt(rgb))


if __name__ == "__main__":
    unittest.main()
