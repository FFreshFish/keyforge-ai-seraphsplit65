'use strict';
/**
 * preview-svg.js — Publication-grade engineering SVG PCB renderer for KeyForge AI.
 * Renders the exact organic board outline, golden crispy soldermask, ENIG pads,
 * top/bottom copper tracks, RF antenna keepout hatch, MX keycap footprints,
 * ESP32-S3 module shield, OLED display window, and EC11 knurled encoder.
 */

const fs = require('fs');
const path = require('path');
const { DEVICE_CATALOG, MM_TO_MIL } = require('./footprints');
const { KEY_PITCH_MM } = require('./wing-geometry');

function esc(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderBoardSvg(arch, outSvgPath) {
  const bb = arch.geometry.bboxMm;
  const padMm = 14;
  const scale = 5.0; // px per mm -> crisp high-res vector
  const viewW = Math.ceil((bb.widthMm + padMm * 2) * scale);
  const viewH = Math.ceil((bb.heightMm + padMm * 2 + 16) * scale);

  const sx = (xMm) => Number(((xMm - bb.minX + padMm) * scale).toFixed(2));
  const sy = (yMm) => Number(((bb.maxY - yMm + padMm) * scale).toFixed(2));

  const outlinePts = arch.geometry.outlineMm.map(([x, y]) => `${sx(x)},${sy(y)}`).join(' ');
  const kb = arch.rfKeepout.bboxMm;
  const kx = sx(kb.minX);
  const ky = sy(kb.maxY);
  const kw = Number(((kb.maxX - kb.minX) * scale).toFixed(2));
  const kh = Number(((kb.maxY - kb.minY) * scale).toFixed(2));

  const partsSvg = [];
  const keysSvg = [];

  for (const part of arch.parts) {
    const dev = DEVICE_CATALOG[part.deviceKey];
    const cx = sx(part.pcb.xMm);
    const cy = sy(part.pcb.yMm);

    if (part.deviceKey === 'KAILH_MX_HOTSWAP' && part.keyMeta) {
      const wPx = (part.keyMeta.widthU * KEY_PITCH_MM - 1.2) * scale;
      const hPx = (KEY_PITCH_MM - 1.2) * scale;
      keysSvg.push(
        `<g transform="translate(${cx},${cy})">` +
        `<rect x="${(-wPx / 2).toFixed(1)}" y="${(-hPx / 2).toFixed(1)}" width="${wPx.toFixed(1)}" height="${hPx.toFixed(1)}" rx="6" fill="rgba(255,248,235,0.11)" stroke="#FCD34D" stroke-width="1.4"/>` +
        `<circle cx="0" cy="0" r="${(2.0 * scale).toFixed(1)}" fill="#18120B" stroke="#F59E0B" stroke-width="1"/>` +
        `<text x="0" y="3" text-anchor="middle" fill="#FEF3C7" font-family="Consolas,monospace" font-size="11" font-weight="700">${esc(part.keyMeta.label)}</text>` +
        `</g>`
      );
      continue;
    }

    if (part.deviceKey === 'ESP32_S3_WROOM_1') {
      const ang = -(part.pcb.angle || 0);
      partsSvg.push(
        `<g transform="translate(${cx},${cy}) rotate(${ang})">` +
        `<rect x="${(-9 * scale).toFixed(1)}" y="${(-12.75 * scale).toFixed(1)}" width="${(18 * scale).toFixed(1)}" height="${(25.5 * scale).toFixed(1)}" rx="3" fill="#1F2937" stroke="#E5E7EB" stroke-width="1.6"/>` +
        `<rect x="${(-8 * scale).toFixed(1)}" y="${(-5.5 * scale).toFixed(1)}" width="${(16 * scale).toFixed(1)}" height="${(17.5 * scale).toFixed(1)}" rx="2" fill="#9CA3AF" stroke="#D1D5DB" stroke-width="1"/>` +
        `<path d="M ${(-6 * scale).toFixed(1)} ${(-8 * scale).toFixed(1)} h ${(12 * scale).toFixed(1)} v ${(-2.5 * scale).toFixed(1)} h ${(-9 * scale).toFixed(1)} v ${(-2 * scale).toFixed(1)} h ${(9 * scale).toFixed(1)}" fill="none" stroke="#FBBF24" stroke-width="2.2"/>` +
        `<text x="0" y="${(3 * scale).toFixed(1)}" text-anchor="middle" fill="#111827" font-family="Consolas,monospace" font-size="9.5" font-weight="700">ESP32-S3</text>` +
        `<text x="0" y="${(6.2 * scale).toFixed(1)}" text-anchor="middle" fill="#111827" font-family="Consolas,monospace" font-size="7.5">WROOM-1</text>` +
        `</g>`
      );
      continue;
    }

    if (part.deviceKey === 'OLED_096_I2C') {
      partsSvg.push(
        `<g transform="translate(${cx},${cy})">` +
        `<rect x="${(-13.5 * scale).toFixed(1)}" y="${(-6 * scale).toFixed(1)}" width="${(27 * scale).toFixed(1)}" height="${(12 * scale).toFixed(1)}" rx="3" fill="#090D16" stroke="#38BDF8" stroke-width="1.8"/>` +
        `<text x="0" y="3" text-anchor="middle" fill="#38BDF8" font-family="Consolas,monospace" font-size="10" font-weight="700">0.96&quot; OLED STATUS</text>` +
        `</g>`
      );
      continue;
    }

    if (part.deviceKey === 'EC11_ENCODER') {
      partsSvg.push(
        `<g transform="translate(${cx},${cy})">` +
        `<rect x="${(-6.2 * scale).toFixed(1)}" y="${(-6.2 * scale).toFixed(1)}" width="${(12.4 * scale).toFixed(1)}" height="${(12.4 * scale).toFixed(1)}" rx="2" fill="#374151" stroke="#FBBF24" stroke-width="1.6"/>` +
        `<circle cx="0" cy="0" r="${(5.2 * scale).toFixed(1)}" fill="#D97706" stroke="#FEF08A" stroke-width="1.8" stroke-dasharray="4 3"/>` +
        `<text x="0" y="3" text-anchor="middle" fill="#111827" font-family="Consolas,monospace" font-size="9.5" font-weight="700">EC11</text>` +
        `</g>`
      );
      continue;
    }

    const hw = (dev.footprint.bodyHalfMm.w || 1.5) * scale;
    const hh = (dev.footprint.bodyHalfMm.h || 1.0) * scale;
    const fill = part.deviceKey === 'SK6812_MINI_E' ? '#EC4899' :
      part.deviceKey === 'TYPE_C_16P' ? '#CBD5E1' :
      part.deviceKey === 'MOUNT_M25' ? '#111827' : '#334155';
    const stroke = part.deviceKey === 'MOUNT_M25' ? '#FBBF24' : '#FDE68A';
    if (part.deviceKey === 'MOUNT_M25') {
      partsSvg.push(`<circle cx="${cx}" cy="${cy}" r="${(2.3 * scale).toFixed(1)}" fill="${fill}" stroke="${stroke}" stroke-width="2.2"/>`);
    } else {
      partsSvg.push(`<rect x="${(cx - hw).toFixed(1)}" y="${(cy - hh).toFixed(1)}" width="${(hw * 2).toFixed(1)}" height="${(hh * 2).toFixed(1)}" rx="1.5" fill="${fill}" stroke="${stroke}" stroke-width="0.9"/>`);
    }
  }

  const tracksSvg = arch.tracks.map((tr) => {
    const x1 = sx(tr.startX / MM_TO_MIL);
    const y1 = sy(tr.startY / MM_TO_MIL);
    const x2 = sx(tr.endX / MM_TO_MIL);
    const y2 = sy(tr.endY / MM_TO_MIL);
    const color = tr.layerId === 2 ? '#38BDF8' : (tr.net.startsWith('USB_') ? '#F43F5E' : '#FACC15');
    const sw = Math.max(1.2, (tr.width / 10) * 1.8);
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${sw.toFixed(1)}" stroke-linecap="round" opacity="0.82"/>`;
  });

  const svg = `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${viewW}" height="${viewH}" viewBox="0 0 ${viewW} ${viewH}">
  <defs>
    <linearGradient id="crispyGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1A1B20"/>
      <stop offset="50%" stop-color="#111216"/>
      <stop offset="100%" stop-color="#0B0C0F"/>
    </linearGradient>
    <pattern id="rfHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="8" stroke="#EA580C" stroke-width="1.8" opacity="0.65"/>
    </pattern>
  </defs>
  <rect width="100%" height="100%" fill="#09090B"/>
  <polygon points="${outlinePts}" fill="url(#crispyGold)" stroke="#E5B95C" stroke-width="3.2" stroke-linejoin="round"/>
  <rect x="${kx}" y="${ky}" width="${kw}" height="${kh}" fill="url(#rfHatch)" stroke="#EF4444" stroke-width="2" stroke-dasharray="6 4"/>
  <text x="${(kx + kw / 2).toFixed(1)}" y="${(ky - 5).toFixed(1)}" text-anchor="middle" fill="#FCA5A5" font-family="Consolas,monospace" font-size="11" font-weight="700">2.4GHz RF KEEPOUT</text>
  ${tracksSvg.join('\n  ')}
  ${keysSvg.join('\n  ')}
  ${partsSvg.join('\n  ')}
  <rect x="16" y="${viewH - 64}" width="${viewW - 32}" height="48" rx="8" fill="#111827" stroke="#374151" stroke-width="1.2"/>
  <text x="32" y="${viewH - 42}" fill="#FBBF24" font-family="Consolas,monospace" font-size="14" font-weight="700">KeyForge AI | ${esc(arch.title)} (${esc(arch.shape)})</text>
  <text x="32" y="${viewH - 24}" fill="#9CA3AF" font-family="Consolas,monospace" font-size="11">Size: ${bb.widthMm}x${bb.heightMm}mm | ${arch.layers}-Layer ENIG | Keys: ${arch.matrix.keyCount} | Parts: ${arch.parts.length} | Tracks: ${arch.tracks.length} | Modes: ${esc(arch.connectivity.join(' / '))}</text>
</svg>
`;

  fs.mkdirSync(path.dirname(outSvgPath), { recursive: true });
  fs.writeFileSync(outSvgPath, svg, 'utf8');
  return outSvgPath;
}

module.exports = {
  renderBoardSvg
};
