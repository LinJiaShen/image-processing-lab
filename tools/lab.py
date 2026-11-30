"""OpenCV codecs, kernel adapter, metrics, and ISP orchestration."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)


class Kernel:
    """Run the portable binary64 C++ kernel protocol."""

    def __init__(self, executable):
        self.executable = str(Path(executable).resolve())

    def run(self, op, image, *params, border="reflect", reps=1, warmups=0):
        image = np.asarray(image, dtype="<f8", order="C")
        if image.ndim not in (2, 3) or (image.ndim == 3 and image.shape[2] != 3):
            raise ValueError("Expected a monochrome or RGB image")
        rows, cols = image.shape[:2]
        channels = 1 if image.ndim == 2 else 3
        command = [op, rows, cols, channels, border, reps, warmups, *params]
        result = subprocess.run([self.executable, *map(str, command)],
                                input=image.tobytes(), capture_output=True,
                                check=False)
        if result.returncode:
            raise ValueError(result.stderr.decode().strip())
        shape = image.shape
        if op in ("bilinear", "nearest"):
            shape = (rows, cols, 3)
        if op == "mosaic":
            shape = (rows, cols)
        return (np.frombuffer(result.stdout, "<f8").reshape(shape),
                json.loads(result.stderr))


def load_image(path):
    """Read 8/16-bit gray or RGB into [0, 1]."""
    image = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    if image is None or image.dtype not in (np.uint8, np.uint16):
        raise ValueError(f"Cannot load 8/16-bit image {path}")
    if image.ndim == 3:
        if image.shape[2] != 3:
            raise ValueError("Expected gray or three-channel image")
        image = image[:, :, ::-1]
    return image / np.iinfo(image.dtype).max


def save_image(path, image):
    encoded = np.uint8(np.clip(image, 0, 1) * 255 + 0.5)
    if encoded.ndim == 3:
        encoded = encoded[:, :, ::-1]
    if not cv.imwrite(str(path), encoded):
        raise ValueError(f"Cannot write {path}")


def linearize(image):
    return np.where(image <= 0.04045, image / 12.92,
                    ((image + 0.055) / 1.055) ** 2.4)


def srgb(image):
    image = np.clip(image, 0, 1)
    return np.where(image <= 0.0031308, image * 12.92,
                    1.055 * image ** (1 / 2.4) - 0.055)


def metrics(reference, result):
    """Compute normalized errors and mean channel-wise local SSIM."""
    if reference.shape != result.shape:
        raise ValueError("Metric images must have identical shapes")
    delta = result - reference
    mse = float(np.mean(delta ** 2))

    def smooth(image):
        return cv.GaussianBlur(image, (11, 11), 1.5, borderType=cv.BORDER_REFLECT)

    a, b = smooth(reference), smooth(result)
    va = smooth(reference ** 2) - a ** 2
    vb = smooth(result ** 2) - b ** 2
    cov = smooth(reference * result) - a * b
    ssim = ((2 * a * b + 0.01 ** 2) * (2 * cov + 0.03 ** 2)
            / ((a ** 2 + b ** 2 + 0.01 ** 2) * (va + vb + 0.03 ** 2)))
    return dict(mse=mse, rmse=mse ** 0.5, mae=float(np.mean(abs(delta))),
                max_error=float(np.max(abs(delta))),
                psnr_db=float(-10 * np.log10(mse)) if mse else None,
                ssim=float(np.mean(ssim)))


def sensor(kernel, linear, *, pattern="RGGB", bits=12, black=64,
           gains=(1.25, 1.0, 0.78), read_noise=0.003, shot=0.002, seed=2027):
    """Simulate an integer Bayer sensor with signal-dependent noise."""
    gains = np.asarray(gains)
    if (type(bits) is not int or not 2 <= bits <= 16 or
            type(black) is not int or not 0 <= black < (1 << bits) - 1 or
            gains.shape != (3,) or not np.all(np.isfinite(gains)) or
            np.any(gains <= 0) or not np.isfinite([read_noise, shot]).all() or
            min(read_noise, shot) < 0):
        raise ValueError("Invalid sensor configuration")
    signal, _ = kernel.run("mosaic", linear * gains, pattern)
    rng = np.random.default_rng(seed)
    sigma = np.sqrt(read_noise ** 2 + shot ** 2 * np.maximum(signal, 0))
    signal = np.clip(signal + rng.normal(0, sigma), 0, 1)
    peak = (1 << bits) - 1
    return np.floor(black + (peak - black) * signal + 0.5), peak


def pipeline(kernel, raw, *, peak, black=64, pattern="RGGB", blc=True,
             demosaic="bilinear", awb="gray-world", matrix=None,
             denoise=(3, 0.8), gamma=(1 / 2.2, 4096),
             sharpen=(3, 0.8, 0.45)):
    """Run stages in order and retain each enabled intermediate."""
    stages = {"Raw codes": raw / peak}
    if blc:
        current, _ = kernel.run("black", raw, black, peak)
        stages["Black corrected"] = current
    else:
        current = raw / peak
    if demosaic is None:
        return stages
    if demosaic not in ("nearest", "bilinear") or awb not in (
            None, "gray-world", "white-patch"):
        raise ValueError("Invalid ISP demosaic or white balance mode")
    current, _ = kernel.run(demosaic, current, pattern)
    stages["Demosaiced"] = current
    for label, op, params in (
            ("White balanced", awb, () if awb else None),
            ("Color corrected", "matrix", matrix),
            ("Denoised", "separable", denoise),
            ("Gamma", "gamma-lut", gamma),
            ("Sharpened", "unsharp", sharpen)):
        if params is not None:
            current, _ = kernel.run(op, current, *params)
            stages[label] = current
    stages["Output RGB"] = np.clip(current, 0, 1)
    return stages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("operation", help="C++ kernel name or isp")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--params", nargs="*", default=[],
                        help="Kernel parameters; negative values require no commas")
    parser.add_argument("--border", choices=["reflect", "replicate", "zero"],
                        default="reflect")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--metrics", type=Path)
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--warmups", type=int, default=0)
    args = parser.parse_args()
    try:
        kernel = Kernel(args.kernel)
        image = load_image(args.input)
        if args.operation == "isp":
            config = json.loads(args.config.read_text()) if args.config else {}
            sensor_config = config.get("sensor", {})
            raw, peak = sensor(kernel, linearize(image), **sensor_config)
            stages = pipeline(kernel, raw, peak=peak,
                              black=sensor_config.get("black", 64),
                              pattern=sensor_config.get("pattern", "RGGB"),
                              **config.get("pipeline", {}))
            result = next(reversed(stages.values()))
            data = {"stages": list(stages)}
        else:
            result, data = kernel.run(args.operation, image, *args.params,
                                      border=args.border, reps=args.reps,
                                      warmups=args.warmups)
        if args.reference:
            data["quality"] = metrics(load_image(args.reference), result)
        save_image(args.output, result)
        if args.metrics:
            args.metrics.write_text(json.dumps(data, indent=2) + "\n")
    except (ValueError, OSError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
