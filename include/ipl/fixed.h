#ifndef IPL_FIXED_H_
#define IPL_FIXED_H_
#include <cstdint>

#include "ipl/filters.h"

namespace ipl {
struct FixedStats {
  std::uint64_t overflow = 0;
  std::uint64_t saturation = 0;
};

std::int64_t Quantize(double value, int bits, int fraction);
double Dequantize(std::int64_t code, int fraction);
std::int64_t AddFixed(std::int64_t a, std::int64_t b, int bits,
                      std::uint64_t& clips);
std::int64_t MultiplyFixed(std::int64_t a, std::int64_t b, int bits,
                           int fraction, std::uint64_t& clips);
std::int64_t RoundScale(std::int64_t value, int fraction);
std::size_t PrepareFixed(const Image& in, const std::vector<double>& kernel,
                         int bits, int fraction, std::vector<int>& pixels,
                         std::vector<std::int64_t>& weights);
void FixedCorrelate(const Image& in, Image& out, const std::vector<int>& pixels,
                    const std::vector<std::int64_t>& weights, int rows,
                    int cols, int fraction, int accumulator_bits, Border border,
                    FixedStats& stats);
}  // namespace ipl
#endif  // IPL_FIXED_H_
