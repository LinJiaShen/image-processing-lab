"""Reproduce Phase II and store independent result files."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

import cv2 as cv
import numpy as np

from lab import Kernel
from phase2_isp import audit
from phase2_numeric import numeric, timings

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/phase2.json")
    parser.add_argument("--measure-only", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    if args.output.resolve() == (ROOT / "results").resolve():
        parser.error("Use a separate output directory to preserve Phase I")
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    kernel = Kernel(args.kernel)
    compiler, flags, build = subprocess.check_output(
        [kernel.executable, "info"], text=True).splitlines()
    if build != "Release":
        parser.error("Run experiments using the Release executable")
    photo = ROOT / "examples/astronaut.png"

    def save(name, contents):
        (out / f"{name}.json").write_text(json.dumps(contents, indent=2, allow_nan=False) + "\n",
                                        encoding="utf-8")

    command = [Path(sys.argv[0]).name if Path(sys.argv[0]).is_absolute() else sys.argv[0]]
    for value in sys.argv[1:]:
        path = Path(value)
        command.append(path.relative_to(ROOT).as_posix() if path.is_absolute()
                       and path.is_relative_to(ROOT) else path.name if path.is_absolute() else value)
    env = dict(platform=platform.platform(), processor=platform.processor(),
               compiler=compiler, flags=flags.strip(), build=build,
               python=platform.python_version(), numpy=np.__version__,
               opencv=cv.__version__, threads=1)
    if platform.system() == "Windows":
        env["cpu"] = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
            text=True).strip()
    save("manifest", dict(
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        baseline="f03a396", baseline_public_revision="fa7a6fd2286fa5e65f80003974bb76476e3a643e",
        environment=env, config=config, command=["python", *command],
        input=dict(generator="tools/generate_test_images.py", photo="examples/astronaut.png",
                   photo_sha256=hashlib.sha256(photo.read_bytes()).hexdigest()),
        raw=["numeric.json", "isp.json", "timings.json", "plot_inputs.npz"],
        metrics="Peak-one RMSE/MAE/PSNR and mean channel-wise SSIM. "
                "Prefix extrema include zero and pre-clip candidate sums. "
                "Clipping rates count events over eligible taps or output samples."))
    rows, stress, maps, replay = numeric(kernel, config)
    save("numeric", dict(sweep=rows, stress=stress, phase1_replay=replay))
    print(f"Verified {len(rows)} precision and {len(stress)} worst-case configurations.", flush=True)
    isp, galleries = audit(kernel, config, photo)
    save("isp", isp)
    np.savez_compressed(out / "plot_inputs.npz", **maps,
                        **{scene + "/" + label: np.uint8(np.clip(image, 0, 1) * 255 + .5)
                           for scene, values in galleries.items() for label, image in values.items()})
    print("Finished ISP ablations and held-out evaluation.", flush=True)
    save("timings", timings(kernel, config))
    print("Finished Release benchmark matrix.", flush=True)
    if not args.measure_only:
        from plot_phase2 import plot
        plot(out)


if __name__ == "__main__":
    main()
