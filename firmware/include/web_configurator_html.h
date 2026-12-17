#ifndef WEB_CONFIGURATOR_HTML_H
#define WEB_CONFIGURATOR_HTML_H

// Embedded single-page WiFi Web Configurator served in WiFi Mode (http://192.168.4.1 or http://wingsplit65.local)
static const char kWebConfiguratorHtml[] = R"rawliteral(<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>WingSplit-65 WiFi Studio</title>
<style>
  :root {
    --bg: #0c0f16; --surface: #151b26; --border: #283244;
    --accent: #f59e0b; --accent-soft: rgba(245,158,11,0.16);
    --text: #f3f4f6; --muted: #9ca3af; --ok: #10b981;
  }
  * { box-sizing: border-box; }
  body { margin: 0; min-height: 100dvh; background: var(--bg); color: var(--text); font-family: system-ui, -apple-system, sans-serif; padding: 24px; }
  .wrap { max-width: 1040px; margin: 0 auto; display: grid; gap: 18px; }
  header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; border-bottom: 1px solid var(--border); padding-bottom: 14px; }
  h1 { margin: 0; font-size: 1.35rem; color: var(--accent); letter-spacing: 0.02em; }
  .pills { display: flex; gap: 8px; flex-wrap: wrap; }
  .pill { padding: 6px 12px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); font-size: 0.85rem; color: var(--muted); }
  .pill.active { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); font-weight: 600; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
  .card h2 { margin: 0 0 12px; font-size: 1rem; color: var(--text); }
  .btn { cursor: pointer; padding: 9px 14px; border-radius: 8px; border: 1px solid var(--border); background: #1e2636; color: var(--text); font-weight: 600; }
  .btn:hover { border-color: var(--accent); }
  .btn.primary { background: var(--accent); color: #111827; border-color: var(--accent); }
  .row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
  .stat { font-size: 1.4rem; font-weight: 700; color: var(--ok); }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>WingSplit-65 Crispy Wing Studio</h1>
      <div style="color:var(--muted);font-size:0.86rem;">ESP32-S3 Quad-Mode Split Mechanical Keyboard · WiFi Config &amp; OTA</div>
    </div>
    <div class="pills">
      <span class="pill" id="m0">USB-C 1kHz</span>
      <span class="pill" id="m1">BLE 5.0</span>
      <span class="pill" id="m4">2.4G ESP-NOW</span>
      <span class="pill active" id="m5">WiFi Studio</span>
    </div>
  </header>
  <div class="grid">
    <div class="card">
      <h2>左翼 / 右翼电量遥测</h2>
      <div style="display:flex;justify-content:space-between;">
        <div><div style="color:var(--muted);font-size:0.82rem;">Left Wing (Master + OLED)</div><div class="stat" id="battL">--%</div></div>
        <div><div style="color:var(--muted);font-size:0.82rem;">Right Wing (Slave + EC11)</div><div class="stat" id="battR">--%</div></div>
      </div>
    </div>
    <div class="card">
      <h2>四模快速切换</h2>
      <div class="row">
        <button class="btn" onclick="setMode(0)">有线 USB-C</button>
        <button class="btn" onclick="setMode(1)">蓝牙 BLE 1</button>
        <button class="btn" onclick="setMode(4)">2.4G 接收器</button>
        <button class="btn primary" onclick="toggleRgb()">RGB 开关</button>
      </div>
    </div>
    <div class="card">
      <h2>无线 OTA 固件升级</h2>
      <form method="POST" action="/api/ota" enctype="multipart/form-data" class="row">
        <input type="file" name="firmware" accept=".bin" style="color:var(--muted);" />
        <button class="btn primary" type="submit">上传固件</button>
      </form>
    </div>
  </div>
</div>
<script>
async function refresh() {
  try {
    const r = await fetch('/api/status');
    const d = await r.json();
    document.getElementById('battL').textContent = d.leftBattPct + '% (' + d.leftBattMv + 'mV)';
    document.getElementById('battR').textContent = d.rightBattPct + '% (' + d.rightBattMv + 'mV)';
  } catch (e) {}
}
async function setMode(m) { await fetch('/api/mode?v=' + m, { method: 'POST' }); refresh(); }
async function toggleRgb() { await fetch('/api/rgb/toggle', { method: 'POST' }); }
refresh(); setInterval(refresh, 3000);
</script>
</body>
</html>)rawliteral";

#endif // WEB_CONFIGURATOR_HTML_H
