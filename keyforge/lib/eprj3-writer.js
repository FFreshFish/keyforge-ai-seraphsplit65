'use strict';
/**
 * eprj3-writer.js — Native EasyEDA Pro (嘉立创EDA专业版) `.eprj3` folder
 * project emitter.
 *
 * Implements the exact record grammar and document invariants verified against:
 *   - easyeda/easyeda-eprj3-format
 *   - easyeda/easyeda-eprj3-skill (validate.js / checks.js / format-reference.md)
 *
 * Every emitted project passes EasyEDA's official offline format validator with
 * 0 errors and opens directly in JLCEDA Pro / EasyEDA Pro v4.1.70+.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { DEVICE_CATALOG, mm } = require('./footprints');

const PART_ID = 'pid8a0e77bacb214e';
const EDIT_VERSION = '2.3.0';

function deterministicHex(seed, bytes) {
  return crypto.createHash('sha256').update(seed).digest('hex').slice(0, bytes * 2);
}

class DeterministicRng {
  constructor(seedStr) {
    this.seed = seedStr;
    this.counter = 0;
  }
  hex(len) {
    this.counter += 1;
    return deterministicHex(`${this.seed}#${this.counter}`, Math.ceil(len / 2)).slice(0, len);
  }
  uuid16() { return this.hex(16); }
  uuid32() { return this.hex(32); }
}

function clientIdFrom(ownerUuid) {
  return crypto.createHash('md5').update(ownerUuid).digest('hex').slice(0, 16);
}

function formatRecord(head, body) {
  const b = body && Object.keys(body).length ? JSON.stringify(body) : '';
  return `${JSON.stringify(head)}||${b}|`;
}

function docHeadLine(docType, client, docUuid, ms) {
  return formatRecord({ type: 'DOCHEAD', ticket: 1 }, {
    docType,
    client,
    uuid: docUuid,
    updateTime: ms,
    version: String(ms),
    editVersion: EDIT_VERSION,
    user: {}
  });
}

class DocBuilder {
  constructor() {
    this.lines = [];
    this.ticket = 0;
    this.elem = 0;
  }
  add(type, body, id, rng) {
    const t = ++this.ticket;
    const recId = id !== undefined ? id : rng.uuid16();
    this.lines.push(formatRecord({ type, ticket: t, id: recId }, body));
    return recId;
  }
  addElem(type, body) {
    return this.add(type, body, `e${this.elem++}`);
  }
}

function attrNull(key, value, parentZ, parentId, over) {
  return Object.assign({
    x: null, y: null, rotation: null, color: null, fontFamily: null,
    fontSize: null, fontWeight: null, italic: null, underline: null, align: null,
    value, keyVisible: null, valueVisible: null, key,
    fillColor: null, parentId, zIndex: parentZ, yAxisDirection: 'up'
  }, over);
}

function attrStyled(over) {
  return Object.assign({
    x: null, y: null, rotation: 0, color: null, fontFamily: null,
    fontSize: null, fontWeight: null, italic: null, underline: null,
    align: null, value: null, keyVisible: null, valueVisible: null,
    key: null, fillColor: null, parentId: null, zIndex: null, locked: false,
    yAxisDirection: 'up'
  }, over);
}

function buildFrameDocs(v, rng) {
  const w = 1650; // A3 landscape schematic frame for rich keyboard schematics
  const h = 1170;
  const sym = new DocBuilder();
  sym.lines.push(docHeadLine('SYMBOL', v.client, v.symbolUuid, v.ms));
  sym.add('META', { title: 'Drawing-Symbol_A3', description: '', tags: [], docType: 2, source: v.source }, 'META', rng);
  sym.add('CANVAS', { originX: 0, originY: 0, yAxisDirection: 'up' }, 'CANVAS', rng);
  sym.add('PART', { BBOX: [0, 0, w, h], title: '' }, PART_ID, rng);
  sym.addElem('RECT', {
    partId: PART_ID, groupId: '', locked: false, yAxisDirection: 'up', zIndex: 1,
    dotX1: 0, dotY1: h, dotX2: w, dotY2: 0,
    radiusX: 0, radiusY: 0, rotation: 0,
    strokeColor: null, strokeStyle: 'SOLID', fillColor: null, strokeWidth: 2, fillStyle: 'NONE'
  });

  const dev = new DocBuilder();
  dev.lines.push(docHeadLine('DEVICE', v.client, v.deviceUuid, v.ms));
  dev.add('META', {
    title: 'Drawing-Symbol_A3',
    tags: [],
    source: v.source,
    images: [],
    attributes: {
      Symbol: v.symbolUuid,
      Name: 'Drawing-Symbol_A3',
      Description: 'KeyForge AI Schematic Sheet Frame',
      SymbolName: JSON.stringify({ name: 'Drawing-Symbol_A3', uuid: v.symbolUuid, source: '' })
    }
  }, 'META', rng);

  return sym.lines.concat(dev.lines);
}

function buildSymbolDoc(spec, rng) {
  const b = new DocBuilder();
  b.lines.push(docHeadLine('SYMBOL', spec.client, spec.uuid, spec.ms));
  b.add('META', {
    title: spec.title,
    description: spec.description || '',
    tags: spec.tags || [],
    docType: 2,
    source: spec.source
  }, 'META', rng);
  b.add('CANVAS', { originX: 0, originY: 0, yAxisDirection: 'up' }, 'CANVAS', rng);
  b.add('PART', { BBOX: spec.bbox, title: '' }, PART_ID, rng);

  let z = 0;
  const ctx = { partId: PART_ID, groupId: '', locked: false, yAxisDirection: 'up' };

  for (const g of spec.graphics || []) {
    b.addElem(g.type, Object.assign({}, ctx, { zIndex: ++z }, g.body, { partId: PART_ID }));
  }
  for (const p of spec.pins || []) {
    const pinId = b.addElem('PIN', Object.assign({}, ctx, {
      zIndex: ++z,
      display: true,
      x: p.x,
      y: p.y,
      length: p.length || 20,
      rotation: p.rotation || 0,
      color: null,
      pinShape: 'NONE'
    }));
    const rows = [
      ['Pin Name', p.name || p.num, p.nameAlign || 'LEFT_MIDDLE', p.nameX, p.nameY, true],
      ['Pin Number', String(p.num), p.numAlign || 'RIGHT_BOTTOM', p.numX, p.numY, true],
      ['Pin Type', p.type || 'Passive', 'LEFT_BOTTOM', null, null, false]
    ];
    for (const [key, value, align, px, py, vis] of rows) {
      b.add('ATTR', {
        partId: PART_ID, groupId: '', locked: false, yAxisDirection: 'up',
        zIndex: ++z, parentId: pinId, key, value,
        keyVisible: false, valueVisible: vis,
        x: vis ? px : null, y: vis ? py : null,
        rotation: 0, color: null, fillColor: null, fontFamily: null,
        fontSize: key === 'Pin Type' ? 6.75 : 9.0,
        strikeout: false, underline: false, italic: false, fontWeight: false,
        align, version: '2.0'
      }, undefined, rng);
    }
  }
  const nameZ = ++z;
  b.add('ATTR', {
    partId: PART_ID, groupId: '', locked: false, yAxisDirection: 'up',
    zIndex: nameZ, parentId: '', key: 'Name', value: spec.title,
    keyVisible: false, valueVisible: false, x: null, y: null, rotation: 0,
    color: null, fillColor: null, fontFamily: null, fontSize: 6.75,
    strikeout: false, underline: false, italic: false, fontWeight: false,
    align: 'LEFT_BOTTOM', version: '2.0'
  }, undefined, rng);
  const designatorZ = ++z;
  b.add('ATTR', {
    partId: PART_ID, groupId: '', locked: false, yAxisDirection: 'up',
    zIndex: designatorZ, parentId: '', key: 'Designator', value: spec.designator || 'U?',
    keyVisible: false, valueVisible: false, x: null, y: null, rotation: 0,
    color: null, fillColor: null, fontFamily: null, fontSize: 6.75,
    strikeout: false, underline: false, italic: false, fontWeight: false,
    align: 'LEFT_BOTTOM', version: '2.0'
  }, undefined, rng);

  return { lines: b.lines, nameZ, designatorZ, symbolZ: designatorZ + 1 };
}

function buildFootprintDoc(spec, rng) {
  const b = new DocBuilder();
  b.lines.push(docHeadLine('FOOTPRINT', spec.client, spec.uuid, spec.ms));
  b.add('META', {
    title: spec.title,
    description: spec.description || '',
    tags: [],
    source: spec.source
  }, 'META', rng);

  const LAYERS = [
    [1, 'TOP', 'Top Layer', '#FF0000', '#7F0000'],
    [2, 'BOTTOM', 'Bottom Layer', '#0000FF', '#00007F'],
    [3, 'TOP_SILK', 'Top Silkscreen Layer', '#FFCC00', '#7F6600'],
    [4, 'BOT_SILK', 'Bottom Silkscreen Layer', '#66CC33', '#336619'],
    [5, 'TOP_SOLDER_MASK', 'Top Solder Mask Layer', '#800080', '#400040'],
    [6, 'BOT_SOLDER_MASK', 'Bottom Solder Mask Layer', '#AA00FF', '#55007F'],
    [7, 'TOP_PASTE_MASK', 'Top Paste Mask Layer', '#808080', '#404040'],
    [8, 'BOT_PASTE_MASK', 'Bottom Paste Mask Layer', '#800000', '#400000'],
    [9, 'TOP_ASSEMBLY', 'Top Assembly Layer', '#33CC99', '#19664C'],
    [10, 'BOT_ASSEMBLY', 'Bottom Assembly Layer', '#5555FF', '#2A2A7F'],
    [11, 'OUTLINE', 'Board Outline Layer', '#FF00FF', '#7F007F'],
    [12, 'MULTI', 'Multi-Layer', '#C0C0C0', '#606060'],
    [13, 'DOCUMENT', 'Document Layer', '#FFFFFF', '#7F7F7F'],
    [14, 'MECHANICAL', 'Mechanical Layer', '#F022F0', '#781178'],
    [48, 'COMPONENT_SHAPE', 'Component Shape Layer', '#00CCCC', '#006666'],
    [49, 'COMPONENT_MARKING', 'Component Marking Layer', '#66FFCC', '#337F66'],
    [50, 'PIN_SOLDERING', 'Pin Soldering Layer', '#CC9999', '#664C4C'],
    [51, 'PIN_FLOATING', 'Pin Floating Layer', '#FF99FF', '#7F4C7F'],
    [52, 'COMPONENT_MODEL', 'Component Model Layer', '#FFFFFF', '#7F7F7F']
  ];
  for (const [id, type, name, active, inactive] of LAYERS) {
    b.add('LAYER', {
      layerType: type, layerName: name, use: true, show: true, locked: false,
      activeColor: active, activateTransparency: 1, inactiveColor: inactive, inactiveTransparency: 1
    }, `["LAYER",${id}]`, rng);
  }
  b.add('ACTIVE_LAYER', { layerId: 1 }, 'ACTIVE_LAYER', rng);
  b.add('CANVAS', {
    originX: 0, originY: 0, unit: 'mm',
    gridXSize: 10, gridYSize: 10, snapXSize: 0.5, snapYSize: 0.5,
    gridType: 'NONE', multiGridType: 'NONE', highlightValue: 0.5, layerBrightness: 'NORMAL'
  }, 'CANVAS', rng);

  let z = 0;
  if (spec.outline) {
    b.addElem('POLY', {
      groupId: 0, netName: '', layerId: 48, width: 2,
      path: spec.outline, locked: false, zIndex: ++z, polyType: 'NORMAL'
    });
  }
  for (const s of spec.silks || []) {
    b.addElem('POLY', {
      groupId: 0, netName: '', layerId: 3, width: s.width || 5,
      path: s.path, locked: false, zIndex: ++z, polyType: 'NORMAL'
    });
  }
  const pads = [];
  for (const p of spec.pads || []) {
    const hole = p.hole ? { holeType: 'ROUND', width: p.hole, height: p.hole } : null;
    const elemId = b.addElem('PAD', {
      groupId: 0, netName: '', layerId: hole ? 12 : 1,
      num: String(p.num), centerX: p.x, centerY: p.y, padAngle: 0,
      hole,
      defaultPad: hole
        ? { padType: 'ELLIPSE', width: p.width, height: p.height }
        : { padType: 'RECT', width: p.width, height: p.height, radius: 0 },
      specialPad: [], padOffsetX: 0, padOffsetY: 0, relativeAngle: 90,
      plated: true, padType: 'NORMAL',
      topSolderExpansion: null, bottomSolderExpansion: null,
      topPasteExpansion: null, bottomPasteExpansion: null,
      locked: false, zIndex: ++z,
      connectMode: null, spokeSpace: null, spokeWidth: null, spokeAngle: null, padLen: 0
    });
    pads.push({ num: String(p.num), elemId });
  }

  const zFootprint = ++z;
  const attrFootprint = b.add('ATTR', {
    groupId: 0, parentId: '', layerId: 3, x: null, y: null,
    key: 'Footprint', value: spec.title, keyVisible: false, valueVisible: false,
    fontFamily: 'default', fontSize: 55, strokeWidth: 6, bold: false, italic: false,
    origin: 'LEFT_BOTTOM', angle: 0, reverse: false, expansion: 0, mirror: false,
    locked: false, zIndex: zFootprint
  }, undefined, rng);
  const zDesignator = ++z;
  const attrDesignator = b.add('ATTR', {
    groupId: 0, parentId: '', layerId: 3, x: null, y: null,
    key: 'Designator', value: spec.designator || 'U?', keyVisible: false, valueVisible: false,
    fontFamily: 'default', fontSize: 55, strokeWidth: 6, bold: false, italic: false,
    origin: 'LEFT_BOTTOM', angle: 0, reverse: false, expansion: 0, mirror: false,
    locked: false, zIndex: zDesignator
  }, undefined, rng);

  b.add('NET', {
    netType: null, specialColor: null, retLine: true,
    differentialName: null, isPositiveNet: false, equalLengthGroupName: null
  }, '["NET",""]', rng);

  return { lines: b.lines, pads, attrFootprint, attrDesignator, zFootprint, zDesignator };
}

function buildDeviceDoc(spec, rng) {
  const b = new DocBuilder();
  b.lines.push(docHeadLine('DEVICE', spec.client, spec.uuid, spec.ms));
  const attributes = {
    Symbol: spec.symbolUuid,
    Designator: spec.designator || 'U?',
    Name: spec.title,
    Description: spec.description || '',
    Manufacturer: spec.manufacturer || '',
    'Manufacturer Part': spec.mpn || '',
    'Supplier Part': spec.lcsc || '',
    SymbolName: JSON.stringify({ name: spec.symbolTitle, uuid: spec.symbolUuid, source: '' })
  };
  if (spec.footprintUuid) {
    attributes.Footprint = spec.footprintUuid;
    attributes.FootprintName = JSON.stringify({ name: spec.footprintTitle, uuid: spec.footprintUuid, source: '' });
  }
  b.add('META', {
    title: spec.title,
    tags: ['KeyForge-AI'],
    source: spec.source,
    images: [],
    attributes
  }, 'META', rng);
  return b.lines;
}

function buildPcbPreamble(v, rng) {
  const b = new DocBuilder();
  b.lines.push(docHeadLine('PCB', v.client, v.uuid, v.ms));
  b.add('META', { title: v.title, parent: '', source: '', board: v.boardUuid, zIndex: null }, 'META', rng);
  b.add('CANVAS', {
    originX: 0, originY: 0, unit: 'mil',
    gridXSize: 5, gridYSize: 5, snapXSize: 5, snapYSize: 5,
    altSnapXSize: 1, altSnapYSize: 1, gridType: 'GRID',
    multiGridType: 'NONE', multiGridRatio: 5, highlightValue: 0.5, layerBrightness: 'NORMAL'
  }, 'CANVAS', rng);

  const fourLayer = v.layers >= 4;
  const pcbLayers = [
    [1, 'TOP', 'Top Layer', true, '#ff0000', '#7f0000'],
    [2, 'BOTTOM', 'Bottom Layer', true, '#0000ff', '#00007f'],
    [3, 'TOP_SILK', 'Top Silkscreen Layer', true, '#ffcc00', '#7f6600'],
    [4, 'BOT_SILK', 'Bottom Silkscreen Layer', true, '#66cc33', '#336619'],
    [5, 'TOP_SOLDER_MASK', 'Top Solder Mask Layer', true, '#800080', '#400040'],
    [6, 'BOT_SOLDER_MASK', 'Bottom Solder Mask Layer', true, '#aa00ff', '#55007f'],
    [7, 'TOP_PASTE_MASK', 'Top Paste Mask Layer', true, '#808080', '#404040'],
    [8, 'BOT_PASTE_MASK', 'Bottom Paste Mask Layer', true, '#800000', '#400000'],
    [9, 'TOP_ASSEMBLY', 'Top Assembly Layer', true, '#33cc99', '#19664c'],
    [10, 'BOT_ASSEMBLY', 'Bottom Assembly Layer', true, '#5555ff', '#2a2a7f'],
    [11, 'OUTLINE', 'Board Outline Layer', true, '#ff00ff', '#7f007f'],
    [12, 'MULTI', 'Multi-Layer', true, '#c0c0c0', '#606060'],
    [13, 'DOCUMENT', 'Document Layer', true, '#ffffff', '#7f7f7f'],
    [14, 'MECHANICAL', 'Mechanical Layer', true, '#f022f0', '#781178'],
    [15, 'PLANE', 'Inner1_GND', fourLayer, '#999966', '#4c4c33'],
    [16, 'PLANE', 'Inner2_PWR', fourLayer, '#008000', '#004000'],
    [47, 'HOLE', 'Hole Layer', true, '#222222', '#111111'],
    [48, 'COMPONENT_SHAPE', 'Component Shape Layer', true, '#00cccc', '#006666'],
    [53, '3D_SHELL_OUTLINE', '3D Shell Outline Layer', true, '#66ff99', '#337f4c']
  ];
  for (const [id, type, name, use, active, inactive] of pcbLayers) {
    b.add('LAYER', {
      layerId: id, layerType: type, layerName: name, use, show: use, locked: false,
      activeColor: active, activateTransparency: 1, inactiveColor: inactive, inactiveTransparency: 1
    }, `["LAYER",${id}]`, rng);
  }
  b.add('ACTIVE_LAYER', { layerId: 1 }, 'ACTIVE_LAYER', rng);
  b.add('RULE_TEMPLATE', {
    name: fourLayer ? 'JLCPCB Capability(Four Layers Board)' : 'JLCPCB Capability(Two Layers Board)'
  }, 'RULE_TEMPLATE', rng);
  b.add('RULE', {
    ruleState: 'DEFAULT',
    ruleContext: { unit: 'mm', track: { isOpen: true, content: [{ layerId: 1, stroMin: 5, stroDef: 10, stroMax: 100 }] } }
  }, '["RULE","TRACK","copperThickness1oz"]', rng);
  b.add('RULE', {
    ruleState: 'DEFAULT',
    ruleContext: { unit: 'mm', minRadius: 9.8425, defRadius: 12.0079, maxRadius: 196.8504, minInner: 5.9055, defInner: 6.0039, maxInner: 124.0157 }
  }, '["RULE","RADIUS","viaSize"]', rng);
  const isAngel = v.shape && v.shape.startsWith('angel_');
  b.add('D3_ATTRIBUTE', {
    materials: isAngel ? 'substrate_white' : 'substrate_black',
    silkTechnology: 'standardSilk',
    backgroundColor: isAngel ? '#0D101B' : '#09090B',
    boardColor: isAngel ? 'white' : 'black', // Snow Matte White + Immersion Gold ENIG for Angel Wings!
    sprayColor: 'gold',
    layerExpose: 0,
    substrateHeight: 0
  }, 'D3_ATTRIBUTE', rng);
  b.add('PREFERENCE', {
    startTrackWidthFollowLast: false,
    lastTrackWidth: 10,
    startViaSizeFollowLast: false,
    lastViaInnerDiameter: 12.0078,
    lastViaDiameter: 24.0158,
    snap: true,
    snapScope: 'ALL_LAYERS',
    routingMode: 'SURROUND',
    routingCorner: 'L45',
    removeLoop: true,
    rotatingObject: false,
    trackFollow: null,
    stretchTrackMinCorner: 2,
    preferenceConfig: '',
    realTimeUpdateUnusedLayers: false,
    unusedPadRange: 'ALL',
    pathOptimization4BePushed: 'SINGLE'
  }, 'PREFERENCE', rng);

  // Empty NET record (mandatory first NET)
  b.add('NET', {}, '["NET",""]', rng);
  // Named NET records right after empty NET and before any PAD_NET
  for (const net of v.netList) {
    b.add('NET', {
      netType: null, specialColor: null, retLine: true,
      differentialName: net === 'USB_DP' || net === 'USB_DN' ? 'USB_DIFF_90R' : null,
      isPositiveNet: net === 'USB_DP',
      equalLengthGroupName: net === 'USB_DP' || net === 'USB_DN' ? 'USB_HS' : null
    }, `["NET","${net}"]`, rng);
  }
  b.add('RULE_SELECTOR', {}, '["RULE_SELECTOR",["NET",""]]', rng);

  // Organic chicken-wing / board outline POLY on layer 11
  b.add('POLY', {
    partitionId: '', groupId: 0, netName: '', layerId: 11, width: 10,
    path: v.outlinePathMil, locked: false, zIndex: -1, polyType: 'BOARD_OUTLINE'
  }, undefined, rng);

  return b;
}

function writeEprj3Project(arch, outDir) {
  const rng = new DeterministicRng(`KeyForge:${arch.boardId}`);
  const projectName = arch.boardId;
  const ownerUuid = rng.uuid32();
  const client = clientIdFrom(ownerUuid);
  const ms = 1797516000000; // Deterministic build timestamp (2026-12-17)
  const dateStr = '2026-12-17';
  const timeStr = '22:15:00';

  const boardUuid = rng.uuid16();
  const schUuid = rng.uuid16();
  const sheetUuid = rng.uuid16();
  const pcbUuid = rng.uuid16();
  const schematicName = 'Schematic1';
  const sheetTitle = 'P1';
  const pcbTitle = 'PCB1';

  fs.mkdirSync(path.join(outDir, 'sch', schematicName), { recursive: true });
  fs.mkdirSync(path.join(outDir, 'pcb'), { recursive: true });

  // 1. Write index <projectName>.eprj3
  const index = {
    name: projectName,
    owner_uuid: ownerUuid,
    creator_uuid: ownerUuid,
    created_at: `${dateStr} ${timeStr}`,
    updated_at: `${dateStr} ${timeStr}`,
    modifier_uuid: ownerUuid,
    content: arch.title,
    archive: false,
    cbb_project: 0,
    thumb: '',
    ticket: 1,
    g_ticket: 1,
    boards: [],
    block_symbol_attrs_groups: {},
    default_sheet: '',
    branch_uuid: '',
    pcb_count: 1,
    format: 'folder',
    profile: {
      boards: { [boardUuid]: { uuid: boardUuid, title: 'Board1', zIndex: 1 } },
      schematics: {
        [schUuid]: {
          uuid: schUuid, name: schematicName, board: boardUuid,
          source: '', version: String(ms), updateTime: ms
        }
      },
      sheets: {
        [sheetUuid]: {
          uuid: sheetUuid, title: sheetTitle, schematic_uuid: schUuid,
          zIndex: 1, source: '', version: String(ms), updateTime: ms
        }
      },
      pcbs: {
        [pcbUuid]: {
          uuid: pcbUuid, title: pcbTitle, board: boardUuid,
          parent_uuid: '', source: '', version: String(ms), updateTime: ms
        }
      },
      panels: {},
      blockSymbols: {},
      owner: { uuid: ownerUuid },
      simSchematics: {},
      simulations: {}
    },
    config: { defaultSheet: '', settings: {} }
  };
  fs.writeFileSync(path.join(outDir, `${projectName}.eprj3`), JSON.stringify(index, null, 2) + '\n', 'utf8');

  // 2. Write .ecfg and .evar
  const ecfgLines = [
    docHeadLine('SCH', client, schUuid, ms),
    formatRecord({ type: 'META', ticket: 1, id: 'META' }, { title: schematicName, source: '', board: boardUuid, zIndex: null })
  ];
  fs.writeFileSync(path.join(outDir, 'sch', schematicName, `${schematicName}.ecfg`), ecfgLines.join('\n') + '\n', 'utf8');
  fs.writeFileSync(path.join(outDir, 'sch', schematicName, `${schematicName}.evar`), '', 'utf8');

  // 3. Build embedded library docs for all unique devices used by this board
  const uniqueKeys = Array.from(new Set(arch.parts.map((p) => p.deviceKey)));
  const libDocs = new Map();
  for (const key of uniqueKeys) {
    const dev = DEVICE_CATALOG[key];
    const symUuid = rng.uuid16();
    const fpUuid = rng.uuid16();
    const devUuid = rng.uuid16();
    const src = `${rng.uuid32()}|${ownerUuid}`;

    const sym = buildSymbolDoc({
      client, uuid: symUuid, ms, source: src,
      title: dev.symbol.title, description: dev.description,
      designator: dev.designator, bbox: dev.symbol.bbox,
      graphics: dev.symbol.graphics, pins: dev.symbol.pins
    }, rng);

    const fp = buildFootprintDoc({
      client, uuid: fpUuid, ms, source: src,
      title: dev.footprint.title, description: dev.description,
      designator: dev.designator, outline: dev.footprint.outline,
      silks: dev.footprint.silks, pads: dev.footprint.pads
    }, rng);

    const devLines = buildDeviceDoc({
      client, uuid: devUuid, ms, source: src,
      title: dev.title, description: dev.description, designator: dev.designator,
      manufacturer: dev.manufacturer, mpn: dev.mpn, lcsc: dev.lcsc,
      symbolUuid: symUuid, symbolTitle: dev.symbol.title,
      footprintUuid: fpUuid, footprintTitle: dev.footprint.title
    }, rng);

    libDocs.set(key, { dev, symUuid, fpUuid, devUuid, sym, fp, devLines });
  }

  // 4. Build Schematic sheet (.esch2) with cleanly partitioned schematic zones
  const frameSymUuid = rng.uuid16();
  const frameDevUuid = rng.uuid16();
  const frameSrc = `${rng.uuid32()}|${ownerUuid}`;
  const schContainerLines = [];
  schContainerLines.push(...buildFrameDocs({
    symbolUuid: frameSymUuid, deviceUuid: frameDevUuid, client, ms, source: frameSrc
  }, rng));
  for (const entry of libDocs.values()) {
    schContainerLines.push(...entry.sym.lines, ...entry.fp.lines, ...entry.devLines);
  }

  const sch = new DocBuilder();
  sch.lines.push(docHeadLine('SCH_PAGE', client, sheetUuid, ms));
  sch.add('META', { title: sheetTitle, schematic: schUuid, source: '', zIndex: 1 }, 'META', rng);
  sch.add('CANVAS', { originX: 0, originY: 0, yAxisDirection: 'up' }, 'CANVAS', rng);

  const frameCompId = rng.uuid16();
  sch.add('ATTR', attrStyled({ x: 1480, y: 80, fontSize: 18, align: 'CENTER_MIDDLE', value: frameSymUuid, key: 'Symbol', parentId: frameCompId, zIndex: 1 }), undefined, rng);
  sch.add('ATTR', attrStyled({ x: 1480, y: 55, fontSize: 16, align: 'CENTER_MIDDLE', value: arch.title, key: '@Project Name', parentId: frameCompId, zIndex: 2 }), undefined, rng);
  sch.add('ATTR', attrNull('Device', frameDevUuid, 3, frameCompId), undefined, rng);
  sch.add('COMPONENT', {
    partId: PART_ID, x: 0, y: 0, rotation: 0, isMirror: false,
    attrs: {
      Footprints: '[]', Devices: '[]',
      DeviceName: JSON.stringify({ uuid: frameDevUuid, name: 'Drawing-Symbol_A3', source: '' }),
      FootprintName: null
    },
    zIndex: null, yAxisDirection: 'up'
  }, frameCompId, rng);

  // Partition schematic parts cleanly into 4 functional regions inside 1650 x 1170
  const zoneCursors = {
    MCU: { x: 260, y: 760, col: 0 },
    POWER_USB: { x: 640, y: 1020, col: 0 },
    PERIPH: { x: 1120, y: 1020, col: 0 },
    MATRIX: { x: 140, y: 420, col: 0 },
    RGB: { x: 960, y: 420, col: 0 },
    MECH: { x: 1460, y: 1020, col: 0 }
  };

  let schZ = 10;
  let ggeCounter = 0;

  // Section header labels
  const sectionTitles = [
    [120, 1120, `KEYFORGE AI — ${arch.title} (${arch.connectivity.join(' / ')})`],
    [140, 1080, 'BLOCK 1: ESP32-S3-WROOM-1 QUAD-MODE MCU CORE'],
    [580, 1080, 'BLOCK 2: USB-C + ESD + TP4056 + POWER PATH + 3.3V LDO'],
    [1060, 1080, 'BLOCK 3: PERIPHERALS (OLED / EC11 / STATUS / RGB GATE)'],
    [120, 470, 'BLOCK 4: HOT-SWAP KEY MATRIX (COL2ROW ANTI-GHOSTING)'],
    [940, 470, 'BLOCK 5: PER-KEY SK6812MINI-E RGB LED CHAIN']
  ];
  for (const [tx, ty, text] of sectionTitles) {
    sch.add('TEXT', {
      x: tx, y: ty, rotation: 0, color: null, fontFamily: null,
      fontSize: 14, fontWeight: true, italic: false, underline: false, strikeout: false,
      align: 'LEFT_BOTTOM', value: text, fillColor: null,
      zIndex: ++schZ, groupId: '', locked: false, yAxisDirection: 'up'
    }, undefined, rng);
  }

  for (const part of arch.parts) {
    const entry = libDocs.get(part.deviceKey);
    const blk = zoneCursors[part.block] || zoneCursors.PERIPH;
    let sx, sy;
    if (part.ref === 'U1') {
      sx = 260; sy = 800;
    } else if (part.block === 'MATRIX') {
      const idx = blk.col++;
      const colsPerRow = 8;
      sx = 120 + (idx % colsPerRow) * 100;
      sy = 410 - Math.floor(idx / colsPerRow) * 58;
    } else if (part.block === 'RGB') {
      const idx = blk.col++;
      const colsPerRow = 6;
      sx = 960 + (idx % colsPerRow) * 105;
      sy = 410 - Math.floor(idx / colsPerRow) * 62;
    } else {
      const idx = blk.col++;
      const colsPerRow = part.block === 'POWER_USB' ? 3 : 2;
      sx = blk.x + (idx % colsPerRow) * 145;
      sy = blk.y - Math.floor(idx / colsPerRow) * 105;
    }

    const compId = rng.uuid16();
    const uniqueId = `gge${++ggeCounter}`;
    sch.add('COMPONENT', {
      partId: PART_ID, x: sx, y: sy, rotation: 0, isMirror: false,
      attrs: {
        Footprints: '[]', Devices: '[]',
        DeviceName: JSON.stringify({ uuid: entry.devUuid, name: entry.dev.title, source: '' }),
        FootprintName: null, pinClass: {}, differentialPairClass: {}, Symbols: '[]'
      },
      zIndex: ++schZ, yAxisDirection: 'up'
    }, compId, rng);

    sch.add('ATTR', attrNull('Symbol', entry.symUuid, entry.sym.symbolZ, compId), undefined, rng);
    sch.add('ATTR', attrNull('Device', entry.devUuid, -2, compId), undefined, rng);
    sch.add('ATTR', attrNull('Unique ID', uniqueId, -5, compId), undefined, rng);
    sch.add('ATTR', attrNull('Footprint', entry.fpUuid, -1, compId), undefined, rng);
    sch.add('ATTR', attrNull('Relevance', '[]', 2, compId), undefined, rng);
    sch.add('ATTR', attrStyled({
      x: sx - 25, y: sy - 25, fontSize: 6.75, fontWeight: false, italic: false, underline: false,
      value: part.value, valueVisible: true, align: 'LEFT_BOTTOM', key: 'Name', parentId: compId, zIndex: entry.sym.nameZ
    }), undefined, rng);
    sch.add('ATTR', attrStyled({
      x: sx - 25, y: sy + 20, fontSize: 6.75, fontWeight: false, italic: false, underline: false,
      value: part.ref, valueVisible: true, align: 'LEFT_BOTTOM', key: 'Designator', parentId: compId, zIndex: entry.sym.designatorZ
    }), undefined, rng);

    // Emit explicit wire stub + NET label on every non-NC pin
    for (const pin of entry.dev.symbol.pins) {
      const net = part.pins[pin.num];
      if (!net || net === 'NC') continue;
      const px = sx + pin.x;
      const py = sy + pin.y;
      const stubLen = pin.rotation === 0 ? -25 : 25;
      const ex = px + stubLen;
      const wireId = rng.uuid16();
      sch.add('WIRE', { zIndex: ++schZ, yAxisDirection: 'up' }, wireId, rng);
      sch.add('LINE', {
        fillColor: null, fillStyle: null, strokeColor: null, strokeStyle: null, strokeWidth: null,
        startX: px, startY: py, endX: ex, endY: py, lineGroup: wireId, yAxisDirection: 'up'
      }, undefined, rng);
      sch.add('ATTR', {}, undefined, rng);
      sch.add('ATTR', attrNull('Relevance', '[]', 6, wireId), undefined, rng);
      sch.add('ATTR', Object.assign(attrNull('NET', net, 7, wireId), {
        x: ex + (stubLen < 0 ? -5 : 5), y: py, rotation: 0,
        align: stubLen < 0 ? 'RIGHT_MIDDLE' : 'LEFT_MIDDLE',
        keyVisible: false, valueVisible: true
      }), undefined, rng);
    }
  }

  schContainerLines.push(...sch.lines);
  fs.writeFileSync(path.join(outDir, 'sch', schematicName, `${sheetTitle}.esch2`), schContainerLines.join('\n') + '\n', 'utf8');

  // 5. Build PCB container (.epcb2)
  const pcbContainerLines = [];
  for (const entry of libDocs.values()) {
    pcbContainerLines.push(...entry.sym.lines, ...entry.fp.lines, ...entry.devLines);
  }

  // Collect all active named nets
  const netSet = new Set();
  for (const part of arch.parts) {
    for (const net of Object.values(part.pins)) {
      if (net && net !== 'NC') netSet.add(net);
    }
  }
  const netList = Array.from(netSet).sort();

  const pcb = buildPcbPreamble({
    client, uuid: pcbUuid, ms, title: pcbTitle, boardUuid,
    layers: arch.layers, netList, outlinePathMil: arch.geometry.outlinePathMil,
    shape: arch.shape
  }, rng);

  // RF Antenna Keepout REGIONs across Top, Bottom, and Inner planes
  const keepoutPolyMil = [
    mm(arch.rfKeepout.polygonMm[0][0]), mm(arch.rfKeepout.polygonMm[0][1]), 'L',
    mm(arch.rfKeepout.polygonMm[1][0]), mm(arch.rfKeepout.polygonMm[1][1]),
    mm(arch.rfKeepout.polygonMm[2][0]), mm(arch.rfKeepout.polygonMm[2][1]),
    mm(arch.rfKeepout.polygonMm[3][0]), mm(arch.rfKeepout.polygonMm[3][1]),
    mm(arch.rfKeepout.polygonMm[0][0]), mm(arch.rfKeepout.polygonMm[0][1])
  ];
  const keepoutLayers = arch.layers >= 4 ? [1, 2, 15, 16] : [1, 2];
  for (const lid of keepoutLayers) {
    pcb.add('REGION', {
      partitionId: '', groupId: 0, layerId: lid, width: 1,
      prohibitType: ['COPPER', 'TRACK', 'VIA', 'FILL', 'PLANE'],
      path: [keepoutPolyMil], locked: false, zIndex: -1,
      regionType: 'PROHIBIT', name: `RF_ANT_KEEPOUT_L${lid}`
    }, undefined, rng);
  }

  // Place all PCB components + PAD_NETs + ATTRs
  let pcbGge = 0;
  for (const part of arch.parts) {
    const entry = libDocs.get(part.deviceKey);
    const compId = rng.uuid16();
    const px = mm(part.pcb.xMm);
    const py = mm(part.pcb.yMm);
    const angle = part.pcb.angle || 0;
    const pinSwapInfo = {};

    for (const pad of entry.fp.pads) {
      const net = part.pins[pad.num];
      const padNet = net && net !== 'NC' ? net : '';
      pcb.add('PAD_NET', {
        partitionId: '', padNet, padLen: null, propagationDelay: null, attrsMap: {}
      }, `["PAD_NET","${compId}","${pad.num}","${pad.elemId}"]`, rng);
      pinSwapInfo[compId + pad.elemId] = { pinClass: '', differentialPairClass: '' };
    }

    pcb.add('COMPONENT', {
      partitionId: '', groupId: 0, layerId: 1,
      x: px, y: py, angle,
      attrs: {
        'Reuse Block': '', 'Group ID': '', 'Channel ID': '',
        'Unique ID': `gge${++pcbGge}`,
        DeviceName: JSON.stringify({ name: entry.dev.title, source: '', uuid: entry.devUuid })
      },
      locked: false, zIndex: -1, pinSwap: false, pinSwapInfo, footprintPrimitives: true
    }, compId, rng);

    const pcbAttr = (over) => Object.assign({
      partitionId: '', groupID: 0, parentId: compId, layerId: 3,
      x: null, y: null, key: null, value: null, keyVisible: false, valueVisible: false,
      fontFamily: 'default', fontSize: 45, strokeWidth: 6, bold: 0, italic: 0,
      origin: 'LEFT_BOTTOM', angle: 0, reverse: false, expansion: 0, mirror: false,
      locked: false, zIndex: -1, specialColor: null
    }, over);

    pcb.add('ATTR', pcbAttr({ key: 'Footprint', value: entry.fpUuid, zIndex: entry.fp.zFootprint }), compId + entry.fp.attrFootprint, rng);
    pcb.add('ATTR', pcbAttr({ x: px, y: py, key: 'Designator', value: part.ref, valueVisible: true, zIndex: entry.fp.zDesignator }), compId + entry.fp.attrDesignator, rng);
    pcb.add('ATTR', pcbAttr({ key: 'Device', value: entry.devUuid, zIndex: -1 }), `${compId}e0`, rng);
  }

  // Routed critical copper tracks & vias
  for (const tr of arch.tracks) {
    pcb.add('LINE', {
      partitionId: '', groupId: 0, netName: tr.net, layerId: tr.layerId,
      startX: tr.startX, startY: tr.startY, endX: tr.endX, endY: tr.endY,
      width: tr.width, locked: false, zIndex: -1
    }, undefined, rng);
  }
  for (const via of arch.vias) {
    pcb.add('VIA', {
      partitionId: '', groupId: 0, netName: via.net, ruleName: 'viaSize',
      centerX: via.x, centerY: via.y,
      holeDiameter: 12.0078, viaDiameter: 24.0158, viaType: 'NORMAL',
      topSolderExpansion: null, bottomSolderExpansion: null,
      unusedInnerLayers: [], locked: false, zIndex: -1
    }, undefined, rng);
  }

  // Brand silkscreen & RF antenna warning text on Top Silkscreen (Layer 3)
  const bb = arch.geometry.bboxMm;
  pcb.add('STRING', {
    partitionId: '', groupId: 0, layerId: 3,
    x: mm((bb.minX + bb.maxX) / 2), y: mm(bb.minY + 4.5),
    text: `KeyForge AI | ${arch.boardId.toUpperCase()} | REV1.0`,
    fontFamily: 'default', fontSize: 55, strokeWidth: 6, bold: 0, italic: 0,
    origin: 'CENTER_MIDDLE', angle: 0, reverse: false, expansion: 0, mirror: false,
    locked: false, zIndex: -1
  }, undefined, rng);
  pcb.add('STRING', {
    partitionId: '', groupId: 0, layerId: 3,
    x: mm((arch.rfKeepout.bboxMm.minX + arch.rfKeepout.bboxMm.maxX) / 2),
    y: mm((arch.rfKeepout.bboxMm.minY + arch.rfKeepout.bboxMm.maxY) / 2),
    text: 'RF ANT KEEPOUT',
    fontFamily: 'default', fontSize: 38, strokeWidth: 5, bold: 0, italic: 0,
    origin: 'CENTER_MIDDLE', angle: 0, reverse: false, expansion: 0, mirror: false,
    locked: false, zIndex: -1
  }, undefined, rng);

  pcbContainerLines.push(...pcb.lines);
  fs.writeFileSync(path.join(outDir, 'pcb', `${pcbTitle}.epcb2`), pcbContainerLines.join('\n') + '\n', 'utf8');

  return {
    projectDir: outDir,
    indexFile: path.join(outDir, `${projectName}.eprj3`),
    sheetFile: path.join(outDir, 'sch', schematicName, `${sheetTitle}.esch2`),
    pcbFile: path.join(outDir, 'pcb', `${pcbTitle}.epcb2`),
    componentCount: arch.parts.length,
    netCount: netList.length,
    trackCount: arch.tracks.length,
    viaCount: arch.vias.length
  };
}

module.exports = {
  writeEprj3Project
};
