# Figure inventory and provenance

Run the experiment command in the [README](../README.md) with the [experiment matrix](../configs/experiments.json) and [ISP settings](../configs/isp.json). Figures 01–10 and 13 use the experiment results from source revision `650565e`. Figures 11–12 use the timing samples collected from `8ece09e`, before an experiment JSON serialization fix that did not change the benchmark code or kernels. The same experiment command with `--reuse-benchmarks results/benchmarks.json` reuses those original performance samples.

The fixture generator derives the synthetic inputs from recorded seeds. The photo is a pinned [NASA image via scikit-image](../docs/attribution.md). JSON retains the per-case measurements and timing samples. Figure panels render the measured arrays produced by replaying the same commands.

| Figure | Input and result |
|---|---|
| [01 ISP stages](01-isp-stages.png) | Synthetic RGB scene, simulated Bayer input and each enabled stage |
| [02 Demosaicing](02-demosaicing.png) | Noise-free RGGB with reference, C++ and OpenCV reconstructions, and scaled errors |
| [03 Denoising](03-denoising.png) | 6% impulse corruption, ground truth and per-method scores |
| [04 Noise robustness](04-noise-robustness.png) | Held-out synthetic scene, all six noise settings |
| [05 Edge response](05-edge-response.png) | Centerline of a step and Sobel response of geometric shapes |
| [06 White balance](06-white-balance.png) | Controlled channel gains on a neutral and colored scene |
| [07 Gamma curves](07-gamma-curves.png) | Normalized ramp, direct power law, nearest LUT, and sRGB |
| [08 Fixed-point heatmap](08-fixed-error.png) | 64×64 crop, fixed Gaussian versus float64 |
| [09 Precision](09-precision.png) | Gaussian fraction and accumulator sweep |
| [10 Integer agreement](10-integer-verification.png) | Gaussian and signed sharpening outputs versus the oracle |
| [11 Runtime](11-runtime.png) | 1280×720 Release timings for Gaussian and gamma variants |
| [12 Resolution scaling](12-resolution-scaling.png) | Gaussian latency and throughput across three sizes |
| [13 End-to-end ISP](13-isp-demo.png) | NASA photograph, demosaiced input and final render with metrics |

[Experiment data](experiments.json) · [Release benchmark data](benchmarks.json) · [Experiment runner](../tools/run_experiments.py) · [Plotting code](../tools/plot_results.py)

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](../docs/measurement_provenance.md)
