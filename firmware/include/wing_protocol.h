#ifndef WINGSPLIT_PROTOCOL_H
#define WINGSPLIT_PROTOCOL_H

#include <stdint.h>
#include <stddef.h>
#include <string.h>

namespace wingsplit {

constexpr uint8_t kMagic0 = 0x57; // 'W'
constexpr uint8_t kMagic1 = 0x47; // 'G'
constexpr uint8_t kProtoVersion = 1;

enum class NodeRole : uint8_t {
  kLeftMaster = 1,
  kRightSlave = 2,
  kDongleRx   = 3,
  kMagicWand  = 4,
};

constexpr uint8_t kFlagCharging = 0x01;
constexpr uint8_t kFlagFnHeld   = 0x10;

enum class PacketType : uint8_t {
  kKeyMatrixBitmap = 0x01,
  kHidNkroReport   = 0x02,
  kEncoderDelta    = 0x03,
  kHeartbeatBatt   = 0x04,
  kPairRequest     = 0x10,
  kPairAck         = 0x11,
  kRgbSync         = 0x20,
};

enum class TransportMode : uint8_t {
  kUsbWired   = 0,
  kBleHost1   = 1,
  kBleHost2   = 2,
  kBleHost3   = 3,
  kRf24Dongle = 4,
  kWifiConfig = 5,
};

#pragma pack(push, 1)
struct WingFrame {
  uint8_t  magic[2];        // 'W', 'G'
  uint8_t  version;         // kProtoVersion
  uint8_t  role;            // NodeRole
  uint8_t  type;            // PacketType
  uint8_t  flags;           // bit0: charging, bit1..3: active layer
  uint16_t seq;             // Monotonic little-endian sequence number
  uint16_t battMv;          // Battery millivolts (3000..4250)
  uint8_t  modifiers;       // USB HID modifier bitmask
  int8_t   encoderDelta;    // Signed rotary ticks since last frame
  uint16_t consumerUsage;   // HID Consumer Control usage (Vol+, Vol-, Play)
  uint8_t  nkroBitmap[16];  // 128-bit HID keycode NKRO bitmap (keys 0x00..0x7F)
  uint16_t crc16;           // CRC16-CCITT (poly 0x1021, init 0xFFFF) over bytes 0..29
};
#pragma pack(pop)

static_assert(sizeof(WingFrame) == 32, "WingFrame must stay exactly 32 bytes for single ESP-NOW burst");

inline uint16_t crc16Ccitt(const uint8_t* data, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; ++i) {
    crc ^= static_cast<uint16_t>(data[i]) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      if (crc & 0x8000) {
        crc = static_cast<uint16_t>((crc << 1) ^ 0x1021);
      } else {
        crc = static_cast<uint16_t>(crc << 1);
      }
    }
  }
  return crc;
}

inline void finalizeFrame(WingFrame& f) {
  f.magic[0] = kMagic0;
  f.magic[1] = kMagic1;
  f.version = kProtoVersion;
  f.crc16 = crc16Ccitt(reinterpret_cast<const uint8_t*>(&f), sizeof(WingFrame) - sizeof(uint16_t));
}

inline bool validateFrame(const WingFrame& f) {
  if (f.magic[0] != kMagic0 || f.magic[1] != kMagic1) return false;
  if (f.version != kProtoVersion) return false;
  const uint16_t expected = crc16Ccitt(reinterpret_cast<const uint8_t*>(&f), sizeof(WingFrame) - sizeof(uint16_t));
  return f.crc16 == expected;
}

inline void setNkroKey(WingFrame& f, uint8_t hidCode) {
  if (hidCode < 128) {
    f.nkroBitmap[hidCode >> 3] |= static_cast<uint8_t>(1u << (hidCode & 7));
  }
}

inline void mergeNkroBitmaps(WingFrame& dst, const WingFrame& src) {
  dst.modifiers |= src.modifiers;
  for (size_t i = 0; i < sizeof(dst.nkroBitmap); ++i) {
    dst.nkroBitmap[i] |= src.nkroBitmap[i];
  }
  if (src.consumerUsage != 0) dst.consumerUsage = src.consumerUsage;
}

} // namespace wingsplit

#endif // WINGSPLIT_PROTOCOL_H
