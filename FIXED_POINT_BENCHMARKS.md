# Fixed-point performance benchmarks

Release build on Windows 11 with Ryzen 7 5700X3D, Clang 22.1.8, `-O3 -DNDEBUG`, single thread. Input is a seeded contiguous normalized grayscale buffer. The 7×7 Gaussian uses σ=1.4 and reflect borders. F=12 rows use 8-bit input/output, 16-bit coefficients, 32-bit accumulator, and, in the numerical study variants, 32-bit modeled products. The legacy model uses a native wide exact product. Both are equivalent at this width. Three warmups precede 21 raw samples per row. The interval includes traversal, arithmetic, output writes and enabled diagnostics. File I/O, Python and preparation are outside it. P99 is omitted given the sample count.

| Variant | 640×480 median (ms) | 1280×720 median (ms) | 1920×1080 median (ms) |
|---|---:|---:|---:|
| float64 | 12.978 | 37.404 | 86.031 |
| Baseline fixed | 45.588 | 138.793 | 309.452 |
| golden | 87.602 | 297.279 | 581.245 |
| interior | 58.879 | 172.525 | 389.368 |
| proof | 31.827 | 94.293 | 210.879 |
| silent | 17.064 | 51.492 | 111.045 |

The raw evidence includes the mean, median, P95, standard deviation, throughput, and golden-relative speedup for every format and resolution. At 1280×720 and F=12, silent reached 17.90 MPix/s versus 6.64 MPix/s for Baseline fixed and 3.10 MPix/s for enhanced golden. P95 was 56.09 ms silent, 187.87 ms legacy, and 425.83 ms golden. The counted proof variant took 94.29 ms median, about 1.83× the silent variant. This compares bundled diagnostic tracking to identical numerics without diagnostics. These are host measurements and do not estimate hardware throughput.

The archived 2.709 ms OpenCV Gaussian was a different implementation and numerical format. It is retained as historical context. This run's controlled cross-variant inference uses identical fixed formats and input; its float64 path provides the quality comparator.

[Raw timings](results/numerical-studies/timings.json) · [Experiment manifest](results/numerical-studies/manifest.json) · [Optimization design](docs/research/fixed_point_optimization.md)
