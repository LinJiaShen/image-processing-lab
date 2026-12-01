# Experimental method

Deterministic fixtures exercise Gaussian and signed kernels under different coefficient and accumulator widths. Stress inputs probe extrema and clipping. An independent integer oracle verifies output codes and recorded diagnostics. The 5?5 recommendation uses a normalized RMSE bound of 0.002 and excludes formats whose theoretical ranges require clipping.

Runtime comparisons use identical inputs, coefficients, border modes and arithmetic contracts, with setup and I/O outside the timed interval. The comparison isolates border handling, provably redundant clamps, and diagnostic tracking.

ISP settings are selected on development fixtures and evaluated on separately seeded fixtures and a held-out NASA image. PSNR and SSIM use a common transfer domain. The stream test compares ordered grayscale outputs to full-frame correlation.

The [measurement manifest](../../results/numerical-studies/manifest.json) records input configuration, seeds, commands and metrics.
