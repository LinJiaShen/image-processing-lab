# Phase II delivery

Development branch `phase-ii` starts from Phase I delivery `f03a396`. Phase I measured kernel revision `8ece09e` and archived results remain intact. The Phase II numerical, performance and ISP measurements use `d10c28c`. The result manifests record exact source revisions independently of later documentation commits.

| Research task | Verified result |
|---|---|
| R01 Numerical architecture | 192 precision configurations and 80 worst-case configurations, 111,952 matching integer codes and matching diagnostic counters |
| R02 Performance | Four Phase II roles measured at three sizes and two formats, with 26,419,200 exact code comparisons against Phase I fixed |
| R03 ISP quality | Native result reproduced, common-transfer ablation, held-out tests, transfer validation and frozen parameter selection |
| R04 Streaming | 18 full-frame comparisons, 19,814,400 equal outputs and theoretical line/window storage |

## Findings

- The Phase I replay recorded 77,559 accumulator clamps out of 102,400 eligible taps, affecting all 4,096 output pixels. At F=12 the theoretical Gaussian sum requires 21 signed bits for 8-bit input. The modeled 16-bit accumulator can represent only about eight rescaled output codes. Product and output clipping were both zero. [Range derivation](docs/research/accumulator_range_analysis.md)
- For the evaluated 5×5 Gaussian and RMSE tolerance 0.002, an 11-bit coefficient including 8 fractional bits with a 24-bit accumulator met the frozen objective for 8-, 10- and 12-bit inputs. The corresponding theoretical accumulator minima were 17, 19 and 21 bits. The measured 7×7 Gaussian at F=8 did not meet that error tolerance on the timing input. [Precision evidence](results/phase2/numeric.json)
- At 1280×720 and F=12, fixed-point latency was 138.79 ms on the Phase I path, 297.28 ms with enhanced golden diagnostics, 94.29 ms on the counted proof path and 51.49 ms on silent, against 37.40 ms for float64. The optimized path was 2.70× faster than Phase I fixed within this run. [Benchmark report](PHASE2_BENCHMARK_REPORT.md)
- The 24.57 to 21.81 dB Phase I NASA result includes a transfer mismatch. With common sRGB rendering the comparison is 24.57 to 22.17 dB. Gray World caused the largest stage loss on the photo. The same selected denoise and sharpen settings gave held-out linear PSNR of 37.69 dB on synthetic and 19.51 dB on NASA. [Metric audit](docs/research/isp_metric_audit.md) · [Stage ablation](docs/research/isp_ablation.md)
- Grayscale streaming matched full-frame results exactly. The 1920×1080 7×7 case uses a theoretical 107,912 bytes of line and window samples versus 16,588,800 bytes of full-frame input samples. The CLI still allocates full input and output. [Streaming model](docs/research/streaming_convolution.md)

## Verification and review

All six CTest suites passed in Release and Debug on Windows. The signed-overflow canary diagnosed its intentional overflow. ASan remains unverified locally and hosted Ubuntu CI has not run. The Phase I runner reproduced its non-timing results exactly. The Phase II measurement and plotting commands are in the README, and all 18 figures are indexed. [Test report](PHASE2_TEST_REPORT.md) · [Figure inventory](results/phase2/INDEX.md)

The MIT license and NASA attribution apply. [Attribution](docs/attribution.md)

Deferred work includes the separate arithmetic contract for separable fixed Gaussian, an integer streaming variant, instruction-level profiling, SIMD, local Linux/ASan verification, and physical hardware implementation and calibration. The project's evidence supports software behavior, numerical verification, host runtime and theoretical storage. [Negative results](docs/research/negative_results.md)

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](docs/measurement_provenance.md)
