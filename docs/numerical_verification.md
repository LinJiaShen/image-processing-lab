# Numerical verification

Pixel input codes are unsigned 8-bit with range 0 through 255. Coefficients are signed two's-complement values stored in int64. For total width B and fraction F the scale is 2^F, the integer code range is [−2^(B−1),2^(B−1)−1], and the real range is that interval divided by the scale. The filter accepts B from 2 through 24 and F from 0 through B−1. The signed accumulator accepts widths 2 through 48.

Round coefficient and pixel conversion to nearest with ties away from zero. Clip coefficients to format before multiplication. Visit taps in row-major order, multiplying exact integer codes and clipping the sum after each addition. The accumulator is scaled by 2^F. Divide by 2^F with ties away from zero and then clip to [0,255]. Applied accumulator saturations count individual tap events; output saturations count samples and coefficient saturations count taps. The maximum product magnitude is at most 255 × 2^23, and an already clipped accumulator is bounded by 2^47, so their sum fits int64. Scalar fixed addition and multiplication validate operand ranges, widen, and saturate as well.

Python's arbitrary-precision oracle uses a separate traversal and magnitude-based division. Compare integer codes and all counters under the same arithmetic contract. Float error measures approximation to clipped float64 output, while the integer oracle measures arithmetic agreement. The raw results report both comparisons, including coefficient error and sum.

Increasing F improves coefficient representation only while accumulator headroom suffices. A normalized positive kernel can lose or gain DC response after quantization, so its quantized coefficient sum is tracked. The last precision gains can disappear into input/output quantization. For signed kernels, order-sensitive saturation can erase cancellations, so comparing a final saturated output alone is insufficient.

The local executable is a software model suitable for making RTL expectations explicit. No physical synthesis, timing closure, power modeling, or FPGA measurements were performed.
