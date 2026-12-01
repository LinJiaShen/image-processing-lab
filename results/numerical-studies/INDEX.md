# Numerical studies and ISP ablations

The [manifest](manifest.json) records the measured source revision, hardware, build, command, seeds, photo hash, configurations and metric definitions. [Streaming evidence](streaming.json) has its own source revision and command. [Spatial filtering and ISP results](../INDEX.md) are indexed separately. [Numeric](numeric.json), [timings](timings.json), [ISP](isp.json), and [plot arrays](plot_inputs.npz) retain all cases, including degraded results. See the [README](../../README.md) for reproduction.

| Figure | Evidence |
|---|---|
| [01 Design space](figures/01-design-space.png) | Gaussian RMSE over depth, fraction and accumulator width |
| [02 Fractional precision](figures/02-fractional-precision.png) | RMSE against evaluation threshold with 64-bit accumulation |
| [03 Clipping rate](figures/03-clipping-rate.png) | Per-tap denominator, 12-bit inputs |
| [04 Accumulator bounds](figures/04-accumulator-bounds.png) | Theoretical intervals and measured adversarial endpoints |
| [05 Error distribution](figures/05-error-distribution.png) | Signed error histograms and held-out error map |
| [06 Golden vs. optimized](figures/06-golden-optimized.png) | Measured runtime at 1280×720 |
| [07 Diagnostics](figures/07-diagnostics.png) | Counted and silent comparison by resolution |
| [08 Ablation](figures/08-optimization-ablation.png) | Throughput of the staged optimization variants |
| [09 Accuracy vs. runtime](figures/09-accuracy-runtime.png) | 7×7 F=8 and F=12 formats at 1280×720 |
| [10 Display domain](figures/10-matched-domain.png) | Original versus matched sRGB evidence |
| [11 ISP ablation](figures/11-isp-ablation.png) | NASA image after each cumulative stage |
| [12 White balance](figures/12-white-balance.png) | Relative gain error on neutral and colored fixtures |
| [13 Denoise/sharpen](figures/13-denoise-sharpen.png) | Development trade-off and flat-field noise |
| [14 Transfer validation](figures/14-transfer-validation.png) | Piecewise sRGB, generic exponent, and LUT error |
| [15 Held-out sensitivity](figures/15-held-out-sensitivity.png) | Gain sensitivity and frozen settings |
| [16 Streaming architecture](figures/16-line-buffer.png) | Theoretical line-buffer control and sliding window |
| [17 Streaming agreement](figures/17-stream-agreement.png) | Measured exact output agreement |
| [18 Streaming storage](figures/18-stream-storage.png) | Theoretical input sample storage comparison |

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](../../docs/measurement_provenance.md)
