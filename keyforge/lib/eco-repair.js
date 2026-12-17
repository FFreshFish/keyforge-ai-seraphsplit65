'use strict';
/**
 * eco-repair.js — Incremental Engineering Change Order (ECO) engine +
 * controlled hardware fault injection & closed-loop AI self-healing repair
 * for Case 3 competition verification.
 */

const fs = require('fs');
const path = require('path');
const { architectBoard } = require('./keyboard-architect');
const { writeEprj3Project } = require('./eprj3-writer');
const { validateEprj3Project, segmentIntersectsRect } = require('./eprj3-validator');
const { mm, MM_TO_MIL } = require('./footprints');

function clone(obj) {
  return JSON.parse(JSON.stringify(obj));
}

/**
 * Apply an incremental ECO on a base keyboard spec while preserving
 * all locked switch coordinates and existing core blocks.
 */
function applyIncrementalEco(baseSpec, ecoChanges) {
  const updatedSpec = clone(baseSpec);
  const changelog = [];

  if (ecoChanges.addOled && !updatedSpec.hasOled) {
    updatedSpec.hasOled = true;
    changelog.push('ECO_ADD_OLED: Added 0.96-inch SSD1306 I2C OLED display + 4.7k pullups on safe auxiliary GPIOs');
  }
  if (ecoChanges.addEncoder && !updatedSpec.hasEncoder) {
    updatedSpec.hasEncoder = true;
    changelog.push('ECO_ADD_ENCODER: Added EC11 rotary encoder + 10k hardware pullups');
  }
  if (ecoChanges.upgradeLayers && ecoChanges.upgradeLayers > (updatedSpec.layers || 2)) {
    changelog.push(`ECO_STACKUP: Upgraded PCB stackup from ${updatedSpec.layers || 2}-layer to ${ecoChanges.upgradeLayers}-layer (GND/PWR planes)`);
    updatedSpec.layers = ecoChanges.upgradeLayers;
  }

  const beforeArch = architectBoard(baseSpec);
  const afterArch = architectBoard(updatedSpec);

  // Verify locked switch coordinates were preserved 100% identically
  const beforeSw = new Map(beforeArch.parts.filter((p) => p.ref.startsWith('SW')).map((p) => [p.ref, p.pcb]));
  let preservedSwitches = 0;
  for (const p of afterArch.parts) {
    if (p.ref.startsWith('SW') && beforeSw.has(p.ref)) {
      const prev = beforeSw.get(p.ref);
      if (prev.xMm === p.pcb.xMm && prev.yMm === p.pcb.yMm) preservedSwitches += 1;
    }
  }

  return {
    updatedSpec,
    beforeArch,
    afterArch,
    changelog,
    preservedSwitches,
    addedParts: afterArch.parts.filter((p) => !beforeArch.parts.some((b) => b.ref === p.ref)).map((p) => p.ref)
  };
}

/**
 * Inject 4 realistic keyboard hardware faults into an architecture to prove
 * KeyForge AI's diagnostic + automated repair loop.
 */
function injectHardwareFaults(cleanArch) {
  const faulty = clone(cleanArch);
  const injected = [];

  // Fault 1: Delete USB-C CC1/CC2 5.1k pulldown resistors (classic USB-C C-to-C dead board bug)
  faulty.parts = faulty.parts.filter((p) => p.ref !== 'R1' && p.ref !== 'R2');
  injected.push({
    id: 'FAULT_1_MISSING_USB_CC',
    description: 'Removed R1/R2 5.1kΩ USB-C CC1/CC2 pulldown resistors'
  });

  // Fault 2: Move C4 into RF_ANT_KEEPOUT & route a stray copper track across the antenna zone
  const cap = faulty.parts.find((p) => p.ref === 'C4');
  const kb = faulty.rfKeepout.bboxMm;
  const rx = Number(((kb.minX + kb.maxX) / 2).toFixed(2));
  const ry = Number(((kb.minY + kb.maxY) / 2).toFixed(2));
  if (cap) {
    cap.pcb.xMm = rx;
    cap.pcb.yMm = ry;
  }
  faulty.tracks.push({
    net: '3V3',
    layerId: 1,
    startX: mm(kb.minX - 2),
    startY: mm(ry),
    endX: mm(kb.maxX + 2),
    endY: mm(ry),
    width: 12
  });
  injected.push({
    id: 'FAULT_2_RF_KEEPOUT_VIOLATION',
    description: `Placed C4 at (${rx}, ${ry})mm inside RF_ANT_KEEPOUT and routed a 3V3 copper trace across the 2.4GHz antenna`
  });

  // Fault 3: Reverse matrix anti-ghosting diodes D1..D3 (Pin 1 & Pin 2 swapped)
  for (const ref of ['D1', 'D2', 'D3']) {
    const d = faulty.parts.find((p) => p.ref === ref);
    if (d) {
      const p1 = d.pins['1'];
      d.pins['1'] = d.pins['2'];
      d.pins['2'] = p1;
    }
  }
  injected.push({
    id: 'FAULT_3_REVERSED_MATRIX_DIODES',
    description: 'Inverted Pin 1 (Cathode) and Pin 2 (Anode) on matrix diodes D1, D2, D3'
  });

  // Fault 4: Bind ROW_0 illegally to ESP32-S3 Pin 28 (IO35 Octal PSRAM internal bus!)
  const mcu = faulty.parts.find((p) => p.ref === 'U1');
  if (mcu) {
    mcu.pins['4'] = 'NC';
    mcu.pins['28'] = 'ROW_0';
  }
  injected.push({
    id: 'FAULT_4_OCTAL_PSRAM_CONFLICT',
    description: 'Re-mapped ROW_0 onto U1 Pin 28 (IO35_PSRAM), colliding with internal Octal PSRAM bus'
  });

  return { faulty, injected };
}

/**
 * Closed-loop automated repair engine: inspects validator diagnostics and
 * executes deterministic rule-based fixes directly on the architecture.
 */
function repairFaultyArchitecture(faultyArch, diagnostics, cleanBaseline) {
  const repaired = clone(faultyArch);
  const actions = [];

  for (const err of diagnostics.errors) {
    if (err.code === 'KF_ERC_USB_CC') {
      for (const ref of ['R1', 'R2']) {
        if (!repaired.parts.some((p) => p.ref === ref)) {
          const orig = cleanBaseline.parts.find((p) => p.ref === ref);
          if (orig) repaired.parts.push(clone(orig));
        }
      }
      actions.push({
        targetCode: err.code,
        fix: 'Restored R1 (USB_CC1 -> GND 5.1kΩ) and R2 (USB_CC2 -> GND 5.1kΩ) next to J1 USB-C receptacle'
      });
    } else if (err.code === 'KF_DRC_RF_KEEPOUT_COMP') {
      const ref = err.detail.ref;
      const part = repaired.parts.find((p) => p.ref === ref);
      const orig = cleanBaseline.parts.find((p) => p.ref === ref);
      if (part && orig) {
        part.pcb = clone(orig.pcb);
        actions.push({
          targetCode: err.code,
          fix: `Relocated ${ref} out of RF_ANT_KEEPOUT back to safe decoupling coordinates (${orig.pcb.xMm}, ${orig.pcb.yMm})mm`
        });
      }
    } else if (err.code === 'KF_DRC_RF_KEEPOUT_TRACK') {
      const kb = repaired.rfKeepout.bboxMm;
      const beforeLen = repaired.tracks.length;
      repaired.tracks = repaired.tracks.filter((tr) => {
        const x1 = tr.startX / MM_TO_MIL;
        const y1 = tr.startY / MM_TO_MIL;
        const x2 = tr.endX / MM_TO_MIL;
        const y2 = tr.endY / MM_TO_MIL;
        return !segmentIntersectsRect(x1, y1, x2, y2, kb);
      });
      if (repaired.tracks.length < beforeLen) {
        actions.push({
          targetCode: err.code,
          fix: `Removed ${beforeLen - repaired.tracks.length} copper track(s) intersecting RF_ANT_KEEPOUT`
        });
      }
    } else if (err.code === 'KF_DRC_OUTLINE') {
      const part = repaired.parts.find((p) => p.ref === err.detail.ref);
      const orig = cleanBaseline.parts.find((p) => p.ref === err.detail.ref);
      if (part && orig) {
        part.pcb = clone(orig.pcb);
        actions.push({
          targetCode: err.code,
          fix: `Relocated out-of-outline part ${part.ref} back inside BOARD_OUTLINE (${orig.pcb.xMm}, ${orig.pcb.yMm})mm`
        });
      }
    } else if (err.code === 'KF_ERC_DIODE_POLARITY') {
      const d = repaired.parts.find((p) => p.ref === err.detail.ref);
      if (d) {
        const p1 = d.pins['1'];
        d.pins['1'] = d.pins['2'];
        d.pins['2'] = p1;
        actions.push({
          targetCode: err.code,
          fix: `Corrected COL2ROW polarity on ${d.ref}: Pin1(K)=${d.pins['1']}, Pin2(A)=${d.pins['2']}`
        });
      }
    } else if (err.code === 'KF_ERC_PSRAM_CONFLICT') {
      const mcu = repaired.parts.find((p) => p.ref === 'U1');
      if (mcu) {
        const stolenNet = err.detail.net;
        mcu.pins[err.detail.pin] = 'NC';
        mcu.pins['4'] = stolenNet; // Restore to safe IO4 (Pin 4)
        actions.push({
          targetCode: err.code,
          fix: `Freed Octal PSRAM Pin ${err.detail.pin} -> NC and reassigned "${stolenNet}" to safe Pin 4 (IO4)`
        });
      }
    }
  }

  return { repaired, actions };
}

function runEcoAndSelfHealPipeline(caseSpec, outDir) {
  fs.mkdirSync(outDir, { recursive: true });

  // Stage 1: Incremental ECO
  const eco = applyIncrementalEco(caseSpec.baseBoard, caseSpec.ecoChanges);
  const ecoBaselineDir = path.join(outDir, 'stage1_eco_clean');
  writeEprj3Project(eco.afterArch, ecoBaselineDir);
  const ecoVal = validateEprj3Project(ecoBaselineDir, eco.afterArch);

  // Stage 2: Inject 4 real hardware faults & capture diagnostic report
  const { faulty, injected } = injectHardwareFaults(eco.afterArch);
  const faultyDir = path.join(outDir, 'stage2_faulty_injected');
  writeEprj3Project(faulty, faultyDir);
  const faultyVal = validateEprj3Project(faultyDir, faulty);

  // Stage 3: Automated closed-loop repair & re-verification
  const { repaired, actions } = repairFaultyArchitecture(faulty, faultyVal, eco.afterArch);
  const repairedDir = path.join(outDir, 'stage3_repaired_verified');
  writeEprj3Project(repaired, repairedDir);
  const repairedVal = validateEprj3Project(repairedDir, repaired);

  const report = {
    caseId: caseSpec.id,
    title: caseSpec.title,
    stage1_eco: {
      changelog: eco.changelog,
      preservedSwitches: eco.preservedSwitches,
      addedParts: eco.addedParts,
      validationOk: ecoVal.ok,
      errorCount: ecoVal.errors.length
    },
    stage2_fault_injection: {
      injectedFaults: injected,
      detectedErrorCount: faultyVal.errors.length,
      detectedCodes: faultyVal.errors.map((e) => e.code),
      errors: faultyVal.errors
    },
    stage3_closed_loop_repair: {
      repairActions: actions,
      validationOk: repairedVal.ok,
      remainingErrors: repairedVal.errors.length,
      stats: repairedVal.stats
    }
  };

  fs.writeFileSync(path.join(outDir, 'eco_repair_report.json'), JSON.stringify(report, null, 2) + '\n', 'utf8');
  return { report, dirs: { ecoBaselineDir, faultyDir, repairedDir }, repairedArch: repaired };
}

module.exports = {
  applyIncrementalEco,
  injectHardwareFaults,
  repairFaultyArchitecture,
  runEcoAndSelfHealPipeline
};
