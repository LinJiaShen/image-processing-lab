# Benchmark report

The measured run used Windows 11 build 26300, AMD Ryzen 7 5700X3D, Zig-hosted Clang 22.1.8 with `-O3 -DNDEBUG`, and OpenCV 4.14.0. C++ and OpenCV each ran on one processing thread. Each algorithm and size has 21 stored samples following three warmups. Source revision `8ece09e20a544f1866b8fb56ffbcff54b7e82df4` contains the measured kernels and benchmark driver.

| Algorithm | 640脳480 median ms | 1280脳720 median ms | 1920脳1080 median ms |
|---|---:|---:|---:|
| Gaussian direct | 13.097 | 38.213 | 85.158 |
| Gaussian separable | 5.223 | 16.255 | 36.372 |
| Gaussian fixed | 47.206 | 139.268 | 334.367 |
| Box direct | 2.608 | 7.799 | 17.775 |
| Median | 26.929 | 80.522 | 174.817 |
| Sobel magnitude | 7.164 | 20.463 | 51.618 |
| Laplacian | 2.667 | 7.789 | 21.475 |
| Laplacian sharp | 2.856 | 8.650 | 20.944 |
| Unsharp | 7.029 | 20.767 | 49.923 |
| Gamma direct | 4.628 | 14.202 | 33.575 |
| Gamma LUT | 1.086 | 3.282 | 7.849 |
| Nearest Bayer | 9.967 | 31.043 | 73.040 |
| Bilinear Bayer | 9.964 | 29.749 | 70.456 |
| Gaussian OpenCV | 1.283 | 2.709 | 9.122 |
| Box OpenCV | 0.376 | 0.829 | 2.718 |
| Median OpenCV | 0.169 | 0.440 | 1.261 |
| Bayer OpenCV | 0.561 | 1.109 | 3.725 |

At 1280脳720, C++ separable Gaussian took 16.26 ms versus 38.21 ms direct. A 7脳7 kernel becomes two 7-tap passes, with another buffer traversal and per-tap border handling. OpenCV's 2.71 ms is consistent with a heavily optimized library backend, although this run did not isolate vectorization or memory traffic. The hardware-oriented fixed version took 139.27 ms. It executes explicit saturating arithmetic and counts events at each tap. The timing does not establish the independent cost of each operation.

The 4096-level gamma LUT took 3.28 ms versus 14.20 ms for the direct power function. The maximum tested error for exponent 1/2.2 was 0.01215 near black, and ramp RMSE was 0.000161. Median and Bayer OpenCV timings use different numerical formats from the independent kernels as documented in the methodology.

The raw JSON includes the full latency samples, mean, median, p95, sample standard deviation, and throughput for all 51 operation/resolution combinations. P99 and peak RSS are omitted for the reasons in the methodology. [Raw measurements](results/benchmarks.json) 路 [Methodology](docs/benchmark_methodology.md) 路 [Scaling figure](results/12-resolution-scaling.png)

Revision identifiers above refer to the original research history. [Measurement provenance and revision mapping](docs/measurement_provenance.md)
