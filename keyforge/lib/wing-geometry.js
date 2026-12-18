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

function buildSymmetricAngelWingOutlineMm(side) {
  // Authoritative bilateral mirror-symmetric Maiden Angel Wing silhouette:
  // Graceful arched upper wing crest + 4 cascading tapered primary feather plumes
  // along the outer wing flank, leaving clean clearance for 65% MX keys + OLED/EC11.
  const W_REF = 268.0;
  const rightCtrl = [
    [14, 18],      // Inner-bottom soft curve
    [64, 10],      // Lower palm arch
    [128, 10],     // Mid-lower belly
    [186, 13],     // Under arrow cluster
    [224, 24],     // Feather Plume 4 (delicate lower tip)
    [214, 40],     // Subtle feather notch 3-4
    [244, 62],     // Feather Plume 3 (lower-mid sweeping tip)
    [224, 80],     // Subtle feather notch 2-3
    [258, 108],    // Feather Plume 2 (upper-mid sweeping tip)
    [234, 128],    // Subtle feather notch 1-2
    [268, 166],    // Feather Plume 1 (iconic primary upper wingtip apex!)
    [238, 174],    // Upper wingtip curved leading edge
    [188, 160],    // Graceful arched shoulder above ESP32-S3 / EC11
    [126, 152],    // Upper mid-wing crest
    [58, 148],     // Inner-top arch
    [16, 136],     // Inner split upper corner
    [9, 98],       // Delicate concave inner wing waist
    [14, 62],      // Gentle inner S-curve
    [9, 34]        // Inner lower curve
  ];

  // Smooth Catmull-Rom interpolation (zero bumpy food noise — silky ceramic feather elegance!)
  const smoothRight = sampleClosedCatmullRom(rightCtrl, 8);
  if (side === 'right') {
    return smoothRight;
  }
  return smoothRight.map(([x, y]) => [Number((W_REF - x).toFixed(2)), y]).reverse();
}

function buildAngelFeatherDongleOutlineMm() {
  // Graceful miniature Angel Feather charm outline (~66mm x 28mm):
  // Sleek quill stem at -X (USB-C) flaring smoothly to wrap the compact 48x18mm rectangular USB PCB
  const ctrl = [
    [1, 8],
    [14, 6],
    [28, 3],
    [46, 3],
    [56, 7],
    [52, 11],     // Subtle feather vane notch
    [66, 15],     // Delicate pointed feather tip
    [54, 23],
    [42, 27],
    [24, 26],
    [12, 23],
    [1, 22],
    [0, 15]
  ];
  return sampleClosedCatmullRom(ctrl, 8);
}

function buildAngelMagicWandOutlineMm() {
  // Standalone Magical Girl Celestial Scepter / Magic Wand outer 3D enclosure silhouette:
  // Centered vertically along x = 46mm (miniature angel wings span ~88mm, slender porcelain
  // scepter handle ~38mm wide, height ~168mm from bottom star pommel to crystal crown apex).
  const CX = 46.0;
  const rightHalf = [
    [46, 2],      // Bottom star pommel tip
    [60, 5],      // Pommel lower flare
    [66, 15],     // Pommel outer facet
    [64, 28],     // Lower wand waist (wraps 30mm rectangular PCB with 2mm wall!)
    [64, 52],     // Mid wand grip right flank
    [64, 76],     // Upper grip flare
    [66, 88],     // Wand collar beneath wings
    [82, 92],     // Miniature lower wing plume tip
    [74, 102],    // Wing feather notch
    [91, 114],    // Miniature mid wing plume tip
    [80, 124],    // Upper feather notch
    [92, 138],    // Miniature upper angel wingtip apex!
    [72, 146],    // Wing-to-crown saddle
    [66, 155],    // Star crown upper shoulder (encloses rectangular PCB + RF crown!)
    [57, 163],    // Crown taper
    [46, 170]     // Celestial Star Crown apex
  ];
  const leftHalf = rightHalf
    .slice(1, -1)
    .reverse()
    .map(([x, y]) => [Number((2 * CX - x).toFixed(2)), y]);
  return sampleClosedCatmullRom([...rightHalf, ...leftHalf], 6);
}

function buildChamferedRectMm(x1, y1, x2, y2, cBL = 5, cBR = 5, cTR = 5, cTL = 5) {
  return [
    [Number((x1 + cBL).toFixed(2)), Number(y1.toFixed(2))],
    [Number((x2 - cBR).toFixed(2)), Number(y1.toFixed(2))],
    [Number(x2.toFixed(2)), Number((y1 + cBR).toFixed(2))],
    [Number(x2.toFixed(2)), Number((y2 - cTR).toFixed(2))],
    [Number((x2 - cTR).toFixed(2)), Number(y2.toFixed(2))],
    [Number((x1 + cTL).toFixed(2)), Number(y2.toFixed(2))],
    [Number(x1.toFixed(2)), Number((y2 - cTL).toFixed(2))],
    [Number(x1.toFixed(2)), Number((y1 + cBL).toFixed(2))]
  ];
}

function buildSymmetricSweptWingOutlineMm(side) {
  // Single authoritative sculptural swept crispy chicken-wing silhouette modeled
  // after the iconic sleek right-wing swept wingtip contour (width ~256mm, height ~168mm).
  // Left wing is the EXACT horizontal mirror (x -> W_REF - x) for true bilateral symmetry!
  const W_REF = 256.0;
  // Right-wing control points (inner split edge near x=10, sleek swept wingtip crest rising up-right to x=254, y=166!)
  const rightCtrl = [
    [14, 16],     // Inner-bottom rounded corner
    [66, 9],      // Lower palm belly
    [136, 11],    // Mid-lower wave
    [194, 16],    // Under arrow keys
    [224, 34],    // Lower-right curve
    [238, 72],    // Rising right flank
    [248, 118],   // Sweeping outer wingtip ridge
    [255, 158],   // Iconic swept crispy wingtip apex (upper-right!)
    [232, 168],   // Upper wingtip crest
    [186, 156],   // Graceful saddle around EC11 / ESP32-S3 shoulder
    [124, 150],   // Upper mid-wing arch
    [56, 146],    // Upper-inner shoulder
    [16, 134],    // Inner-top corner
    [8, 96],      // Gently concave inner split waist
    [13, 62],     // Inner S-curve
    [8, 34]       // Inner-lower curve
  ];

  const smoothRight = sampleClosedCatmullRom(rightCtrl, 8);
  const crispyRight = addCrispyScallops(smoothRight, 1.15, 22);

  if (side === 'right') {
    return crispyRight;
  }
  // Exact horizontal bilateral mirror for Left Wing (preserving CCW orientation by reversing order)
  return crispyRight.map(([x, y]) => [Number((W_REF - x).toFixed(2)), y]).reverse();
}

function solveBoardGeometry(boardSpec) {
  const shape = boardSpec.shape || 'macropad_rounded';

  if (shape === 'angel_wing_left') {
    // 29-key Left Angel Wing: bottom row merged into ONE single continuous 3.25u Spacebar (SPC_L)!
    // PCB & 1.5mm Switch Plate use a compact chamfered rectangle for low-cost JLCPCB DFM;
    // ONLY the sculpted 3D outer enclosure (`enclosureOutlineMm`) carries the sweeping Angel Wings!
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
          { label: 'SPC_L', w: 3.25 }
        ]
      }
    ];
    const originX = 108.0;
    const topRowY = 104.0;
    const keys = buildKeyRows(rowSpecs, originX, topRowY);
    const outlineMm = buildChamferedRectMm(92.0, 16.0, 248.0, 142.0, 6.0, 6.0, 16.0, 6.0);
    const enclosureOutlineMm = buildSymmetricAngelWingOutlineMm('left');

    return {
      shape,
      side: 'left',
      splayDeg: -10,
      theme: 'angel',
      outlineMm,
      enclosureOutlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      enclosureBboxMm: polygonBBox(enclosureOutlineMm),
      keys,
      placementsMm: {
        mcu: { x: 114, y: 129, angle: 0 },
        usb: { x: 204, y: 136, angle: 0 },
        esd: { x: 204, y: 126, angle: 0 },
        cc1: { x: 194, y: 130, angle: 90 },
        cc2: { x: 214, y: 130, angle: 90 },
        charger: { x: 222, y: 128, angle: 0 },
        ldo: { x: 140, y: 128, angle: 0 },
        pmosPwr: { x: 150, y: 124, angle: 0 },
        schottky: { x: 214, y: 121, angle: 0 },
        pmosRgb: { x: 132, y: 120, angle: 0 },
        batt: { x: 234, y: 124, angle: 0 },
        pwrSw: { x: 242, y: 118, angle: 0 },
        rstBtn: { x: 98, y: 132, angle: 0 },
        bootBtn: { x: 98, y: 124, angle: 0 },
        oled: { x: 174, y: 130, angle: 0 },
        statLed: { x: 158, y: 120, angle: 0 },
        mountingHoles: [
          { x: 98, y: 22 },
          { x: 242, y: 22 },
          { x: 98, y: 114 },
          { x: 242, y: 112 }
        ]
      }
    };
  }

  if (shape === 'angel_wing_right') {
    // 37-key Right Angel Wing: bottom row merged into ONE single continuous 3.75u Spacebar (SPC_R)!
    // EC11 rotary encoder removed from keyboard body and decoupled into standalone Magic Wand (`seraphsplit65-wand`)!
    // PCB & 1.5mm Switch Plate use a compact chamfered rectangle; ONLY outer 3D enclosure has Angel Wings!
    const rowSpecs = [
      { keys: ['7', '8', '9', '0', '-', '=', { label: 'BSPC', w: 2.0 }] },
      { keys: ['Y', 'U', 'I', 'O', 'P', '[', ']', { label: '\\', w: 1.5 }, 'PGUP'] },
      { keys: ['H', 'J', 'K', 'L', ';', '\'', { label: 'ENT', w: 2.25 }, 'PGDN'] },
      { keys: ['N', 'M', ',', '.', '/', { label: 'RSHFT', w: 1.75 }, 'UP', 'END'] },
      {
        keys: [
          { label: 'SPC_R', w: 3.75 },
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
    const outlineMm = buildChamferedRectMm(20.0, 16.0, 210.0, 142.0, 6.0, 16.0, 6.0, 16.0);
    const enclosureOutlineMm = buildSymmetricAngelWingOutlineMm('right');

    return {
      shape,
      side: 'right',
      splayDeg: 10,
      theme: 'angel',
      outlineMm,
      enclosureOutlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      enclosureBboxMm: polygonBBox(enclosureOutlineMm),
      keys,
      placementsMm: {
        mcu: { x: 184, y: 129, angle: 0 },
        usb: { x: 108, y: 136, angle: 0 },
        esd: { x: 108, y: 126, angle: 0 },
        cc1: { x: 98, y: 130, angle: 90 },
        cc2: { x: 118, y: 130, angle: 90 },
        charger: { x: 84, y: 128, angle: 0 },
        ldo: { x: 146, y: 128, angle: 0 },
        pmosPwr: { x: 136, y: 124, angle: 0 },
        schottky: { x: 94, y: 121, angle: 0 },
        pmosRgb: { x: 156, y: 120, angle: 0 },
        batt: { x: 64, y: 126, angle: 0 },
        pwrSw: { x: 46, y: 124, angle: 0 },
        rstBtn: { x: 202, y: 132, angle: 0 },
        bootBtn: { x: 202, y: 124, angle: 0 },
        statLed: { x: 128, y: 120, angle: 0 },
        mountingHoles: [
          { x: 26, y: 22 },
          { x: 192, y: 22 },
          { x: 26, y: 114 },
          { x: 204, y: 114 }
        ]
      }
    };
  }

  if (shape === 'angel_magic_wand') {
    // Standalone Wireless Magic Wand Rotary Knob (`SeraphWand`):
    // Compact slim 30mm x 148mm rounded-rectangle internal PCB housed inside a sculpted
    // Magical Girl Winged Star Scepter 3D shell (`enclosureOutlineMm`).
    const outlineMm = buildChamferedRectMm(31.0, 6.0, 61.0, 154.0, 4.0, 4.0, 4.0, 4.0);
    const enclosureOutlineMm = buildAngelMagicWandOutlineMm();
    const encCx = 46.0;
    const encCy = 102.0;
    const haloRadius = 11.8;
    const haloLeds = Array.from({ length: 6 }, (_, i) => {
      const a = (i * 60 * Math.PI) / 180;
      return {
        x: Number((encCx + haloRadius * Math.cos(a)).toFixed(2)),
        y: Number((encCy + haloRadius * Math.sin(a)).toFixed(2)),
        angle: i * 60
      };
    });

    return {
      shape,
      side: 'wand',
      splayDeg: 0,
      theme: 'angel',
      outlineMm,
      enclosureOutlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      enclosureBboxMm: polygonBBox(enclosureOutlineMm),
      keys: [],
      placementsMm: {
        mcu: { x: 46, y: 136, angle: 0 },
        encoder: { x: encCx, y: encCy, angle: 0 },
        haloLeds,
        usb: { x: 46, y: 10, angle: 0 },
        esd: { x: 46, y: 16, angle: 0 },
        cc1: { x: 37, y: 13, angle: 0 },
        cc2: { x: 55, y: 13, angle: 0 },
        batt: { x: 46, y: 27, angle: 0 },
        pwrSw: { x: 35, y: 30, angle: 0 },
        charger: { x: 46, y: 38, angle: 0 },
        pmosPwr: { x: 42, y: 48, angle: 0 },
        schottky: { x: 54, y: 48, angle: 0 },
        ldo: { x: 46, y: 60, angle: 0 },
        pmosRgb: { x: 42, y: 72, angle: 0 },
        statLed: { x: 54, y: 72, angle: 0 },
        rstBtn: { x: 38, y: 82, angle: 0 },
        bootBtn: { x: 54, y: 82, angle: 0 },
        mountingHoles: [
          { x: 35, y: 19 },
          { x: 57, y: 19 },
          { x: 35, y: 88 },
          { x: 57, y: 88 }
        ]
      }
    };
  }

  if (shape === 'angel_feather_dongle') {
    // Compact 48mm x 18mm rectangular USB stick PCB housed strictly inside sculpted Angel Feather 3D shell!
    const outlineMm = buildChamferedRectMm(3.0, 6.0, 51.0, 24.0, 2.5, 4.0, 4.0, 2.5);
    const enclosureOutlineMm = buildAngelFeatherDongleOutlineMm();
    return {
      shape,
      side: 'dongle',
      splayDeg: 0,
      theme: 'angel',
      outlineMm,
      enclosureOutlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      enclosureBboxMm: polygonBBox(enclosureOutlineMm),
      keys: [],
      placementsMm: {
        mcu: { x: 37, y: 15, angle: 270 },
        usb: { x: 8, y: 15, angle: 90 },
        esd: { x: 15, y: 15, angle: 0 },
        cc1: { x: 14, y: 19, angle: 0 },
        cc2: { x: 14, y: 11, angle: 0 },
        ldo: { x: 26, y: 19, angle: 0 },
        bootBtn: { x: 26, y: 11, angle: 0 },
        statLed: { x: 21, y: 15, angle: 0 },
        mountingHoles: []
      }
    };
  }

  if (shape === 'chicken_wing_left') {
    // Left half of 65% Split (30 standard keys) inside EXACT MIRROR-SYMMETRIC swept chicken wing!
    // Keys hug the inner right split seam (x ~ 112..242mm) while the sleek crispy wingtip sweeps gracefully UP-LEFT (x ~ 0..75mm)!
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
    const originX = 96.0;
    const topRowY = 104.0;
    const keys = buildKeyRows(rowSpecs, originX, topRowY);
    const outlineMm = buildSymmetricSweptWingOutlineMm('left');

    return {
      shape,
      side: 'left',
      splayDeg: -8,
      outlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      keys,
      placementsMm: {
        mcu: { x: 86, y: 132, angle: 0 },        // Symmetrical ESP32-S3 crest inside upper-left wing shoulder
        usb: { x: 148, y: 136, angle: 0 },       // Flush upper-inner USB-C edge
        esd: { x: 148, y: 126, angle: 0 },
        cc1: { x: 138, y: 130, angle: 90 },
        cc2: { x: 158, y: 130, angle: 90 },
        charger: { x: 172, y: 131, angle: 0 },
        ldo: { x: 118, y: 130, angle: 0 },
        pmosPwr: { x: 130, y: 124, angle: 0 },
        schottky: { x: 162, y: 124, angle: 0 },
        pmosRgb: { x: 110, y: 121, angle: 0 },
        batt: { x: 192, y: 129, angle: 0 },
        pwrSw: { x: 208, y: 127, angle: 0 },
        rstBtn: { x: 64, y: 132, angle: 0 },
        bootBtn: { x: 64, y: 122, angle: 0 },
        oled: { x: 58, y: 104, angle: 0 },       // Flush smoked-glass OLED symmetrically opposite right wing's EC11 knob!
        statLed: { x: 136, y: 119, angle: 0 },
        mountingHoles: [
          { x: 42, y: 42 },
          { x: 238, y: 28 },
          { x: 24, y: 138 },
          { x: 236, y: 118 }
        ]
      }
    };
  }

  if (shape === 'chicken_wing_right') {
    // Right half of 65% Split (38 standard keys + EC11 Rotary Encoder) inside iconic swept crispy chicken wing!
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
    const outlineMm = buildSymmetricSweptWingOutlineMm('right');

    return {
      shape,
      side: 'right',
      splayDeg: 8,
      outlineMm,
      outlinePathMil: polyMmToEasyEdaPathMil(outlineMm),
      bboxMm: polygonBBox(outlineMm),
      keys,
      placementsMm: {
        mcu: { x: 170, y: 132, angle: 0 },       // Exact mirror of Left Wing's ESP32-S3!
        usb: { x: 108, y: 136, angle: 0 },
        esd: { x: 108, y: 126, angle: 0 },
        cc1: { x: 98, y: 130, angle: 90 },
        cc2: { x: 118, y: 130, angle: 90 },
        charger: { x: 84, y: 131, angle: 0 },
        ldo: { x: 138, y: 130, angle: 0 },
        pmosPwr: { x: 126, y: 124, angle: 0 },
        schottky: { x: 94, y: 124, angle: 0 },
        pmosRgb: { x: 146, y: 121, angle: 0 },
        batt: { x: 64, y: 129, angle: 0 },
        pwrSw: { x: 48, y: 127, angle: 0 },
        rstBtn: { x: 192, y: 132, angle: 0 },
        bootBtn: { x: 192, y: 122, angle: 0 },
        encoder: { x: 198, y: 104, angle: 0 },   // Brushed champagne-gold EC11 knob symmetrically opposite Left Wing's OLED!
        statLed: { x: 120, y: 119, angle: 0 },
        mountingHoles: [
          { x: 18, y: 28 },
          { x: 214, y: 42 },
          { x: 20, y: 118 },
          { x: 232, y: 138 }
        ]
      }
    };
  }

  if (shape === 'drumstick_dongle') {
    // Iconic Mini Crispy Drumstick with sculpted bone handle (-X) + plump crispy bulb (+X)
    const controlPoints = [
      [1, 10],
      [10, 9],
      [17, 5],
      [32, 1],
      [48, 4],
      [56, 15],
      [48, 26],
      [32, 29],
      [17, 25],
      [10, 21],
      [1, 20],
      [0, 15]
    ];
    const smooth = sampleClosedCatmullRom(controlPoints, 8);
    const outlineMm = addCrispyScallops(smooth, 0.55, 16);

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
