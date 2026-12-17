#ifndef MATRIX_SCANNER_H
#define MATRIX_SCANNER_H

#include <stdint.h>

namespace wingsplit {

constexpr uint8_t kMaxRows = 6;
constexpr uint8_t kMaxCols = 10;
constexpr uint32_t kDebounceMs = 5;

class DebouncedMatrix {
 public:
  DebouncedMatrix(uint8_t rows, uint8_t cols);
  bool updateCell(uint8_t r, uint8_t c, bool rawPressed, uint32_t nowMs);
  bool isPressed(uint8_t r, uint8_t c) const;
  uint8_t rows() const { return rows_; }
  uint8_t cols() const { return cols_; }

 private:
  uint8_t rows_;
  uint8_t cols_;
  bool stable_[kMaxRows][kMaxCols];
  bool lastRaw_[kMaxRows][kMaxCols];
  uint32_t lastEdgeMs_[kMaxRows][kMaxCols];
};

// Quadrature Gray-code decoder for EC11 rotary encoder
class Ec11Decoder {
 public:
  Ec11Decoder() : prevState_(0x03), accum_(0) {}
  // Returns -1 (CCW detent), 0 (no full detent), or +1 (CW detent)
  int8_t sample(bool pinA, bool pinB);

 private:
  uint8_t prevState_;
  int8_t accum_;
};

} // namespace wingsplit

#endif // MATRIX_SCANNER_H
