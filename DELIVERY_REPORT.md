# Local delivery

The repository contains independent C++ kernels for spatial filters, edge detection, sharpening, Bayer interpolation, color processing and fixed-point correlation. Python provides OpenCV codecs and reference comparisons, seeded fixtures and sensor simulation, quality metrics, an arithmetic oracle, benchmark orchestration, and plotting. The complete build, test and demonstration commands are in the [README](README.md).

| Directory | Contents |
|---|---|
| `include/ipl`, `src` | Image buffer, numerical kernels, ISP routines and fixed-point arithmetic |
| `apps` | C++ command-line kernel runner |
| `tools` | Practical image CLI, NumPy fixture generation, integer oracle, measurements and plots |
| `tests` | Analytic, reference comparison, integer, integration and native arithmetic coverage |
| `configs`, `examples` | Seeded experiment configuration, ISP defaults and attributed NASA photo |
| `results`, `docs` | Raw measured data, 13 figures, mathematics, verification and limitations |
| `.github/workflows` | Prepared Ubuntu Release and ASan/UBSan test matrix |

## Results and interpretation

- All five CTest suites passed on Windows Release and Debug with verified UBSan. The four Bayer patterns reproduced constant channel values at every site, and the bilinear OpenCV interiors agreed within 0.5 RAW code. [Test report](TEST_REPORT.md)
- The integer model matched 98,304 of 98,304 codes across 24 configurations and matched coefficient, accumulator and output saturation counts. The 4-fractional-bit Gaussian weights summed to 0.625, and the 16-bit accumulator clipped 77,559 additions with 12 fractional bits. [Numerical contract](docs/numerical_verification.md)
- At 1280×720, direct, separable, fixed and OpenCV 7×7 Gaussian medians were 38.21, 16.26, 139.27 and 2.71 ms. Gamma LUT was 4.33× faster than the direct power function on the recorded ramp-independent benchmark image. [Benchmark report](BENCHMARK_REPORT.md)
- Median filtering yielded 44.89 dB and 0.996 SSIM at 6% impulse corruption. All tested denoisers improved the noisy PSNR in this evaluation. At Gaussian noise σ=0.09, box led at 33.72 dB and Gaussian reached 33.16 dB with its development-selected window. Strong Laplacian sharpening increased flat-field noise standard deviation 4.02× and clipped 384 step samples. [Experiment data](results/experiments.json)
- Gray World achieved 51.91 dB on the neutral fixture and 21.95 dB on the colored fixture. The rendered NASA image scored 21.81 dB versus 24.57 dB for the demosaiced intermediate, showing the effect of scene chroma and the default rendering stages. [Figure inventory](results/INDEX.md)

## Commits and scope

| Commit | Scope |
|---|---|
| `b31fe88` | Design, risks and numerical contracts |
| `8ece09e` | Source, tests, CI, and benchmark driver |
| `650565e` | Experiment result serialization correction |
| `9bbd33a` | Pinned dependencies, measurements, figures, documentation and publication review |
| `5fa3ba3` and verification notes | Windows sanitizer flags and clean reproduction evidence |

Deferred extensions include optimized box filtering, bilateral filtering, an edge-aware demosaicer, fixed-point unsharp and gamma, SIMD, multithreading, embedded benchmarks and physical hardware validation. The hosted Linux CI remains unexecuted, and local ASan was unavailable with the selected Windows toolchain. [Known limitations](docs/limitations.md)

The local code license is MIT. Attribution covers the public-domain NASA photograph from scikit-image and the licenses for OpenCV, NumPy, Matplotlib, Python and the build tools. [License](LICENSE) · [Attribution](docs/attribution.md)

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](docs/measurement_provenance.md)
