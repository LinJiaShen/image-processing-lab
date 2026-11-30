#ifndef IPL_FILTERS_H_
#define IPL_FILTERS_H_
#include <vector>

#include "ipl/image.h"

namespace ipl {
enum class Border { kZero, kReplicate, kReflect };
int BorderIndex(int i, int length, Border border);
void ValidateKernel(int rows, int cols, std::size_t count);
void Correlate(const Image& input, Image& output,
               const std::vector<double>& kernel, int rows, int cols,
               Border border);
std::vector<double> Gaussian(int size, double sigma);
std::vector<double> Outer(const std::vector<double>& values);
void Median(const Image& input, Image& output, int size, Border border,
            std::vector<double>& scratch);
}  // namespace ipl
#endif  // IPL_FILTERS_H_
