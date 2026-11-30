#ifndef IPL_FIXED_STUDY_H_
#define IPL_FIXED_STUDY_H_

#include <cstdint>
#include <type_traits>
#include <utility>

#include "ipl/filters.h"

namespace ipl {
struct StudyFormat {
  int input_bits;
  int coefficient_bits;
  int fraction;
  int product_bits;
  int accumulator_bits;
  bool truncate;
  bool end_only;
};

struct StudyStats {
  std::uint64_t taps = 0;
  std::uint64_t products = 0;
  std::uint64_t accumulators = 0;
  std::uint64_t outputs = 0;
  std::uint64_t affected = 0;
  std::int64_t product_min = 0;
  std::int64_t product_max = 0;
  std::int64_t prefix_min = 0;
  std::int64_t prefix_max = 0;
};

enum class StudyVariant { kGolden, kInterior, kProof, kSilent };

class FixedStudy {
 public:
  FixedStudy(const Image& input, const std::vector<double>& kernel, int rows,
             int cols, StudyFormat format);
  StudyStats Run(const Image& shape, Image& output, Border border,
                 StudyVariant variant) const;

  std::pair<std::int64_t, std::int64_t> product_range() const {
    return product_range_;
  }
  std::pair<std::int64_t, std::int64_t> prefix_range() const {
    return prefix_range_;
  }

 private:
  template <bool Interior, bool Count, bool Proven>
  StudyStats Process(const Image& shape, Image& output, Border border) const;

  StudyFormat format_;
  int input_rows_;
  int input_cols_;
  int input_channels_;
  int rows_;
  int cols_;
  int peak_;
  std::vector<int> pixels_;
  std::vector<std::int64_t> weights_;
  std::pair<std::int64_t, std::int64_t> product_range_{};
  std::pair<std::int64_t, std::int64_t> prefix_range_{};
};
}  // namespace ipl
#endif  // IPL_FIXED_STUDY_H_
