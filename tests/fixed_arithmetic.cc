#include <iostream>
#include <stdexcept>

#include "ipl/fixed.h"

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
  } catch (const std::invalid_argument&) {
    return 0;
  }
  std::cerr << "Out-of-format word accepted\n";
  return 1;
}
