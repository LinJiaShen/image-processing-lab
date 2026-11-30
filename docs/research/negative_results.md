# Negative results and limits

- F=4 produced large Gaussian normalization error. Larger F caused pervasive clipping with too few accumulator bits. Even with adequate width, measured RMSE was nonmonotonic because individual quantized taps and their sum changed. Both coefficient total widths represented the tested coefficients for the primary sweep.
- The 7×7 benchmark's F=8 configuration yielded roughly 0.010 RMSE, versus 0.00126 for F=12. The F=8 recommendation applies to the 5×5 study kernel, crop and threshold.
- Fixed-point CPU runtime remained slower than the matching full-frame float64 path even after optimization. Enhanced instrumentation increased cost. Some P95 values were markedly above medians on the Windows host and should be treated as run-specific.
- The original ISP result remains visible. Applying a common sRGB transfer recovered only about 0.36 dB for the NASA render. Gray World failed on that scene and both automatic estimators overestimated blue gains on the colored fixture.
- Sharpening without denoising at strength 0.75 increased flat-field noise standard deviation to 1.55× and overshot the step by about 0.090. Denoising alone at σ=1.1 reduced noise to 0.36× but lowered development linear PSNR on this pipeline. The selected combination's development gain over doing neither was only about 0.01 dB.
- Full-frame and streaming host code have different storage and I/O wrappers. The theoretical buffer graph covers algorithmic sample storage only.
- Local signed-overflow instrumentation is verified on Windows. The local ASan canary does not diagnose its intentional write. No non-privileged Linux distribution was available in WSL. The hosted workflow remains unrun.
