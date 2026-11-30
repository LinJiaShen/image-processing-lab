"""Generate seeded synthetic fixtures and a continuous-tone evaluation scene."""
import argparse
from pathlib import Path

import numpy as np

from lab import save_image, srgb


def fixtures(size=192, seed=2027):
    y, x = np.mgrid[:size, :size] / (size - 1)
    rng = np.random.default_rng(seed)
    step = np.where(x < 0.5, 0.25, 0.75)
    checker = ((x * 12).astype(int) + (y * 12).astype(int)) % 2
    impulse = np.zeros_like(x)
    impulse[size // 2, size // 2] = 1
    circles = (x - 0.31) ** 2 + (y - 0.62) ** 2 < 0.19 ** 2
    rectangle = (x > 0.59) & (x < 0.85) & (y > 0.2) & (y < 0.48)
    base = 0.16 + 0.24 * x + 0.1 * y + 0.24 * circles - 0.14 * rectangle
    base += 0.04 * np.sin((7 + seed % 5) * np.pi * x) * np.cos(8 * np.pi * y)
    rgb = np.stack([base + 0.12 * rectangle, base, base - 0.10 * circles], -1)
    patches = np.eye(3)[(np.arange(size) * 3 // size)[None, :].repeat(size, 0)]
    return dict(constant=np.full_like(x, 0.5), impulse=impulse, checker=checker,
                step=step, gradient=x, patches=patches, scene=rgb, mono=base,
                noisy=np.clip(base + rng.normal(0, 0.06, base.shape), 0, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=2027)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, array in fixtures(seed=args.seed).items():
        save_image(args.output / f"{name}.png", srgb(array) if name == "scene" else array)


if __name__ == "__main__":
    main()
