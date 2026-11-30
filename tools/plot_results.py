"""Create a consistent set of figures from the measured experiment arrays."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from lab import srgb

NAMES = {"Noisy": "Noisy input", "box": "Box", "separable": "Gaussian",
         "median": "Median"}
COLORS = ["#475569", "#006d77", "#be5b20", "#5c4c9a"]


def figures(output, data, benchmarks, filtered, bayer, profiles, geometric,
            awb, ramp, gamma, heat, stages, natural, natural_stages):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "axes.prop_cycle":
                         plt.cycler(color=COLORS)})

    def save(fig, number, name, caption):
        fig.text(0.012, 0.015, caption, color="#475569", fontsize=8)
        fig.tight_layout(rect=(0, 0.045, 1, 0.94))
        fig.savefig(output / f"{number:02d}-{name}.png", dpi=170, facecolor="white")
        plt.close(fig)

    def gallery(items, title, cols, number, name, caption):
        rows = (len(items) + cols - 1) // cols
        fig, axes = plt.subplots(rows, cols, figsize=(3.05 * cols, 3 * rows),
                                 squeeze=False)
        fig.suptitle(title, fontweight="bold")
        for ax in axes.flat:
            ax.set_axis_off()
        for ax, (label, image) in zip(axes.flat, items):
            if image.ndim == 2:
                ax.imshow(image, cmap="gray", vmin=0, vmax=1)
            else:
                ax.imshow(np.clip(image, 0, 1))
            ax.set_title(label)
        save(fig, number, name, caption)

    gamma_index = list(stages).index("Gamma")
    gallery([(key, srgb(value) if value.ndim == 3 and i < gamma_index else value)
             for i, (key, value) in enumerate(stages.items())],
            "From Bayer codes to rendered RGB", 4, 1, "isp-stages",
            "12-bit synthetic sensor, RGGB. Linear RGB intermediates are shown with sRGB display encoding.")

    truth = bayer["Ground truth"]
    gallery([(key.title(), srgb(bayer[key]) if bayer[key].ndim == 3 else bayer[key])
             for key in ("Ground truth", "Mosaic", "nearest", "bilinear", "OpenCV")] +
            [(f"{key.title()} error ×4", np.clip(4 * abs(bayer[key] - truth), 0, 1))
             for key in ("nearest", "bilinear", "OpenCV")],
            "Demosaicing and absolute RGB error", 4, 2, "demosaicing",
            "RGGB at 12 bits, no simulated noise. Error panels share a 4× linear scale.")

    evaluation = [row for row in data["noise"] if row["split"] == "evaluation"]
    names = ("Noisy", "box", "separable", "median")
    entries = [("Clean reference", filtered["Clean"])]
    for key in names:
        row = next(r for r in evaluation if r["noise"] == "impulse"
                   and r["level"] == data["config"]["noise_levels"]["impulse"][1]
                   and r["algorithm"] == key)
        entries.append((f"{NAMES[key]}\n{row['psnr_db']:.1f} dB  |  SSIM {row['ssim']:.3f}",
                        filtered[key]))
    gallery(entries, "Denoising under salt-and-pepper corruption", 3, 3, "denoising",
            "Evaluation scene. Window sizes were selected by MSE on the development scene.")

    fig, axes = plt.subplots(2, 2, figsize=(10, 7.2))
    fig.suptitle("Noise robustness on the evaluation scene", fontweight="bold")
    for j, kind in enumerate(("gaussian", "impulse")):
        for i, (metric, label) in enumerate((("psnr_db", "PSNR (dB)"), ("ssim", "SSIM"))):
            ax = axes[i, j]
            for key in names:
                series = [r for r in evaluation if r["noise"] == kind and r["algorithm"] == key]
                ax.plot([r["level"] for r in series], [r[metric] for r in series],
                        "o-", label=NAMES[key])
            ax.set(xlabel="Noise standard deviation" if j == 0 else "Corruption probability",
                   ylabel=label, title=("Gaussian noise" if j == 0 else "Salt and pepper") if i == 0 else "")
            ax.grid(alpha=0.2)
    axes[0, 0].legend()
    save(fig, 4, "noise-robustness", "Points show one deterministic realization per noise level.")

    fig, (ax, edge_ax) = plt.subplots(1, 2, figsize=(10, 4.3))
    fig.suptitle("Sharpness, overshoot, and edge localization", fontweight="bold")
    for label, values in profiles.items():
        x = np.arange(values.size) - values.size // 2
        ax.plot(x, values, "o-", label=label, markersize=3)
    ax.axhspan(0, 1, color="#e2e8f0", alpha=0.45)
    ax.set(xlim=(-6, 5), xlabel="Column relative to edge (pixels)",
           ylabel="Intensity before clipping", title="Step response")
    ax.legend(fontsize=8)
    edge_ax.imshow(geometric, cmap="magma")
    edge_ax.set_title("Sobel magnitude on shapes")
    edge_ax.set_axis_off()
    save(fig, 5, "edge-response", "The shaded range is displayable. Strong Laplacian sharpening clips both sides of the step.")

    fig, axes = plt.subplots(2, 4, figsize=(12, 6))
    fig.suptitle("Automatic white balance under known gains", fontweight="bold")
    for i, scene in enumerate(("Neutral", "Colored")):
        for j, name in enumerate(("input", "gray-world", "white-patch")):
            axes[i, j].imshow(srgb(awb[f"{scene} {name}"]))
            axes[i, j].set_title(f"{scene} · {name}")
            axes[i, j].set_axis_off()
        for j, record in enumerate(r for r in data["awb"] if r["scene"] == scene):
            axes[i, 3].bar(np.arange(3) + (j - 0.5) * 0.34, record["residual"],
                           width=0.34, label=record["algorithm"])
        axes[i, 3].set(xticks=np.arange(3), xticklabels=["R", "G", "B"],
                       ylabel="Mean signed error")
        axes[i, 3].axhline(0, color="black", linewidth=0.6)
        axes[i, 3].legend(fontsize=8)
    save(fig, 6, "white-balance", "The colored scene violates neutral-scene and white-highlight assumptions.")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    fig.suptitle("Power-law gamma and table approximation", fontweight="bold")
    for exponent, (direct, lut) in gamma.items():
        label = f"Exponent {float(exponent):.3g}"
        axes[0].plot(ramp, direct, label=label)
        axes[1].plot(ramp[:240], (lut - direct)[:240], label=label, linewidth=0.8)
    axes[0].plot(ramp, srgb(ramp), "--", color="#111827", label="sRGB")
    axes[0].set(xlabel="Linear intensity", ylabel="Output intensity")
    axes[1].set(xlabel="Linear intensity near black", ylabel="LUT minus direct")
    axes[0].legend()
    save(fig, 7, "gamma-curves", "The 4096-level nearest-entry LUT has its largest fractional-power error near black.")

    fig, ax = plt.subplots(figsize=(6, 5))
    color = ax.imshow(heat, cmap="magma", vmin=0)
    fig.colorbar(color, ax=ax, label="Absolute normalized error")
    ax.set(title="Fixed-point Gaussian error", xlabel="Column", ylabel="Row")
    save(fig, 8, "fixed-error", "64×64 evaluation crop · 12-bit coefficient, 8 fractional bits, 32-bit accumulator.")

    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    fig.suptitle("Coefficient precision and accumulator width", fontweight="bold")
    fixed = [r for r in data["fixed"] if r["kernel"] == "Gaussian"]
    for ax, key, label in zip(axes, ("rmse", "max_error", "psnr_db"),
                              ("RMSE", "Maximum absolute error", "PSNR (dB)")):
        for width in data["config"]["accumulator_bits"]:
            rows = [r for r in fixed if r["accumulator_bits"] == width]
            ax.plot([r["fractional_bits"] for r in rows], [r[key] for r in rows],
                    "o-", label=f"{width}-bit accumulator")
        ax.set(xlabel="Coefficient fractional bits", ylabel=label)
        ax.grid(alpha=0.2)
    axes[0].legend(fontsize=8)
    save(fig, 9, "precision", "Errors are relative to clipped float64 output, with explicit 8-bit pixel quantization.")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    fig.suptitle("C++ agreement with the independent Python integer model", fontweight="bold")
    models = ("Gaussian", "Signed sharpen")
    for i, model in enumerate(models):
        rows = [r for r in data["fixed"] if r["kernel"] == model]
        axes[0].barh(i, min(r["exact_match_percent"] for r in rows))
        count = sum(r["mismatches"] for r in rows)
        axes[1].barh(i, count)
        axes[1].text(0.02, i, f"{count} mismatches / {sum(r['compared_codes'] for r in rows):,} codes",
                     va="center")
    for ax in axes:
        ax.set(yticks=range(2), yticklabels=models)
    axes[0].set(xlim=(0, 105), xlabel="Worst-case exact match (%)")
    axes[1].set(xlim=(0, 1), xlabel="Mismatching output codes")
    save(fig, 10, "integer-verification", "All overflow, output saturation, and coefficient saturation counters also matched.")

    rows = benchmarks["rows"]
    width, height = data["config"]["resolutions"][1]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    fig.suptitle(f"Release kernel runtime at {width}×{height}", fontweight="bold")
    for ax, prefix in zip(axes, ("Gaussian", "Gamma")):
        series = [r for r in rows if r["width"] == width and r["height"] == height
                  and r["algorithm"].startswith(prefix)]
        y = np.arange(len(series))
        ax.barh(y, [r["median_ms"] for r in series], color=COLORS[:len(series)])
        ax.scatter([r["p95_ms"] for r in series], y, marker="|", color="black", label="P95")
        ax.set(yticks=y, yticklabels=[r["algorithm"] for r in series],
               xlabel="Kernel runtime (ms)", xscale="log")
        ax.invert_yaxis()
        ax.legend()
    save(fig, 11, "runtime", "Bars show medians on a log scale. Source conversion, I/O, and caller allocation are excluded.")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    fig.suptitle("Gaussian resolution scaling", fontweight="bold")
    for name in ("Gaussian direct", "Gaussian separable", "Gaussian fixed", "Gaussian OpenCV"):
        series = [r for r in rows if r["algorithm"] == name]
        x = [r["width"] * r["height"] / 1e6 for r in series]
        for ax, key, label in zip(axes, ("median_ms", "mpix_s"),
                                  ("Median runtime (ms)", "Throughput (MPix/s)")):
            ax.plot(x, [r[key] for r in series], "o-", label=name)
            ax.set(xlabel="Resolution (MPix)", ylabel=label, yscale="log")
            ax.grid(alpha=0.2)
    axes[0].legend(fontsize=8)
    save(fig, 12, "resolution-scaling", "Throughput is input pixels divided by median kernel time.")

    q = data["isp"]["astronaut"]
    gallery([("NASA input reference", natural),
             (f"Demosaiced input\n{q['Demosaiced']['psnr_db']:.2f} dB",
              srgb(natural_stages["Demosaiced"])),
             (f"Rendered output\n{q['Output RGB']['psnr_db']:.2f} dB  |  SSIM {q['Output RGB']['ssim']:.3f}",
              natural_stages["Output RGB"])],
            "End-to-end ISP on a natural image", 3, 13, "isp-demo",
            "Eileen Collins photograph courtesy of NASA, via scikit-image. The sensor input is simulated.")

