"""Analytic, OpenCV, integer-model, and end-to-end regression checks."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from generate_test_images import fixtures
from integer_oracle import reference
from lab import Kernel, pipeline, sensor

KERNEL = Kernel(sys.argv.pop(1))


class Verification(unittest.TestCase):
    def close(self, op, image, expected, *params, **kwargs):
        actual, _ = KERNEL.run(op, image, *params, **kwargs)
        np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12)

    def test_analytic(self):
        a = np.arange(1, 7, dtype=float).reshape(2, 3)
        self.close("correlate", a, a, 1, 1, 1)
        self.close("correlate", a, -2 * a, 1, 1, -2)
        self.close("correlate", a, [[2, 3, 0], [5, 6, 0]], 1, 3, 0, 0, 1,
                   border="zero")
        self.close("correlate", a, [[2, 3, 3], [5, 6, 6]], 1, 3, 0, 0, 1,
                   border="reflect")
        self.close("correlate", a, [[3, 3, 3], [6, 6, 6]], 1, 5, 0, 0, 0, 0, 1,
                   border="replicate")
        self.close("gaussian", np.ones((2, 3)), np.ones((2, 3)), 11, 2)
        self.close("median", np.pad([[1.0]], 1), np.zeros((3, 3)), 3)
        self.close("sobel-x", a, [[4, 8, 4], [4, 8, 4]])
        self.close("sobel-y", a, np.full((2, 3), 12))
        self.close("gradient", a, np.hypot([[4, 8, 4], [4, 8, 4]], 12))
        self.close("laplacian", a, [[4, 3, 2], [-2, -3, -4]])
        self.close("black", [[0, 64, 96, 128, 200]], [[0, 0, .5, 1, 1]], 64, 128)
        self.close("gamma", [[-1, .25, 2]], [[0, .5, 1]], .5)
        self.close("gamma-lut", [[0, .25, .5, 1]], [[0, .5 ** .5, .5 ** .5, 1]], .5, 3)
        self.close("gray-world", np.zeros((2, 2, 3)), np.zeros((2, 2, 3)))
        color = np.broadcast_to([.2, .4, .6], (5, 7, 3))
        self.close("gray-world", color, np.full_like(color, .4))
        self.close("white-patch", color, np.ones_like(color))
        self.close("matrix", color, color[..., ::-1], 0, 0, 1, 0, 1, 0, 1, 0, 0)
        for pattern, tile in {
                "RGGB": [[.2, .4], [.4, .6]], "BGGR": [[.6, .4], [.4, .2]],
                "GRBG": [[.4, .2], [.6, .4]], "GBRG": [[.4, .6], [.2, .4]]}.items():
            expected = np.tile(tile, (3, 4))[:5, :7]
            self.close("mosaic", color, expected, pattern)
            for op in ("bilinear", "nearest"):
                self.close(op, expected, color, pattern)

    def test_opencv(self):
        rng = np.random.default_rng(45)
        a = rng.random((23, 27, 3))
        weights = rng.normal(size=(3, 5))
        for border, cv_border in (("zero", cv.BORDER_CONSTANT),
                                  ("reflect", cv.BORDER_REFLECT),
                                  ("replicate", cv.BORDER_REPLICATE)):
            expected = cv.filter2D(a, -1, weights, borderType=cv_border)
            self.close("correlate", a, expected, 3, 5, *weights.flat, border=border)
            expected = cv.GaussianBlur(a, (7, 7), 1.3, borderType=cv_border)
            self.close("gaussian", a, expected, 7, 1.3, border=border)
            self.close("separable", a, expected, 7, 1.3, border=border)
        for pattern in ("RGGB", "BGGR", "GRBG", "GBRG"):
            codes = rng.integers(0, 4096, (27, 31), dtype=np.uint16)
            cv_rgb = cv.demosaicing(codes, getattr(cv, f"COLOR_Bayer{pattern}2RGB"))
            actual, _ = KERNEL.run("bilinear", codes, pattern)
            self.assertLessEqual(np.max(abs(actual[1:-1, 1:-1] -
                                            cv_rgb[1:-1, 1:-1])), .5)

    def test_integer(self):
        rng = np.random.default_rng(87)
        images = [np.array([[0., 1 / 255, 3 / 255, 1.]]), rng.random((11, 13))]
        weights = [np.array([[.5]]), np.array([[-.5]]),
                   np.array([[2., -1., .5], [.5, -2., 1.], [1., .5, -.25]])]
        for a in images:
            for w in weights:
                for border in ("zero", "reflect", "replicate"):
                    for bits, frac, acc in ((4, 3, 8), (12, 8, 16), (20, 16, 32)):
                        expected, _, counters = reference(a.tolist(), w.tolist(),
                                                           bits, frac, acc, border)
                        result, evidence = KERNEL.run("fixed", a, *w.shape,
                                                      bits, frac, acc, *w.flat,
                                                      border=border)
                        np.testing.assert_array_equal(np.rint(result * 255), expected)
                        self.assertEqual({k: evidence[k] for k in counters}, counters)
        g = cv.getGaussianKernel(5, 1.15).ravel()
        a = images[-1]
        expected, _, _ = reference(a.tolist(), np.outer(g, g).tolist(),
                                   18, 14, 32, "reflect")
        self.close("fixed-gaussian", a, np.asarray(expected) / 255, 5, 1.15, 18, 14, 32)

    def test_integration(self):
        rgb = fixtures(25)["scene"]
        raw1, peak = sensor(KERNEL, rgb)
        raw2, _ = sensor(KERNEL, rgb)
        np.testing.assert_array_equal(raw1, raw2)
        stages = pipeline(KERNEL, raw1, peak=peak)
        np.testing.assert_array_equal(stages["Output RGB"],
                                      pipeline(KERNEL, raw2, peak=peak)["Output RGB"])
        self.assertEqual(stages["Output RGB"].shape, rgb.shape)
        self.assertEqual(len(pipeline(KERNEL, raw1, peak=peak,
                                      blc=False, demosaic=None)), 1)
        for op, data, params in (
                ("correlate", [[0]], (2, 1, 1, 1)),
                ("gaussian", [[0]], (3, 0)),
                ("gamma", [[0]], (0,)),
                ("black", [[0]], (10, 9)),
                ("mosaic", rgb, ("RRGB",)),
                ("nearest", [[0]], ("RGGB",)),
                ("box", [[np.nan]], (3,)),
                ("box", np.empty((0, 2)), (3,))):
            with self.assertRaises(ValueError):
                KERNEL.run(op, data, *params)
        with self.assertRaises(ValueError):
            sensor(KERNEL, rgb, bits=17)
        with tempfile.TemporaryDirectory() as tmp:
            tools = Path(__file__).resolve().parents[1] / "tools"
            subprocess.run([sys.executable, str(tools / "generate_test_images.py"),
                            tmp], check=True)
            args = [sys.executable, str(tools / "lab.py"), "--kernel",
                    KERNEL.executable, "isp", str(Path(tmp) / "scene.png")]
            for i in range(2):
                subprocess.run([*args, str(Path(tmp) / f"out{i}.png"), "--metrics",
                                str(Path(tmp) / "metrics.json")], check=True)
            self.assertEqual((Path(tmp) / "out0.png").read_bytes(),
                             (Path(tmp) / "out1.png").read_bytes())
            self.assertIn("Output RGB", json.loads(
                (Path(tmp) / "metrics.json").read_text())["stages"])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], f"Verification.test_{sys.argv[1]}"])


