"""Measure preallocated C++ and OpenCV kernel calls on seeded inputs."""
import platform
import subprocess
import time

import cv2 as cv
import numpy as np


def snapshot(samples, pixels):
    median = float(np.median(samples))
    return dict(samples_ms=samples, mean_ms=float(np.mean(samples)),
                median_ms=median, p95_ms=float(np.percentile(samples, 95)),
                stdev_ms=float(np.std(samples, ddof=1)) if len(samples) > 1 else 0,
                mpix_s=pixels / median / 1000)


def benchmark(kernel, config):
    compiler, flags, build = subprocess.check_output(
        [kernel.executable, "info"], text=True).splitlines()
    if build != "Release":
        raise ValueError("Benchmarks require a Release build")
    metadata = dict(os=platform.platform(), machine=platform.machine(),
                    processor=platform.processor(), compiler=compiler,
                    flags=flags.strip(), build=build, opencv=cv.__version__,
                    numpy=np.__version__, opencv_threads=cv.getNumThreads(),
                    cpp_threads=1, warmups=config["warmups"],
                    repetitions=config["repetitions"])
    if platform.system() == "Windows":
        metadata["cpu"] = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
            text=True).strip()
    rng = np.random.default_rng(config["evaluation_seed"])
    rows = []
    reps, warmups = config["repetitions"], config["warmups"]
    operations = [
        ("Gaussian direct", "gaussian", (7, 1.4)),
        ("Gaussian separable", "separable", (7, 1.4)),
        ("Gaussian fixed", "fixed-gaussian", (7, 1.4, 16, 12, 32)),
        ("Box direct", "box", (3,)),
        ("Median", "median", (3,)),
        ("Sobel magnitude", "gradient", ()),
        ("Laplacian", "laplacian", ()),
        ("Laplacian sharp", "lap-sharp", (0.35,)),
        ("Unsharp", "unsharp", (5, 1.1, 0.65)),
        ("Gamma direct", "gamma", (1 / 2.2,)),
        ("Gamma LUT", "gamma-lut", (1 / 2.2, 4096)),
        ("Nearest Bayer", "nearest", ("RGGB",)),
        ("Bilinear Bayer", "bilinear", ("RGGB",)),
    ]
    reference_ops = [
        ("Gaussian OpenCV", lambda image, dest: cv.GaussianBlur(
            image, (7, 7), 1.4, dst=dest, borderType=cv.BORDER_REFLECT), False),
        ("Box OpenCV", lambda image, dest: cv.boxFilter(
            image, -1, (3, 3), dst=dest, borderType=cv.BORDER_REFLECT), False),
        ("Median OpenCV", lambda image, dest: cv.medianBlur(
            image, 3, dst=dest), False),
        ("Bayer OpenCV", lambda image, dest: cv.demosaicing(
            image, cv.COLOR_BayerRGGB2RGB, dst=dest), True),
    ]
    for width, height in config["resolutions"]:
        image = rng.random((height, width))
        codes = np.uint16(np.floor(image * 4095 + 0.5))
        for name, operation, params in operations:
            border = "replicate" if operation == "median" else "reflect"
            _, evidence = kernel.run(operation, codes / 4095 if operation in (
                "bilinear", "nearest") else image, *params, border=border,
                reps=reps, warmups=warmups)
            rows.append(dict(algorithm=name, width=width, height=height,
                             **snapshot(evidence["ms"], width * height)))
        for name, operation, is_bayer in reference_ops:
            source = codes if is_bayer else image.astype(
                np.float32 if name == "Median OpenCV" else np.float64)
            dest = np.empty((*codes.shape, 3), np.uint16) if is_bayer else np.empty_like(source)
            samples = []
            for i in range(-warmups, reps):
                start = time.perf_counter_ns()
                operation(source, dest)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                if i >= 0:
                    samples.append(elapsed)
            rows.append(dict(algorithm=name, width=width, height=height,
                             **snapshot(samples, width * height)))
    return dict(metadata=metadata, rows=rows)

