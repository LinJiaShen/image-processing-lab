# ISP stage isolation and parameter study

All stages use the same seeded RAW per scene. Compare demosaicing before and after black level normalization. Then enable Gray World, Gaussian denoising, LUT gamma, and unsharp filtering in that order. Gamma and sharpening results are decoded for linear scoring and re-encoded to sRGB for matched display scoring. The selected setting study applies sharpening in linear light and is reported separately from the archived default pipeline, which sharpens after gamma.

| NASA stage | Linear PSNR (dB) | Matched sRGB PSNR (dB) |
|---|---:|---:|
| Demosaic only | 21.49 | 21.38 |
| Black + demosaic | 21.56 | 24.57 |
| White balance | 19.50 | 22.54 |
| Denoise | 19.45 | 22.11 |
| Gamma decoded | 19.45 | 22.11 |
| Sharpen decoded | 19.46 | 22.17 |

On the neutral fixture both AWB methods recovered the known relative gains to floating tolerance. White Patch still chose a different common exposure. On the colored fixture with a neutral patch, Gray World overestimated relative blue gain by 1.273 and White Patch by 0.890. Neutral-patch residuals and clipped sample counts are recorded by channel or stage as applicable. The known inverse is a synthetic control.

The development grid selected σ=0.6 and unsharp strength 0.75 by linear MSE. Without retuning these scored 37.69 dB linear on the held-out synthetic image and 19.51 dB on the natural image. The two synthetic fixtures share geometric structure and differ by seeded texture and noise. The NASA photo supplies a stronger domain shift. The full candidate grid records gradient error, step excursions, flat-patch noise gain and clipping. Relative gain and mapping sensitivity are reported separately to avoid conflating known sensor calibration with an automatic estimator. Stage ordering contributes to interactions, so the results apply to the given sequence.
