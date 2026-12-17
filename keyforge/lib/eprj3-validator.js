'use strict';
/**
 * eprj3-validator.js — Comprehensive offline verifier for KeyForge AI `.eprj3`
 * projects covering:
 *   1. EasyEDA Pro .eprj3 folder & record format invariants (KF_FMT_*)
 *   2. Schematic <-> PCB netlist parity (KF_ERC_NETLIST_PARITY)
 *   3. ESP32-S3-WROOM-1 Octal PSRAM & Strapping pin safety (KF_ERC_PSRAM / STRAP)
 *   4. USB-C CC1/CC2 5.1k pulldown presence (KF_ERC_USB_CC)
 *   5. Matrix anti-ghosting diode polarity (KF_ERC_DIODE_POLARITY)
 *   6. 2.4GHz RF antenna keepout intrusion check (KF_DRC_RF_KEEPOUT)
 *   7. Organic chicken-wing board outline containment check (KF_DRC_OUTLINE)
 */

const fs = require('fs');
const path = require('path');
const { MM_TO_MIL } = require('./footprints');
const { pointInPolygon } = require('./wing-geometry');

function parseRecord(line) {
  const sep = line.indexOf('||');
  if (sep < 0) return null;
  let head;
  try { head = JSON.parse(line.slice(0, sep)); } catch { return null; }
  const bodySrc = line.slice(sep + 2).replace(/\|+\s*$/, '').trim();
  let body = {};
  if (bodySrc) {
    try { body = JSON.parse(bodySrc); } catch { return { head, body: null, parseError: true }; }
  }
  return { head, body, type: head.type, ticket: head.ticket, id: head.id };
}

function splitDocs(filePath) {
  const lines = fs.readFileSync(filePath, 'utf8').split(/\r?\n/).filter((l) => l.trim());
  const docs = [];
  let cur = null;
  for (const line of lines) {
    const rec = parseRecord(line);
    if (!rec) continue;
    if (rec.type === 'DOCHEAD') {
      cur = { docType: rec.body.docType, uuid: rec.body.uuid, records: [rec] };
      docs.push(cur);
    } else if (cur) {
      cur.records.push(rec);
    }
  }
  return docs;
}

function polyPathMilToPointsMm(pathArr) {
  const pts = [];
  if (!Array.isArray(pathArr) || pathArr.length < 5) return pts;
  pts.push([pathArr[0] / MM_TO_MIL, pathArr[1] / MM_TO_MIL]);
  const startIdx = pathArr[2] === 'L' ? 3 : 2;
  for (let i = startIdx; i + 1 < pathArr.length; i += 2) {
    if (typeof pathArr[i] === 'number' && typeof pathArr[i + 1] === 'number') {
      pts.push([pathArr[i] / MM_TO_MIL, pathArr[i + 1] / MM_TO_MIL]);
    }
  }
  return pts;
}

function segmentIntersectsRect(x1, y1, x2, y2, r) {
  // Liang-Barsky clipping test against AABB [r.minX..r.maxX] x [r.minY..r.maxY]
  const dx = x2 - x1;
  const dy = y2 - y1;
  let t0 = 0;
  let t1 = 1;
  const checks = [
    [-dx, x1 - r.minX],
    [dx, r.maxX - x1],
    [-dy, y1 - r.minY],
    [dy, r.maxY - y1]
  ];
  for (const [p, q] of checks) {
    if (Math.abs(p) < 1e-9) {
      if (q < 0) return false;
    } else {
      const t = q / p;
      if (p < 0) {
        if (t > t1) return false;
        if (t > t0) t0 = t;
      } else {
        if (t < t0) return false;
        if (t < t1) t1 = t;
      }
    }
  }
  return t0 <= t1;
}

function validateEprj3Project(projectDir, arch = null) {
  const errors = [];
  const warnings = [];
  const addErr = (code, message, detail = {}) => errors.push({ code, message, detail });
  const addWarn = (code, message, detail = {}) => warnings.push({ code, message, detail });

  if (!fs.existsSync(projectDir)) {
    addErr('KF_FMT_MISSING_DIR', `Project directory not found: ${projectDir}`);
    return { ok: false, errors, warnings, stats: {} };
  }

  const idxFiles = fs.readdirSync(projectDir).filter((f) => f.endsWith('.eprj3'));
  if (idxFiles.length !== 1) {
    addErr('KF_FMT_INDEX', `Expected 1 .eprj3 index file, found ${idxFiles.length}`);
    return { ok: false, errors, warnings, stats: {} };
  }

  const index = JSON.parse(fs.readFileSync(path.join(projectDir, idxFiles[0]), 'utf8'));
  if (index.format !== 'folder') addErr('KF_FMT_FORMAT', 'index.format must be "folder"');

  const schList = Object.values(index.profile.schematics || {});
  const sheetList = Object.values(index.profile.sheets || {});
  const pcbList = Object.values(index.profile.pcbs || {});
  if (!schList.length || !sheetList.length || !pcbList.length) {
    addErr('KF_FMT_PROFILE', 'Missing schematic, sheet, or pcb entries in profile');
    return { ok: false, errors, warnings, stats: {} };
  }

  const sch = schList[0];
  const sheet = sheetList[0];
  const pcb = pcbList[0];
  const schFile = path.join(projectDir, 'sch', sch.name, `${sheet.title}.esch2`);
  const ecfgFile = path.join(projectDir, 'sch', sch.name, `${sch.name}.ecfg`);
  const pcbFile = path.join(projectDir, 'pcb', `${pcb.title}.epcb2`);

  for (const reqFile of [schFile, ecfgFile, pcbFile]) {
    if (!fs.existsSync(reqFile)) addErr('KF_FMT_MISSING_FILE', `Missing required file: ${reqFile}`);
  }
  if (errors.length) return { ok: false, errors, warnings, stats: {} };

  const schDocs = splitDocs(schFile);
  const pcbDocs = splitDocs(pcbFile);
  const mainSch = schDocs[schDocs.length - 1];
  const mainPcb = pcbDocs[pcbDocs.length - 1];

  if (!mainSch || mainSch.docType !== 'SCH_PAGE') {
    addErr('KF_FMT_SCH_MAIN', 'Last document in .esch2 must be SCH_PAGE');
  }
  if (!mainPcb || mainPcb.docType !== 'PCB') {
    addErr('KF_FMT_PCB_MAIN', 'Last document in .epcb2 must be PCB');
  }

  // Validate PCB structure & extract components, PAD_NETs, outline, keepouts, tracks
  const pcbRecords = mainPcb.records.slice(1);
  const compById = new Map();
  const refByCompId = new Map();
  const padNetsByCompId = new Map();
  const namedNets = new Set();
  const keepouts = [];
  const tracks = [];
  let outlinePtsMm = [];

  for (const r of pcbRecords) {
    if (r.parseError) {
      addErr('KF_FMT_JSON', `Corrupt JSON in PCB record ${r.id}`);
      continue;
    }
    if (r.type === 'NET' && r.id) {
      try {
        const arr = JSON.parse(r.id);
        if (arr[1]) namedNets.add(arr[1]);
      } catch { /* ignore */ }
    } else if (r.type === 'POLY' && r.body && r.body.polyType === 'BOARD_OUTLINE') {
      outlinePtsMm = polyPathMilToPointsMm(r.body.path);
    } else if (r.type === 'REGION' && r.body && r.body.regionType === 'PROHIBIT') {
      const pts = r.body.path && r.body.path[0] ? polyPathMilToPointsMm(r.body.path[0]) : [];
      if (pts.length >= 3) {
        const xs = pts.map((p) => p[0]);
        const ys = pts.map((p) => p[1]);
        keepouts.push({
          name: r.body.name || 'KEEPOUT',
          layerId: r.body.layerId,
          bbox: { minX: Math.min(...xs), minY: Math.min(...ys), maxX: Math.max(...xs), maxY: Math.max(...ys) }
        });
      }
    } else if (r.type === 'COMPONENT') {
      compById.set(r.id, r.body);
    } else if (r.type === 'ATTR' && r.body && r.body.key === 'Designator' && r.body.parentId) {
      refByCompId.set(r.body.parentId, r.body.value);
    } else if (r.type === 'PAD_NET') {
      try {
        const arr = JSON.parse(r.id);
        const compId = arr[1];
        const padNum = arr[2];
        if (!padNetsByCompId.has(compId)) padNetsByCompId.set(compId, {});
        padNetsByCompId.get(compId)[padNum] = r.body.padNet || '';
      } catch { /* ignore */ }
    } else if (r.type === 'LINE') {
      tracks.push(r.body);
    }
  }

  if (outlinePtsMm.length < 4) {
    addErr('KF_FMT_OUTLINE', 'PCB lacks a valid closed BOARD_OUTLINE polyline');
  }

  // Map ref -> component info from PCB
  const pcbByRef = new Map();
  for (const [cid, body] of compById.entries()) {
    const ref = refByCompId.get(cid) || cid;
    pcbByRef.set(ref, {
      id: cid,
      ref,
      xMm: body.x / MM_TO_MIL,
      yMm: body.y / MM_TO_MIL,
      angle: body.angle || 0,
      pads: padNetsByCompId.get(cid) || {}
    });
  }

  // Domain Check 1: ESP32-S3 Octal PSRAM (Pins 28, 29, 30) & Strapping Pin Safety
  const mcu = pcbByRef.get('U1');
  if (!mcu) {
    addErr('KF_ERC_NO_MCU', 'Missing primary MCU U1 (ESP32-S3-WROOM-1)');
  } else {
    for (const psramPin of ['28', '29', '30']) {
      const net = mcu.pads[psramPin];
      if (net && net !== 'NC') {
        addErr('KF_ERC_PSRAM_CONFLICT',
          `U1 Pin ${psramPin} (Octal PSRAM IO35/36/37) is illegally bound to net "${net}"`,
          { ref: 'U1', pin: psramPin, net });
      }
    }
    for (const strapPin of ['15', '16', '26']) {
      const net = mcu.pads[strapPin];
      if (net && (net.startsWith('ROW_') || net.startsWith('COL_'))) {
        addErr('KF_ERC_STRAPPING_MATRIX',
          `U1 Strapping Pin ${strapPin} (IO3/IO46/IO45) must not drive key matrix net "${net}"`,
          { ref: 'U1', pin: strapPin, net });
      }
    }
    if (mcu.pads['13'] !== 'USB_DN' || mcu.pads['14'] !== 'USB_DP') {
      addErr('KF_ERC_USB_PINOUT', 'ESP32-S3 USB OTG pins must map Pin13=USB_DN and Pin14=USB_DP', {
        pin13: mcu.pads['13'], pin14: mcu.pads['14']
      });
    }
  }

  // Domain Check 2: USB-C 5.1k CC1 & CC2 Pulldowns
  const usb = pcbByRef.get('J1');
  if (usb) {
    const hasCc1Pull = Array.from(pcbByRef.values()).some((c) => {
      const vals = Object.values(c.pads);
      return c.ref.startsWith('R') && vals.includes('USB_CC1') && vals.includes('GND');
    });
    const hasCc2Pull = Array.from(pcbByRef.values()).some((c) => {
      const vals = Object.values(c.pads);
      return c.ref.startsWith('R') && vals.includes('USB_CC2') && vals.includes('GND');
    });
    if (!hasCc1Pull || !hasCc2Pull) {
      addErr('KF_ERC_USB_CC',
        `USB-C CC pulldown resistor missing (CC1=${hasCc1Pull}, CC2=${hasCc2Pull}); USB-C C-to-C hosts will not supply 5V VBUS`,
        { cc1: hasCc1Pull, cc2: hasCc2Pull });
    }
  }

  // Domain Check 3: Matrix Diode Polarity (COL2ROW: Pin 1=Cathode -> ROW_*, Pin 2=Anode -> KNET_*)
  for (const comp of pcbByRef.values()) {
    if (/^D\d+$/.test(comp.ref)) {
      const p1 = comp.pads['1'] || '';
      const p2 = comp.pads['2'] || '';
      if (!p1.startsWith('ROW_') || !p2.startsWith('KNET_')) {
        addErr('KF_ERC_DIODE_POLARITY',
          `Matrix diode ${comp.ref} polarity inverted or miswired (Pin1/K="${p1}", Pin2/A="${p2}"; expected K->ROW_*, A->KNET_*)`,
          { ref: comp.ref, pin1: p1, pin2: p2 });
      }
    }
  }

  // Domain Check 4: 2.4GHz RF Antenna Keepout Zone & Intrusion Check
  const rfRegions = keepouts.filter((k) => k.name.includes('RF_ANT_KEEPOUT'));
  if (!rfRegions.length) {
    addErr('KF_DRC_NO_RF_KEEPOUT', 'Missing RF_ANT_KEEPOUT PROHIBIT region around ESP32-S3 antenna');
  } else {
    const box = rfRegions[0].bbox;
    // Check non-MCU components intruding into RF antenna keepout box
    for (const comp of pcbByRef.values()) {
      if (comp.ref === 'U1') continue;
      if (comp.xMm >= box.minX && comp.xMm <= box.maxX && comp.yMm >= box.minY && comp.yMm <= box.maxY) {
        addErr('KF_DRC_RF_KEEPOUT_COMP',
          `Component ${comp.ref} at (${comp.xMm.toFixed(1)}, ${comp.yMm.toFixed(1)})mm intrudes into RF_ANT_KEEPOUT`,
          { ref: comp.ref, xMm: comp.xMm, yMm: comp.yMm, keepout: box });
      }
    }
    // Check routed copper tracks crossing RF antenna keepout box
    for (const tr of tracks) {
      const x1 = tr.startX / MM_TO_MIL;
      const y1 = tr.startY / MM_TO_MIL;
      const x2 = tr.endX / MM_TO_MIL;
      const y2 = tr.endY / MM_TO_MIL;
      if (segmentIntersectsRect(x1, y1, x2, y2, box)) {
        addErr('KF_DRC_RF_KEEPOUT_TRACK',
          `Copper track on net "${tr.netName}" (layer ${tr.layerId}) crosses RF_ANT_KEEPOUT`,
          { net: tr.netName, layerId: tr.layerId, keepout: box });
      }
    }
  }

  // Domain Check 5: Organic Board Outline Containment
  if (outlinePtsMm.length >= 4) {
    for (const comp of pcbByRef.values()) {
      if (!pointInPolygon(comp.xMm, comp.yMm, outlinePtsMm)) {
        addErr('KF_DRC_OUTLINE',
          `Component ${comp.ref} at (${comp.xMm.toFixed(1)}, ${comp.yMm.toFixed(1)})mm lies outside organic BOARD_OUTLINE`,
          { ref: comp.ref, xMm: comp.xMm, yMm: comp.yMm });
      }
    }
  }

  // Domain Check 6: Schematic <-> PCB Component Count & Architecture Parity
  const schMainRecs = mainSch.records.slice(1);
  const schRefs = new Set();
  for (const r of schMainRecs) {
    if (r.type === 'ATTR' && r.body && r.body.key === 'Designator' && r.body.value) {
      schRefs.add(r.body.value);
    }
  }
  for (const ref of pcbByRef.keys()) {
    if (!schRefs.has(ref)) {
      addErr('KF_ERC_NETLIST_PARITY', `PCB component ${ref} missing from Schematic sheet`, { ref });
    }
  }
  for (const ref of schRefs) {
    if (!pcbByRef.has(ref)) {
      addErr('KF_ERC_NETLIST_PARITY', `Schematic component ${ref} missing from PCB`, { ref });
    }
  }

  if (arch && arch.parts.length !== pcbByRef.size) {
    addWarn('KF_STAT_COUNT', `Architecture part count (${arch.parts.length}) differs from PCB (${pcbByRef.size})`);
  }

  return {
    ok: errors.length === 0,
    errors,
    warnings,
    stats: {
      components: pcbByRef.size,
      nets: namedNets.size,
      tracks: tracks.length,
      rfKeepoutLayers: rfRegions.length,
      outlineVertices: outlinePtsMm.length
    }
  };
}

module.exports = {
  validateEprj3Project,
  segmentIntersectsRect,
  parseRecord,
  splitDocs
};
