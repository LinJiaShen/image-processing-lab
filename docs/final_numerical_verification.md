# Final numerical verification

## Trace the clipping case

The revised handoff preserves the baseline study replay and the numerical study precision sweep. The unsigned B-bit input ceiling is M = 2^B − 1. A coefficient w is represented by q ≈ w × 2^F. Products retain F fractional bits. For every prefix ending at tap j, the unsaturated sum lies between M times the sum of negative q through j and M times the sum of positive q through j. The full negative and positive sums bound all prefixes. A zero coefficient sum can still hide large terms of both signs. Interior sign masks achieve the range endpoints. [Derivation and measured extrema](research/accumulator_range_analysis.md)

At 8-bit input and F=12, the baseline study Gaussian's quantized coefficient sum is 4090. The theoretical positive bound is 255 × 4090 = **1,042,950 codes**, so the accumulator needs 21 signed bits. A signed 16-bit accumulator tops out at 32,767 codes, or about eight rescaled output levels. The measured crop reached a pre-clamp candidate of 76,797 and logged **77,559 clamps in 102,400 eligible tap additions**. All 4,096 output samples were affected. Product clips and final output clips were both zero. Increasing F increases the integer-domain sum roughly by a factor of two per bit until the quantized weights or a format limit changes. [Replay data](../results/numerical-studies/numeric.json)

## Manually traceable signed example

The existing boundary regression uses an 8-bit maximum input [255,255,255] and taps [2,2,−1.5]. With F=1 the taps encode as [4,4,−3]. The signed 11-bit accumulator tops out at 1023. At the center:

| Step | Per-tap clamp | End-only clamp |
|---|---:|---:|
| Add +1020 | 1020 | 1020 |
| Add +1020 | 1023 | 2040 |
| Add −765 | 258 | 1275 |
| Final accumulator | 258 | 1023 |
| Rescale with nearest, ties away | 129 | 512 |
| Clip to unsigned 8-bit | 129 | 255 |

The product width in this fixture admits all three products. A narrow product width would clip a tap **before** addition. An accumulator clamp discards part of the running sum, and a later negative tap cannot recover it. Final output clipping happens **after** rescaling. [Regression case](../tests/phase2_verify.py) · [C++ arithmetic](../src/fixed_study.cc) · [Independent oracle](../tools/study_oracle.py)

## Evidence and limits

- The independent sweep compared **111,952** integer output codes across 192 precision and 80 stress configurations. All outputs and enabled diagnostics agreed. The timed matrix separately compared **26,419,200** output codes among fixed implementations. [Numeric data](../results/numerical-studies/numeric.json) · [Timing data](../results/numerical-studies/timings.json)
- At the evaluated **0.002** normalized RMSE tolerance, the evaluated 5×5 Gaussian met the objective at 11 total coefficient bits, F=8 and a 24-bit accumulator for 8-, 10- and 12-bit inputs. The corresponding theoretical accumulator minima are 17, 19 and 21 bits. The benchmarked 7×7 F=8 format had about 0.0101 RMSE at 720p and missed that tolerance. [Range analysis](research/accumulator_range_analysis.md) · [Benchmark data](../results/numerical-studies/timings.json)
- The C++ proof dispatch skips clamps only when the conservative ranges fit. The fallback preserves the required product and accumulation limits. The counted proof path took **94.293 ms** median at 720p, versus **51.492 ms** with diagnostic counters and extrema disabled. Float64 took **37.404 ms**. CPU runtime depends on the work in the loop, compiler and host. Integer operations alone do not guarantee faster execution. [Optimization analysis](research/fixed_point_optimization.md) · [Benchmark report](../FIXED_POINT_BENCHMARKS.md)

The host range proof bounds each product below 2^35 and the sum of absolute products below 2^50 for the supported format and largest kernel. Signed 64-bit arithmetic has headroom before any modeled clamp. The full-width signed limits use numeric_limits rather than constructing them with a signed shift. The software comparisons establish code agreement under this contract. An RTL handoff would also require implementation-specific equivalence, reset, framing, backpressure and timing verification. [Contract audit](research/numerical_contract_audit.md)
