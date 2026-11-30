#include <iostream>
#include <stdexcept>

#include "ipl/fixed.h"
#include "ipl/fixed_study.h"

int main() {
  std::uint64_t clips = 0;
  if (ipl::Quantize(-0.125, 8, 2) != -1 || ipl::Quantize(0.125, 8, 2) != 1 ||
      ipl::RoundScale(-6, 2) != -2 || ipl::Dequantize(-6, 2) != -1.5 ||
      ipl::AddFixed(120, 12, 8, clips) != 127 || clips != 1 ||
      ipl::AddFixed(-128, -1, 8, clips) != -128 || clips != 2 ||
      ipl::MultiplyFixed(-3, 2, 8, 2, clips) != -2 ||
      ipl::MultiplyFixed(127, 127, 8, 2, clips) != 127 || clips != 3) {
    std::cerr << "Fixed arithmetic contract failed\n";
    return 1;
  }
  try {
    ipl::AddFixed(128, 0, 8, clips);
    std::cerr << "Out-of-format word accepted\n";
    return 1;
  } catch (const std::invalid_argument&) {
  }

  const ipl::Image source(2, 3, 1);
  const ipl::Image wrong_shape(3, 2, 1);
  ipl::Image output(3, 2, 1);
  const ipl::FixedStudy study(source, {1.0}, 1, 1,
                              {8, 8, 0, 16, 16, false, false});
  try {
    study.Run(wrong_shape, output, ipl::Border::kReflect,
              ipl::StudyVariant::kGolden);
  } catch (const std::invalid_argument&) {
    return 0;
  }
  std::cerr << "Equal sample count accepted with different geometry\n";
  return 1;
}
