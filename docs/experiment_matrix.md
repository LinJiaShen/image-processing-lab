# Experiment matrix

| Study | Controlled variables | Output |
|---|---|---|
| Denoising | Gaussian and impulse noise, three intensities, 3/5/7 windows, separate seeds | Quality, edge error, time |
| Bayer | Four patterns, nearest, bilinear, OpenCV | Reconstruction and chroma errors |
| AWB | Neutral and colored scenes, known gains | Estimated gains and residual |
| Fixed | Signed coefficient fractions 4/8/12/16, accumulator 16/24/32, positive and signed kernels | Pixel errors, clipping, integer agreement |
| Throughput | Three sizes, warmups, repeated release runs | Latency and throughput |
