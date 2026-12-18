'use strict';
/**
 * keyboard-architect.js — Converts a high-level keyboard board specification
 * into a complete, electrically verified circuit architecture:
 *   - Safe ESP32-S3-WROOM-1 GPIO allocation (hard-blocking Octal PSRAM IO35-37
 *     and Strapping IO0/3/45/46 from matrix use; placing VBAT ADC on ADC1 IO1)
 *   - Complete quad-mode power tree (USB-C 5.1k CC + USBLC6 ESD + TP4056 +
 *     SI2301/SS34 auto power-path + AP2112K 600mA 3.3V LDO + RGB sleep MOSFET)
 *   - Full switch matrix + 1N4148W diodes + optional SK6812MINI-E RGB chain +
 *     EC11 encoder + SSD1306 OLED
 *   - Explicit PCB coordinates (mm & mil), RF antenna keepout zone, routed
 *     critical copper tracks, and BOM/CPL export tables
 */

const { DEVICE_CATALOG, ESP32_S3_WROOM_1_PINS, mm } = require('./footprints');
const { solveBoardGeometry, pointInPolygon, minEdgeClearanceMm } = require('./wing-geometry');

const OCTAL_PSRAM_GPIOS = new Set(['IO35_PSRAM', 'IO36_PSRAM', 'IO37_PSRAM']);
const STRAPPING_GPIOS = new Set(['IO0', 'IO3', 'IO45', 'IO46']);

const SAFE_ROW_POOL = ['IO4', 'IO5', 'IO6', 'IO7', 'IO15'];
const SAFE_COL_POOL = ['IO16', 'IO17', 'IO18', 'IO8', 'IO9', 'IO10', 'IO11', 'IO12', 'IO13', 'IO14'];
const SAFE_AUX_POOL = ['IO12', 'IO13', 'IO14', 'IO21', 'IO38', 'IO39', 'IO40', 'IO41', 'IO42', 'IO47', 'IO48'];

function pinNumberByName(name) {
  const hit = ESP32_S3_WROOM_1_PINS.find((p) => p.name === name);
  if (!hit) throw new Error(`Unknown ESP32-S3-WROOM-1 pin name: ${name}`);
  return hit.num;
}

function rotateLocalMm(x, y, angleDeg) {
  const rad = (angleDeg * Math.PI) / 180;
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return { x: x * c - y * s, y: x * s + y * c };
}

function computeRfKeepoutMm(mcuPlacement) {
  const az = DEVICE_CATALOG.ESP32_S3_WROOM_1.footprint.antennaZoneLocalMm;
  const corners = [
    rotateLocalMm(az.x1, az.y1, mcuPlacement.angle || 0),
    rotateLocalMm(az.x2, az.y1, mcuPlacement.angle || 0),
    rotateLocalMm(az.x2, az.y2, mcuPlacement.angle || 0),
    rotateLocalMm(az.x1, az.y2, mcuPlacement.angle || 0)
  ].map((p) => [
    Number((mcuPlacement.x + p.x).toFixed(2)),
    Number((mcuPlacement.y + p.y).toFixed(2))
  ]);
  const xs = corners.map((c) => c[0]);
  const ys = corners.map((c) => c[1]);
  return {
    name: 'RF_ANT_KEEPOUT',
    polygonMm: corners,
    bboxMm: {
      minX: Math.min(...xs),
      minY: Math.min(...ys),
      maxX: Math.max(...xs),
      maxY: Math.max(...ys)
    }
  };
}

function architectBoard(boardSpec) {
  const geom = solveBoardGeometry(boardSpec);
  const isDongle = boardSpec.role === 'dongle';
  const hasBattery = !isDongle && boardSpec.hasBattery !== false;
  const hasRgb = !isDongle && boardSpec.hasRgb !== false;
  const hasOled = Boolean(boardSpec.hasOled);
  const hasEncoder = Boolean(boardSpec.hasEncoder);
  const keys = geom.keys;

  const numRows = keys.length ? Math.max(...keys.map((k) => k.row)) + 1 : 0;
  const numCols = keys.length ? Math.max(...keys.map((k) => k.col)) + 1 : 0;

  if (numRows > SAFE_ROW_POOL.length) {
    throw new Error(`Row count ${numRows} exceeds safe ESP32-S3 row pool (${SAFE_ROW_POOL.length})`);
  }
  if (numCols > SAFE_COL_POOL.length) {
    throw new Error(`Col count ${numCols} exceeds safe ESP32-S3 col pool (${SAFE_COL_POOL.length})`);
  }

  // Deterministic safe GPIO allocator
  const usedGpios = new Set(['IO0', 'IO19_DN', 'IO20_DP']);
  if (hasBattery) {
    usedGpios.add('IO1');
    usedGpios.add('IO2');
  }

  const rowGpios = SAFE_ROW_POOL.slice(0, numRows);
  rowGpios.forEach((g) => usedGpios.add(g));

  const colGpios = SAFE_COL_POOL.slice(0, numCols);
  colGpios.forEach((g) => usedGpios.add(g));

  const allocAux = (purpose) => {
    const pick = SAFE_AUX_POOL.find((g) => !usedGpios.has(g) && !OCTAL_PSRAM_GPIOS.has(g) && !STRAPPING_GPIOS.has(g));
    if (!pick) throw new Error(`Exhausted safe auxiliary GPIOs for ${purpose}`);
    usedGpios.add(pick);
    return pick;
  };

  const gpioMap = {
    rows: rowGpios,
    cols: colGpios,
    usbDn: 'IO19_DN',
    usbDp: 'IO20_DP',
    boot: 'IO0',
    vbatAdc: hasBattery ? 'IO1' : null,
    chgStat: hasBattery ? 'IO2' : null,
    oledSda: hasOled ? allocAux('OLED_SDA') : null,
    oledScl: hasOled ? allocAux('OLED_SCL') : null,
    encA: hasEncoder ? allocAux('ENC_A') : null,
    encB: hasEncoder ? allocAux('ENC_B') : null,
    encSw: hasEncoder ? allocAux('ENC_SW') : null,
    rgbData: hasRgb ? allocAux('RGB_DATA') : null,
    rgbPwrEn: hasRgb ? allocAux('RGB_PWR_EN') : null,
    statLed: allocAux('STAT_LED')
  };

  // Build ESP32-S3 pin -> net map
  const mcuPins = {};
  for (const p of ESP32_S3_WROOM_1_PINS) {
    mcuPins[p.num] = 'NC';
  }
  mcuPins[pinNumberByName('GND')] = 'GND';
  mcuPins['40'] = 'GND';
  mcuPins['41'] = 'GND';
  mcuPins[pinNumberByName('3V3')] = '3V3';
  mcuPins[pinNumberByName('EN')] = 'ESP_EN';
  mcuPins[pinNumberByName('IO0')] = 'ESP_BOOT';
  mcuPins[pinNumberByName('IO19_DN')] = 'USB_DN';
  mcuPins[pinNumberByName('IO20_DP')] = 'USB_DP';

  rowGpios.forEach((g, idx) => { mcuPins[pinNumberByName(g)] = `ROW_${idx}`; });
  colGpios.forEach((g, idx) => { mcuPins[pinNumberByName(g)] = `COL_${idx}`; });
  if (gpioMap.vbatAdc) mcuPins[pinNumberByName(gpioMap.vbatAdc)] = 'VBAT_ADC';
  if (gpioMap.chgStat) mcuPins[pinNumberByName(gpioMap.chgStat)] = 'CHG_STAT';
  if (gpioMap.oledSda) mcuPins[pinNumberByName(gpioMap.oledSda)] = 'OLED_SDA';
  if (gpioMap.oledScl) mcuPins[pinNumberByName(gpioMap.oledScl)] = 'OLED_SCL';
  if (gpioMap.encA) mcuPins[pinNumberByName(gpioMap.encA)] = 'ENC_A';
  if (gpioMap.encB) mcuPins[pinNumberByName(gpioMap.encB)] = 'ENC_B';
  if (gpioMap.encSw) mcuPins[pinNumberByName(gpioMap.encSw)] = 'ENC_SW';
  if (gpioMap.rgbData) mcuPins[pinNumberByName(gpioMap.rgbData)] = 'RGB_DATA';
  if (gpioMap.rgbPwrEn) mcuPins[pinNumberByName(gpioMap.rgbPwrEn)] = 'RGB_PWR_EN';
  if (gpioMap.statLed) mcuPins[pinNumberByName(gpioMap.statLed)] = 'STAT_LED';

  const parts = [];
  const p = geom.placementsMm;
  const addPart = (part) => { parts.push(part); };

  // 1. MCU Core
  addPart({
    ref: 'U1',
    deviceKey: 'ESP32_S3_WROOM_1',
    value: 'ESP32-S3-WROOM-1-N16R8',
    block: 'MCU',
    pins: mcuPins,
    pcb: { xMm: p.mcu.x, yMm: p.mcu.y, angle: p.mcu.angle || 0 }
  });

  // 2. USB-C + ESD + CC Pulldowns
  addPart({
    ref: 'J1',
    deviceKey: 'TYPE_C_16P',
    value: 'TYPE-C-31-M-12',
    block: 'POWER_USB',
    pins: {
      A1B12: 'GND', A4B9: 'VBUS', A5: 'USB_CC1', A6: 'USB_DP_RAW', A7: 'USB_DN_RAW', SBU1: 'NC',
      B1A12: 'GND', B4A9: 'VBUS', B5: 'USB_CC2', B6: 'USB_DP_RAW', B7: 'USB_DN_RAW', SHIELD: 'GND'
    },
    pcb: { xMm: p.usb.x, yMm: p.usb.y, angle: p.usb.angle || 0 }
  });
  addPart({
    ref: 'U2',
    deviceKey: 'USBLC6_2SC6',
    value: 'USBLC6-2SC6',
    block: 'POWER_USB',
    pins: { '1': 'USB_DP_RAW', '2': 'GND', '3': 'USB_DN_RAW', '4': 'USB_DN', '5': 'VBUS', '6': 'USB_DP' },
    pcb: { xMm: p.esd.x, yMm: p.esd.y, angle: p.esd.angle || 0 }
  });
  addPart({
    ref: 'R1',
    deviceKey: 'R0603',
    value: '5.1k',
    role: 'usb_cc1',
    block: 'POWER_USB',
    pins: { '1': 'USB_CC1', '2': 'GND' },
    pcb: { xMm: p.cc1.x, yMm: p.cc1.y, angle: p.cc1.angle || 0 }
  });
  addPart({
    ref: 'R2',
    deviceKey: 'R0603',
    value: '5.1k',
    role: 'usb_cc2',
    block: 'POWER_USB',
    pins: { '1': 'USB_CC2', '2': 'GND' },
    pcb: { xMm: p.cc2.x, yMm: p.cc2.y, angle: p.cc2.angle || 0 }
  });

  // 3. LDO 3.3V & Power Tree
  const ldoVinNet = hasBattery ? 'VSYS' : 'VBUS';
  addPart({
    ref: 'U4',
    deviceKey: 'AP2112K_3V3',
    value: 'AP2112K-3.3TRG1',
    block: 'POWER_USB',
    pins: { '1': ldoVinNet, '2': 'GND', '3': ldoVinNet, '4': 'NC', '5': '3V3' },
    pcb: { xMm: p.ldo.x, yMm: p.ldo.y, angle: p.ldo.angle || 0 }
  });

  // Decoupling & Reset/Boot network
  addPart({
    ref: 'C1', deviceKey: 'C0603', value: '10uF', block: 'POWER_USB',
    pins: { '1': 'VBUS', '2': 'GND' },
    pcb: { xMm: p.ldo.x + 5, yMm: p.ldo.y + 4, angle: 0 }
  });
  addPart({
    ref: 'C3', deviceKey: 'C0603', value: '10uF', block: 'POWER_USB',
    pins: { '1': '3V3', '2': 'GND' },
    pcb: { xMm: p.ldo.x - 5, yMm: p.ldo.y + 4, angle: 0 }
  });
  addPart({
    ref: 'C4', deviceKey: 'C0603', value: '100nF', block: 'MCU',
    pins: { '1': '3V3', '2': 'GND' },
    pcb: { xMm: p.mcu.x - (isDongle ? 12 : 12), yMm: p.mcu.y - (isDongle ? 6 : 6), angle: 0 }
  });
  addPart({
    ref: 'C5', deviceKey: 'C0603', value: '1uF', block: 'MCU',
    pins: { '1': 'ESP_EN', '2': 'GND' },
    pcb: { xMm: p.mcu.x - (isDongle ? 12 : 12), yMm: p.mcu.y - (isDongle ? 9 : 10), angle: 0 }
  });
  addPart({
    ref: 'R6', deviceKey: 'R0603', value: '10k', block: 'MCU',
    pins: { '1': '3V3', '2': 'ESP_EN' },
    pcb: { xMm: p.mcu.x - (isDongle ? 12 : 12), yMm: p.mcu.y - (isDongle ? 3 : 2), angle: 0 }
  });
  addPart({
    ref: 'R7', deviceKey: 'R0603', value: '10k', block: 'MCU',
    pins: { '1': '3V3', '2': 'ESP_BOOT' },
    pcb: { xMm: p.bootBtn.x, yMm: p.bootBtn.y - 4.5, angle: 0 }
  });
  addPart({
    ref: 'BTN_BOOT', deviceKey: 'SW_TACT_2P', value: 'BOOT', block: 'MCU',
    pins: { '1': 'ESP_BOOT', '2': 'GND' },
    pcb: { xMm: p.bootBtn.x, yMm: p.bootBtn.y, angle: 0 }
  });
  if (p.rstBtn) {
    addPart({
      ref: 'BTN_RST', deviceKey: 'SW_TACT_2P', value: 'RESET', block: 'MCU',
      pins: { '1': 'ESP_EN', '2': 'GND' },
      pcb: { xMm: p.rstBtn.x, yMm: p.rstBtn.y, angle: 0 }
    });
  }
  // Status LED + current limit resistor
  addPart({
    ref: 'R11', deviceKey: 'R0603', value: '1k', block: 'PERIPH',
    pins: { '1': '3V3', '2': 'STAT_LED_A' },
    pcb: { xMm: p.statLed.x - 4, yMm: p.statLed.y, angle: 0 }
  });
  addPart({
    ref: 'D_STAT', deviceKey: 'LED0603', value: 'AMBER_LED', block: 'PERIPH',
    polarity: { '1': '+', '2': '-' },
    pins: { '1': 'STAT_LED_A', '2': 'STAT_LED' },
    pcb: { xMm: p.statLed.x, yMm: p.statLed.y, angle: 0 }
  });

  // 4. Battery Charger + Auto Power Path (Keyboard halves & Macropad)
  if (hasBattery) {
    addPart({
      ref: 'U3', deviceKey: 'TP4056_CHARGER', value: 'TP4056', block: 'POWER_USB',
      pins: {
        '1': 'GND', '2': 'CHG_PROG', '3': 'GND', '4': 'VBUS',
        '5': 'VBAT_RAW', '6': 'NC', '7': 'CHG_STAT', '8': 'VBUS', '9': 'GND'
      },
      pcb: { xMm: p.charger.x, yMm: p.charger.y, angle: 0 }
    });
    addPart({
      ref: 'R3', deviceKey: 'R0603', value: '2k', block: 'POWER_USB',
      pins: { '1': 'CHG_PROG', '2': 'GND' },
      pcb: { xMm: p.charger.x - 5, yMm: p.charger.y - 4, angle: 0 }
    });
    addPart({
      ref: 'R4', deviceKey: 'R0603', value: '10k', block: 'POWER_USB',
      pins: { '1': '3V3', '2': 'CHG_STAT' },
      pcb: { xMm: p.charger.x + 5, yMm: p.charger.y - 4, angle: 0 }
    });
    addPart({
      ref: 'J2', deviceKey: 'JST_PH_2P', value: 'LIPO_3V7', block: 'POWER_USB',
      pins: { '1': 'VBAT_RAW', '2': 'GND' },
      pcb: { xMm: p.batt.x, yMm: p.batt.y, angle: 0 }
    });
    addPart({
      ref: 'SW_PWR', deviceKey: 'SW_SLIDE_SPDT', value: 'PWR_SW', block: 'POWER_USB',
      pins: { '1': 'VBAT_RAW', '2': 'VBAT_SW', '3': 'NC' },
      pcb: { xMm: p.pwrSw.x, yMm: p.pwrSw.y, angle: 0 }
    });
    addPart({
      ref: 'D_PWR', deviceKey: 'SS34_SCHOTTKY', value: 'SS34', block: 'POWER_USB',
      polarity: { '2': '+', '1': '-' },
      pins: { '2': 'VBUS', '1': 'VSYS' },
      pcb: { xMm: p.schottky.x, yMm: p.schottky.y, angle: 0 }
    });
    addPart({
      ref: 'Q1', deviceKey: 'SI2301_PMOS', value: 'SI2301', block: 'POWER_USB',
      pins: { '1': 'VBUS', '2': 'VSYS', '3': 'VBAT_SW' },
      pcb: { xMm: p.pmosPwr.x, yMm: p.pmosPwr.y, angle: 0 }
    });
    addPart({
      ref: 'R5', deviceKey: 'R0603', value: '100k', block: 'POWER_USB',
      pins: { '1': 'VBUS', '2': 'GND' },
      pcb: { xMm: p.pmosPwr.x - 4.5, yMm: p.pmosPwr.y, angle: 0 }
    });
    addPart({
      ref: 'C2', deviceKey: 'C0603', value: '10uF', block: 'POWER_USB',
      pins: { '1': 'VSYS', '2': 'GND' },
      pcb: { xMm: p.ldo.x, yMm: p.ldo.y - 4.5, angle: 0 }
    });
    // VBAT ADC voltage divider (ADC1 IO1)
    addPart({
      ref: 'R8', deviceKey: 'R0603', value: '100k', block: 'POWER_USB',
      pins: { '1': 'VBAT_SW', '2': 'VBAT_ADC' },
      pcb: { xMm: p.batt.x - 5, yMm: p.batt.y - 4.5, angle: 0 }
    });
    addPart({
      ref: 'R9', deviceKey: 'R0603', value: '100k', block: 'POWER_USB',
      pins: { '1': 'VBAT_ADC', '2': 'GND' },
      pcb: { xMm: p.batt.x, yMm: p.batt.y - 4.5, angle: 0 }
    });
    addPart({
      ref: 'C6', deviceKey: 'C0603', value: '100nF', block: 'POWER_USB',
      pins: { '1': 'VBAT_ADC', '2': 'GND' },
      pcb: { xMm: p.batt.x + 5, yMm: p.batt.y - 4.5, angle: 0 }
    });
  }

  // 5. RGB Power Gate MOSFET
  if (hasRgb) {
    addPart({
      ref: 'Q2', deviceKey: 'SI2301_PMOS', value: 'SI2301', block: 'PERIPH',
      pins: { '1': 'RGB_PWR_EN', '2': 'VSYS', '3': 'VDD_RGB' },
      pcb: { xMm: p.pmosRgb.x, yMm: p.pmosRgb.y, angle: 0 }
    });
    addPart({
      ref: 'R10', deviceKey: 'R0603', value: '10k', block: 'PERIPH',
      pins: { '1': '3V3', '2': 'RGB_PWR_EN' },
      pcb: { xMm: p.pmosRgb.x - 4.5, yMm: p.pmosRgb.y, angle: 0 }
    });
  }

  // 6. Optional OLED Display
  if (hasOled && p.oled) {
    addPart({
      ref: 'DISP1', deviceKey: 'OLED_096_I2C', value: 'SSD1306_0.96_I2C', block: 'PERIPH',
      pins: { '1': 'GND', '2': '3V3', '3': 'OLED_SCL', '4': 'OLED_SDA' },
      pcb: { xMm: p.oled.x, yMm: p.oled.y, angle: 0 }
    });
    addPart({
      ref: 'R_SCL', deviceKey: 'R0603', value: '4.7k', block: 'PERIPH',
      pins: { '1': '3V3', '2': 'OLED_SCL' },
      pcb: { xMm: p.oled.x - 5, yMm: p.oled.y - 7.5, angle: 0 }
    });
    addPart({
      ref: 'R_SDA', deviceKey: 'R0603', value: '4.7k', block: 'PERIPH',
      pins: { '1': '3V3', '2': 'OLED_SDA' },
      pcb: { xMm: p.oled.x + 5, yMm: p.oled.y - 7.5, angle: 0 }
    });
  }

  // 7. Optional EC11 Rotary Encoder
  if (hasEncoder && p.encoder) {
    addPart({
      ref: 'ENC1', deviceKey: 'EC11_ENCODER', value: 'EC11E15244G1', block: 'PERIPH',
      pins: { A: 'ENC_A', C: 'GND', B: 'ENC_B', S1: 'ENC_SW', S2: 'GND' },
      pcb: { xMm: p.encoder.x, yMm: p.encoder.y, angle: 0 }
    });
    addPart({
      ref: 'R_ENCA', deviceKey: 'R0603', value: '10k', block: 'PERIPH',
      pins: { '1': '3V3', '2': 'ENC_A' },
      pcb: { xMm: p.encoder.x - 9, yMm: p.encoder.y + 5, angle: 0 }
    });
    addPart({
      ref: 'R_ENCB', deviceKey: 'R0603', value: '10k', block: 'PERIPH',
      pins: { '1': '3V3', '2': 'ENC_B' },
      pcb: { xMm: p.encoder.x - 9, yMm: p.encoder.y + 1, angle: 0 }
    });
    addPart({
      ref: 'R_ENCSW', deviceKey: 'R0603', value: '10k', block: 'PERIPH',
      pins: { '1': '3V3', '2': 'ENC_SW' },
      pcb: { xMm: p.encoder.x - 9, yMm: p.encoder.y - 3, angle: 0 }
    });
  }

  // 8. Mechanical Key Matrix (Hot-Swap Switches + 1N4148W Diodes + SK6812MINI-E RGB)
  keys.forEach((k, idx) => {
    const n = k.index;
    const kNet = `KNET_${n}`;
    addPart({
      ref: `SW${n}`,
      deviceKey: 'KAILH_MX_HOTSWAP',
      value: k.label,
      block: 'MATRIX',
      keyMeta: k,
      pins: { '1': `COL_${k.col}`, '2': kNet },
      pcb: { xMm: k.xMm, yMm: k.yMm, angle: 0 }
    });
    addPart({
      ref: `D${n}`,
      deviceKey: 'DIODE_1N4148W',
      value: '1N4148W',
      role: 'matrix_diode',
      block: 'MATRIX',
      polarity: { '2': '+', '1': '-' },
      pins: { '2': kNet, '1': `ROW_${k.row}` },
      pcb: { xMm: Number((k.xMm + 6.2).toFixed(2)), yMm: Number((k.yMm - 5.2).toFixed(2)), angle: 0 }
    });
    if (k.widthU >= 2.0) {
      const stabType = k.widthU >= 3.0 ? 'STAB_MX_3U' : 'STAB_MX_2U';
      addPart({
        ref: `STAB_${k.label.replace(/[^A-Z0-9]/g, '')}`,
        deviceKey: stabType,
        value: k.widthU >= 3.0 ? '3U_STAB' : '2U_STAB',
        block: 'MECH',
        pins: { '1': 'NC', '2': 'NC', '3': 'NC', '4': 'NC' },
        pcb: { xMm: k.xMm, yMm: k.yMm, angle: 0 }
      });
    }
    if (hasRgb) {
      const dinNet = idx === 0 ? 'RGB_DATA' : `RGB_CHAIN_${idx}`;
      const doutNet = idx === keys.length - 1 ? 'NC' : `RGB_CHAIN_${idx + 1}`;
      addPart({
        ref: `LED${n}`,
        deviceKey: 'SK6812_MINI_E',
        value: 'SK6812MINI-E',
        block: 'RGB',
        pins: { '1': 'VDD_RGB', '2': doutNet, '3': 'GND', '4': dinNet },
        pcb: { xMm: k.xMm, yMm: Number((k.yMm - 5.2).toFixed(2)), angle: 0 }
      });
    }
  });

  // 8b. Standalone Celestial Halo RGB Ring (e.g., Magic Wand Rotary Controller with no key matrix)
  if (hasRgb && keys.length === 0 && Array.isArray(p.haloLeds) && p.haloLeds.length > 0) {
    p.haloLeds.forEach((led, idx) => {
      const n = idx + 1;
      const dinNet = idx === 0 ? 'RGB_DATA' : `RGB_CHAIN_${idx}`;
      const doutNet = idx === p.haloLeds.length - 1 ? 'NC' : `RGB_CHAIN_${idx + 1}`;
      addPart({
        ref: `LED${n}`,
        deviceKey: 'SK6812_MINI_E',
        value: 'SK6812MINI-E',
        block: 'RGB',
        pins: { '1': 'VDD_RGB', '2': doutNet, '3': 'GND', '4': dinNet },
        pcb: { xMm: led.x, yMm: led.y, angle: led.angle || 0 }
      });
    });
  }

  // 9. Mounting Holes
  (p.mountingHoles || []).forEach((mh, idx) => {
    addPart({
      ref: `H${idx + 1}`,
      deviceKey: 'MOUNT_M25',
      value: 'M2.5_GND',
      block: 'MECH',
      pins: { '1': 'GND' },
      pcb: { xMm: mh.x, yMm: mh.y, angle: 0 }
    });
  });

  // 10. RF Antenna Keepout Region
  const rfKeepout = computeRfKeepoutMm(p.mcu);

  // 11. Critical Copper Routing (USB Differential Pair + Row/Col Matrix Buses + Power Trunk)
  const tracks = [];
  const vias = [];
  const addTrack = (net, layerId, x1Mm, y1Mm, x2Mm, y2Mm, widthMil = 10) => {
    if (Math.hypot(x2Mm - x1Mm, y2Mm - y1Mm) < 0.05) return;
    tracks.push({
      net,
      layerId,
      startX: mm(x1Mm),
      startY: mm(y1Mm),
      endX: mm(x2Mm),
      endY: mm(y2Mm),
      width: widthMil
    });
  };

  // USB-C differential tracks (90-ohm target pair width 8mil) J1 -> U2 -> U1
  addTrack('USB_DP_RAW', 1, p.usb.x - 0.75, p.usb.y - 2.8, p.esd.x - 0.95, p.esd.y - 1.3, 8);
  addTrack('USB_DN_RAW', 1, p.usb.x - 0.25, p.usb.y - 2.8, p.esd.x + 0.95, p.esd.y - 1.3, 8);
  addTrack('USB_DP', 1, p.esd.x - 0.95, p.esd.y + 1.3, p.mcu.x - 8.75, p.mcu.y - 11.71, 8);
  addTrack('USB_DN', 1, p.esd.x + 0.95, p.esd.y + 1.3, p.mcu.x - 8.75, p.mcu.y - 10.44, 8);
  addTrack('USB_CC1', 1, p.usb.x - 1.75, p.usb.y - 2.8, p.cc1.x, p.cc1.y, 10);
  addTrack('USB_CC2', 1, p.usb.x + 1.75, p.usb.y - 2.8, p.cc2.x, p.cc2.y, 10);

  // Power bus trunk (20mil wide for ESP32-S3 500mA TX bursts)
  addTrack('3V3', 1, p.ldo.x - 0.95, p.ldo.y + 1.3, p.mcu.x - 8.75, p.mcu.y + 3.53, 20);
  addTrack('VBUS', 1, p.usb.x - 2.4, p.usb.y - 2.8, p.esd.x, p.esd.y + 1.3, 20);
  if (hasBattery && p.charger) {
    addTrack('VBUS', 1, p.esd.x, p.esd.y + 1.3, p.charger.x + 1.9, p.charger.y - 2.6, 20);
    addTrack('VBAT_RAW', 1, p.charger.x + 1.9, p.charger.y + 2.6, p.batt.x - 1.0, p.batt.y, 20);
  }

  // Matrix Row buses (Bottom Layer 2) and Col buses (Top Layer 1) + switch-to-diode traces
  for (let r = 0; r < numRows; r++) {
    const rowKeys = keys.filter((k) => k.row === r).sort((a, b) => a.xMm - b.xMm);
    for (let i = 0; i < rowKeys.length - 1; i++) {
      addTrack(`ROW_${r}`, 2, rowKeys[i].xMm + 4.6, rowKeys[i].yMm - 5.2, rowKeys[i + 1].xMm + 4.6, rowKeys[i + 1].yMm - 5.2, 10);
    }
    if (rowKeys.length) {
      vias.push({ net: `ROW_${r}`, x: mm(rowKeys[0].xMm + 4.6), y: mm(rowKeys[0].yMm - 5.2) });
    }
  }
  for (let c = 0; c < numCols; c++) {
    const colKeys = keys.filter((k) => k.col === c).sort((a, b) => b.yMm - a.yMm);
    for (let i = 0; i < colKeys.length - 1; i++) {
      addTrack(`COL_${c}`, 1, colKeys[i].xMm - 6.85, colKeys[i].yMm + 2.54, colKeys[i + 1].xMm - 6.85, colKeys[i + 1].yMm + 2.54, 10);
    }
  }
  keys.forEach((k) => {
    addTrack(`KNET_${k.index}`, 1, k.xMm + 5.58, k.yMm + 5.08, k.xMm + 7.8, k.yMm - 5.2, 10);
  });

  // Peripheral copper routing (OLED I2C pullups, EC11 encoder pullups, VBAT divider, RGB daisy-chain)
  if (hasOled && p.oled) {
    addTrack('OLED_SCL', 1, p.oled.x + 1.27, p.oled.y - 3.5, p.oled.x - 5.0, p.oled.y - 7.5, 8);
    addTrack('OLED_SDA', 1, p.oled.x + 3.81, p.oled.y - 3.5, p.oled.x + 5.0, p.oled.y - 7.5, 8);
  }
  if (hasEncoder && p.encoder) {
    addTrack('ENC_A', 1, p.encoder.x - 2.5, p.encoder.y - 7.5, p.encoder.x - 9.0, p.encoder.y + 5.0, 8);
    addTrack('ENC_B', 1, p.encoder.x + 2.5, p.encoder.y - 7.5, p.encoder.x - 9.0, p.encoder.y + 1.0, 8);
    addTrack('ENC_SW', 1, p.encoder.x - 2.5, p.encoder.y + 7.0, p.encoder.x - 9.0, p.encoder.y - 3.0, 8);
  }
  if (hasBattery && p.batt && p.charger) {
    addTrack('CHG_PROG', 1, p.charger.x - 1.9, p.charger.y - 2.6, p.charger.x - 5.0, p.charger.y - 4.0, 8);
    addTrack('CHG_STAT', 1, p.charger.x + 0.635, p.charger.y + 2.6, p.charger.x + 5.0, p.charger.y - 4.0, 8);
    addTrack('VBAT_ADC', 1, p.batt.x - 5.0, p.batt.y - 4.5, p.batt.x + 5.0, p.batt.y - 4.5, 8);
  }
  if (hasRgb) {
    const rgbParts = parts.filter((pt) => pt.deviceKey === 'SK6812_MINI_E');
    for (let i = 0; i < rgbParts.length - 1; i++) {
      const a = rgbParts[i].pcb;
      const b = rgbParts[i + 1].pcb;
      addTrack(`RGB_CHAIN_${i + 1}`, 2, a.xMm, a.yMm, b.xMm, b.yMm, 8);
    }
  }

  // Build deduplicated BOM and SMT CPL rows
  const bomMap = new Map();
  const cplRows = [];
  for (const part of parts) {
    const dev = DEVICE_CATALOG[part.deviceKey];
    const bomKey = `${dev.mpn}|${part.value}|${dev.packageName}`;
    if (!bomMap.has(bomKey)) {
      bomMap.set(bomKey, {
        mpn: dev.mpn,
        manufacturer: dev.manufacturer,
        lcsc: dev.lcsc,
        value: part.value,
        footprint: dev.packageName,
        description: dev.description,
        designators: [],
        qty: 0
      });
    }
    const entry = bomMap.get(bomKey);
    entry.designators.push(part.ref);
    entry.qty += 1;

    if (dev.lcsc !== 'NOT_SMT') {
      cplRows.push({
        designator: part.ref,
        midXMm: part.pcb.xMm,
        midYMm: part.pcb.yMm,
        layer: part.deviceKey === 'KAILH_MX_HOTSWAP' || part.deviceKey === 'SK6812_MINI_E' ? 'Bottom' : 'Top',
        rotation: part.pcb.angle || 0
      });
    }
  }

  // Check geometric containment of every component center inside organic outline
  const containment = parts.map((part) => ({
    ref: part.ref,
    xMm: part.pcb.xMm,
    yMm: part.pcb.yMm,
    inside: pointInPolygon(part.pcb.xMm, part.pcb.yMm, geom.outlineMm),
    edgeClearanceMm: Number(minEdgeClearanceMm(part.pcb.xMm, part.pcb.yMm, geom.outlineMm).toFixed(2))
  }));

  return {
    boardId: boardSpec.id,
    title: boardSpec.title,
    role: boardSpec.role || 'keyboard',
    side: geom.side,
    shape: geom.shape,
    layers: boardSpec.layers || 4,
    connectivity: boardSpec.connectivity || ['USB-C', 'BLE 5.0', '2.4GHz ESP-NOW', 'WiFi 2.4GHz'],
    geometry: geom,
    rfKeepout,
    gpioMap,
    matrix: { rows: numRows, cols: numCols, keyCount: keys.length },
    parts,
    tracks,
    vias,
    bom: Array.from(bomMap.values()),
    cpl: cplRows,
    containment
  };
}

module.exports = {
  OCTAL_PSRAM_GPIOS,
  STRAPPING_GPIOS,
  architectBoard,
  computeRfKeepoutMm
};
