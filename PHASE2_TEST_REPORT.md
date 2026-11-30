# Phase II test report

Before changes, all five Phase I test suites passed at f03a396. After implementation, all six CTest cases passed in Windows Release and Debug with verified UBSan. The original five are analytic, opencv, integer, integration and fixed_arithmetic. The added phase2 suite checks the four fixed variants against independent integer codes and counted statistics, rounding ties, invalid widths, saturation ordering, RGB transfer and ISP stage isolation. It also compares full-frame to sequential output for all three borders and for images smaller than the window.

| Evidence | Cases | Compared output samples | Mismatches |
|---|---:|---:|---:|
| Precision sweep vs. oracle | 192 | 110,592 | 0 |
| Worst-case fixtures vs. oracle | 80 | 1,360 | 0 |
| Optimized and golden variants vs. Phase I in timed matrix | 24 | 26,419,200 | 0 |
| Streaming vs. full frame | 18 | 19,814,400 | 0 |

All enabled counters agreed in their comparisons. The original Phase I experiment runner was also replayed with archived performance samples in an ignored output directory. All Phase I non-timing experiment values agreed exactly, and the original artifacts are unchanged. The Phase II numeric and ISP studies were independently replayed from the final executable and also matched their non-timing values exactly.

A parallel benchmark process held the Windows runner executable during an optional streaming build attempt. The linker reported permission denied. After the benchmark exited, the same build linked and its tests passed. An initial C++17 build warned about lambda capture of structured bindings, a C++20 extension. The code now captures named pairs. An initial saturation-order fixture clipped both final values to the same output ceiling. The revised analytic fixture isolates accumulator ordering without masking the difference at output. No experimental thresholds changed.

The address-sanitizer canary remains ineffective on this Windows Zig toolchain. The signed-overflow canary was rerun. Ubuntu CI is configured and unexecuted remotely. No installed WSL distribution was available.

[Test entry point](tests/phase2_verify.py) · [Raw fixed evidence](results/phase2/numeric.json) · [Streaming verification](results/phase2/streaming.json)

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](docs/measurement_provenance.md)
