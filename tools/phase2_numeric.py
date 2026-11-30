"""Phase II range, precision, worst-case and timing experiments."""
import numpy as np
import cv2 as cv

from benchmark import snapshot
from generate_test_images import fixtures
from lab import metrics
from study_oracle import oracle, signed_limits


def execute(kernel, image, weights, fmt, variant="golden", **kwargs):
    return kernel.run("study", image, *weights.shape, *fmt, variant,
                      *weights.flat, **kwargs)


def gaussian(size, sigma):
    line = cv.getGaussianKernel(size, sigma).ravel()
    return np.outer(line, line)


def required(bounds):
    return next(bits for bits in range(2, 65)
                if signed_limits(bits)[0] <= bounds[0] <= bounds[1] <= signed_limits(bits)[1])


def numeric(kernel, config):
    image = fixtures(seed=config["evaluation_seed"])["mono"]
    size = config["crop_size"]
    crop = image[49:49 + size, 47:47 + size]
    kernels = {"Gaussian": gaussian(5, 1.15),
               "Laplacian": np.array([[0., 1., 0.], [1., -4., 1.], [0., 1., 0.]])}
    rows, stress, maps = [], [], {}
    for name, weights in kernels.items():
        truth, _ = kernel.run("correlate", crop, *weights.shape, *weights.flat)
        truth = np.clip(truth, 0, 1)

        def record(image, fmt, border="reflect"):
            out, evidence = execute(kernel, image, weights, fmt, border=border)
            expected, quantized, counters = oracle(image.tolist(), weights.tolist(), fmt, border)
            mismatch = np.count_nonzero(np.rint(out * (2 ** fmt[0] - 1)) != expected)
            if mismatch or evidence["study"] != counters:
                raise ValueError(f"Oracle disagreement: {name} {fmt}")
            delta = np.asarray(quantized) / 2 ** fmt[2] - weights
            return out, dict(
                kernel=name, format=fmt, samples_ms=evidence["ms"], mismatch=int(mismatch),
                codes=out.size, exact_match_percent=100.0, **counters,
                product_required=required(counters["product_range"]),
                accumulator_required=required(counters["prefix_range"]),
                coefficient_max_error=float(np.max(abs(delta))),
                coefficient_mae=float(np.mean(abs(delta))),
                coefficient_sum=float((delta + weights).sum()))

        for depth in config["input_bits"]:
            for frac in config["fractional_bits"]:
                for guard in config["coefficient_guard_bits"]:
                    for acc in config["accumulator_bits"]:
                        fmt = (depth, frac + guard, frac, 32, acc, "nearest", "tap")
                        out, row = record(crop, fmt)
                        rows.append(dict(row, **metrics(truth, out)))
                        if guard == 5 and depth == 8 and acc == 24:
                            maps[f"{name} F{frac}"] = out - truth

        # Maximum/minimum masks attain the signed bound at the center.
        patterns = {
            "maximum": np.ones(weights.shape),
            "minimum": np.zeros(weights.shape),
            "checkerboard": np.indices(weights.shape).sum(axis=0) % 2,
            "impulse": np.pad([[1.]], ((weights.shape[0] // 2,) * 2,
                                      (weights.shape[1] // 2,) * 2)),
            "positive mask": (weights > 0).astype(float),
            "negative mask": (weights < 0).astype(float),
            "rounding boundary": np.full(weights.shape, 7.5 / 4095),
            "saturation boundary": np.full(weights.shape, 2048 / 4095),
        }
        for label, fixture in patterns.items():
            for pbits, abits, rounding, policy in (
                    (32, 64, "nearest", "tap"),
                    (12, 16, "nearest", "tap"),
                    (32, 16, "nearest", "tap"),
                    (32, 16, "truncate", "tap"),
                    (32, 16, "nearest", "end")):
                fmt = (12, 17, 12, pbits, abits, rounding, policy)
                out, row = record(fixture, fmt, "zero")
                cy, cx = np.array(weights.shape) // 2
                if abits == 64 and label == "positive mask":
                    assert row["prefix_max"] == row["prefix_range"][1]
                if abits == 64 and label == "negative mask":
                    assert row["prefix_min"] == row["prefix_range"][0]
                stress.append(dict(row, fixture=label, center=float(out[cy, cx])))

    # Replay the Phase I crop and arithmetic with enhanced instrumentation.
    original = fixtures()["mono"][16:80, 16:80]
    weights = kernels["Gaussian"]
    baseline, counters = kernel.run("fixed-gaussian", original, 5, 1.15, 16, 12, 16)
    replay, data = execute(kernel, original, weights, (8, 16, 12, 32, 16, "nearest", "tap"))
    np.testing.assert_array_equal(baseline, replay)
    assert data["study"]["accumulators"] == counters["overflow"] == 77559
    return rows, stress, maps, data["study"]


def timings(kernel, config):
    rng = np.random.default_rng(config["evaluation_seed"])
    rows = []
    weights = gaussian(7, 1.4)
    for width, height in config["benchmark_resolutions"]:
        image = rng.random((height, width))
        opts = dict(reps=config["repetitions"], warmups=config["warmups"])
        truth, evidence = kernel.run("correlate", image, 7, 7, *weights.flat, **opts)
        rows.append(dict(variant="float64", width=width, height=height,
                         **snapshot(evidence["ms"], width * height)))
        for frac in (8, 12):
            fmt = (8, 16, frac, 32, 32, "nearest", "tap")
            legacy, evidence = kernel.run("fixed", image, 7, 7, 16, frac, 32,
                                         *weights.flat, **opts)
            mse = float(np.mean((legacy - truth) ** 2))
            rows.append(dict(variant="Phase I fixed", format=fmt, width=width,
                             height=height, rmse=mse ** .5,
                             **snapshot(evidence["ms"], width * height)))
            counted = None
            for variant in ("golden", "interior", "proof", "silent"):
                result, info = execute(kernel, image, weights, fmt, variant, **opts)
                np.testing.assert_array_equal(result, legacy)
                if variant == "golden":
                    counted = info["study"]
                elif variant != "silent":
                    assert counted == info["study"]
                rows.append(dict(variant=variant, format=fmt, width=width, height=height,
                                 rmse=mse ** .5, mismatches=0, compared_codes=result.size,
                                 **snapshot(info["ms"], width * height)))
    for row in rows:
        if "format" in row:
            gold = next(r for r in rows if r["width"] == row["width"]
                        and r["height"] == row["height"] and r.get("format") == row["format"]
                        and r["variant"] == "golden")
            row["speedup_vs_golden"] = gold["median_ms"] / row["median_ms"]
    return rows
