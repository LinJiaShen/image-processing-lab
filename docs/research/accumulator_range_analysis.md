# Accumulator range analysis

Let M = 2^B − 1 for an unsigned B-bit input and let q[i] be the quantized coefficient. For any row-major prefix j, its exact no-clipping bounds are M times the sum of negative q through j and M times the sum of positive q through j. The full negative and positive sums bound every prefix. Repeated border samples can make these bounds loose at individual border sites. An interior sign mask attains each endpoint by activating either the positive or negative taps at maximum. A zero-sum kernel can have large positive and negative bounds even when its DC response is zero.

The product interval is [min(0, M min(q)), max(0, M max(q))]. To size either interval [L,U], take the least signed width W such that −2^(W−1) ≤ L and U ≤ 2^(W−1)−1. The guard requirement is the difference between required accumulator and product widths. Both representations retain F fractional bits until final division. The more conservative magnitude bound M Σ|q| can be useful when only the absolute coefficient sum is known.

For the baseline study 5×5 Gaussian, F=12 quantizes the coefficients to a sum of 4090, close to the ideal 4096. A maximum 8-bit image gives a bound of 1,042,950 codes and requires a signed 21-bit accumulator. The 16-bit positive limit is 32,767, only 8.0 output codes after dividing by 4096. The 64×64 crop replay reached a maximum pre-clamp candidate of 76,797, with 77,559 clamps over 102,400 tap opportunities and 4,096 affected pixels. No product or final output clips occurred. Scaling and insufficient accumulator width dominate. The small normalization deficit does not explain the result.

For the F=12 Laplacian with a 12-bit input, the zero-sum kernel spans [−67,092,480, +67,092,480], requiring 27 signed bits. Both bounds were attained by the sign masks. Product width alone also requires 27 signed bits for the negative center term.

## Recommended configurations under the frozen objective

For the evaluated 5×5 Gaussian and RMSE ≤ 0.002 with zero theoretical arithmetic clipping, choose nearest ties away, per-tap saturation, an 11-bit coefficient with 8 fractional bits and a 24-bit accumulator. The 32-bit product was used in every primary sweep row. Widths below are theoretical minima for the same coefficients, with no guard margin beyond that provided by exact range analysis.

| Input bits | Required product bits | Required accumulator bits | Held-out RMSE |
|---:|---:|---:|---:|
| 8 | 14 | 17 | 0.00114517 |
| 10 | 16 | 19 | 0.00029688 |
| 12 | 18 | 21 | 0.00007324 |

These choices minimize accumulator width and then fractional width within the measured grid. They are specific to this kernel and crop tolerance, and exclude interface, synthesis and deployment constraints. Full sweep, stress counts and error maps are in the numerical study evidence.
