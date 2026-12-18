/**
 * main_wand.cpp — SeraphWand Standalone Wireless Magic Wand Rotary Knob Firmware
 * Target: ESP32-S3-WROOM-1-N16R8 inside sculpted Magical Girl Angel Wing Scepter.
 *
 * Features:
 *   - Hardware quadrature EC11 rotary dial + center opal gemstone push-switch
 *   - 6x SK6812MINI-E Celestial Halo LED ring with SI2301 power-save MOSFET gate
 *   - 4 switchable wand modes (long-press center opal crystal 600ms):
 *       0: Sakura Pink    — Volume Up/Down + Play/Pause (Consumer HID)
 *       1: Ice Crystal    — Creative Brush Size '[' / ']' + Undo (Ctrl+Z)
 *       2: Champagne Gold — Timeline / Zoom Scrub + Space Play/Pause
 *       3: Opal Lavender  — SeraphSplit-65 Aura Brightness Sync
 *   - Native 2.4GHz ESP-NOW burst (NodeRole::kMagicWand) to both Left Master &
 *     Celestial Feather 2.4G Dongle, plus direct USB-C HID fallback when wired.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <USB.h>
#include <USBHIDKeyboard.h>
#include <Adafruit_NeoPixel.h>

#include "keyforge_pins_wand.h"
#include "wing_protocol.h"
#include "matrix_scanner.h"

namespace {

namespace pins = keyforge_pins_wand;

constexpr uint8_t  kBroadcastPeer[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
constexpr uint32_t kSleepTimeoutMs   = 180000;
constexpr uint32_t kLongPressMs      = 600;

constexpr uint16_t kUsageVolUp   = 0x00E9;
constexpr uint16_t kUsageVolDown = 0x00EA;
constexpr uint16_t kUsagePlay    = 0x00CD;

wingsplit::Ec11Decoder gEncoder;
USBHIDKeyboard gUsbKbd;
Adafruit_NeoPixel gHalo(pins::kRgbLedCount, pins::kPinRgbData, NEO_GRB + NEO_KHZ800);

uint8_t  gWandMode = 0; // 0: Volume, 1: Brush, 2: Timeline, 3: Aura
uint16_t gTxSeq = 0;
uint32_t gLastActivityMs = 0;
bool     gRgbEnabled = true;
bool     gBtnPrev = false;
uint32_t gBtnDownMs = 0;
bool     gLongPressHandled = false;

uint16_t readBatteryMv() {
  if (pins::kPinVbatAdc < 0) return 0;
  return static_cast<uint16_t>(analogReadMilliVolts(pins::kPinVbatAdc) * 2);
}

void setHaloPower(bool on) {
  gRgbEnabled = on;
  if (pins::kPinRgbPwrEn >= 0) {
    digitalWrite(pins::kPinRgbPwrEn, on ? LOW : HIGH);
  }
  if (!on) {
    gHalo.clear();
    gHalo.show();
  }
}

void renderModeHalo(uint32_t nowMs) {
  if (!gRgbEnabled) return;
  static const uint8_t kPalette[4][3] = {
    { 255, 168, 204 }, // 0: Sakura Pink (Volume)
    { 156, 214, 255 }, // 1: Ice Blue (Brush)
    { 246, 202, 148 }, // 2: Champagne Rose-Gold (Timeline)
    { 216, 182, 255 }, // 3: Opal Lavender (Aura)
  };
  const uint8_t* rgb = kPalette[gWandMode & 3];
  const float phase = (nowMs % 2400) / 2400.0f;
  const float breath = 0.45f + 0.55f * (0.5f + 0.5f * sinf(phase * 6.283185f));
  for (uint8_t i = 0; i < pins::kRgbLedCount; ++i) {
    gHalo.setPixelColor(i,
      static_cast<uint8_t>(rgb[0] * breath),
      static_cast<uint8_t>(rgb[1] * breath),
      static_cast<uint8_t>(rgb[2] * breath));
  }
  gHalo.show();
}

void transmitWandEvent(int8_t encDelta, uint16_t consumerUsage, uint8_t hidKey = 0) {
  wingsplit::WingFrame f = {};
  f.role = static_cast<uint8_t>(wingsplit::NodeRole::kMagicWand);
  f.type = static_cast<uint8_t>(wingsplit::PacketType::kEncoderDelta);
  f.flags = static_cast<uint8_t>((gWandMode & 0x03) << 1);
  f.seq = ++gTxSeq;
  f.battMv = readBatteryMv();
  f.encoderDelta = encDelta;
  f.consumerUsage = consumerUsage;
  if (hidKey != 0) wingsplit::setNkroKey(f, hidKey);
  wingsplit::finalizeFrame(f);
  esp_now_send(kBroadcastPeer, reinterpret_cast<const uint8_t*>(&f), sizeof(f));

  // Direct USB-C fallback if wand is plugged into PC for charging/wired use
  if (hidKey != 0) {
    KeyReport rep = {};
    rep.keys[0] = hidKey;
    gUsbKbd.sendReport(&rep);
    delay(6);
    KeyReport rel = {};
    gUsbKbd.sendReport(&rel);
  }
}

void initEspNow() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  if (esp_now_init() != ESP_OK) return;
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, kBroadcastPeer, 6);
  peer.channel = 0;
  peer.encrypt = false;
  esp_now_add_peer(&peer);
}

} // namespace

void setup() {
  if (pins::kPinEncA >= 0) pinMode(pins::kPinEncA, INPUT_PULLUP);
  if (pins::kPinEncB >= 0) pinMode(pins::kPinEncB, INPUT_PULLUP);
  if (pins::kPinEncSw >= 0) pinMode(pins::kPinEncSw, INPUT_PULLUP);
  if (pins::kPinRgbPwrEn >= 0) pinMode(pins::kPinRgbPwrEn, OUTPUT);
  if (pins::kPinStatLed >= 0) {
    pinMode(pins::kPinStatLed, OUTPUT);
    digitalWrite(pins::kPinStatLed, LOW);
  }

  setHaloPower(true);
  gHalo.begin();
  gHalo.setBrightness(64);

  USB.productName("SeraphWand Magic Rotary Controller");
  USB.manufacturerName("KeyForge AI");
  USB.begin();
  gUsbKbd.begin();
  initEspNow();
  gLastActivityMs = millis();
}

void loop() {
  const uint32_t now = millis();

  // 1. Sample EC11 Star Halo rotary dial
  if (pins::kPinEncA >= 0 && pins::kPinEncB >= 0) {
    const int8_t delta = gEncoder.sample(
      digitalRead(pins::kPinEncA) == HIGH,
      digitalRead(pins::kPinEncB) == HIGH
    );
    if (delta != 0) {
      gLastActivityMs = now;
      if (!gRgbEnabled) setHaloPower(true);
      if (gWandMode == 0) {
        transmitWandEvent(delta, delta > 0 ? kUsageVolUp : kUsageVolDown);
      } else if (gWandMode == 1) {
        transmitWandEvent(delta, 0, delta > 0 ? 0x30 : 0x2F); // ']' or '[' brush resize
      } else {
        transmitWandEvent(delta, 0, delta > 0 ? 0x4F : 0x50); // Right / Left frame scrub
      }
    }
  }

  // 2. Sample center opal gemstone push-switch (short click = action, long press = mode switch)
  if (pins::kPinEncSw >= 0) {
    const bool down = (digitalRead(pins::kPinEncSw) == LOW);
    if (down && !gBtnPrev) {
      gBtnDownMs = now;
      gLongPressHandled = false;
      gLastActivityMs = now;
      if (!gRgbEnabled) setHaloPower(true);
    } else if (down && !gLongPressHandled && (now - gBtnDownMs) >= kLongPressMs) {
      gWandMode = static_cast<uint8_t>((gWandMode + 1) & 0x03);
      gLongPressHandled = true;
    } else if (!down && gBtnPrev && !gLongPressHandled && (now - gBtnDownMs) >= 25) {
      transmitWandEvent(0, gWandMode == 0 ? kUsagePlay : 0, gWandMode == 0 ? 0 : 0x2C);
    }
    gBtnPrev = down;
  }

  if (gRgbEnabled && (now - gLastActivityMs) > kSleepTimeoutMs) {
    setHaloPower(false);
  }
  renderModeHalo(now);
  delay(1);
}
