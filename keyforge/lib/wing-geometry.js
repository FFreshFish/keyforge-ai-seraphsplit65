'use strict';
/**
 * wing-geometry.js — Parametric organic silhouette & 19.05mm mechanical key-grid
 * layout solver for KeyForge AI.
 *
 * Supports:
 *   - "chicken_wing_left"  : Left half of 65% split keyboard (30 standard MX keys)
 *                            sculpted as a crispy golden fried chicken wing silhouette
 *   - "chicken_wing_right" : Right half of 65% split keyboard (38 standard MX keys + EC11)
 *                            sculpted as a mirror-asymmetric crispy chicken wing silhouette
 *   - "drumstick_dongle"   : Compact organic mini drumstick 2.4GHz USB Dongle
 *   - "macropad_rounded"   : Compact <100x100mm rounded rectangle Macropad (Case 2)
 */

const { MM_TO_MIL, mm } = require('./footprints');

const KEY_PITCH_MM = 19.05; // 0.75 in Cherry MX standard

// Catmull-Rom closed spline sampler for smooth organic crispy contours
function sampleClosedCatmullRom(ctrlPts, samplesPerSeg = 8) {
  const n = ctrlPts.length;
  const out = [];
  for (let i = 0; i < n; i++) {
    const p0 = ctrlPts[(i - 1 + n) % n];
    const p1 = ctrlPts[i];
    const p2 = ctrlPts[(i + 1) % n];
    const p3 = ctrlPts[(i + 2) % n];
    for (let s = 0; s < samplesPerSeg; s++) {
      const t = s / samplesPerSeg;
      const t2 = t * t;
      const t3 = t2 * t;
      const x = 0.5 * (
        (2 * p1[0]) +
        (-p0[0] + p2[0]) * t +
        (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
        (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
      );
      const y = 0.5 * (
        (2 * p1[1]) +
        (-p0[1] + p2[1]) * t +
        (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
        (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
      );
      out.push([Number(x.toFixed(2)), Number(y.toFixed(2))]);
    }
  }
  return out;
}

// Add deterministic subtle fried-crust scallop modulation strictly outward
function addCrispyScallops(pts, amplitudeMm = 1.6, lobes = 18) {
  let cx = 0;
  let cy = 0;
  for (const [x, y] of pts) { cx += x; cy += y; }
  cx /= pts.length;
  cy /= pts.length;

  return pts.map(([x, y], idx) => {
    const dx = x - cx;
    const dy = y - cy;
    const len = Math.hypot(dx, dy) || 1;
    const theta = (idx / pts.length) * Math.PI * 2;
    // Outward-biased crispy batter bumps (>= 0 so interior clearance never shrinks!)
    const bump = amplitudeMm * (0.5 + 0.5 * Math.sin(theta * lobes + 0.4 * Math.sin(theta * 5)));
    return [
      Number((x + (dx / len) * bump).toFixed(2)),
      Number((y + (dy / len) * bump).toFixed(2))
    ];
  });
}

function pointInPolygon(px, py, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0];
    const yi = poly[i][1];
    const xj = poly[j][0];
    const yj = poly[j][1];
    const intersect = ((yi > py) !== (yj > py)) &&
      (px < ((xj - xi) * (py - yi)) / ((yj - yi) || 1e-9) + xi);
    if (intersect) inside = !inside;
  }
  return inside;
}

function pointToSegmentDist(px, py, x1, y1, x2, y2) {
  const vx = x2 - x1;
  const vy = y2 - y1;
  const l2 = vx * vx + vy * vy;
  if (l2 === 0) return Math.hypot(px - x1, py - y1);
  let t = ((px - x1) * vx + (py - y1) * vy) / l2;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x1 + t * vx), py - (y1 + t * vy));
}

function minEdgeClearanceMm(px, py, poly) {
  let minD = Infinity;
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i];
    const [x2, y2] = poly[(i + 1) % poly.length];
    const d = pointToSegmentDist(px, py, x1, y1, x2, y2);
    if (d < minD) minD = d;
  }
  return minD;
}

function polygonBBox(poly) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const [x, y] of poly) {
    if (x < minX) minX = x;
    if (y < minY) minY = y;
    if (x > maxX) maxX = x;
    if (y > maxY) maxY = y;
  }
  return {
    minX: Number(minX.toFixed(2)),
    minY: Number(minY.toFixed(2)),
    maxX: Number(maxX.toFixed(2)),
    maxY: Number(maxY.toFixed(2)),
    widthMm: Number((maxX - minX).toFixed(2)),
    heightMm: Number((maxY - minY).toFixed(2))
  };
}

function polyMmToEasyEdaPathMil(polyMm) {
  if (!polyMm.length) return [];
  const path = [mm(polyMm[0][0]), mm(polyMm[0][1]), 'L'];
  for (let i = 1; i < polyMm.length; i++) {
    path.push(mm(polyMm[i][0]), mm(polyMm[i][1]));
  }
  path.push(mm(polyMm[0][0]), mm(polyMm[0][1]));
  return path;
}

function buildKeyRows(rowSpecs, originXmm, topRowYmm) {
  const keys = [];
  let keyIdx = 1;
  rowSpecs.forEach((row, rIdx) => {
    let cursorU = row.offsetU || 0;
    const yMm = topRowYmm - rIdx * KEY_PITCH_MM;
    row.keys.forEach((k, cIdx) => {
      const wU = typeof k === 'object' ? (k.w || 1) : 1;
      const label = typeof k === 'object' ? k.label : k;
      const code = typeof k === 'object' ? (k.code || label) : k;
      const xMm = originXmm + (cursorU + wU / 2) * KEY_PITCH_MM;
      keys.push({
        index: keyIdx++,
        ref: `SW${keyIdx - 1}`,
        row: rIdx,
        col: cIdx,
        label,
        code,
        widthU: wU,
        xMm: Number(xMm.toFixed(2)),
        yMm: Number(yMm.toFixed(2))
      });
      cursorU += wU;
    });
  });
  return keys;
}

function solveBoardGeometry(boardSpec) {
  const shape = boardSpec.shape || 'macropad_rounded';

  if (shape === 'chicken_wing_left') {
    // Left half of 65% Split (30 standard keys)
    const rowSpecs = [
      { keys: ['ESC', '1', '2', '3', '4', '5', '6'] },
      { keys: [{ label: 'TAB', w: 1.5 }, 'Q', 'W', 'E', 'R', 'T'] },
      { keys: [{ label: 'CAPS', w: 1.75 }, 'A', 'S', 'D', 'F', 'G'] },
      { keys: [{ label: 'LSHFT', w: 2.25 }, 'Z', 'X', 'C', 'V', 'B'] },
      {
        keys: [
          { label: 'LCTL', w: 1.25 },
          { label: 'LGUI', w: 1.25 },
          { label: 'LALT', w: 1.25 },
          { label: 'SPC_L', w: 2.25 },
          { label: 'FN_L', w: 1.0 }
        ]
      }
    ];
    const originX = 30.0;
    const topRowY = 104.0;
    const keys = buildKeyRows(rowSpecs, originX, topRowY);

    // Sculpted fried chicken wing left silhouette:
    // - Plump curved drumette bulge on top-left housing ESP32-S3 + antenna crest
    // - Curved crispy mid-wing belly embracing the 5 rows
    // - Tapered crispy wingtip curving cleanly around the right thumb/B-key edge
    const controlPoints = [
      [14, 18],
      [62, 9],
      [126, 10],
      [168, 17],
      [182, 42],
      [178, 76],
      [174, 112],
      [160, 140],
      [122, 154],
      [78, 162],
      [34, 152],
      [12, 126],
      [7, 82],
      [9, 44]
    ];
    const smooth = sampleClosedCatmullRom(controlPoints, 6);
    const outlineMm = addCrispyScallops(smooth, 1.8, 16);

    return {
      shape,
      side: 'left',
      splayDeg: -6,
      outlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      keys,
      placementsMm: {
        mcu: { x: 52, y: 136, angle: 0 },        // Antenna protrudes up to y=148.75..155 inside top drumette crest
        usb: { x: 102, y: 148, angle: 0 },       // Flush near top-center wing ridge
        esd: { x: 102, y: 137, angle: 0 },
        cc1: { x: 92, y: 141, angle: 90 },
        cc2: { x: 112, y: 141, angle: 90 },
        charger: { x: 124, y: 138, angle: 0 },
        ldo: { x: 78, y: 135, angle: 0 },
        pmosPwr: { x: 88, y: 130, angle: 0 },
        schottky: { x: 114, y: 131, angle: 0 },
        pmosRgb: { x: 70, y: 125, angle: 0 },
        batt: { x: 140, y: 134, angle: 0 },
        pwrSw: { x: 152, y: 132, angle: 0 },
        rstBtn: { x: 30, y: 134, angle: 0 },
        bootBtn: { x: 30, y: 125, angle: 0 },
        oled: { x: 144, y: 121, angle: 0 },      // Nestled in upper-inner wing knuckle bay
        statLed: { x: 116, y: 123, angle: 0 },
        mountingHoles: [
          { x: 20, y: 30 },
          { x: 162, y: 28 },
          { x: 20, y: 112 },
          { x: 162, y: 108 }
        ]
      }
    };
  }

  if (shape === 'chicken_wing_right') {
    // Right half of 65% Split (38 standard keys + EC11 Rotary Encoder at top-right!)
    const rowSpecs = [
      { keys: ['7', '8', '9', '0', '-', '=', { label: 'BSPC', w: 2.0 }] },
      { keys: ['Y', 'U', 'I', 'O', 'P', '[', ']', { label: '\\', w: 1.5 }, 'PGUP'] },
      { keys: ['H', 'J', 'K', 'L', ';', '\'', { label: 'ENT', w: 2.25 }, 'PGDN'] },
      { keys: ['N', 'M', ',', '.', '/', { label: 'RSHFT', w: 1.75 }, 'UP', 'END'] },
      {
        keys: [
          { label: 'SPC_R', w: 2.75 },
          'RALT',
          'FN_R',
          'LEFT',
          'DOWN',
          'RGHT'
        ]
      }
    ];
    const originX = 24.0;
    const topRowY = 104.0;
    const keys = buildKeyRows(rowSpecs, originX, topRowY);

    // Mirror-asymmetric crispy chicken wing right silhouette:
    // - Wide plump joint on upper-right holding ESP32-S3 + EC11 Metal Rotary Knob
    // - Crisp scalloped lower edge tapering toward the right arrow cluster
    const controlPoints = [
      [14, 17],
      [70, 10],
      [148, 10],
      [204, 17],
      [226, 40],
      [230, 82],
      [224, 124],
      [204, 152],
      [158, 162],
      [104, 156],
      [52, 146],
      [18, 134],
      [9, 92],
      [8, 48]
    ];
    const smooth = sampleClosedCatmullRom(controlPoints, 6);
    const outlineMm = addCrispyScallops(smooth, 1.8, 18);

    return {
      shape,
      side: 'right',
      splayDeg: 6,
      outlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      keys,
      placementsMm: {
        mcu: { x: 158, y: 136, angle: 0 },       // Antenna sits in upper-right crispy drumette crest
        usb: { x: 108, y: 146, angle: 0 },
        esd: { x: 108, y: 135, angle: 0 },
        cc1: { x: 98, y: 139, angle: 90 },
        cc2: { x: 118, y: 139, angle: 90 },
        charger: { x: 82, y: 136, angle: 0 },
        ldo: { x: 132, y: 135, angle: 0 },
        pmosPwr: { x: 122, y: 129, angle: 0 },
        schottky: { x: 94, y: 129, angle: 0 },
        pmosRgb: { x: 138, y: 124, angle: 0 },
        batt: { x: 64, y: 133, angle: 0 },
        pwrSw: { x: 48, y: 131, angle: 0 },
        rstBtn: { x: 184, y: 134, angle: 0 },
        bootBtn: { x: 184, y: 125, angle: 0 },
        encoder: { x: 196, y: 104, angle: 0 },   // Right beside Backspace on Row 0!
        statLed: { x: 124, y: 122, angle: 0 },
        mountingHoles: [
          { x: 18, y: 28 },
          { x: 212, y: 30 },
          { x: 18, y: 114 },
          { x: 214, y: 116 }
        ]
      }
    };
  }

  if (shape === 'drumstick_dongle') {
    // Cute compact Crispy Mini Drumstick 2.4G USB Dongle (~52mm x 28mm)
    const controlPoints = [
      [4, 9],
      [18, 4],
      [38, 2],
      [50, 7],
      [54, 15],
      [50, 24],
      [36, 28],
      [18, 25],
      [4, 21],
      [1, 15]
    ];
    const smooth = sampleClosedCatmullRom(controlPoints, 6);
    const outlineMm = addCrispyScallops(smooth, 0.7, 12);

    return {
      shape,
      side: 'dongle',
      splayDeg: 0,
      outlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      keys: [],
      placementsMm: {
        mcu: { x: 35, y: 15, angle: 270 },       // Antenna faces right tip (+X) into RF keepout
        usb: { x: 7, y: 15, angle: 90 },         // USB-C at narrow bone handle end (-X)
        esd: { x: 14, y: 15, angle: 0 },
        cc1: { x: 13, y: 20, angle: 0 },
        cc2: { x: 13, y: 10, angle: 0 },
        ldo: { x: 20, y: 20, angle: 0 },
        bootBtn: { x: 20, y: 10, angle: 0 },
        statLed: { x: 24, y: 15, angle: 0 },
        mountingHoles: []
      }
    };
  }

  // Default: Case 2 CrispyPad-12 compact <100x100mm Macropad (88mm x 88mm rounded-chamfer)
  const rowSpecs = [
    { keys: ['M1', 'M2', 'M3'] },
    { keys: ['M4', 'M5', 'M6'] },
    { keys: ['M7', 'M8', 'M9'] },
    { keys: ['MODE', 'WIFI', 'PAIR'] }
  ];
  const keys = buildKeyRows(rowSpecs, 10.0, 68.0);
  const c = 5.0;
  const W = 92.0;
  const H = 96.0;
  const outlineMm = [
    [c, 0], [W - c, 0], [W, c], [W, H - c],
    [W - c, H], [c, H], [0, H - c], [0, c]
  ];

  return {
    shape: 'macropad_rounded',
    side: 'single',
    splayDeg: 0,
    outlineMm,
    outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
    bboxMm: polygonBBox(outlineMm),
    keys,
    placementsMm: {
      mcu: { x: 76, y: 72, angle: 0 },
      usb: { x: 42, y: 90, angle: 0 },
      esd: { x: 42, y: 81, angle: 0 },
      cc1: { x: 34, y: 84, angle: 90 },
      cc2: { x: 50, y: 84, angle: 90 },
      charger: { x: 20, y: 86, angle: 0 },
      ldo: { x: 58, y: 83, angle: 0 },
      pmosPwr: { x: 28, y: 82, angle: 0 },
      schottky: { x: 14, y: 80, angle: 0 },
      pmosRgb: { x: 58, y: 76, angle: 0 },
      batt: { x: 10, y: 88, angle: 0 },
      pwrSw: { x: 6, y: 76, angle: 0 },
      rstBtn: { x: 64, y: 50, angle: 0 },
      bootBtn: { x: 64, y: 40, angle: 0 },
      encoder: { x: 76, y: 24, angle: 0 },
      oled: boardSpec.hasOled ? { x: 24, y: 88, angle: 0 } : null,
      statLed: { x: 64, y: 60, angle: 0 },
      mountingHoles: [
        { x: 6, y: 6 },
        { x: 86, y: 6 },
        { x: 6, y: 90 },
        { x: 86, y: 90 }
      ]
    }
  };
}

module.exports = {
  KEY_PITCH_MM,
  sampleClosedCatmullRom,
  addCrispyScallops,
  pointInPolygon,
  minEdgeClearanceMm,
  polygonBBox,
  polyMmToEasyEdaPathMil,
  solveBoardGeometry
};
