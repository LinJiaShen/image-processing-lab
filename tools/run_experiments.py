"""Run controlled experiments, save raw evidence, and render figures."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from benchmark import benchmark
from generate_test_images import fixtures
from integer_oracle import reference
from lab import Kernel, linearize, load_image, metrics, pipeline, sensor, srgb
from plot_results import figures

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = ("RGGB", "BGGR", "GRBG", "GBRG")


def noise_study(kernel, config):
    rows, gallery, selection = [], {}, {}
    for split, seed in (("development", config["development_seed"]),
                        ("evaluation", config["evaluation_seed"])):
        data = fixtures(config["size"], seed)
        clean = data["mono"]
        edge = np.hypot(*np.gradient(clean)) > 0.025
        rng = np.random.default_rng(seed)
        for kind, levels in config["noise_levels"].items():
            for level in levels:
                if kind == "gaussian":
                    noisy = np.clip(clean + rng.normal(0, level, clean.shape), 0, 1)
                else:
                    draw = rng.random(clean.shape)
                    noisy = np.where(draw < level / 2, 0,
                                     np.where(draw > 1 - level / 2, 1, clean))
                runs = [("Noisy", 0, noisy, [])]
                for operation in ("box", "separable", "median"):
                    key = (kind, level, operation)
                    sizes = config["windows"] if split == "development" else [selection[key]]
                    for size in sizes:
                        params = (size, size / 5) if operation == "separable" else (size,)
                        result, evidence = kernel.run(operation, noisy, *params)
                        runs.append((operation, size, result, evidence["ms"]))
                subset = []
                for name, size, result, samples in runs:
                    quality = metrics(clean, result)
                    item = dict(split=split, noise=kind, level=level, algorithm=name,
                                window=size, samples_ms=samples,
                                edge_mae=float(np.mean(abs(result[edge] - clean[edge]))),
                                **quality)
                    subset.append(item)
                    if split == "evaluation" and kind == "impulse" and level == levels[1]:
                        gallery[name] = result
                rows.extend(subset)
                if split == "development":
                    for op in ("box", "separable", "median"):
                        selection[kind, level, op] = min(
                            (row for row in subset if row["algorithm"] == op),
                            key=lambda row: row["mse"])["window"]
                if split == "evaluation" and kind == "impulse":
                    gallery["Clean"] = clean
    return rows, gallery


def bayer_study(kernel, rgb, seed):
    rows, images = [], {}
    for pattern in PATTERNS:
        raw, peak = sensor(kernel, rgb, pattern=pattern, black=0,
                           gains=(1, 1, 1), read_noise=0, shot=0, seed=seed)
        normalized = raw / peak
        cv_samples = []
        import time
        for _ in range(5):
            codes = raw.astype(np.uint16)
            start = time.perf_counter_ns()
            ref = cv.demosaicing(codes, getattr(cv, f"COLOR_Bayer{pattern}2RGB"))
            cv_samples.append((time.perf_counter_ns() - start) / 1e6)
        methods = {"OpenCV": (ref / peak, cv_samples)}
        for op in ("nearest", "bilinear"):
            result, evidence = kernel.run(op, normalized, pattern, reps=5, warmups=1)
            methods[op] = (result, evidence["ms"])
        for name, (result, samples) in methods.items():
            delta = result - rgb
            chroma = delta[..., (0, 2)] - delta[..., 1, None]
            rows.append(dict(pattern=pattern, algorithm=name, **metrics(rgb, result),
                             channel_mae=np.mean(abs(delta), axis=(0, 1)).tolist(),
                             chroma_mae=float(np.mean(abs(chroma))), samples_ms=samples))
        if pattern == "RGGB":
            images = {key: value[0] for key, value in methods.items()}
            images["Ground truth"] = rgb
            images["Mosaic"] = normalized
    return rows, images


def edge_study(kernel, data):
    step = data["step"]
    rng = np.random.default_rng(86)
    flat = np.full_like(step, 0.5)
    noisy_flat = flat + rng.normal(0, 0.02, step.shape)
    rows, profiles = [], {"Input": step[step.shape[0] // 2]}
    for label, op, params in (("Gaussian", "separable", (5, 1.1)),
                               ("Unsharp", "unsharp", (5, 1.1, 1.8)),
                               ("Laplacian sharp", "lap-sharp", (0.7,))):
        result, _ = kernel.run(op, step, *params)
        sharpened, _ = kernel.run(op, noisy_flat, *params)
        profiles[label] = result[step.shape[0] // 2]
        rows.append(dict(algorithm=label, overshoot=float(max(0, result.max() - 0.75)),
                         undershoot=float(max(0, 0.25 - result.min())),
                         clip_low=int(np.count_nonzero(result < 0)),
                         clip_high=int(np.count_nonzero(result > 1)),
                         edge_slope=float(np.max(abs(np.diff(result, axis=1)))),
                         noise_gain=float(np.std(sharpened) / np.std(noisy_flat))))
    sobel, _ = kernel.run("gradient", step)
    expected = {step.shape[1] // 2 - 1, step.shape[1] // 2}
    detected = set(np.flatnonzero(sobel[step.shape[0] // 2]))
    geometric, _ = kernel.run("gradient", data["mono"])
    rows.append(dict(algorithm="Sobel step", peak=float(sobel.max()),
                     columns=sorted(map(int, detected)), exact_localization=expected == detected))
    return rows, profiles, geometric


def awb_study(kernel, data):
    mono = data["mono"] * 0.7
    neutral = np.repeat(mono[..., None], 3, axis=2)
    gains = np.array([1.25, 1, .78])
    rows, gallery = [], {}
    for scene, truth in (("Neutral", neutral), ("Colored", neutral * [1, .55, .25])):
        disturbed = truth * gains
        gallery[f"{scene} input"] = disturbed
        for op in ("gray-world", "white-patch"):
            result, evidence = kernel.run(op, disturbed)
            rows.append(dict(scene=scene, algorithm=op, applied=evidence["gains"],
                             true_inverse=(1 / gains).tolist(),
                             residual=np.mean(result - truth, axis=(0, 1)).tolist(),
                             **metrics(truth, result)))
            gallery[f"{scene} {op}"] = result
    return rows, gallery


def fixed_study(kernel, image, config):
    weights_1d = cv.getGaussianKernel(5, 1.15).ravel()
    gaussian = np.outer(weights_1d, weights_1d)
    signed = np.array([[0., -1., 0.], [-1., 5., -1.], [0., -1., 0.]])
    rows, heat = [], None
    sample = image[16:80, 16:80]
    for name, weights in (("Gaussian", gaussian), ("Signed sharpen", signed)):
        floating, _ = kernel.run("correlate", sample, *weights.shape, *weights.flat)
        floating = np.clip(floating, 0, 1)
        for frac in config["fractional_bits"]:
            bits = frac + 4
            for acc in config["accumulator_bits"]:
                params = (5, 1.15) if name == "Gaussian" else weights.shape
                op = "fixed-gaussian" if name == "Gaussian" else "fixed"
                tail = () if name == "Gaussian" else tuple(weights.flat)
                result, evidence = kernel.run(op, sample, *params, bits, frac, acc,
                                              *tail, reps=5, warmups=1)
                codes, coefficients, counters = reference(
                    sample.tolist(), weights.tolist(), bits, frac, acc, "reflect")
                delta = np.rint(result * 255).astype(int) - codes
                assert not np.any(delta), (name, bits, frac, acc)
                assert all(evidence[key] == value for key, value in counters.items())
                quantized = np.asarray(coefficients) / 2 ** frac
                rows.append(dict(kernel=name, coefficient_bits=bits, fractional_bits=frac,
                                 accumulator_bits=acc, coefficient_sum=float(quantized.sum()),
                                 coefficient_mae=float(np.mean(abs(quantized - weights))),
                                 coefficient_max=float(np.max(abs(quantized - weights))),
                                 exact_match_percent=float(100 * np.mean(delta == 0)),
                                 float_code_match_percent=float(100 * np.mean(
                                     np.rint(result * 255) == np.floor(floating * 255 + .5))),
                                 mismatches=int(np.count_nonzero(delta)),
                                 max_code_mismatch=int(np.max(abs(delta))),
                                 compared_codes=int(delta.size), **counters,
                                 **metrics(floating, result), samples_ms=evidence["ms"]))
                if name == "Gaussian" and frac == 8 and acc == 32:
                    heat = abs(result - floating)
    return rows, heat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/experiments.json")
    parser.add_argument("--reuse-benchmarks", type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    sensor_config = json.loads((ROOT / "configs/isp.json").read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    kernel = Kernel(args.kernel)
    seed = config["evaluation_seed"]
    data = fixtures(config["size"], seed)
    natural_path = ROOT / "examples/astronaut.png"
    natural = load_image(natural_path)
    rgb = data["scene"]
    noise, filtered = noise_study(kernel, config)
    bayer, bayer_images = bayer_study(kernel, rgb, seed)
    edge, profiles, geometric = edge_study(kernel, data)
    awb, awb_images = awb_study(kernel, data)
    fixed, heat = fixed_study(kernel, data["mono"], config)
    ramp = np.linspace(0, 1, 16381)[None, :]
    gamma = {}
    for exponent in (1 / 2.2, 1., 2.2):
        direct, _ = kernel.run("gamma", ramp, exponent)
        lut, _ = kernel.run("gamma-lut", ramp, exponent, 4096)
        gamma[str(exponent)] = (direct[0], lut[0])
    settings = sensor_config["sensor"]
    raw, peak = sensor(kernel, rgb, **settings)
    pipe_params = dict(peak=peak, black=settings["black"], pattern=settings["pattern"],
                       **sensor_config["pipeline"])
    stages = pipeline(kernel, raw, **pipe_params)
    natural_raw, _ = sensor(kernel, linearize(natural), **settings)
    natural_stages = pipeline(kernel, natural_raw, **pipe_params)
    isp_quality = {}
    for name, stage, truth in (("synthetic", stages, srgb(rgb)),
                               ("astronaut", natural_stages, natural)):
        isp_quality[name] = {key: metrics(truth, srgb(stage[key]) if key == "Demosaiced"
                                         else stage[key])
                             for key in ("Demosaiced", "Output RGB")}
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=ROOT, text=True).strip()
    benchmarks = (json.loads(args.reuse_benchmarks.read_text()) if args.reuse_benchmarks
                  else benchmark(kernel, config))
    if not args.reuse_benchmarks:
        benchmarks["metadata"]["commit"] = revision
    (args.output / "benchmarks.json").write_text(json.dumps(benchmarks, indent=2) + "\n")
    evidence = dict(commit=revision, config=config, isp_config=sensor_config,
                    natural_sha256=hashlib.sha256(natural_path.read_bytes()).hexdigest(),
                    noise=noise, bayer=bayer, edge=edge, awb=awb, fixed=fixed,
                    gamma={key: dict(max_error=float(np.max(abs(a - b))),
                                     rmse=float(np.mean((a - b) ** 2) ** .5))
                           for key, (a, b) in gamma.items()}, isp=isp_quality)
    (args.output / "experiments.json").write_text(json.dumps(evidence, indent=2) + "\n")
    figures(args.output, evidence, benchmarks, filtered, bayer_images, profiles,
            geometric, awb_images, ramp[0], gamma, heat, stages, natural, natural_stages)


if __name__ == "__main__":
    main()


