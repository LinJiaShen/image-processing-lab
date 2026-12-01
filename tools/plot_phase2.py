"""Render Phase II figures from recorded study files."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(root):
    def load(name):
        return json.loads((root / f"{name}.json").read_text(encoding="utf-8"))

    charts = np.load(root / "plot_inputs.npz")
    numbers = load("numeric")
    timings = load("timings")
    isp = load("isp")
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "axes.titleweight": "bold", "font.size": 10,
                         "axes.prop_cycle": plt.cycler(color=["#007d86", "#b6522b", "#51497a", "#547146"])})
    output = root / "figures"
    output.mkdir(exist_ok=True)

    def finish(fig, name, caption):
        fig.text(.025, .026, caption, fontsize=8, color="#334155", wrap=True)
        fig.tight_layout(rect=(0, .09, 1, 1))
        fig.savefig(output / f"{name}.png", dpi=160, facecolor="white")
        plt.close(fig)

    gaussian = [r for r in numbers["sweep"] if r["kernel"] == "Gaussian"
                and r["format"][1] - r["format"][2] == 5]
    frac = sorted({r["format"][2] for r in gaussian})
    acc = sorted({r["format"][4] for r in gaussian})

    def rows_at(depth):
        return [r for r in gaussian if r["format"][0] == depth]

    fig, axs = plt.subplots(1, 3, figsize=(10, 3.6), layout=None)
    grid = []
    for depth, ax in zip((8, 10, 12), axs):
        values = {(r["format"][2], r["format"][4]): r["rmse"] for r in rows_at(depth)}
        grid.append(np.array([[values[f, a] for f in frac] for a in acc]))
    for depth, ax, values in zip((8, 10, 12), axs, grid):
        im = ax.imshow(np.log10(values.clip(1e-8)), cmap="viridis", vmin=-4, vmax=0,
                       aspect="auto")
        ax.set(xticks=range(len(frac)), xticklabels=frac, yticks=range(len(acc)),
               yticklabels=acc, xlabel="Fractional bits", title=f"{depth}-bit samples")
        for y, x in np.ndindex(values.shape):
            ax.text(x, y, f"{values[y, x]:.3g}", ha="center", va="center",
                    fontsize=7, color="white" if values[y, x] < .04 else "black")
    axs[0].set_ylabel("Accumulator width (bits)")
    fig.colorbar(im, ax=axs[-1], label="log10(RMSE)")
    finish(fig, "01-design-space", "Gaussian output versus clipped float64 · coefficient width = fractional bits + 5.")

    fig, ax = plt.subplots(figsize=(7, 3.8))
    for depth in (8, 10, 12):
        series = [r for r in rows_at(depth) if r["format"][4] == 64]
        ax.plot(frac, [r["rmse"] for r in series], "o-", label=f"{depth}-bit input")
    ax.axhline(.002, color="gray", ls="--", label="Declared tolerance")
    ax.set(xlabel="Coefficient fractional bits", ylabel="RMSE", yscale="log",
           title="Accuracy with a wide accumulator")
    ax.legend()
    finish(fig, "02-fractional-precision", "Held-out crop · 64-bit accumulator · normalized intensity errors.")

    fig, ax = plt.subplots(figsize=(7, 3.7))
    for f in frac:
        series = [r for r in rows_at(12) if r["format"][2] == f]
        ax.plot(acc, [100 * r["accumulators"] / r["taps"] for r in series],
                "o-", label=f"{f} fractional bits")
    ax.set(xlabel="Accumulator width (bits)", ylabel="Clipped tap additions (%)",
           title="Clipping rises when scaling outgrows the accumulator")
    ax.legend()
    finish(fig, "03-clipping-rate", "12-bit samples; tap counts include visited zero-weight taps.")

    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    bounds = [r for r in numbers["stress"] if r["format"][4] == 64
              and r["fixture"] in ("positive mask", "negative mask")]
    for i, name in enumerate(("Gaussian", "Laplacian")):
        data = [r for r in bounds if r["kernel"] == name]
        lo, hi = data[0]["prefix_range"]
        ax.hlines(i, lo, hi, color="#64748b", linewidth=4, label="Range proof" if not i else None)
        ax.scatter([min(r["prefix_min"] for r in data), max(r["prefix_max"] for r in data)],
                   [i, i], color="#f28f38", zorder=3, marker="D",
                   label="Stress masks" if not i else None)
    ax.set(yticks=[0, 1], yticklabels=["Gaussian", "Laplacian"],
           xlabel="Signed accumulator code", title="Adversarial inputs attain the theoretical bounds")
    ax.legend()
    finish(fig, "04-accumulator-bounds", "12-bit inputs, 12 fractional bits, wide arithmetic and zero padding.")

    fig, axs = plt.subplots(1, 2, figsize=(8.5, 3.8))
    for f in (8, 12, 16):
        axs[0].hist(charts[f"Gaussian F{f}"].ravel(), bins=34, histtype="step", label=f"F={f}")
    axs[0].set(xlabel="Signed normalized error", ylabel="Samples", title="Error distribution")
    axs[0].legend()
    im = axs[1].imshow(charts["Gaussian F8"], cmap="RdBu_r", vmin=-.004, vmax=.004)
    axs[1].set(title="F=8 spatial error", xlabel="Column", ylabel="Row")
    fig.colorbar(im, ax=axs[1], label="Fixed minus float")
    finish(fig, "05-error-distribution", "8-bit inputs, 24-bit accumulator; both panels use the held-out crop.")

    benchmark = [r for r in timings if r.get("format", [0, 0, 0])[2] == 12]
    stages = ("Phase I fixed", "golden", "interior", "proof", "silent")
    mid = {r["variant"]: r for r in benchmark if r["width"] == 1280}
    fig, ax = plt.subplots(figsize=(7.2, 4))
    labels = ["Baseline fixed" if s == stages[0] else s for s in stages]
    ax.barh(labels, [mid[s]["median_ms"] for s in stages])
    ax.scatter([mid[s]["p95_ms"] for s in stages], labels, marker="|", color="black", label="P95")
    ax.invert_yaxis()
    ax.set(xlabel="Runtime (ms)", title="Release latency at 1280×720")
    ax.legend()
    finish(fig, "06-golden-optimized", "7×7 Gaussian, reflect border, F=12, 32-bit product and accumulator.")

    fig, ax = plt.subplots(figsize=(7, 3.8))
    for v in ("proof", "silent"):
        rows = [r for r in benchmark if r["variant"] == v]
        ax.plot([r["width"] * r["height"] / 1e6 for r in rows],
                [r["median_ms"] for r in rows], "o-", label=v)
    ax.set(xlabel="Resolution (MPix)", ylabel="Median runtime (ms)",
           title="Cost of counters and extrema tracking")
    ax.legend()
    finish(fig, "07-diagnostics", "Both variants use the range proof and return identical integer output.")

    fig, ax = plt.subplots(figsize=(7, 3.8))
    for v in stages:
        rows = [r for r in benchmark if r["variant"] == v]
        ax.plot([r["width"] * r["height"] / 1e6 for r in rows],
                [r["mpix_s"] for r in rows], "o-", label="Baseline fixed" if v == stages[0] else v)
    ax.set(xlabel="Resolution (MPix)", ylabel="Throughput (MPix/s)", title="Optimization ablation and scaling")
    ax.legend(ncols=2)
    finish(fig, "08-optimization-ablation", "Interior adds contiguous valid taps; proof elides provably inert clamps; silent drops diagnostics.")

    fig, ax = plt.subplots(figsize=(7, 4))
    for v in stages:
        rows = [r for r in timings if r["variant"] == v and r["width"] == 1280]
        ax.plot([r["median_ms"] for r in rows], [r["rmse"] for r in rows], "o-",
                label="Baseline fixed" if v == stages[0] else v)
        if v == "silent":
            for r in rows:
                ax.annotate(f"F={r['format'][2]}", (r["median_ms"], r["rmse"]),
                            xytext=(0, 7), textcoords="offset points", fontsize=8)
    ax.set(xlabel="Median runtime (ms)", ylabel="RMSE vs. float64",
           title="Accuracy and runtime across two formats")
    ax.legend(ncols=2)
    finish(fig, "09-accuracy-runtime", "Variant changes are code-exact at fixed format; fractional precision changes the result.")

    fig, ax = plt.subplots(figsize=(8, 4))
    scenes = list(isp["comparisons"])
    keys = ("phase1_demosaic", "phase1_native_render", "matched_render")
    labels = ("Demosaic in sRGB", "Original display transfer", "Final matched sRGB")
    for i, (key, label) in enumerate(zip(keys, labels)):
        ax.bar(np.arange(len(scenes)) + .24 * (i - 1),
               [isp["comparisons"][s][key]["psnr_db"] for s in scenes], .23, label=label)
    ax.set(xticks=range(len(scenes)), xticklabels=scenes, ylabel="PSNR (dB)",
           title="Display interpretation affects reported PSNR")
    ax.legend(fontsize=8)
    finish(fig, "10-matched-domain", "Matched rendering decodes the known generic power transfer, then re-encodes sRGB.")

    fig, axs = plt.subplots(2, 3, figsize=(11, 6.4))
    stage_rows = [r for r in isp["stages"] if r["scene"] == "Held-out NASA"]
    for ax, r in zip(axs.flat, stage_rows):
        ax.imshow(charts["Held-out NASA/" + r["stage"]])
        ax.set_title(f"{r['stage']} · {r['srgb']['psnr_db']:.2f} dB", fontsize=9)
        ax.axis("off")
    finish(fig, "11-isp-ablation", "NASA photo via scikit-image. All panels displayed and scored in matched sRGB.")

    fig, axs = plt.subplots(1, 2, figsize=(8.5, 3.7), sharey=True)
    for ax, scene in zip(axs, ("Neutral fixture", "Colored with neutral patch")):
        for i, r in enumerate(r for r in isp["white_balance"] if r["scene"] == scene):
            ax.bar(np.arange(3) + .23 * (i - 1), r["relative_error"], .22, label=r["mode"])
        ax.set(xticks=range(3), xticklabels=["R", "G", "B"], title=scene)
    axs[0].set_ylabel("Estimated minus true relative gain")
    axs[1].legend(fontsize=8)
    finish(fig, "12-white-balance", "Gains are normalized to green; the known inverse is a synthetic control.")

    fig, axs = plt.subplots(1, 2, figsize=(9, 3.9))
    for sigma in sorted({r["sigma"] for r in isp["tradeoff"]}):
        rows = [r for r in isp["tradeoff"] if r["scene"] == "Development" and r["sigma"] == sigma]
        for ax, values in zip(axs, ([r["linear"]["psnr_db"] for r in rows],
                                  [r["noise_gain"] for r in rows])):
            ax.plot([r["strength"] for r in rows], values, "o-", label=f"σ={sigma}")
            ax.set_xlabel("Unsharp strength")
    axs[0].set_ylabel("Linear PSNR (dB)")
    axs[1].set_ylabel("Noise std. gain on flat patch")
    axs[0].legend()
    finish(fig, "13-denoise-sharpen", "Development grid; lowest linear MSE determines the frozen held-out setting.")

    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8))
    t = isp["transfer"]
    axs[0].plot(t["input"], t["power_minus_srgb"])
    axs[0].set(xlabel="Linear input", ylabel="Power minus sRGB", title="Transfer mismatch")
    axs[1].plot(t["input"][:160], t["lut_error"][:160], label="LUT approximation")
    axs[1].plot(t["input"][:160], t["power_error"][:160], label="Direct vs. reference")
    axs[1].set(xlabel="Linear input near black", ylabel="Signed error", title="4096-entry nearest LUT")
    axs[1].legend(fontsize=8)
    finish(fig, "14-transfer-validation", "Generic exponent 1/2.2 and piecewise sRGB validated against separate formulas.")

    fig, axs = plt.subplots(1, 2, figsize=(9, 3.9))
    for scene in scenes:
        rows = [r for r in isp["sensitivity"] if r["scene"] == scene
                and r["parameter"] == "Known gain correction fraction"]
        axs[0].plot([r["value"] for r in rows], [r["srgb"]["psnr_db"] for r in rows],
                    "o-", label=scene)
    axs[0].set(xlabel="Known gain correction fraction", ylabel="sRGB PSNR (dB)",
               title="Gain sensitivity")
    axs[0].legend(fontsize=8)
    rows = isp["selected"]
    axs[1].bar([r["scene"].replace("Held-out ", "") for r in rows],
               [r["linear"]["psnr_db"] for r in rows])
    axs[1].set(ylabel="Linear PSNR (dB)", title="Frozen settings across inputs")
    finish(fig, "15-held-out-sensitivity", "Right panel applies the development-selected settings without retuning.")
    charts.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    plot(parser.parse_args().results)
