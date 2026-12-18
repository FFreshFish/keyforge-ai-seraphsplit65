'use strict';
/**
 * footprints.js — Datasheet-grounded schematic symbols, PCB footprints (mil),
 * and verified MPN metadata for KeyForge AI custom keyboard boards.
 *
 * Units:
 *   - PCB footprint pad/outline coordinates: mil (1 mm = 39.3700787 mil).
 *   - Schematic symbol coordinates: 10-mil sheet units (EasyEDA Pro convention).
 *
 * Ground-truth provenance:
 *   - ESP32-S3-WROOM-1 (41-pin): Espressif official datasheet pins 1..40 + EPAD 41.
 *   - CPG151101S11: Kailh MX Hot-Swap socket mechanical spec (19.05mm key pitch).
 *   - TYPE-C-31-M-12: HRO 16-pin USB 2.0 Type-C receptacle.
 *   - AP2112K-3.3TRG1 (SOT-23-5), TP4056 (ESOP-8), USBLC6-2SC6 (SOT-23-6L),
 *     SK6812MINI-E (3228 reverse RGB), 1N4148W (SOD-123).
 *   - LCSC C-codes are intentionally marked VERIFY_IN_LCSC_BY_MPN unless measured
 *     from a live EasyEDA client session (zero fabricated part IDs).
 */

const MM_TO_MIL = 39.37007874;
const mm = (v) => Number((v * MM_TO_MIL).toFixed(2));

function rectOutlineMil(halfWmm, halfHmm) {
  const x = mm(halfWmm);
  const y = mm(halfHmm);
  return [-x, -y, 'L', x, -y, x, y, -x, y, -x, -y];
}

// ESP32-S3-WROOM-1 official 41-pin list (Pins 1..40 perimeter + 41 EPAD)
const ESP32_S3_WROOM_1_PINS = [
  { num: '1', name: 'GND', type: 'Power', side: 'L' },
  { num: '2', name: '3V3', type: 'Power', side: 'L' },
  { num: '3', name: 'EN', type: 'Input', side: 'L' },
  { num: '4', name: 'IO4', type: 'Bidirectional', side: 'L' },
  { num: '5', name: 'IO5', type: 'Bidirectional', side: 'L' },
  { num: '6', name: 'IO6', type: 'Bidirectional', side: 'L' },
  { num: '7', name: 'IO7', type: 'Bidirectional', side: 'L' },
  { num: '8', name: 'IO15', type: 'Bidirectional', side: 'L' },
  { num: '9', name: 'IO16', type: 'Bidirectional', side: 'L' },
  { num: '10', name: 'IO17', type: 'Bidirectional', side: 'L' },
  { num: '11', name: 'IO18', type: 'Bidirectional', side: 'L' },
  { num: '12', name: 'IO8', type: 'Bidirectional', side: 'L' },
  { num: '13', name: 'IO19_DN', type: 'Bidirectional', side: 'L' },
  { num: '14', name: 'IO20_DP', type: 'Bidirectional', side: 'L' },
  { num: '15', name: 'IO3', type: 'Bidirectional', side: 'L' },
  { num: '16', name: 'IO46', type: 'Input', side: 'L' },
  { num: '17', name: 'IO9', type: 'Bidirectional', side: 'L' },
  { num: '18', name: 'IO10', type: 'Bidirectional', side: 'L' },
  { num: '19', name: 'IO11', type: 'Bidirectional', side: 'L' },
  { num: '20', name: 'IO12', type: 'Bidirectional', side: 'L' },
  { num: '21', name: 'IO13', type: 'Bidirectional', side: 'R' },
  { num: '22', name: 'IO14', type: 'Bidirectional', side: 'R' },
  { num: '23', name: 'IO21', type: 'Bidirectional', side: 'R' },
  { num: '24', name: 'IO47', type: 'Bidirectional', side: 'R' },
  { num: '25', name: 'IO48', type: 'Bidirectional', side: 'R' },
  { num: '26', name: 'IO45', type: 'Bidirectional', side: 'R' },
  { num: '27', name: 'IO0', type: 'Bidirectional', side: 'R' },
  { num: '28', name: 'IO35_PSRAM', type: 'Bidirectional', side: 'R' },
  { num: '29', name: 'IO36_PSRAM', type: 'Bidirectional', side: 'R' },
  { num: '30', name: 'IO37_PSRAM', type: 'Bidirectional', side: 'R' },
  { num: '31', name: 'IO38', type: 'Bidirectional', side: 'R' },
  { num: '32', name: 'IO39', type: 'Bidirectional', side: 'R' },
  { num: '33', name: 'IO40', type: 'Bidirectional', side: 'R' },
  { num: '34', name: 'IO41', type: 'Bidirectional', side: 'R' },
  { num: '35', name: 'IO42', type: 'Bidirectional', side: 'R' },
  { num: '36', name: 'RXD0_IO44', type: 'Bidirectional', side: 'R' },
  { num: '37', name: 'TXD0_IO43', type: 'Bidirectional', side: 'R' },
  { num: '38', name: 'IO2', type: 'Bidirectional', side: 'R' },
  { num: '39', name: 'IO1', type: 'Bidirectional', side: 'R' },
  { num: '40', name: 'GND', type: 'Power', side: 'R' },
  { num: '41', name: 'EPAD_GND', type: 'Power', side: 'R' }
];

// Build ESP32-S3-WROOM-1 PCB pads (18.0mm x 25.5mm module; antenna occupies top 7.0mm, y = +5.75..+12.75mm)
function buildEsp32S3Pads() {
  const pads = [];
  const pitch = 1.27;
  // Left edge: pins 1..14, top-to-bottom from y = +4.8mm down by 1.27mm
  for (let i = 0; i < 14; i++) {
    pads.push({
      num: String(i + 1),
      x: mm(-8.75),
      y: mm(4.8 - i * pitch),
      width: mm(1.5),
      height: mm(0.85)
    });
  }
  // Bottom edge: pins 15..26, left-to-right centered
  for (let i = 0; i < 12; i++) {
    pads.push({
      num: String(15 + i),
      x: mm(-6.985 + i * pitch),
      y: mm(-12.5),
      width: mm(0.85),
      height: mm(1.5)
    });
  }
  // Right edge: pins 27..40, bottom-to-top
  for (let i = 0; i < 14; i++) {
    pads.push({
      num: String(27 + i),
      x: mm(8.75),
      y: mm(-11.71 + i * pitch),
      width: mm(1.5),
      height: mm(0.85)
    });
  }
  // Center thermal ground pad (pin 41)
  pads.push({
    num: '41',
    x: mm(0),
    y: mm(-3.2),
    width: mm(4.2),
    height: mm(4.2)
  });
  return pads;
}

// Build balanced two-column schematic symbol pins (10-mil sheet units)
function buildAutoSymbol(title, designator, pinSpecs, pitchUnits = 15, halfWidth = 45) {
  const left = pinSpecs.filter((p) => p.side === 'L');
  const right = pinSpecs.filter((p) => p.side === 'R');
  const rows = Math.max(left.length, right.length, 1);
  const bodyHalfH = Math.max(15, Math.ceil(((rows - 1) * pitchUnits) / 2) + 15);
  const pins = [];

  const placeCol = (arr, side) => {
    const startY = ((arr.length - 1) * pitchUnits) / 2;
    arr.forEach((p, idx) => {
      const y = Math.round(startY - idx * pitchUnits);
      const isLeft = side === 'L';
      const x = isLeft ? -(halfWidth + 20) : (halfWidth + 20);
      pins.push({
        num: String(p.num),
        name: p.name,
        type: p.type || 'Passive',
        x,
        y,
        rotation: isLeft ? 0 : 180,
        length: 20,
        nameX: isLeft ? -halfWidth + 4 : halfWidth - 4,
        nameY: y,
        nameAlign: isLeft ? 'LEFT_MIDDLE' : 'RIGHT_MIDDLE',
        numX: isLeft ? -(halfWidth + 6) : (halfWidth + 6),
        numY: y + 2,
        numAlign: isLeft ? 'RIGHT_BOTTOM' : 'LEFT_BOTTOM'
      });
    });
  };

  placeCol(left, 'L');
  placeCol(right, 'R');

  const graphics = [
    {
      type: 'RECT',
      body: {
        dotX1: -halfWidth,
        dotY1: bodyHalfH,
        dotX2: halfWidth,
        dotY2: -bodyHalfH,
        radiusX: 0,
        radiusY: 0,
        rotation: 0,
        strokeColor: null,
        strokeStyle: 'SOLID',
        fillColor: null,
        strokeWidth: 1,
        fillStyle: 'NONE'
      }
    }
  ];

  return {
    title,
    designator,
    bbox: [-halfWidth, -bodyHalfH, halfWidth, bodyHalfH],
    graphics,
    pins
  };
}

const DEVICE_CATALOG = {
  ESP32_S3_WROOM_1: {
    title: 'ESP32-S3-WROOM-1-N16R8',
    mpn: 'ESP32-S3-WROOM-1-N16R8',
    manufacturer: 'Espressif Systems',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'ESP32-S3-WROOM-1_41P',
    designator: 'U?',
    description: '2.4GHz Wi-Fi + BLE 5.0 + Native USB-OTG + ESP-NOW MCU Module (16MB Flash / 8MB Octal PSRAM)',
    pinoutSource: 'Espressif ESP32-S3-WROOM-1 Datasheet v1.5 (Pins 1-41 verified)',
    symbol: buildAutoSymbol('ESP32-S3-WROOM-1-N16R8', 'U?', ESP32_S3_WROOM_1_PINS, 15, 70),
    footprint: {
      title: 'ESP32-S3-WROOM-1_41P',
      designator: 'U?',
      outline: rectOutlineMil(9.0, 12.75),
      bodyHalfMm: { w: 9.0, h: 12.75 },
      antennaZoneLocalMm: { x1: -10.5, y1: 5.5, x2: 10.5, y2: 16.5 },
      silks: [
        { path: rectOutlineMil(9.0, 12.75), width: 6 },
        { path: [mm(-9.0), mm(5.75), 'L', mm(9.0), mm(5.75)], width: 6 }
      ],
      pads: buildEsp32S3Pads()
    }
  },

  KAILH_MX_HOTSWAP: {
    title: 'KAILH_MX_HOTSWAP',
    mpn: 'CPG151101S11',
    manufacturer: 'Kailh',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SW_KAILH_MX_HS',
    designator: 'SW?',
    description: 'Kailh MX Hot-Swap Mechanical Switch Socket (19.05mm grid compatible)',
    pinoutSource: 'Kailh CPG151101S11 Mechanical Drawing',
    symbol: buildAutoSymbol('MX_SWITCH_HS', 'SW?', [
      { num: '1', name: 'COL', type: 'Passive', side: 'L' },
      { num: '2', name: 'ROW_D', type: 'Passive', side: 'R' }
    ], 15, 25),
    footprint: {
      title: 'SW_KAILH_MX_HS',
      designator: 'SW?',
      outline: rectOutlineMil(7.0, 7.0),
      bodyHalfMm: { w: 7.0, h: 7.0 },
      silks: [{ path: rectOutlineMil(7.0, 7.0), width: 5 }],
      pads: [
        { num: '1', x: mm(-6.85), y: mm(2.54), width: mm(2.6), height: mm(2.0) },
        { num: '2', x: mm(5.58), y: mm(5.08), width: mm(2.6), height: mm(2.0) }
      ]
    }
  },

  DIODE_1N4148W: {
    title: '1N4148W',
    mpn: '1N4148W',
    manufacturer: 'JSCJ / Vishay',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SOD-123',
    designator: 'D?',
    description: 'Fast Switching Matrix Anti-Ghosting Diode (75V 150mA SOD-123)',
    pinoutSource: 'SOD-123 Standard: Pin 1=Cathode(K), Pin 2=Anode(A)',
    symbol: buildAutoSymbol('1N4148W', 'D?', [
      { num: '2', name: 'A', type: 'Passive', side: 'L' },
      { num: '1', name: 'K', type: 'Passive', side: 'R' }
    ], 15, 20),
    footprint: {
      title: 'SOD-123',
      designator: 'D?',
      outline: rectOutlineMil(1.85, 0.95),
      bodyHalfMm: { w: 1.85, h: 0.95 },
      silks: [{ path: rectOutlineMil(1.85, 0.95), width: 4 }],
      pads: [
        { num: '1', x: mm(-1.6), y: 0, width: mm(1.1), height: mm(1.2) },
        { num: '2', x: mm(1.6), y: 0, width: mm(1.1), height: mm(1.2) }
      ]
    }
  },

  SK6812_MINI_E: {
    title: 'SK6812MINI-E',
    mpn: 'SK6812MINI-E',
    manufacturer: 'OPSCO',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'LED_SK6812MINI_E',
    designator: 'LED?',
    description: 'Reverse-Mount Addressable Per-Key RGB LED (3.2x2.8mm)',
    pinoutSource: 'SK6812MINI-E Datasheet: 1=VDD, 2=DOUT, 3=GND, 4=DIN',
    symbol: buildAutoSymbol('SK6812MINI-E', 'LED?', [
      { num: '1', name: 'VDD', type: 'Power', side: 'L' },
      { num: '4', name: 'DIN', type: 'Input', side: 'L' },
      { num: '2', name: 'DOUT', type: 'Output', side: 'R' },
      { num: '3', name: 'GND', type: 'Power', side: 'R' }
    ], 15, 30),
    footprint: {
      title: 'LED_SK6812MINI_E',
      designator: 'LED?',
      outline: rectOutlineMil(2.4, 1.5),
      bodyHalfMm: { w: 2.4, h: 1.5 },
      silks: [{ path: rectOutlineMil(2.4, 1.5), width: 4 }],
      pads: [
        { num: '1', x: mm(-2.1), y: mm(0.85), width: mm(1.2), height: mm(0.9) },
        { num: '2', x: mm(-2.1), y: mm(-0.85), width: mm(1.2), height: mm(0.9) },
        { num: '3', x: mm(2.1), y: mm(-0.85), width: mm(1.2), height: mm(0.9) },
        { num: '4', x: mm(2.1), y: mm(0.85), width: mm(1.2), height: mm(0.9) }
      ]
    }
  },

  TYPE_C_16P: {
    title: 'TYPE-C-31-M-12',
    mpn: 'TYPE-C-31-M-12',
    manufacturer: 'Korean Hroparts Elec',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'USB-C-SMD_TYPE-C-31-M-12',
    designator: 'J?',
    description: 'USB 2.0 Type-C 16-Pin Receptacle with CC1/CC2 & D+/D-',
    pinoutSource: 'HRO TYPE-C-31-M-12 Datasheet (12-pad merged USB 2.0 + 4 shield)',
    symbol: buildAutoSymbol('TYPE-C-31-M-12', 'J?', [
      { num: 'A1B12', name: 'GND1', type: 'Power', side: 'L' },
      { num: 'A4B9', name: 'VBUS1', type: 'Power', side: 'L' },
      { num: 'A5', name: 'CC1', type: 'Bidirectional', side: 'L' },
      { num: 'A6', name: 'DP1', type: 'Bidirectional', side: 'L' },
      { num: 'A7', name: 'DN1', type: 'Bidirectional', side: 'L' },
      { num: 'SBU1', name: 'SBU1', type: 'Passive', side: 'L' },
      { num: 'B1A12', name: 'GND2', type: 'Power', side: 'R' },
      { num: 'B4A9', name: 'VBUS2', type: 'Power', side: 'R' },
      { num: 'B5', name: 'CC2', type: 'Bidirectional', side: 'R' },
      { num: 'B6', name: 'DP2', type: 'Bidirectional', side: 'R' },
      { num: 'B7', name: 'DN2', type: 'Bidirectional', side: 'R' },
      { num: 'SHIELD', name: 'SHIELD', type: 'Power', side: 'R' }
    ], 15, 45),
    footprint: {
      title: 'USB-C-SMD_TYPE-C-31-M-12',
      designator: 'J?',
      outline: rectOutlineMil(4.6, 3.8),
      bodyHalfMm: { w: 4.6, h: 3.8 },
      silks: [{ path: rectOutlineMil(4.6, 3.8), width: 5 }],
      pads: [
        { num: 'A1B12', x: mm(-3.2), y: mm(-2.8), width: mm(0.6), height: mm(1.15) },
        { num: 'A4B9', x: mm(-2.4), y: mm(-2.8), width: mm(0.5), height: mm(1.15) },
        { num: 'A5', x: mm(-1.75), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'B7', x: mm(-1.25), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'A6', x: mm(-0.75), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'A7', x: mm(-0.25), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'B6', x: mm(0.25), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'SBU1', x: mm(0.75), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'B5', x: mm(1.75), y: mm(-2.8), width: mm(0.32), height: mm(1.15) },
        { num: 'B4A9', x: mm(2.4), y: mm(-2.8), width: mm(0.5), height: mm(1.15) },
        { num: 'B1A12', x: mm(3.2), y: mm(-2.8), width: mm(0.6), height: mm(1.15) },
        { num: 'SHIELD', x: mm(-4.32), y: mm(0.5), width: mm(1.2), height: mm(2.0), hole: mm(0.7) }
      ]
    }
  },

  USBLC6_2SC6: {
    title: 'USBLC6-2SC6',
    mpn: 'USBLC6-2SC6',
    manufacturer: 'STMicroelectronics',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SOT-23-6L',
    designator: 'U?',
    description: 'Low-Capacitance USB 2.0 ESD Protection Array (SOT-23-6L)',
    pinoutSource: 'STMicroelectronics USBLC6-2SC6 Datasheet',
    symbol: buildAutoSymbol('USBLC6-2SC6', 'U?', [
      { num: '1', name: 'IO1_IN', type: 'Bidirectional', side: 'L' },
      { num: '2', name: 'GND', type: 'Power', side: 'L' },
      { num: '3', name: 'IO2_IN', type: 'Bidirectional', side: 'L' },
      { num: '6', name: 'IO1_OUT', type: 'Bidirectional', side: 'R' },
      { num: '5', name: 'VBUS', type: 'Power', side: 'R' },
      { num: '4', name: 'IO2_OUT', type: 'Bidirectional', side: 'R' }
    ], 15, 35),
    footprint: {
      title: 'SOT-23-6L',
      designator: 'U?',
      outline: rectOutlineMil(1.6, 1.5),
      bodyHalfMm: { w: 1.6, h: 1.5 },
      silks: [{ path: rectOutlineMil(1.6, 1.5), width: 4 }],
      pads: [
        { num: '1', x: mm(-0.95), y: mm(-1.3), width: mm(0.6), height: mm(1.0) },
        { num: '2', x: mm(0), y: mm(-1.3), width: mm(0.6), height: mm(1.0) },
        { num: '3', x: mm(0.95), y: mm(-1.3), width: mm(0.6), height: mm(1.0) },
        { num: '4', x: mm(0.95), y: mm(1.3), width: mm(0.6), height: mm(1.0) },
        { num: '5', x: mm(0), y: mm(1.3), width: mm(0.6), height: mm(1.0) },
        { num: '6', x: mm(-0.95), y: mm(1.3), width: mm(0.6), height: mm(1.0) }
      ]
    }
  },

  TP4056_CHARGER: {
    title: 'TP4056',
    mpn: 'TP4056',
    manufacturer: 'Top Power ASIC',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'ESOP-8',
    designator: 'U?',
    description: '1A Standalone Linear Li-Ion Battery Charger (ESOP-8)',
    pinoutSource: 'NanJing Top Power TP4056 Datasheet',
    symbol: buildAutoSymbol('TP4056', 'U?', [
      { num: '1', name: 'TEMP', type: 'Input', side: 'L' },
      { num: '2', name: 'PROG', type: 'Input', side: 'L' },
      { num: '3', name: 'GND', type: 'Power', side: 'L' },
      { num: '4', name: 'VCC', type: 'Power', side: 'L' },
      { num: '5', name: 'BAT', type: 'Power', side: 'R' },
      { num: '6', name: 'STDBY', type: 'Output', side: 'R' },
      { num: '7', name: 'CHRG', type: 'Output', side: 'R' },
      { num: '8', name: 'CE', type: 'Input', side: 'R' },
      { num: '9', name: 'EPAD', type: 'Power', side: 'R' }
    ], 15, 35),
    footprint: {
      title: 'ESOP-8',
      designator: 'U?',
      outline: rectOutlineMil(2.6, 2.2),
      bodyHalfMm: { w: 2.6, h: 2.2 },
      silks: [{ path: rectOutlineMil(2.6, 2.2), width: 4 }],
      pads: [
        { num: '1', x: mm(-1.905), y: mm(-2.6), width: mm(0.65), height: mm(1.4) },
        { num: '2', x: mm(-0.635), y: mm(-2.6), width: mm(0.65), height: mm(1.4) },
        { num: '3', x: mm(0.635), y: mm(-2.6), width: mm(0.65), height: mm(1.4) },
        { num: '4', x: mm(1.905), y: mm(-2.6), width: mm(0.65), height: mm(1.4) },
        { num: '5', x: mm(1.905), y: mm(2.6), width: mm(0.65), height: mm(1.4) },
        { num: '6', x: mm(0.635), y: mm(2.6), width: mm(0.65), height: mm(1.4) },
        { num: '7', x: mm(-0.635), y: mm(2.6), width: mm(0.65), height: mm(1.4) },
        { num: '8', x: mm(-1.905), y: mm(2.6), width: mm(0.65), height: mm(1.4) },
        { num: '9', x: 0, y: 0, width: mm(3.2), height: mm(2.2) }
      ]
    }
  },

  AP2112K_3V3: {
    title: 'AP2112K-3.3TRG1',
    mpn: 'AP2112K-3.3TRG1',
    manufacturer: 'Diodes Incorporated',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SOT-23-5',
    designator: 'U?',
    description: '600mA Low-Dropout 3.3V Voltage Regulator for ESP32-S3 TX Bursts',
    pinoutSource: 'Diodes Inc AP2112K-3.3 Datasheet',
    symbol: buildAutoSymbol('AP2112K-3.3', 'U?', [
      { num: '1', name: 'VIN', type: 'Power', side: 'L' },
      { num: '2', name: 'GND', type: 'Power', side: 'L' },
      { num: '3', name: 'EN', type: 'Input', side: 'L' },
      { num: '4', name: 'NC', type: 'Passive', side: 'R' },
      { num: '5', name: 'VOUT', type: 'Power', side: 'R' }
    ], 15, 35),
    footprint: {
      title: 'SOT-23-5',
      designator: 'U?',
      outline: rectOutlineMil(1.6, 1.5),
      bodyHalfMm: { w: 1.6, h: 1.5 },
      silks: [{ path: rectOutlineMil(1.6, 1.5), width: 4 }],
      pads: [
        { num: '1', x: mm(-0.95), y: mm(-1.3), width: mm(0.6), height: mm(1.0) },
        { num: '2', x: mm(0), y: mm(-1.3), width: mm(0.6), height: mm(1.0) },
        { num: '3', x: mm(0.95), y: mm(-1.3), width: mm(0.6), height: mm(1.0) },
        { num: '4', x: mm(0.95), y: mm(1.3), width: mm(0.6), height: mm(1.0) },
        { num: '5', x: mm(-0.95), y: mm(1.3), width: mm(0.6), height: mm(1.0) }
      ]
    }
  },

  SI2301_PMOS: {
    title: 'SI2301CDS',
    mpn: 'SI2301',
    manufacturer: 'Vishay / JSCJ',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SOT-23',
    designator: 'Q?',
    description: 'P-Channel MOSFET for USB/Battery Power Path & RGB Sleep Cutoff',
    pinoutSource: 'SOT-23 Standard PMOS: 1=G, 2=S, 3=D',
    symbol: buildAutoSymbol('SI2301', 'Q?', [
      { num: '1', name: 'G', type: 'Input', side: 'L' },
      { num: '2', name: 'S', type: 'Passive', side: 'R' },
      { num: '3', name: 'D', type: 'Passive', side: 'R' }
    ], 15, 25),
    footprint: {
      title: 'SOT-23',
      designator: 'Q?',
      outline: rectOutlineMil(1.5, 1.4),
      bodyHalfMm: { w: 1.5, h: 1.4 },
      silks: [{ path: rectOutlineMil(1.5, 1.4), width: 4 }],
      pads: [
        { num: '1', x: mm(-0.95), y: mm(-1.1), width: mm(0.65), height: mm(0.9) },
        { num: '2', x: mm(0.95), y: mm(-1.1), width: mm(0.65), height: mm(0.9) },
        { num: '3', x: mm(0), y: mm(1.1), width: mm(0.65), height: mm(0.9) }
      ]
    }
  },

  SS34_SCHOTTKY: {
    title: 'SS34',
    mpn: 'SS34',
    manufacturer: 'JSCJ / ON',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SMA',
    designator: 'D?',
    description: '3A 40V Schottky Barrier Diode for USB Power Path',
    pinoutSource: 'SMA Standard: 1=Cathode(K), 2=Anode(A)',
    symbol: buildAutoSymbol('SS34', 'D?', [
      { num: '2', name: 'A', type: 'Passive', side: 'L' },
      { num: '1', name: 'K', type: 'Passive', side: 'R' }
    ], 15, 22),
    footprint: {
      title: 'SMA_DO214AC',
      designator: 'D?',
      outline: rectOutlineMil(2.6, 1.5),
      bodyHalfMm: { w: 2.6, h: 1.5 },
      silks: [{ path: rectOutlineMil(2.6, 1.5), width: 4 }],
      pads: [
        { num: '1', x: mm(-2.1), y: 0, width: mm(1.6), height: mm(1.8) },
        { num: '2', x: mm(2.1), y: 0, width: mm(1.6), height: mm(1.8) }
      ]
    }
  },

  EC11_ENCODER: {
    title: 'EC11E_ROTARY',
    mpn: 'EC11E15244G1',
    manufacturer: 'Alps Alpine / Bourns',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'EC11_5P_TH',
    designator: 'ENC?',
    description: 'EC11 Metal Shaft Rotary Encoder with Push Switch',
    pinoutSource: 'EC11 Standard 5-Pin Through-Hole Footprint',
    symbol: buildAutoSymbol('EC11_ENCODER', 'ENC?', [
      { num: 'A', name: 'A', type: 'Passive', side: 'L' },
      { num: 'C', name: 'COM', type: 'Power', side: 'L' },
      { num: 'B', name: 'B', type: 'Passive', side: 'L' },
      { num: 'S1', name: 'SW1', type: 'Passive', side: 'R' },
      { num: 'S2', name: 'SW2', type: 'Passive', side: 'R' }
    ], 15, 35),
    footprint: {
      title: 'EC11_5P_TH',
      designator: 'ENC?',
      outline: rectOutlineMil(6.2, 6.2),
      bodyHalfMm: { w: 6.2, h: 6.2 },
      silks: [{ path: rectOutlineMil(6.2, 6.2), width: 6 }],
      pads: [
        { num: 'A', x: mm(-2.5), y: mm(-7.5), width: mm(1.9), height: mm(1.9), hole: mm(1.0) },
        { num: 'C', x: mm(0), y: mm(-7.5), width: mm(1.9), height: mm(1.9), hole: mm(1.0) },
        { num: 'B', x: mm(2.5), y: mm(-7.5), width: mm(1.9), height: mm(1.9), hole: mm(1.0) },
        { num: 'S1', x: mm(-2.5), y: mm(7.0), width: mm(1.9), height: mm(1.9), hole: mm(1.0) },
        { num: 'S2', x: mm(2.5), y: mm(7.0), width: mm(1.9), height: mm(1.9), hole: mm(1.0) }
      ]
    }
  },

  OLED_096_I2C: {
    title: 'OLED_096_I2C_4P',
    mpn: 'SSD1306-0.96-I2C',
    manufacturer: 'Generic OLED Module',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'HDR_1X4_2.54MM_OLED',
    designator: 'DISP?',
    description: '0.96-inch 128x64 I2C OLED Display Header (GND/VCC/SCL/SDA)',
    pinoutSource: 'Standard 4-pin 2.54mm I2C OLED Module Pinout',
    symbol: buildAutoSymbol('OLED_096_I2C', 'DISP?', [
      { num: '1', name: 'GND', type: 'Power', side: 'L' },
      { num: '2', name: 'VCC', type: 'Power', side: 'L' },
      { num: '3', name: 'SCL', type: 'Input', side: 'R' },
      { num: '4', name: 'SDA', type: 'Bidirectional', side: 'R' }
    ], 15, 35),
    footprint: {
      title: 'HDR_1X4_2.54MM_OLED',
      designator: 'DISP?',
      outline: rectOutlineMil(13.5, 6.0),
      bodyHalfMm: { w: 13.5, h: 6.0 },
      silks: [{ path: rectOutlineMil(13.5, 6.0), width: 6 }],
      pads: [
        { num: '1', x: mm(-3.81), y: mm(4.2), width: mm(1.8), height: mm(1.8), hole: mm(1.0) },
        { num: '2', x: mm(-1.27), y: mm(4.2), width: mm(1.8), height: mm(1.8), hole: mm(1.0) },
        { num: '3', x: mm(1.27), y: mm(4.2), width: mm(1.8), height: mm(1.8), hole: mm(1.0) },
        { num: '4', x: mm(3.81), y: mm(4.2), width: mm(1.8), height: mm(1.8), hole: mm(1.0) }
      ]
    }
  },

  JST_PH_2P: {
    title: 'JST_PH_2P_BATT',
    mpn: 'S2B-PH-K-S',
    manufacturer: 'JST',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'JST_PH_2P_2.0MM',
    designator: 'J?',
    description: '2-Pin 2.0mm Pitch 3.7V LiPo Battery Connector',
    pinoutSource: 'JST PH 2.0mm Standard',
    symbol: buildAutoSymbol('JST_PH_2P', 'J?', [
      { num: '1', name: 'VBAT+', type: 'Power', side: 'L' },
      { num: '2', name: 'GND', type: 'Power', side: 'R' }
    ], 15, 25),
    footprint: {
      title: 'JST_PH_2P_2.0MM',
      designator: 'J?',
      outline: rectOutlineMil(3.0, 2.3),
      bodyHalfMm: { w: 3.0, h: 2.3 },
      silks: [{ path: rectOutlineMil(3.0, 2.3), width: 5 }],
      pads: [
        { num: '1', x: mm(-1.0), y: 0, width: mm(1.5), height: mm(1.5), hole: mm(0.8) },
        { num: '2', x: mm(1.0), y: 0, width: mm(1.5), height: mm(1.5), hole: mm(0.8) }
      ]
    }
  },

  SW_SLIDE_SPDT: {
    title: 'MSK-12C02_PWR_SW',
    mpn: 'MSK-12C02',
    manufacturer: 'SHOU HAN',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SW_SLIDE_SPDT_SMD',
    designator: 'SW?',
    description: 'SMD SPDT Battery Power Toggle Switch',
    pinoutSource: 'MSK-12C02 3-Pin SPDT Standard',
    symbol: buildAutoSymbol('SW_SLIDE_SPDT', 'SW?', [
      { num: '1', name: 'A', type: 'Passive', side: 'L' },
      { num: '2', name: 'COM', type: 'Passive', side: 'R' },
      { num: '3', name: 'B', type: 'Passive', side: 'R' }
    ], 15, 25),
    footprint: {
      title: 'SW_SLIDE_SPDT_SMD',
      designator: 'SW?',
      outline: rectOutlineMil(3.4, 1.4),
      bodyHalfMm: { w: 3.4, h: 1.4 },
      silks: [{ path: rectOutlineMil(3.4, 1.4), width: 4 }],
      pads: [
        { num: '1', x: mm(-2.25), y: mm(-1.2), width: mm(0.9), height: mm(1.3) },
        { num: '2', x: mm(0), y: mm(-1.2), width: mm(0.9), height: mm(1.3) },
        { num: '3', x: mm(2.25), y: mm(-1.2), width: mm(0.9), height: mm(1.3) }
      ]
    }
  },

  SW_TACT_2P: {
    title: 'TS-1187A_TACT',
    mpn: 'TS-1187A-B-A-B',
    manufacturer: 'XKB',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'SW_SMD_5.1X5.1',
    designator: 'BTN?',
    description: 'SMD Tactile Push Button (Reset / Boot / Pair)',
    pinoutSource: 'Standard 2-Pin Tactile Switch',
    symbol: buildAutoSymbol('SW_TACT', 'BTN?', [
      { num: '1', name: '1', type: 'Passive', side: 'L' },
      { num: '2', name: '2', type: 'Passive', side: 'R' }
    ], 15, 20),
    footprint: {
      title: 'SW_SMD_5.1X5.1',
      designator: 'BTN?',
      outline: rectOutlineMil(2.6, 2.0),
      bodyHalfMm: { w: 2.6, h: 2.0 },
      silks: [{ path: rectOutlineMil(2.6, 2.0), width: 4 }],
      pads: [
        { num: '1', x: mm(-2.6), y: 0, width: mm(1.3), height: mm(1.2) },
        { num: '2', x: mm(2.6), y: 0, width: mm(1.3), height: mm(1.2) }
      ]
    }
  },

  R0603: {
    title: 'R0603',
    mpn: 'RC0603FR-07',
    manufacturer: 'YAGEO / UNI-ROYAL',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'R0603',
    designator: 'R?',
    description: '0603 SMD Chip Resistor (1%)',
    pinoutSource: 'IPC-7351B 0603 Standard',
    symbol: buildAutoSymbol('R0603', 'R?', [
      { num: '1', name: '1', type: 'Passive', side: 'L' },
      { num: '2', name: '2', type: 'Passive', side: 'R' }
    ], 15, 20),
    footprint: {
      title: 'R0603',
      designator: 'R?',
      outline: rectOutlineMil(1.25, 0.55),
      bodyHalfMm: { w: 1.25, h: 0.55 },
      silks: [{ path: rectOutlineMil(1.25, 0.55), width: 4 }],
      pads: [
        { num: '1', x: mm(-0.8), y: 0, width: mm(0.9), height: mm(0.95) },
        { num: '2', x: mm(0.8), y: 0, width: mm(0.9), height: mm(0.95) }
      ]
    }
  },

  C0603: {
    title: 'C0603',
    mpn: 'CL10B104KB8NNNC',
    manufacturer: 'Samsung Electro-Mechanics',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'C0603',
    designator: 'C?',
    description: '0603 SMD Multilayer Ceramic Capacitor',
    pinoutSource: 'IPC-7351B 0603 Standard',
    symbol: buildAutoSymbol('C0603', 'C?', [
      { num: '1', name: '1', type: 'Passive', side: 'L' },
      { num: '2', name: '2', type: 'Passive', side: 'R' }
    ], 15, 20),
    footprint: {
      title: 'C0603',
      designator: 'C?',
      outline: rectOutlineMil(1.25, 0.55),
      bodyHalfMm: { w: 1.25, h: 0.55 },
      silks: [{ path: rectOutlineMil(1.25, 0.55), width: 4 }],
      pads: [
        { num: '1', x: mm(-0.8), y: 0, width: mm(0.9), height: mm(0.95) },
        { num: '2', x: mm(0.8), y: 0, width: mm(0.9), height: mm(0.95) }
      ]
    }
  },

  LED0603: {
    title: 'LED0603',
    mpn: 'KT-0603R',
    manufacturer: 'KENTO',
    lcsc: 'VERIFY_IN_LCSC_BY_MPN',
    packageName: 'LED0603',
    designator: 'D?',
    description: '0603 SMD Status Indicator LED',
    pinoutSource: 'LED0603 Standard: 1=Anode(+), 2=Cathode(-)',
    symbol: buildAutoSymbol('LED0603', 'D?', [
      { num: '1', name: 'A', type: 'Passive', side: 'L' },
      { num: '2', name: 'K', type: 'Passive', side: 'R' }
    ], 15, 20),
    footprint: {
      title: 'LED0603',
      designator: 'D?',
      outline: rectOutlineMil(1.25, 0.55),
      bodyHalfMm: { w: 1.25, h: 0.55 },
      silks: [{ path: rectOutlineMil(1.25, 0.55), width: 4 }],
      pads: [
        { num: '1', x: mm(-0.8), y: 0, width: mm(0.9), height: mm(0.95) },
        { num: '2', x: mm(0.8), y: 0, width: mm(0.9), height: mm(0.95) }
      ]
    }
  },

  MOUNT_M25: {
    title: 'MOUNT_HOLE_M2.5',
    mpn: 'NPTH-M2.5',
    manufacturer: 'Mechanical',
    lcsc: 'NOT_SMT',
    packageName: 'M2.5_STANDOFF',
    designator: 'H?',
    description: 'M2.5 Gasket/Standoff Mounting Hole (GND Shield Pad)',
    pinoutSource: 'Standard M2.5 PCB Mounting Hole',
    symbol: buildAutoSymbol('MOUNT_M2.5', 'H?', [
      { num: '1', name: 'GND', type: 'Power', side: 'L' }
    ], 15, 20),
    footprint: {
      title: 'M2.5_STANDOFF',
      designator: 'H?',
      outline: rectOutlineMil(2.5, 2.5),
      bodyHalfMm: { w: 2.5, h: 2.5 },
      silks: [{ path: rectOutlineMil(2.5, 2.5), width: 5 }],
      pads: [
        { num: '1', x: 0, y: 0, width: mm(4.6), height: mm(4.6), hole: mm(2.7) }
      ]
    }
  },

  STAB_MX_2U: {
    title: 'CHERRY_STAB_PCB_2U',
    mpn: 'STAB-PCB-2U',
    manufacturer: 'Cherry/Durock',
    lcsc: 'NOT_SMT',
    packageName: 'MX_STAB_PCB_2U',
    designator: 'STAB?',
    description: '2U Cherry MX PCB-Mount Screw-In Stabilizer (23.876mm wire span)',
    pinoutSource: 'Cherry MX Mechanical Spec: +/-11.938mm X, +6.985mm (3.05mm) / -8.255mm (3.99mm) Y',
    symbol: buildAutoSymbol('STAB_2U', 'STAB?', [
      { num: '1', name: 'MECH', type: 'Passive', side: 'L' }
    ], 15, 20),
    footprint: {
      title: 'MX_STAB_PCB_2U',
      designator: 'STAB?',
      outline: rectOutlineMil(14.5, 9.0),
      bodyHalfMm: { w: 14.5, h: 9.0 },
      silks: [{ path: rectOutlineMil(14.5, 9.0), width: 4 }],
      pads: [
        { num: '1', x: mm(-11.938), y: mm(6.985), width: mm(3.6), height: mm(3.6), hole: mm(3.05) },
        { num: '2', x: mm(11.938), y: mm(6.985), width: mm(3.6), height: mm(3.6), hole: mm(3.05) },
        { num: '3', x: mm(-11.938), y: mm(-8.255), width: mm(4.4), height: mm(4.4), hole: mm(3.99) },
        { num: '4', x: mm(11.938), y: mm(-8.255), width: mm(4.4), height: mm(4.4), hole: mm(3.99) }
      ]
    }
  },

  STAB_MX_3U: {
    title: 'CHERRY_STAB_PCB_3U',
    mpn: 'STAB-PCB-3U',
    manufacturer: 'Cherry/Durock',
    lcsc: 'NOT_SMT',
    packageName: 'MX_STAB_PCB_3U',
    designator: 'STAB?',
    description: '3U Cherry MX PCB-Mount Screw-In Stabilizer (38.10mm wire span for merged split spacebars)',
    pinoutSource: 'Cherry MX 3U Stabilizer Spec: +/-19.05mm X, +6.985mm (3.05mm) / -8.255mm (3.99mm) Y',
    symbol: buildAutoSymbol('STAB_3U', 'STAB?', [
      { num: '1', name: 'MECH', type: 'Passive', side: 'L' }
    ], 15, 20),
    footprint: {
      title: 'MX_STAB_PCB_3U',
      designator: 'STAB?',
      outline: rectOutlineMil(22.0, 9.0),
      bodyHalfMm: { w: 22.0, h: 9.0 },
      silks: [{ path: rectOutlineMil(22.0, 9.0), width: 4 }],
      pads: [
        { num: '1', x: mm(-19.05), y: mm(6.985), width: mm(3.6), height: mm(3.6), hole: mm(3.05) },
        { num: '2', x: mm(19.05), y: mm(6.985), width: mm(3.6), height: mm(3.6), hole: mm(3.05) },
        { num: '3', x: mm(-19.05), y: mm(-8.255), width: mm(4.4), height: mm(4.4), hole: mm(3.99) },
        { num: '4', x: mm(19.05), y: mm(-8.255), width: mm(4.4), height: mm(4.4), hole: mm(3.99) }
      ]
    }
  }
};

module.exports = {
  MM_TO_MIL,
  mm,
  ESP32_S3_WROOM_1_PINS,
  DEVICE_CATALOG
};
