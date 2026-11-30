#include "ipl/filters.h"

#include <numeric>

namespace ipl {
int BorderIndex(int i, int length, Border border) {
  if (i >= 0 && i < length) return i;
  if (border == Border::kZero) return -1;
  if (border == Border::kReplicate) return std::clamp(i, 0, length - 1);
  const int period = 2 * length;
  i %= period;
  if (i < 0) i += period;
  return i < length ? i : period - 1 - i;
}

void ValidateKernel(int rows, int cols, std::size_t count) {
  if (rows < 1 || cols < 1 || rows > 127 || cols > 127 || rows % 2 == 0 ||
      cols % 2 == 0 || count != static_cast<std::size_t>(rows) * cols) {
    throw std::invalid_argument(
        "Kernel must have matching odd dimensions in [1, 127]");
  }
}

void Correlate(const Image& in, Image& out, const std::vector<double>& kernel,
               int rows, int cols, Border border) {
  ValidateKernel(rows, cols, kernel.size());
  for (int y = 0; y < in.rows; ++y) {
    for (int x = 0; x < in.cols; ++x) {
      for (int c = 0; c < in.channels; ++c) {
        double sum = 0;
        for (int ky = 0; ky < rows; ++ky) {
          const int sy = BorderIndex(y + ky - rows / 2, in.rows, border);
          if (sy < 0) continue;
          for (int kx = 0; kx < cols; ++kx) {
            const int sx = BorderIndex(x + kx - cols / 2, in.cols, border);
            if (sx >= 0) sum += in.At(sy, sx, c) * kernel[ky * cols + kx];
          }
        }
        out.At(y, x, c) = sum;
      }
    }
  }
}

std::vector<double> Gaussian(int size, double sigma) {
  ValidateKernel(1, size, size);
  if (!(sigma > 0) || !std::isfinite(sigma)) {
    throw std::invalid_argument("Sigma must be positive and finite");
  }
  std::vector<double> weights(size);
  for (int i = 0; i < size; ++i) {
    const double z = (i - size / 2) / sigma;
    weights[i] = std::exp(-0.5 * z * z);
  }
  const double sum = std::accumulate(weights.begin(), weights.end(), 0.0);
  for (double& weight : weights) weight /= sum;
  return weights;
}

std::vector<double> Outer(const std::vector<double>& values) {
  std::vector<double> matrix;
  matrix.reserve(values.size() * values.size());
  for (double y : values) {
    for (double x : values) matrix.push_back(y * x);
  }
  return matrix;
}

void Median(const Image& in, Image& out, int size, Border border,
            std::vector<double>& scratch) {
  ValidateKernel(size, size, scratch.size());
  for (int y = 0; y < in.rows; ++y) {
    for (int x = 0; x < in.cols; ++x) {
      for (int c = 0; c < in.channels; ++c) {
        int i = 0;
        for (int dy = -size / 2; dy <= size / 2; ++dy) {
          const int sy = BorderIndex(y + dy, in.rows, border);
          for (int dx = -size / 2; dx <= size / 2; ++dx) {
            const int sx = BorderIndex(x + dx, in.cols, border);
            scratch[i++] = sy < 0 || sx < 0 ? 0 : in.At(sy, sx, c);
          }
        }
        const auto center = scratch.begin() + scratch.size() / 2;
        std::nth_element(scratch.begin(), center, scratch.end());
        out.At(y, x, c) = *center;
      }
    }
  }
}
}  // namespace ipl
