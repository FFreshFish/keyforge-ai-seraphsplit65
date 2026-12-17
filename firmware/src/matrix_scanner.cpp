#include "matrix_scanner.h"

namespace wingsplit {

DebouncedMatrix::DebouncedMatrix(uint8_t rows, uint8_t cols)
    : rows_(rows > kMaxRows ? kMaxRows : rows),
      cols_(cols > kMaxCols ? kMaxCols : cols) {
  for (uint8_t r = 0; r < kMaxRows; ++r) {
    for (uint8_t c = 0; c < kMaxCols; ++c) {
      stable_[r][c] = false;
      lastRaw_[r][c] = false;
      lastEdgeMs_[r][c] = 0;
    }
  }
}

bool DebouncedMatrix::updateCell(uint8_t r, uint8_t c, bool rawPressed, uint32_t nowMs) {
  if (r >= rows_ || c >= cols_) return false;
  if (rawPressed != lastRaw_[r][c]) {
    lastRaw_[r][c] = rawPressed;
    lastEdgeMs_[r][c] = nowMs;
    return false;
  }
  if (rawPressed != stable_[r][c] && (nowMs - lastEdgeMs_[r][c]) >= kDebounceMs) {
    stable_[r][c] = rawPressed;
    return true;
  }
  return false;
}

bool DebouncedMatrix::isPressed(uint8_t r, uint8_t c) const {
  if (r >= rows_ || c >= cols_) return false;
  return stable_[r][c];
}

int8_t Ec11Decoder::sample(bool pinA, bool pinB) {
  static constexpr int8_t kTransitionTable[16] = {
      0, -1,  1,  0,
      1,  0,  0, -1,
     -1,  0,  0,  1,
      0,  1, -1,  0
  };
  const uint8_t cur = static_cast<uint8_t>((pinA ? 2 : 0) | (pinB ? 1 : 0));
  const uint8_t idx = static_cast<uint8_t>((prevState_ << 2) | cur);
  prevState_ = cur;
  accum_ = static_cast<int8_t>(accum_ + kTransitionTable[idx]);
  if (accum_ >= 4) {
    accum_ = 0;
    return 1;
  }
  if (accum_ <= -4) {
    accum_ = 0;
    return -1;
  }
  return 0;
}

} // namespace wingsplit
