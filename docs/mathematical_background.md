# Mathematical background

## Spatial filtering

The output at row y, column x, channel c is the sum of K[j,i] × I[y+j−r,x+i−s,c], where r and s are the center offsets. This is cross-correlation. Mathematical convolution reverses both kernel axes. Symmetric Gaussian and box weights give the same result in both conventions, while a derivative reverses sign.

Zero extension contributes no term, replication clamps the coordinate, and reflection repeats the endpoint with period 2N. For a width of three the reflected signal extends as `c b a | a b c | c b a`. No renormalization is applied at zero-padded borders.

The box uses uniform weights 1/(h×w). Gaussian weights are exp(−t²/(2σ²)) divided by their sum. Their outer product yields the 2D kernel. Two one-dimensional passes reduce k² taps per pixel to 2k at the cost of an intermediate image. Median uses selection on the local k² samples. Expected work is proportional to window area, and nonlinear ranking can alter fine textures.

Sobel combines first differences with orthogonal smoothing. Gradient magnitude is hypot(Gx,Gy). The four-neighbor Laplacian is the sum of neighbors minus four times the center. Unsharp masking computes I + a(I−G*I), whereas Laplacian sharpening computes I−aΔI. Both boost high spatial frequencies including noise. Signed responses remain available for analysis, and display encoding clips to the legal range.

## ISP

Bayer sampling selects one channel by the parity of row and column. Bilinear interpolation averages nearest like-colored neighbors in the local 3×3 window. Samples at the opposite chromatic site use diagonals, and interior green estimates at a red or blue site use four axial neighbors. The nearest variant picks the first of those candidates in row-major order. Borders restrict the candidate set to valid samples.

The synthetic sensor multiplies linear RGB by channel gains, uses independent normal perturbations with variance read² + shot² × signal, clips, then quantizes into the integer code range. Black correction computes clamp((code−black)/(white−black),0,1).

Gray World adjusts each channel mean toward their arithmetic mean. White Patch scales each nonzero channel peak to one. An unobserved channel keeps unit gain. Colored scenes and absent neutral highlights can cause false corrections. Even exact relative gain recovery leaves a common exposure factor undetermined. The optional 3×3 matrix multiplies linear RGB and clips each output channel.

The renderer applies x^g directly or uses the nearest table sample round(x × (L−1)). Standard sRGB instead uses a linear toe and an affine power function on the upper segment. Input photography is decoded using the inverse sRGB curve before applying the toy sensor.

## Quality metrics

MSE averages squared channel errors, RMSE takes its square root, and MAE averages absolute errors. PSNR is −10 log10(MSE) for peak one. JSON represents infinite PSNR with null. SSIM uses an 11×11 Gaussian window with σ=1.5, reflect borders, constants 0.01² and 0.03², and a mean over pixels and channels. Reported Bayer chroma error averages the absolute errors in R−G and B−G. It serves as a proxy for false color. Denoising edge MAE is restricted to ground-truth gradient magnitudes greater than 0.025.
