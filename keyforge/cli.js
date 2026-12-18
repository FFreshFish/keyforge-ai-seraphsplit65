#!/usr/bin/env node
'use strict';
/**
 * cli.js — KeyForge AI main command-line interface.
 *
 * Commands:
 *   generate --spec <spec.json> --out <dir>
 *   generate-all
 *   eco-demo --spec <case3.json> --out <dir>
 *   verify --project <eprj3-dir>
 *   eda-detect
 *   eda-sync --project <eprj3-dir>
 *   eval-models --out <report.json>
 */

const fs = require('fs');
const path = require('path');
const { architectBoard } = require('./lib/keyboard-architect');
const { writeEprj3Project } = require('./lib/eprj3-writer');
const { validateEprj3Project } = require('./lib/eprj3-validator');
const { runEcoAndSelfHealPipeline } = require('./lib/eco-repair');
const { detectEasyEdaCli, syncProjectWithClient } = require('./lib/eda-bridge');
const { emitFirmwarePinHeader } = require('./lib/firmware-gen');
const { renderBoardSvg } = require('./lib/preview-svg');
const { runModelMatrixEval } = require('./lib/model-eval');
const { planSpecFromPrompt } = require('./lib/nl-planner');

function parseFlags(argv) {
  const opts = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) {
      const k = argv[i].slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith('--')) {
        opts[k] = next;
        i += 1;
      } else {
        opts[k] = true;
      }
    }
  }
  return opts;
}

function writeCsv(filePath, headers, rows) {
  const esc = (v) => {
    const s = String(v === undefined || v === null ? '' : v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lines = [headers.map(esc).join(',')];
  for (const r of rows) lines.push(r.map(esc).join(','));
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, lines.join('\n') + '\n', 'utf8');
}

function generateFromSpec(specPath, outDir, repoRoot) {
  const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
  fs.mkdirSync(outDir, { recursive: true });
  const mfgDir = path.join(outDir, 'manufacturing');
  const prevDir = path.join(outDir, 'previews');
  fs.mkdirSync(mfgDir, { recursive: true });
  fs.mkdirSync(prevDir, { recursive: true });

  const boardResults = [];
  const geometryManifest = {
    projectId: spec.id,
    projectName: spec.name,
    connectivity: spec.connectivity,
    boards: []
  };

  for (const boardSpec of spec.boards) {
    const arch = architectBoard(boardSpec);
    const projDir = path.join(outDir, boardSpec.id);
    const emitted = writeEprj3Project(arch, projDir);
    const validation = validateEprj3Project(projDir, arch);

    // Emit JLCPCB SMT-compatible BOM & CPL CSV files
    writeCsv(
      path.join(mfgDir, `${boardSpec.id}_BOM.csv`),
      ['Comment', 'Designator', 'Footprint', 'MPN', 'Manufacturer', 'LCSC Part #', 'Qty', 'Description'],
      arch.bom.map((b) => [
        b.value, b.designators.join(' '), b.footprint, b.mpn, b.manufacturer, b.lcsc, b.qty, b.description
      ])
    );
    writeCsv(
      path.join(mfgDir, `${boardSpec.id}_CPL.csv`),
      ['Designator', 'Mid X(mm)', 'Mid Y(mm)', 'Layer', 'Rotation'],
      arch.cpl.map((c) => [c.designator, c.midXMm, c.midYMm, c.layer, c.rotation])
    );

    // Emit SVG PCB preview
    const svgPath = renderBoardSvg(arch, path.join(prevDir, `${boardSpec.id}_pcb.svg`));

    // Emit netlist-derived firmware pin header when configured
    let fwHeader = null;
    if (boardSpec.firmwareHeaderOut) {
      const targetH = path.resolve(repoRoot, boardSpec.firmwareHeaderOut);
      fwHeader = emitFirmwarePinHeader(emitted.pcbFile, arch, targetH);
    }

    geometryManifest.boards.push({
      id: boardSpec.id,
      title: boardSpec.title,
      role: boardSpec.role,
      side: arch.side,
      shape: arch.shape,
      splayDeg: arch.geometry.splayDeg,
      bboxMm: arch.geometry.bboxMm,
      enclosureBboxMm: arch.geometry.enclosureBboxMm || arch.geometry.bboxMm,
      outlineMm: arch.geometry.outlineMm,
      enclosureOutlineMm: arch.geometry.enclosureOutlineMm || arch.geometry.outlineMm,
      keys: arch.geometry.keys,
      placementsMm: arch.geometry.placementsMm,
      rfKeepout: arch.rfKeepout,
      partsSummary: arch.parts.map((pt) => ({
        ref: pt.ref,
        deviceKey: pt.deviceKey,
        value: pt.value,
        xMm: pt.pcb.xMm,
        yMm: pt.pcb.yMm,
        angle: pt.pcb.angle || 0
      })),
      tracksMm: arch.tracks.map((tr) => ({
        net: tr.net,
        layerId: tr.layerId,
        x1: Number((tr.startX / 39.37007874).toFixed(2)),
        y1: Number((tr.startY / 39.37007874).toFixed(2)),
        x2: Number((tr.endX / 39.37007874).toFixed(2)),
        y2: Number((tr.endY / 39.37007874).toFixed(2)),
        widthMil: tr.width
      })),
      hasOled: Boolean(boardSpec.hasOled),
      hasEncoder: Boolean(boardSpec.hasEncoder),
      hasRgb: Boolean(boardSpec.hasRgb),
      hasBattery: Boolean(boardSpec.hasBattery)
    });

    boardResults.push({
      boardId: boardSpec.id,
      projectDir: projDir,
      indexFile: emitted.indexFile,
      svgPreview: svgPath,
      firmwareHeader: fwHeader ? fwHeader.outHeaderPath : null,
      validation,
      bomUniqueLines: arch.bom.length,
      totalComponents: arch.parts.length,
      matrix: arch.matrix,
      gpioMap: arch.gpioMap
    });
  }

  fs.writeFileSync(
    path.join(outDir, 'geometry_manifest.json'),
    JSON.stringify(geometryManifest, null, 2) + '\n',
    'utf8'
  );
  fs.writeFileSync(
    path.join(outDir, 'build_summary.json'),
    JSON.stringify({ specId: spec.id, name: spec.name, boards: boardResults }, null, 2) + '\n',
    'utf8'
  );

  return { specId: spec.id, boards: boardResults };
}

async function main() {
  const repoRoot = path.resolve(__dirname, '..');
  const [cmd, ...rest] = process.argv.slice(2);
  const opts = parseFlags(rest);

  if (!cmd || cmd === '--help' || cmd === '-h') {
    console.log('KeyForge AI CLI — Custom Multi-Mode Keyboard EasyEDA .eprj3 Toolchain');
    console.log('Commands: wish | generate | generate-all | eco-demo | verify | eda-detect | eda-sync | eval-models');
    return;
  }

  if (cmd === 'wish') {
    const promptText = opts.prompt || '';
    const outDir = path.resolve(opts.out || path.join(repoRoot, 'outputs/wish-demo'));
    const plan = await planSpecFromPrompt(promptText, repoRoot, { offlineOnly: Boolean(opts.offline) });
    if (!plan.ok) {
      console.log(JSON.stringify(plan, null, 2));
      process.exit(2);
    }
    fs.mkdirSync(outDir, { recursive: true });
    const specOut = path.join(outDir, 'planned_spec.json');
    fs.writeFileSync(specOut, JSON.stringify(plan.spec, null, 2) + '\n', 'utf8');
    const res = generateFromSpec(specOut, outDir, repoRoot);
    const failed = res.boards.filter((b) => !b.validation.ok);
    console.log(JSON.stringify({
      ok: failed.length === 0,
      plannerMode: plan.spec.plannerMode,
      matchedTemplate: plan.spec.matchedTemplate,
      llmUsed: plan.llmUsed,
      plannedSpec: specOut,
      boards: res.boards.map((b) => ({ id: b.boardId, ok: b.validation.ok, parts: b.totalComponents }))
    }, null, 2));
    if (failed.length) process.exit(1);
    return;
  }

  if (cmd === 'generate') {
    const res = generateFromSpec(path.resolve(opts.spec), path.resolve(opts.out), repoRoot);
    const failed = res.boards.filter((b) => !b.validation.ok);
    console.log(JSON.stringify({ ok: failed.length === 0, ...res }, null, 2));
    if (failed.length) process.exit(1);
    return;
  }

  if (cmd === 'eco-demo') {
    const spec = JSON.parse(fs.readFileSync(path.resolve(opts.spec), 'utf8'));
    const outDir = path.resolve(opts.out);
    const { report, repairedArch } = runEcoAndSelfHealPipeline(spec, outDir);
    renderBoardSvg(repairedArch, path.join(outDir, 'stage3_repaired_pcb.svg'));
    console.log(JSON.stringify({ ok: report.stage3_closed_loop_repair.validationOk, report }, null, 2));
    if (!report.stage3_closed_loop_repair.validationOk) process.exit(1);
    return;
  }

  if (cmd === 'generate-all') {
    const c1 = generateFromSpec(path.join(repoRoot, 'specs/case1-seraphsplit65.json'), path.join(repoRoot, 'outputs/case1-seraphsplit65'), repoRoot);
    const c2 = generateFromSpec(path.join(repoRoot, 'specs/case2-crispypad12.json'), path.join(repoRoot, 'outputs/case2-crispypad12'), repoRoot);
    const c3Spec = JSON.parse(fs.readFileSync(path.join(repoRoot, 'specs/case3-eco-fault-heal.json'), 'utf8'));
    const c3 = runEcoAndSelfHealPipeline(c3Spec, path.join(repoRoot, 'outputs/case3-eco-fault-heal'));
    renderBoardSvg(c3.repairedArch, path.join(repoRoot, 'outputs/case3-eco-fault-heal/stage3_repaired_pcb.svg'));
    const allOk = c1.boards.every((b) => b.validation.ok) &&
      c2.boards.every((b) => b.validation.ok) &&
      c3.report.stage3_closed_loop_repair.validationOk;
    console.log(JSON.stringify({
      ok: allOk,
      case1Boards: c1.boards.map((b) => ({ id: b.boardId, ok: b.validation.ok, parts: b.totalComponents })),
      case2Boards: c2.boards.map((b) => ({ id: b.boardId, ok: b.validation.ok, parts: b.totalComponents })),
      case3SelfHeal: {
        injectedErrorsCaught: c3.report.stage2_fault_injection.detectedErrorCount,
        remainingAfterRepair: c3.report.stage3_closed_loop_repair.remainingErrors,
        ok: c3.report.stage3_closed_loop_repair.validationOk
      }
    }, null, 2));
    if (!allOk) process.exit(1);
    return;
  }

  if (cmd === 'verify') {
    const res = validateEprj3Project(path.resolve(opts.project));
    console.log(JSON.stringify(res, null, 2));
    if (!res.ok) process.exit(1);
    return;
  }

  if (cmd === 'eda-detect') {
    const det = detectEasyEdaCli();
    console.log(JSON.stringify(det, null, 2));
    return;
  }

  if (cmd === 'eda-sync') {
    const res = syncProjectWithClient(path.resolve(opts.project));
    console.log(JSON.stringify(res, null, 2));
    return;
  }

  if (cmd === 'eval-models') {
    const report = await runModelMatrixEval(opts.out ? path.resolve(opts.out) : null);
    console.log(JSON.stringify(report, null, 2));
    return;
  }

  throw new Error(`Unknown command: ${cmd}`);
}

main().catch((err) => {
  console.error(err.stack || err.message);
  process.exit(1);
});
