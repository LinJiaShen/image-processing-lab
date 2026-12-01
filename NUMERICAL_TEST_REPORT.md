# Numerical regression results

The numerical regression suite checks fixed variants against independent integer codes and counters, including rounding ties, invalid widths, saturation order, RGB transfer, and ISP stage isolation. It also checks streaming equivalence for all three borders and inputs smaller than the window.

| Evidence | Cases | Compared output samples | Mismatches |
|---|---:|---:|---:|
| Precision sweep vs. oracle | 192 | 110,592 | 0 |
| Worst-case fixtures vs. oracle | 80 | 1,360 | 0 |
| Optimized and golden variants vs. the baseline study in timed matrix | 24 | 26,419,200 | 0 |
| Streaming vs. full frame | 18 | 19,814,400 | 0 |

All enabled counters agreed, and deterministic numeric and ISP measurements reproduced exactly. [Test entry point](tests/phase2_verify.py) ? [Fixed study data](results/numerical-studies/numeric.json) ? [Streaming verification](results/numerical-studies/streaming.json)
