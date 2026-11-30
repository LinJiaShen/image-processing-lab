"""Stage isolation and evaluation in matched linear and display domains."""
import numpy as np

from generate_test_images import fixtures
from lab import linearize, load_image, metrics, sensor, srgb


GAINS = np.array([1.25, 1., .78])
EXPONENT = 1 / 2.2


def gradient_error(truth, image):
    return float(np.mean([
        np.mean(abs(a - b)) for a, b in zip(
            np.gradient(truth, axis=(0, 1)), np.gradient(image, axis=(0, 1)))]))


def quality(truth, estimated):
    valid = np.clip(estimated, 0, 1)
    return dict(linear=metrics(truth, valid), srgb=metrics(srgb(truth), srgb(valid)),
                gradient_mae=gradient_error(truth, valid),
                clipped=int(np.count_nonzero((estimated < 0) | (estimated > 1))),
                samples=estimated.size)


def sharpen(kernel, image, strength):
    if not strength:
        return image
    return kernel.run("unsharp", image, 3, .8, strength)[0]


def denoise(kernel, image, sigma):
    if not sigma:
        return image
    return kernel.run("separable", image, 3, sigma)[0]


def ablation(kernel, scene, truth, seed):
    raw, peak = sensor(kernel, truth, seed=seed, gains=GAINS)
    demosaic_only, _ = kernel.run("bilinear", raw / peak, "RGGB")
    black, _ = kernel.run("black", raw, 64, peak)
    demosaic, _ = kernel.run("bilinear", black, "RGGB")
    wb, _ = kernel.run("gray-world", demosaic)
    denoised = denoise(kernel, wb, .8)
    power, _ = kernel.run("gamma-lut", denoised, EXPONENT, 4096)
    rendered = sharpen(kernel, power, .45)
    # Invert the known generic transfer before interpreting it as an sRGB display.
    decoded = np.clip(rendered, 0, 1) ** (1 / EXPONENT)
    stages = {"Demosaic only": demosaic_only, "Black + demosaic": demosaic,
              "White balance": wb, "Denoise": denoised,
              "Gamma decoded": power ** (1 / EXPONENT), "Sharpen decoded": decoded}
    rows = [dict(scene=scene, stage=name, **quality(truth, image))
            for name, image in stages.items()]
    rows[-1]["clipped"] = int(np.count_nonzero((rendered < 0) | (rendered > 1)))
    comparisons = dict(
        phase1_demosaic=metrics(srgb(truth), srgb(demosaic)),
        phase1_native_render=metrics(srgb(truth), np.clip(rendered, 0, 1)),
        matched_render=metrics(srgb(truth), srgb(decoded)),
        generic_domain=metrics(truth ** EXPONENT, np.clip(rendered, 0, 1)))
    gallery = {name: srgb(image) for name, image in stages.items()}
    gallery["Ground truth"] = srgb(truth)
    gallery["Phase I native render"] = np.clip(rendered, 0, 1)
    return rows, comparisons, gallery, demosaic, wb


def white_balance(kernel, truth):
    neutral = np.repeat(truth[..., 1, None] * .6, 3, axis=2)
    rows = []
    for name, reference in (("Neutral fixture", neutral),
                            ("Colored with neutral patch", neutral * [1, .6, .3])):
        reference = reference.copy()
        reference[:12, :12] = neutral[:12, :12]
        disturbed = reference * GAINS
        for mode in ("gray-world", "white-patch", "known inverse"):
            if mode == "known inverse":
                result, gains = disturbed / GAINS, 1 / GAINS
            else:
                result, metadata = kernel.run(mode, disturbed)
                gains = np.asarray(metadata["gains"])
            patch = result[:12, :12].mean(axis=(0, 1))
            gains_relative = gains / gains[1]
            rows.append(dict(scene=name, mode=mode, gains=gains.tolist(),
                             true_relative=(1 / GAINS).tolist(),
                             relative_error=(gains_relative - 1 / GAINS).tolist(),
                             neutral_residual=(patch - patch.mean()).tolist(),
                             at_upper_limit=int(np.count_nonzero(result >= 1)),
                             clipped_high=int(np.count_nonzero(disturbed * gains > 1)),
                             **quality(reference, result)))
    return rows


def tradeoff(kernel, config, seed, label, reference, demosaic, wb):
    rows = []
    step = np.where(np.indices((64, 64))[1] < 32, .25, .75)
    rng = np.random.default_rng(seed)
    flat = .5 + rng.normal(0, .02, step.shape)
    for sigma in config["denoise_sigma"]:
        for gain in config["sharpen_strength"]:
            result = sharpen(kernel, denoise(kernel, wb, sigma), gain)
            edge = sharpen(kernel, denoise(kernel, step, sigma), gain)
            noisy_flat = sharpen(kernel, denoise(kernel, flat, sigma), gain)
            rows.append(dict(scene=label, sigma=sigma, strength=gain,
                             overshoot=max(0., float(edge.max() - .75)),
                             undershoot=max(0., float(.25 - edge.min())),
                             step_max_gradient=float(np.max(abs(np.diff(edge, axis=1)))),
                             noise_gain=float(noisy_flat.std() / flat.std()),
                             **quality(reference, result)))
    sensitivity = []
    corrected = demosaic / GAINS
    for alpha in (0., .5, 1., 1.25):
        estimate = demosaic * (1 + alpha * (1 / GAINS - 1))
        sensitivity.append(dict(scene=label, parameter="Known gain correction fraction",
                                value=alpha, **quality(reference, estimate)))
    for mode in ("sRGB", "power 0.45", "power 0.5", "linear"):
        if mode == "sRGB":
            output = srgb(corrected)
        elif mode.startswith("power"):
            output = np.clip(corrected, 0, 1) ** float(mode.split()[-1])
        else:
            output = np.clip(corrected, 0, 1)
        sensitivity.append(dict(scene=label, parameter="Display mapping",
                                value=mode, **metrics(srgb(reference), output)))
    return rows, sensitivity


def audit(kernel, config, photo):
    dev, held = config["development_seed"], config["evaluation_seed"]
    cases = {"Development": (fixtures(seed=dev)["scene"], dev),
             "Held-out synthetic": (fixtures(seed=held)["scene"], held),
             "Held-out NASA": (linearize(load_image(photo)), held)}
    stages, comparisons, trade, sensitivity, selected = [], {}, [], [], []
    galleries = {}
    for name, (truth, seed) in cases.items():
        rows, comparisons[name], galleries[name], demosaic, wb = ablation(
            kernel, name, truth, seed)
        stages.extend(rows)
        grid, k = tradeoff(kernel, config, seed, name, truth, demosaic, wb)
        trade.extend(grid)
        sensitivity.extend(k)
        if name == "Development":
            choice = min(grid, key=lambda x: x["linear"]["mse"])
        selected.append(next(row for row in grid if
                             (row["sigma"], row["strength"]) ==
                             (choice["sigma"], choice["strength"])))
    # Match the Phase I qualitative input and compare only after explicitly
    # declaring the different interpretation of its generic power-law output.
    x = np.linspace(0, 1, 8193)
    direct, _ = kernel.run("gamma", x[None, :], EXPONENT)
    lut, _ = kernel.run("gamma-lut", x[None, :], EXPONENT, 4096)
    expected = x ** EXPONENT
    encoded = np.array([12.92 * t if t <= .0031308 else 1.055 * t ** (1 / 2.4) - .055
                        for t in x])
    np.testing.assert_allclose(direct.ravel(), expected, atol=1e-14)
    np.testing.assert_allclose(srgb(x), encoded, atol=1e-14)
    transfer = dict(input=x.tolist(), power_error=(direct.ravel() - expected).tolist(),
                    lut_error=(lut.ravel() - expected).tolist(),
                    srgb_error=(srgb(x) - encoded).tolist(),
                    power_minus_srgb=(direct.ravel() - encoded).tolist(),
                    inverse_max_error=float(np.max(abs(linearize(encoded) - x))))
    return dict(stages=stages, comparisons=comparisons, tradeoff=trade,
                sensitivity=sensitivity, selected=selected, transfer=transfer,
                white_balance=white_balance(kernel, cases["Held-out synthetic"][0])), galleries

