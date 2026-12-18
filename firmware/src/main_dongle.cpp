/**
 * main_dongle.cpp — WingSplit-65 Mini Drumstick 2.4GHz USB Dongle Firmware
 * Receives CRC16-verified ESP-NOW 32-byte WingFrame bursts from the split
 * keyboard master and forwards 1000Hz USB HID reports with zero host drivers.
 */

#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <USB.h>
#include <USBHIDKeyboard.h>

#include "keyforge_pins_dongle.h"
#include "wing_protocol.h"

namespace {

USBHIDKeyboard gDongleHid;
volatile uint32_t gRxPacketCount = 0;
volatile uint32_t gCrcErrorCount = 0;
volatile uint16_t gLastSeq = 0;
volatile bool gHasPendingReport = false;
wingsplit::WingFrame gPendingFrame = {};

void onDongleEspNowRecv(const uint8_t* /*mac*/, const uint8_t* data, int len) {
  if (len != sizeof(wingsplit::WingFrame)) return;
  wingsplit::WingFrame rx = {};
  memcpy(&rx, data, sizeof(rx));
  if (!wingsplit::validateFrame(rx)) {
    gCrcErrorCount++;
    return;
  }
  if (rx.type == static_cast<uint8_t>(wingsplit::PacketType::kHidNkroReport) ||
      rx.type == static_cast<uint8_t>(wingsplit::PacketType::kEncoderDelta)) {
    gPendingFrame = rx;
    gLastSeq = rx.seq;
    gRxPacketCount++;
    gHasPendingReport = true;
  }
}

} // namespace

void setup() {
  if (keyforge_pins_dongle::kPinStatLed >= 0) {
    pinMode(keyforge_pins_dongle::kPinStatLed, OUTPUT);
    digitalWrite(keyforge_pins_dongle::kPinStatLed, LOW);
  }
  if (keyforge_pins_dongle::kPinBootBtn >= 0) {
    pinMode(keyforge_pins_dongle::kPinBootBtn, INPUT_PULLUP);
  }

  USB.productName("SeraphSplit-65 2.4G Feather Hub");
  USB.manufacturerName("KeyForge AI");
  USB.begin();
  gDongleHid.begin();

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onDongleEspNowRecv);
  }
}

void loop() {
  if (gHasPendingReport) {
    wingsplit::WingFrame f = gPendingFrame;
    gHasPendingReport = false;

    KeyReport rep = {};
    rep.modifiers = f.modifiers;
    uint8_t slot = 0;
    for (uint8_t code = 4; code < 128 && slot < 6; ++code) {
      if (f.nkroBitmap[code >> 3] & (1u << (code & 7))) {
        rep.keys[slot++] = code;
      }
    }
    gDongleHid.sendReport(&rep);
  }
  delayMicroseconds(250);
}
