# Limitations and deferred work

- The sensor is synthetic. It has a simple independent Gaussian read and signal-dependent approximation, with no optical response, lens shading, analog noise correlations, or real RAW container support.
- The two interpolators exhibit aliasing and false color at high spatial frequencies. Valid-sample extension differs from OpenCV at image borders.
- Gray World and White Patch can alter intentionally colored scenes. The matrix demonstrates linear mixing with no calibration measurements.
- Generic gamma and sRGB produce different midtones. Rendered versus sRGB reference scores include the transfer and exposure differences.
- Float64 buffers and subprocess communication favor reproducibility and numerical inspection over embedded deployment. Reported kernel runtime excludes this boundary.
- Kernels accept odd dimensions through 127. The median has per-pixel selection work. SIMD, parallel kernels, integral box filtering, bilateral filtering, edge-aware demosaicing, fixed-point unsharp and gamma, and embedded benchmarking are deferred.
- The baseline uses unsigned 8-bit input/output and signed fixed coefficients. the numerical study covers unsigned 8?12-bit input/output with modeled product limits and selectable per-add or end-only clipping. A different accumulation or saturation policy can change the result.
- Streaming is a grayscale Float64 software model. Its line/window storage figures are theoretical, and the CLI keeps full-frame buffers. Integer streaming, RTL, FPGA synthesis, hardware timing, area, and power remain outside scope.
- The checked-in Ubuntu workflow is prepared for GitHub Actions. Windows Release and Debug UBSan were verified locally. The Windows Zig address-sanitizer canary did not detect the intentional out-of-bounds write. Hosted Ubuntu execution is pending.
