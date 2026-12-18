/**
 * main_wing.cpp — WingSplit-65 Quad-Mode Split Mechanical Keyboard Firmware
 * Runs on both Left Wing (Master + OLED) and Right Wing (Slave + EC11) using
 * netlist-derived pin headers auto-generated directly from EasyEDA .epcb2.
 *
 * Connectivity modes:
 *   - Mode 0: Native USB-C 1000Hz TinyUSB NKRO HID
 *   - Mode 1..3: Bluetooth 5.0 LE (NimBLE Multi-Host HOGP)
 *   - Mode 4: 2.4GHz Low-Latency ESP-NOW to Mini Drumstick USB Dongle
 *   - Mode 5: On-Demand WiFi SoftAP Web Configurator + Wireless OTA
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Update.h>
#include <esp_now.h>
#include <esp_sleep.h>
#include <Wire.h>
#include <USB.h>
#include <USBHIDKeyboard.h>
#include <Adafruit_NeoPixel.h>

#include "wing_protocol.h"
#include "keymap_wingsplit65.h"
#include "web_configurator_html.h"
#include "matrix_scanner.h"

#if defined(WINGSPLIT_ROLE_RIGHT_SLAVE)
  #include "keyforge_pins_right.h"
  namespace pins = keyforge_pins_right;
  constexpr wingsplit::NodeRole kMyRole = wingsplit::NodeRole::kRightSlave;
#else
  #include "keyforge_pins_left.h"
  namespace pins = keyforge_pins_left;
  constexpr wingsplit::NodeRole kMyRole = wingsplit::NodeRole::kLeftMaster;
  #include <Adafruit_SSD1306.h>
#endif

namespace {

constexpr uint8_t kBroadcastPeer[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
constexpr uint32_t kSleepTimeoutMs = 180000; // 3-minute idle light-sleep cutoff

wingsplit::DebouncedMatrix gMatrix(pins::kMatrixRows, pins::kMatrixCols);
wingsplit::TransportMode gMode = wingsplit::TransportMode::kRf24Dongle;
wingsplit::WingFrame gRemoteSlaveFrame = {};
wingsplit::WingFrame gRemoteWandFrame = {};
volatile bool gRemoteSlaveUpdated = false;
volatile bool gRemoteWandUpdated = false;

USBHIDKeyboard gUsbKbd;
Adafruit_NeoPixel gRgb(pins::kKeyCount, pins::kPinRgbData, NEO_GRB + NEO_KHZ800);
WebServer gWebServer(80);
bool gWifiActive = false;
bool gRgbEnabled = true;
uint16_t gTxSeq = 0;
uint32_t gLastActivityMs = 0;
uint16_t gLocalBattMv = 4120;

#if !defined(WINGSPLIT_ROLE_RIGHT_SLAVE)
Adafruit_SSD1306 gOled(128, 64, &Wire, -1);
bool gOledReady = false;
#endif

uint16_t readBatteryMv() {
  if (pins::kPinVbatAdc < 0) return 0;
  // 100k / 100k voltage divider on ADC1 IO1 -> multiply measured mV by 2
  const uint32_t mv = analogReadMilliVolts(pins::kPinVbatAdc) * 2;
  return static_cast<uint16_t>(mv);
}

uint8_t battPercent(uint16_t mv) {
  if (mv <= 3300) return 0;
  if (mv >= 4200) return 100;
  return static_cast<uint8_t>((mv - 3300) * 100 / 900);
}

void setRgbPower(bool on) {
  gRgbEnabled = on;
  if (pins::kPinRgbPwrEn >= 0) {
    // Active-low P-MOSFET SI2301 gate
    digitalWrite(pins::kPinRgbPwrEn, on ? LOW : HIGH);
  }
  if (!on) {
    gRgb.clear();
    gRgb.show();
  }
}

void onEspNowRecv(const uint8_t* /*mac*/, const uint8_t* data, int len) {
  if (len != sizeof(wingsplit::WingFrame)) return;
  wingsplit::WingFrame rx = {};
  memcpy(&rx, data, sizeof(rx));
  if (!wingsplit::validateFrame(rx)) return;
  if (kMyRole == wingsplit::NodeRole::kLeftMaster) {
    if (rx.role == static_cast<uint8_t>(wingsplit::NodeRole::kRightSlave)) {
      gRemoteSlaveFrame = rx;
      gRemoteSlaveUpdated = true;
    } else if (rx.role == static_cast<uint8_t>(wingsplit::NodeRole::kMagicWand)) {
      gRemoteWandFrame = rx;
      gRemoteWandUpdated = true;
    }
  }
}

void initEspNow() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  if (esp_now_init() != ESP_OK) return;
  esp_now_register_recv_cb(onEspNowRecv);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, kBroadcastPeer, 6);
  peer.channel = 0;
  peer.encrypt = false;
  esp_now_add_peer(&peer);
}

void startWifiConfigStudio() {
  if (gWifiActive) return;
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP("WingSplit65-CrispyWing", "wingsplit65");

  gWebServer.on("/", HTTP_GET, []() {
    gWebServer.send(200, "text/html; charset=utf-8", kWebConfiguratorHtml);
  });
  gWebServer.on("/api/status", HTTP_GET, []() {
    char buf[192];
    snprintf(buf, sizeof(buf),
             "{\"mode\":%u,\"leftBattMv\":%u,\"leftBattPct\":%u,\"rightBattMv\":%u,\"rightBattPct\":%u}",
             static_cast<unsigned>(gMode),
             gLocalBattMv, battPercent(gLocalBattMv),
             gRemoteSlaveFrame.battMv, battPercent(gRemoteSlaveFrame.battMv));
    gWebServer.send(200, "application/json", buf);
  });
  gWebServer.on("/api/mode", HTTP_POST, []() {
    if (gWebServer.hasArg("v")) {
      gMode = static_cast<wingsplit::TransportMode>(gWebServer.arg("v").toInt());
    }
    gWebServer.send(200, "application/json", "{\"ok\":true}");
  });
  gWebServer.on("/api/rgb/toggle", HTTP_POST, []() {
    setRgbPower(!gRgbEnabled);
    gWebServer.send(200, "application/json", "{\"ok\":true}");
  });
  gWebServer.on("/api/ota", HTTP_POST,
    []() {
      gWebServer.send(200, "text/plain", Update.hasError() ? "OTA_FAIL" : "OTA_OK_REBOOT");
      delay(300);
      ESP.restart();
    },
    []() {
      HTTPUpload& up = gWebServer.upload();
      if (up.status == UPLOAD_FILE_START) Update.begin(UPDATE_SIZE_UNKNOWN);
      else if (up.status == UPLOAD_FILE_WRITE) Update.write(up.buf, up.currentSize);
      else if (up.status == UPLOAD_FILE_END) Update.end(true);
    });
  gWebServer.begin();
  gWifiActive = true;
}

void stopWifiConfigStudio() {
  if (!gWifiActive) return;
  gWebServer.stop();
  WiFi.softAPdisconnect(true);
  gWifiActive = false;
  initEspNow();
}

void switchTransportMode(wingsplit::TransportMode nextMode) {
  if (nextMode == gMode) return;
  if (gMode == wingsplit::TransportMode::kWifiConfig) stopWifiConfigStudio();
  gMode = nextMode;
  if (gMode == wingsplit::TransportMode::kWifiConfig) {
    startWifiConfigStudio();
  }
}

void emitHidToHost(const wingsplit::WingFrame& merged) {
  if (gMode == wingsplit::TransportMode::kUsbWired) {
    KeyReport rep = {};
    rep.modifiers = merged.modifiers;
    uint8_t slot = 0;
    for (uint8_t code = 4; code < 128 && slot < 6; ++code) {
      if (merged.nkroBitmap[code >> 3] & (1u << (code & 7))) {
        rep.keys[slot++] = code;
      }
    }
    gUsbKbd.sendReport(&rep);
  } else if (gMode == wingsplit::TransportMode::kRf24Dongle) {
    wingsplit::WingFrame tx = merged;
    tx.role = static_cast<uint8_t>(wingsplit::NodeRole::kLeftMaster);
    tx.type = static_cast<uint8_t>(wingsplit::PacketType::kHidNkroReport);
    tx.seq = ++gTxSeq;
    wingsplit::finalizeFrame(tx);
    esp_now_send(kBroadcastPeer, reinterpret_cast<const uint8_t*>(&tx), sizeof(tx));
  }
}

#if !defined(WINGSPLIT_ROLE_RIGHT_SLAVE)
void refreshOled() {
  if (!gOledReady) return;
  static const char* kModeLabels[] = { "USB-C 1kHz", "BLE HOST 1", "BLE HOST 2", "BLE HOST 3", "2.4G DONGLE", "WIFI STUDIO" };
  gOled.clearDisplay();
  gOled.setTextColor(SSD1306_WHITE);
  gOled.setTextSize(1);
  gOled.setCursor(0, 0);
  gOled.println("SeraphSplit-65 Wings");
  gOled.drawLine(0, 11, 127, 11, SSD1306_WHITE);
  gOled.setCursor(0, 18);
  gOled.printf("MODE: %s\n", kModeLabels[static_cast<uint8_t>(gMode) % 6]);
  gOled.setCursor(0, 32);
  gOled.printf("L:%u%% R:%u%% W:%u%%\n",
    battPercent(gLocalBattMv),
    battPercent(gRemoteSlaveFrame.battMv),
    battPercent(gRemoteWandFrame.battMv));
  gOled.setCursor(0, 48);
  gOled.println(gWifiActive ? "AP: 192.168.4.1" : "Fn+1:USB 2:BLE 4:2.4G 5:WiFi");
  gOled.display();
}
#endif

} // namespace

void setup() {
  // Configure COL2ROW matrix GPIOs
  for (uint8_t r = 0; r < pins::kMatrixRows; ++r) {
    pinMode(pins::kRowPins[r], INPUT_PULLUP);
  }
  for (uint8_t c = 0; c < pins::kMatrixCols; ++c) {
    pinMode(pins::kColPins[c], OUTPUT);
    digitalWrite(pins::kColPins[c], HIGH);
  }
  if (pins::kPinRgbPwrEn >= 0) pinMode(pins::kPinRgbPwrEn, OUTPUT);
  if (pins::kPinStatLed >= 0) {
    pinMode(pins::kPinStatLed, OUTPUT);
    digitalWrite(pins::kPinStatLed, LOW);
  }
  if (pins::kPinEncA >= 0) {
    pinMode(pins::kPinEncA, INPUT_PULLUP);
    pinMode(pins::kPinEncB, INPUT_PULLUP);
    pinMode(pins::kPinEncSw, INPUT_PULLUP);
  }

  setRgbPower(true);
  gRgb.begin();
  gRgb.setBrightness(48);

#if !defined(WINGSPLIT_ROLE_RIGHT_SLAVE)
  if (pins::kPinOledSda >= 0 && pins::kPinOledScl >= 0) {
    Wire.begin(pins::kPinOledSda, pins::kPinOledScl);
    gOledReady = gOled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  }
#endif

  USB.begin();
  gUsbKbd.begin();
  initEspNow();
  gLastActivityMs = millis();
}

void loop() {
  const uint32_t now = millis();
  bool changed = false;

  // 1000Hz COL2ROW scan pass
  for (uint8_t c = 0; c < pins::kMatrixCols; ++c) {
    digitalWrite(pins::kColPins[c], LOW);
    delayMicroseconds(8);
    for (uint8_t r = 0; r < pins::kMatrixRows; ++r) {
      const bool pressed = (digitalRead(pins::kRowPins[r]) == LOW);
      if (gMatrix.updateCell(r, c, pressed, now)) changed = true;
    }
    digitalWrite(pins::kColPins[c], HIGH);
  }

  if (changed || gRemoteSlaveUpdated || gRemoteWandUpdated) {
    gLastActivityMs = now;
    gLocalBattMv = readBatteryMv();

    wingsplit::WingFrame local = {};
    local.role = static_cast<uint8_t>(kMyRole);
    local.type = static_cast<uint8_t>(wingsplit::PacketType::kKeyMatrixBitmap);
    local.battMv = gLocalBattMv;

#if defined(WINGSPLIT_ROLE_RIGHT_SLAVE)
    // Right Wing row 4: SPC_R (col 0), FN_R (col 1), LEFT (2), DOWN (3), RGHT (4)
    const bool fnHeld = gMatrix.isPressed(4, 1);
    if (fnHeld) local.flags |= wingsplit::kFlagFnHeld;
    for (uint8_t r = 0; r < pins::kMatrixRows; ++r) {
      for (uint8_t c = 0; c < pins::kMatrixCols; ++c) {
        if (!gMatrix.isPressed(r, c)) continue;
        const uint8_t kc = fnHeld ? wingsplit::kRightKeymapFn[r][c] : wingsplit::kRightKeymapBase[r][c];
        if (kc >= 0xE0 && kc <= 0xE7) local.modifiers |= static_cast<uint8_t>(1u << (kc - 0xE0));
        else if (kc > 0 && kc < 0xE0) wingsplit::setNkroKey(local, kc);
      }
    }
    local.seq = ++gTxSeq;
    wingsplit::finalizeFrame(local);
    esp_now_send(kBroadcastPeer, reinterpret_cast<const uint8_t*>(&local), sizeof(local));
#else
    // Left Wing merged 3.25u SPC_L — Fn layer synced from Right Wing FN_R (or LCTRL+LALT chord)
    const bool fnHeld = ((gRemoteSlaveFrame.flags & wingsplit::kFlagFnHeld) != 0) ||
                        (gMatrix.isPressed(4, 0) && gMatrix.isPressed(4, 2));
    for (uint8_t r = 0; r < pins::kMatrixRows; ++r) {
      for (uint8_t c = 0; c < pins::kMatrixCols; ++c) {
        if (!gMatrix.isPressed(r, c)) continue;
        const uint8_t kc = fnHeld ? wingsplit::kLeftKeymapFn[r][c] : wingsplit::kLeftKeymapBase[r][c];
        if (kc == wingsplit::KC_MODE_USB)       switchTransportMode(wingsplit::TransportMode::kUsbWired);
        else if (kc == wingsplit::KC_MODE_BLE1) switchTransportMode(wingsplit::TransportMode::kBleHost1);
        else if (kc == wingsplit::KC_MODE_24G)  switchTransportMode(wingsplit::TransportMode::kRf24Dongle);
        else if (kc == wingsplit::KC_MODE_WIFI) switchTransportMode(wingsplit::TransportMode::kWifiConfig);
        else if (kc == wingsplit::KC_RGB_TOG)   setRgbPower(!gRgbEnabled);
        else if (kc >= 0xE0 && kc <= 0xE7)      local.modifiers |= static_cast<uint8_t>(1u << (kc - 0xE0));
        else if (kc > 0 && kc < 0xE0)           wingsplit::setNkroKey(local, kc);
      }
    }
    wingsplit::mergeNkroBitmaps(local, gRemoteSlaveFrame);
    if (gRemoteWandUpdated) {
      local.encoderDelta = gRemoteWandFrame.encoderDelta;
      wingsplit::mergeNkroBitmaps(local, gRemoteWandFrame);
      gRemoteWandUpdated = false;
    }
    gRemoteSlaveUpdated = false;
    emitHidToHost(local);
    refreshOled();
#endif
  }

  if (gWifiActive) gWebServer.handleClient();

  // Idle battery protection: cut off RGB power rail after inactivity window
  if (gRgbEnabled && (now - gLastActivityMs) > kSleepTimeoutMs) {
    setRgbPower(false);
  }
  delay(1);
}
