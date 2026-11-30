#ifndef IPL_STREAMING_H_
#define IPL_STREAMING_H_

#include <functional>

#include "ipl/filters.h"

namespace ipl {
// Calls read once per input sample and write once per output sample, both in
// row-major order. Output begins after the first complete required input rows.
void StreamCorrelate(int rows, int cols, const std::vector<double>& kernel,
                     int kh, int kw, Border border,
                     const std::function<double()>& read,
                     const std::function<void(double)>& write);
}  // namespace ipl
#endif  // IPL_STREAMING_H_
