# Final verification and publication review

The publication candidate is on local `main`, with the original Phase II delivery retained on `phase-ii`. The Phase I delivery `f03a396`, Phase I measured revision `8ece09e`, Phase II measured revision `d10c28c`, and Phase II delivery `ac2384c` are all ancestors of the candidate. The result directories, configs, license, and archived research reports retain their recorded evidence.

## Build and execution

| Verification | Result |
|---|---|
| Clean Windows Release build | Passed with Zig 0.17.1, Clang 22.1.8, Python 3.12.4, and Release optimization |
| Clean Windows Debug sanitizer-flag build | Passed with the same toolchain |
| CTest | 6/6 passed in each build: analytic, opencv, integer, integration, fixed_arithmetic, and phase2 |
| Independent integer and streaming regression | Passed in both builds, including signed saturation, borders and small geometries |
| UBSan canary | Deliberate signed overflow diagnosed, exit 3 |
| ASan canary | Intentional out-of-bounds write exited 0 without a diagnostic. Coverage remains unverified |
| Linux and hosted CI | No usable installed WSL distribution. The Ubuntu workflow is configured, with no hosted result |

The code review followed exact source paths and tests for RGB ordering, padding, gamma, bit shifts, host arithmetic bounds, optimized dispatch, deterministic fixtures and streaming flush. One defect was corrected. `FixedStudy::Run` previously accepted a different geometry with the same total sample count and could reinterpret prepared pixels. It now checks the geometry captured during preparation and the output buffer size. The existing native arithmetic suite now asserts rejection for 2×3 versus 3×2. Processing for compatible geometry retains the measured contract. Other native low-level buffer preconditions are documented. [Code walkthrough](docs/code_walkthrough.md)

## Reproduction and claims

The Windows commands in the README ran the synthetic demo, Phase I with archived timing samples, Phase II with fresh timing samples, and full-size streaming verification. Phase I and Phase II non-timing results matched exactly after excluding run provenance and sample timings. Phase II plot arrays matched element for element. All 13 Phase I and 18 Phase II replay figures decoded, as did the demo output. Fresh host latencies were collected for workflow verification. The public performance table quotes the archived measurement run.

The review recalculated the published numeric claims directly from archived files: sample totals, clamp denominators, medians and speedup, transfer-matched PSNR, recommended precision widths and storage. It resolved each measured source revision, compared the embedded configurations to tracked configs, verified the source photo hash in both phases, and checked the raw artifact inventory. [Numerical report](docs/final_numerical_verification.md) · [Benchmark report](PHASE2_BENCHMARK_REPORT.md) · [Manifest](results/phase2/manifest.json)

## Repository checks

The final scan checks all reachable Git trees and staged publication files, including metadata in PNG and NPZ artifacts. It checks credential-shaped values and machine paths, confirms the seven README figures and all local documentation links resolve, and identifies the largest tracked artifacts. The largest is the 6,013,406-byte compressed Phase II plot-array archive, retained because it reproduces figures independently of a new measurement run. Build trees, virtual environments and reproduction outputs are ignored. The MIT license and credited natural-image input are retained. [Attribution](docs/attribution.md)
