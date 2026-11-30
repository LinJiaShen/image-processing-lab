# Digital Image Processing and ISP Lab

A C++17 research lab for implementing image kernels, testing their numerical contracts, and measuring their performance. It connects the math behind spatial filters and Bayer processing to an integer model that can serve as a reference for downstream hardware verification.

![Synthetic Bayer codes through rendered RGB](results/01-isp-stages.png)

The integer sweep reproduced **98,304 of 98,304** output codes and all event counters with an independent Python implementation. The separable 7×7 Gaussian was **2.35× faster** than the direct C++ implementation at 1280×720. Median filtering raised PSNR from **17.79 to 44.89 dB** at 6% salt-and-pepper corruption on the evaluation scene.

## Phase II research

The local `phase-ii` branch adds a 192-configuration precision sweep, independent worst-case verification, fixed-point optimization ablations, transfer-matched ISP evaluation, and a grayscale line-buffer model. The silent fixed path preserved exact codes and ran in 51.49 ms versus 138.79 ms for the remeasured Phase I path at 1280?720. The held-out NASA render reached 22.17 dB in a matched sRGB comparison, below the 24.57 dB black-corrected demosaic. [Phase II delivery](PHASE2_DELIVERY_REPORT.md) ? [18 figures and raw data](results/phase2/INDEX.md)

After the Release build below, reproduce Phase II using the existing environment. The original measurement command used `--measure-only` and invoked the plotting script afterward. These commands put new evidence under the ignored work directory.

```powershell
.venv/Scripts/python tools/run_phase2.py --kernel build/ipl_kernel.exe --output work/phase2-reproduced
.venv/Scripts/python tools/phase2_stream.py --kernel build/ipl_kernel.exe --output work/phase2-reproduced
```

On Linux or macOS, use the activated environment's `python` and `build/ipl_kernel`. To regenerate Figures 01?15 from archived raw evidence, run `python tools/plot_phase2.py results/phase2` (or point it at a copy to keep the archived PNGs untouched).

## Build and run

Use Python 3.12, CMake 3.20 or later, and a C++17 compiler. Run the commands from the repository root.

**Linux or macOS with a configured compiler**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DPython3_EXECUTABLE="$(command -v python)"
cmake --build build --parallel
ctest --test-dir build --output-on-failure
python tools/generate_test_images.py work/demo
python tools/lab.py --kernel build/ipl_kernel isp work/demo/scene.png work/demo/isp.png --config configs/isp.json --reference work/demo/scene.png --metrics work/demo/isp.json
python tools/lab.py --kernel build/ipl_kernel median work/demo/noisy.png work/demo/median.png --params 3 --reference work/demo/mono.png --metrics work/demo/median.json --warmups 3 --reps 21
python tools/run_experiments.py --kernel build/ipl_kernel --output work/reproduced
```

**Windows PowerShell with workspace-local Zig and Ninja**

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt cmake ninja ziglang==0.17.1
$env:Path = "$PWD\.venv\Scripts;$env:Path"
$zig = (Resolve-Path .venv/Lib/site-packages/ziglang/zig.exe).Path
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release "-DCMAKE_CXX_COMPILER=$zig;c++" "-DPython3_EXECUTABLE=$PWD/.venv/Scripts/python.exe"
cmake --build build
ctest --test-dir build --output-on-failure
.venv/Scripts/python tools/generate_test_images.py work/demo
.venv/Scripts/python tools/lab.py --kernel build/ipl_kernel.exe isp work/demo/scene.png work/demo/isp.png --config configs/isp.json --reference work/demo/scene.png --metrics work/demo/isp.json
.venv/Scripts/python tools/lab.py --kernel build/ipl_kernel.exe median work/demo/noisy.png work/demo/median.png --params 3 --reference work/demo/mono.png --metrics work/demo/median.json --warmups 3 --reps 21
.venv/Scripts/python tools/run_experiments.py --kernel build/ipl_kernel.exe --output work/reproduced
```

For a report using the original performance samples, append `--reuse-benchmarks results/benchmarks.json`. The full run measures the local machine and retains every timing sample. See the [test report](TEST_REPORT.md) and [benchmark report](BENCHMARK_REPORT.md) for the measured configuration.

## Architecture

```mermaid
flowchart LR
    A[Image files or seeded fixtures] --> B[Python CLI and OpenCV codecs]
    B --> C[C++17 kernel runner]
    C --> D[Spatial and edge filters]
    C --> E[Bayer and RGB stages]
    C --> F[Saturating integer filters]
    B --> G[Python quality metrics and figures]
    C --> G
    H[OpenCV references and Python integer oracle] --> G
```

The Python CLI exchanges RGB-interleaved or monochrome float64 buffers with the C++ runner. It supports configurable kernel parameters and borders, PNG output, reference quality metrics, and repeated kernel timing. `apps/` contains the runner, `include/` and `src/` contain kernels, `tools/` contains the CLI, fixture generator, benchmarks, and plotting, `configs/` contains experiment inputs, and `tests/` and `results/` contain verification and measurements. [Architecture and contracts](ARCHITECTURE.md)

| Module | Implementations |
|---|---|
| Spatial | Generic 2D cross-correlation, box averaging, direct and separable Gaussian, neighborhood median |
| Edge and detail | Sobel x/y and magnitude, Laplacian, Laplacian sharpening, unsharp masking |
| ISP | Seeded Bayer sensor, black-level normalization, nearest and bilinear demosaicing for four patterns, Gray World and White Patch, 3×3 matrix, denoising, direct and LUT gamma, sharpening |
| Fixed-point | Quantize/dequantize, saturating add and multiply, rescaling, generic correlation and Gaussian with separate coefficient and accumulator widths |

The educational ISP simulates a sensor from linear RGB. It applies black-level correction, demosaicing, white balance, optional color correction, denoising, gamma and sharpening. `configs/isp.json` shows the stage settings. Set `blc` to `false` to bypass black subtraction, or set a processing stage to `null` to bypass it. Setting demosaic to `null` returns the last 2D intermediate because subsequent stages operate on RGB. The matrix takes nine row-major values. Standard sRGB input is linearized before adding simulated sensor gains and noise. [Pipeline mathematics](docs/mathematical_background.md)

## Evaluation

| Measurement | Result |
|---|---:|
| Synthetic RGGB, nearest / bilinear / OpenCV | 38.21 / 41.78 / 41.78 dB |
| 6% impulse noise, input / box / Gaussian / median | 17.79 / 31.29 / 30.07 / 44.89 dB |
| Synthetic ISP, demosaiced to rendered | 25.27 → 40.16 dB |
| NASA image, demosaiced to rendered | 24.57 → 21.81 dB |
| 8-fractional-bit Gaussian, 32-bit accumulator | 58.79 dB vs. float64 |
| Independent integer verification | 98,304 / 98,304 codes, zero mismatches |

The denoising sweep selects windows on a development scene, then evaluates at the same noise levels on a separately seeded scene. It records MSE, RMSE, MAE, PSNR, SSIM, edge MAE, and runtime. The NASA photo demonstrates a failure case for default ISP settings: its full render has a cyan cast and lower fidelity than the demosaiced intermediate. Display transfer, white balance, smoothing, and the synthetic sensor all affect these image-domain scores. [Experiment data](results/experiments.json)

![Precision and accumulator width](results/09-precision.png)

The fixed-point model takes unsigned 8-bit pixel codes and signed coefficients with independently specified total and fractional widths. It rounds ties away from zero and counts clipping after each accumulator addition. The Gaussian sweep compares 4, 8, 12, and 16 fractional bits and 16-, 24-, and 32-bit accumulators. At 12 fractional bits the 16-bit accumulator clipped **77,559** tap additions. At 8 fractional bits and with adequate headroom, the error on this crop was already near the 8-bit pixel quantization floor. [Numerical verification](docs/numerical_verification.md)

## Release performance

Single-thread medians at 1280×720 on Ryzen 7 5700X3D, Windows 11, Clang 22.1.8, `-O3 -DNDEBUG`, OpenCV 4.14.0, three warmups and 21 measurements.

| Operation | Median ms | P95 ms | MPix/s |
|---|---:|---:|---:|
| Gaussian direct | 38.21 | 43.38 | 24.1 |
| Gaussian separable | 16.26 | 17.62 | 56.7 |
| Gaussian fixed | 139.27 | 150.36 | 6.6 |
| Gaussian OpenCV | 2.71 | 3.25 | 340.2 |
| Gamma direct | 14.20 | 16.30 | 64.9 |
| Gamma LUT | 3.28 | 3.51 | 280.8 |

These intervals exclude file I/O and caller allocation. Fixed-point timing includes per-tap saturation accounting and excludes input/weight quantization. OpenCV uses an optimized backend. [Benchmark method](docs/benchmark_methodology.md) · [Raw timings](results/benchmarks.json)

## Verification and handoff

The local Release and UBSan-instrumented Debug builds each passed five CTest suites covering analytic fixtures, OpenCV agreement, the independent integer oracle, scalar fixed arithmetic, and deterministic CLI integration. The Ubuntu GitHub Actions workflow is prepared for hosted execution. [Test report](TEST_REPORT.md)

The pipeline uses simplified sensor physics, generic gamma, and scene-dependent AWB. The performance measurements apply to the recorded CPU and software configuration. [Limitations](docs/limitations.md)

[All 13 figures and provenance](results/INDEX.md) · [Engineering delivery report](DELIVERY_REPORT.md) · [License and attribution](docs/attribution.md)
