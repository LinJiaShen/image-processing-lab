#ifndef IPL_IMAGE_H_
#define IPL_IMAGE_H_

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <vector>

namespace ipl {
struct Image {
  int rows;
  int cols;
  int channels;
  std::vector<double> pixels;

  Image(int height, int width, int depth)
      : rows(height), cols(width), channels(depth) {
    if (rows < 1 || cols < 1 || rows > 16384 || cols > 16384 ||
        (channels != 1 && channels != 3)) {
      throw std::invalid_argument("Invalid image dimensions or channels");
    }
    pixels.resize(static_cast<std::size_t>(rows) * cols * channels);
  }

  std::size_t Index(int y, int x, int c) const {
    return (static_cast<std::size_t>(y) * cols + x) * channels + c;
  }
  double& At(int y, int x, int c = 0) { return pixels[Index(y, x, c)]; }
  double At(int y, int x, int c = 0) const { return pixels[Index(y, x, c)]; }
};

inline double Unit(double value) { return std::clamp(value, 0.0, 1.0); }
}  // namespace ipl
#endif  // IPL_IMAGE_H_
