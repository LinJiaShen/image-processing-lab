# Final verification and publication review

This report records the Windows verification of the measured implementation. Original measurement and delivery identifiers are linked to equivalent revisions in this distribution. Archived measurements and input configurations retain their original values. [Measurement provenance](docs/measurement_provenance.md)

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

## Reproduction and results

The reproduction commands regenerated the demo, spatial and ISP experiments, numerical studies, and streaming comparisons. Deterministic metrics and plot inputs matched the archived evidence. The published timing tables use the recorded benchmark runs.

The input configuration, photo hash, benchmark sample counts, and source revisions are recorded with the evidence. [Numerical report](docs/final_numerical_verification.md) ? [Benchmark report](FIXED_POINT_BENCHMARKS.md) ? [Manifest](results/numerical-studies/manifest.json)
