#ifndef IPL_ISP_H_
#define IPL_ISP_H_
#include <array>
#include <string>

#include "ipl/image.h"

namespace ipl {
int BayerChannel(const std::string& pattern, int y, int x);
void ValidatePattern(const std::string& pattern);
void Demosaic(const Image& in, Image& out, const std::string& pattern,
              bool nearest);
std::array<double, 3> WhiteBalance(const Image& in, Image& out, bool peak);
void ColorMatrix(const Image& in, Image& out,
                 const std::vector<double>& matrix);
}  // namespace ipl
#endif  // IPL_ISP_H_
