"""Verify streaming output and report theoretical storage."""
import argparse
import json
from pathlib import Path
import platform
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

from lab import Kernel
from phase2_numeric import gaussian


def figures(output, rows):
    target = output / "figures"
    target.mkdir(exist_ok=True)
    fig, (ax, window) = plt.subplots(2, 1, figsize=(9.2, 4.6),
                                    gridspec_kw={"height_ratios": [1, 1.35]})
    ax.set_axis_off()
    labels = ("Row-major input", "Circular line buffer", "Sliding tap window", "Row-major output")
    for i, label in enumerate(labels):
        ax.text(.12 + .25 * i, .58, label, ha="center", va="center", fontsize=11,
                bbox=dict(boxstyle="round,pad=.55", fc="#e7f3f2", ec="#007d86"))
        if i:
            ax.annotate("", xy=(.02 + .25 * i, .58), xytext=(-.02 + .25 * i, .58),
                        arrowprops=dict(arrowstyle="->", color="#334155", lw=1.4))
    ax.text(.5, .17, "Fill required rows → rotate entering columns → flush using mapped borders",
            ha="center", fontsize=10, color="#334155")
    ax.set_title("Sequential grayscale convolution", fontweight="bold")
    window.set(xlim=(0, 9.6), ylim=(0, 3), aspect="equal")
    window.set_axis_off()
    for row in range(3):
        for col in range(7):
            fill = "#b5e0dc" if col == 4 else "#f1f5f9"
            window.add_patch(Rectangle((col, row), 1, 1, fc=fill, ec="#b2bdc9"))
    window.add_patch(Rectangle((1, 0), 3, 3, fill=False, ec="#64748b", ls="--", lw=2))
    window.add_patch(Rectangle((2, 0), 3, 3, fill=False, ec="#007d86", lw=2))
    window.text(5.4, 1.5, "One new column loaded per step", ha="left", va="center", fontsize=8)
    window.set_title("3x3 window moving one column right", fontsize=10)
    fig.tight_layout()
    fig.savefig(target / "16-line-buffer.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    selected = [r for r in rows if r["kernel"] == 7 and r["border"] == "reflect"]
    labels = [f"{r['width']}×{r['height']}" for r in selected]
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="tight")
    x = np.arange(len(selected))
    ax.bar(x, [r["codes"] for r in selected], color="#007d86")
    for i, r in enumerate(selected):
        ax.text(i, r["codes"] * .55, "0 mismatches", ha="center", color="white")
    ax.set(xticks=x, xticklabels=labels, ylabel="Exactly matching float64 samples",
           title="Streaming and full-frame numerical agreement")
    fig.savefig(target / "17-stream-agreement.png", dpi=160)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="tight")
    for key, label in (("frame_bytes", "Full-frame input"),
                       ("stream_sample_bytes", "Line buffer plus window")):
        ax.plot(x, [r[key] / 1024 for r in selected], "o-", label=label)
    ax.set(xticks=x, xticklabels=labels, ylabel="Sample storage (KiB)", yscale="log",
           title="Theoretical 7×7 sample storage")
    ax.legend()
    fig.savefig(target / "18-stream-storage.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    kernel = Kernel(args.kernel)
    seed = 151
    rng = np.random.default_rng(seed)
    rows = []
    for height, width in ((480, 640), (720, 1280), (1080, 1920)):
        source = rng.random((height, width))
        for k in (3, 7):
            weights = gaussian(k, 1.4)
            for border in ("zero", "replicate", "reflect"):
                ref, _ = kernel.run("correlate", source, k, k, *weights.flat, border=border)
                out, _ = kernel.run("stream", source, k, k, *weights.flat, border=border)
                delta = np.abs(ref - out)
                np.testing.assert_array_equal(ref, out)
                rows.append(dict(kernel=k, width=width, height=height, border=border,
                                 codes=source.size, mismatches=int(np.count_nonzero(delta)),
                                 max_error=float(np.max(delta)), frame_bytes=source.size * 8,
                                 line_bytes=k * width * 8, window_bytes=k * k * 8,
                                 stream_sample_bytes=(k * width + k * k) * 8,
                                 first_output_after_input_samples=(k // 2 + 1) * width,
                                 nominal_products_per_output=k * k))
    args.output.mkdir(parents=True, exist_ok=True)
    evidence = dict(
        source=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        environment=platform.platform(), seed=seed, rows=rows,
        command=["python", "tools/phase2_stream.py", "--kernel", args.kernel,
                 "--output", args.output.as_posix()],
        storage="Float64 samples only. Excludes weights, index metadata, allocator "
                "overhead and full-frame runner input/output buffers.")
    (args.output / "streaming.json").write_text(json.dumps(evidence, indent=2) + "\n",
                                               encoding="utf-8")
    figures(args.output, rows)


if __name__ == "__main__":
    main()
