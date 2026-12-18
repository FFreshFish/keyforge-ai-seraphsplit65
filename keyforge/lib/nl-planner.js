'use strict';
/**
 * nl-planner.js — Natural-Language Hardware Intent Planner for KeyForge AI.
 *
 * Implements the "许愿式硬件开发" (Wish-Driven Hardware Synthesis) entry point
 * supporting 3 official OSHWHub AI Agent Track model access modes:
 *   1. Cloud LLM API (auto-detects configured provider key across 12 vendors)
 *   2. Local Ollama OpenAI-compatible server (when OLLAMA_MODEL is set)
 *   3. Deterministic Rule-Based Fallback + Strict Hardware Guardrail Rejector
 *      (for zero-key offline reproducibility and abnormal-constraint testing)
 */

const fs = require('fs');
const path = require('path');

const FORBIDDEN_GPIO_PATTERNS = [
  { regex: /\b(?:GPIO|IO)\s*3[567]\b/i, code: 'KF_PLAN_FORBIDDEN_PSRAM', reason: 'ESP32-S3-WROOM-1-N16R8 的 IO35/IO36/IO37 为八线 Octal PSRAM 专用引脚，严禁分配给按键矩阵或外设。' },
  { regex: /\b(?:GPIO|IO)\s*(?:0|3|45|46)\b.*(?:矩阵|matrix|row|col)/i, code: 'KF_PLAN_FORBIDDEN_STRAPPING', reason: 'IO0/IO3/IO45/IO46 为 ESP32-S3 启动 Strapping 引脚，禁止直接用于按键矩阵扫描。' }
];

function validateNaturalPromptGuardrails(promptText) {
  const issues = [];
  if (!promptText || String(promptText).trim().length < 4) {
    issues.push({ code: 'KF_PLAN_EMPTY_PROMPT', reason: '需求描述过短，请至少说明键盘配列/形态、连接模式或外设需求。' });
    return { ok: false, issues };
  }

  for (const rule of FORBIDDEN_GPIO_PATTERNS) {
    if (rule.regex.test(promptText)) {
      issues.push({ code: rule.code, reason: rule.reason });
    }
  }

  // Catch impossible matrix size requests (ESP32-S3 safe row pool <= 5, col pool <= 10 per half)
  const dimMatch = promptText.match(/(\d+)\s*[xX×*]\s*(\d+)/);
  if (dimMatch) {
    const r = Number(dimMatch[1]);
    const c = Number(dimMatch[2]);
    if (r > 5 || c > 10) {
      issues.push({
        code: 'KF_PLAN_MATRIX_EXCEEDS_SAFE_GPIO',
        reason: `请求的矩阵尺寸 ${r}×${c} 超出单颗 ESP32-S3-N16R8 安全矩阵引脚池上限（最大 5 行 × 10 列/半边），请改为分体架构或加入 I/O 扩展方案。`
      });
    }
  }

  // Catch unsafe removal of USB-C CC pulldowns
  if (/(?:去掉|删除|不要|omit|remove).*(?:5\.1k|cc\s*电阻|cc\s*下拉|cc\s*pulldown)/i.test(promptText)) {
    issues.push({
      code: 'KF_PLAN_UNSAFE_USB_CC',
      reason: 'USB-C 规范强制要求 CC1/CC2 双 5.1kΩ 下拉电阻，移除后 C-to-C 线缆无法供电与枚举，已拒绝不合规设计请求。'
    });
  }

  return { ok: issues.length === 0, issues };
}

function deterministicPlanFromPrompt(promptText, repoRoot) {
  const p = String(promptText || '');
  const lower = p.toLowerCase();

  const wantsMacropad = /(小键盘|macropad|12\s*键|100\s*x\s*100|免费打样|numpad)/i.test(p) && !/(分体|split|65%|双翼|翅膀|天使)/i.test(p);
  const wantsCrispy = /(鸡翅|炸鸡|chicken|crispy|drumstick)/i.test(p) && !/(天使|少女|魔法棒|seraph)/i.test(p);
  const wantsWand = /(魔法棒|独立.*旋钮|旋钮.*独立|wand|scepter)/i.test(p);
  const wantsSplit = /(分体|split|65%|双翼|翅膀|天使|seraph)/i.test(p) || !wantsMacropad;

  let baseSpecRel = 'specs/case1-seraphsplit65.json';
  let matchedTemplate = 'seraphsplit65_angel_wings_magic_wand';
  if (wantsMacropad) {
    baseSpecRel = 'specs/case2-crispypad12.json';
    matchedTemplate = 'crispypad12_compact_macropad';
  } else if (wantsCrispy) {
    baseSpecRel = 'specs/case1-wingsplit65.json';
    matchedTemplate = 'wingsplit65_crispy_wings';
  }

  const spec = JSON.parse(fs.readFileSync(path.join(repoRoot, baseSpecRel), 'utf8'));
  spec.plannedFromPrompt = p;
  spec.plannerMode = 'DETERMINISTIC_GUARDRAIL_SOLVER';
  spec.matchedTemplate = matchedTemplate;

  // Apply dynamic user toggles cleanly
  if (wantsSplit && baseSpecRel === 'specs/case1-seraphsplit65.json') {
    const wantsNoOled = /(?:不要|无|去掉)\s*oled/i.test(p);
    if (wantsNoOled) {
      const left = spec.boards.find((b) => b.role === 'keyboard_master');
      if (left) left.hasOled = false;
    }
    if (!wantsWand && /(?:不要|去掉)\s*(?:魔法棒|旋钮)/i.test(p)) {
      spec.boards = spec.boards.filter((b) => b.role !== 'wand');
    }
  }
  if (wantsMacropad && /(?:加|带|追加|含)\s*oled/i.test(p)) {
    spec.boards[0].hasOled = true;
    spec.boards[0].layers = 4;
  }

  // Never overwrite firmware/include/* during ad-hoc wish runs unless explicit
  spec.boards = spec.boards.map((b) => ({ ...b, firmwareHeaderOut: null }));

  const detectedModes = [];
  if (/usb|有线/i.test(lower)) detectedModes.push('USB-C 1000Hz');
  if (/ble|蓝牙|bluetooth/i.test(lower)) detectedModes.push('BLE 5.0');
  if (/2\.4g|接收器|dongle|esp-now/i.test(lower)) detectedModes.push('2.4GHz ESP-NOW');
  if (/wifi|网页|ota/i.test(lower)) detectedModes.push('WiFi WebUI & OTA');
  if (detectedModes.length >= 2) spec.connectivity = detectedModes;

  return spec;
}

async function planSpecFromPrompt(promptText, repoRoot, opts = {}) {
  const guard = validateNaturalPromptGuardrails(promptText);
  if (!guard.ok) {
    return {
      ok: false,
      blockedByGuardrail: true,
      prompt: promptText,
      issues: guard.issues,
      spec: null
    };
  }

  const baseSpec = deterministicPlanFromPrompt(promptText, repoRoot);

  // Optional live LLM augmentation when explicitly enabled via env key (non-destructive overlay)
  let llmUsed = null;
  if (!opts.offlineOnly) {
    const { PROVIDERS, invokeProviderPrompt } = require('./model-eval');
    const activeProvider = PROVIDERS.find((pr) => pr.envKey && process.env[pr.envKey]);
    if (activeProvider) {
      try {
        const res = await invokeProviderPrompt(activeProvider, promptText);
        if (res.ok && res.parsed) {
          llmUsed = { vendor: activeProvider.vendor, model: activeProvider.model, httpStatus: res.httpStatus };
          baseSpec.plannerMode = `LIVE_LLM_${activeProvider.vendor.toUpperCase().replace(/\s+/g, '_')}`;
          baseSpec.llmSummary = res.parsed;
        }
      } catch {
        // Gracefully keep deterministic validated spec if transient network error occurs
      }
    }
  }

  return {
    ok: true,
    blockedByGuardrail: false,
    prompt: promptText,
    llmUsed,
    spec: baseSpec
  };
}

module.exports = {
  validateNaturalPromptGuardrails,
  deterministicPlanFromPrompt,
  planSpecFromPrompt
};
