---
name: keyforge-ai
description: >-
  End-to-end AI hardware engineering skill for custom multi-mode (USB-C / BLE / 2.4GHz ESP-NOW / WiFi)
  mechanical keyboards targeting EasyEDA Pro (嘉立创EDA专业版) .eprj3 projects and CLI workflows.
  Generates organic board outlines (including split ergonomic silhouettes), verified ESP32-S3 schematics,
  19.05mm switch-grid PCBs with RF keepout regions, parametric 3D enclosures, and netlist-synced firmware.
---

# KeyForge AI Skill

## 适用场景
- 用户用自然语言或结构化规格 JSON 描述一把客制化键盘（普通矩形、分体人体工学、或异形轮廓如炸鸡翅造型），要求生成可直接导入 **嘉立创 EDA 专业版（`.eprj3`）** 的原理图与 PCB 工程、制造文件（BOM/CPL）、同源 3D 外壳（STL/OBJ）以及匹配引脚定义的四模固件。
- 对已有键盘 `.eprj3` 工程执行**增量改版（ECO）**（如追加 EC11 旋钮、SSD1306 OLED、增加按键或切换四模）与**硬件故障检测 + 自动闭环修复**。

## 核心命令
```bash
# 1. 检测本地嘉立创 EDA 专业版 CLI (lceda-pro / easyeda-pro v4.1.70+)
node keyforge/cli.js eda-detect

# 2. 按规格生成完整 .eprj3 工程 + BOM/CPL + 固件引脚表 + 预览图
node keyforge/cli.js generate --spec specs/case1-wingsplit65.json --out outputs/case1-wingsplit65

# 3. 执行增量改版与硬件故障注入-自愈闭环测试
node keyforge/cli.js eco-demo --spec specs/case3-eco-fault-heal.json --out outputs/case3-eco-fault-heal

# 4. 生成与 PCB 坐标同源的 3D 外壳与定位板 (STL / OBJ / 渲染图)
python keyforge/cad/generate_wing_enclosure.py --meta outputs/case1-wingsplit65/geometry_manifest.json --out outputs/case1-wingsplit65/cad

# 5. 当本地已打开嘉立创 EDA 专业版时，通过 CLI 驱动编辑器校验/截图/导出制造文件
node keyforge/cli.js eda-sync --project outputs/case1-wingsplit65/wingsplit65-left

# 6. 运行全套离线格式校验、ERC、键盘领域 DRC、网表一致性和固件逻辑验收
npm test
```

## 工程红线与不变量
1. **ESP32-S3-WROOM-1 安全引脚隔离**：严禁把 Octal PSRAM 专用脚（`IO35/IO36/IO37`）与关键 Strapping 脚（`IO0/IO3/IO45/IO46`）分配给按键矩阵；电池电压采样必须走 `ADC1`（`IO1`，WiFi 开启时仍可用）。
2. **USB-C 规范强制校验**：必须包含 `CC1`/`CC2` 双 `5.1kΩ` 下拉电阻、`USBLC6-2SC6` 差分 ESD 保护以及 `IO19(D-)/IO20(D+)` 极性核对。
3. **2.4GHz 射频天线净空**：自动在 `.epcb2` 中写入 `REGION (PROHIBIT: COPPER/TRACK/VIA/FILL/PLANE)` 射频净空区，任何器件、走线或铺铜侵入即触发 `KF_DRC_RF_KEEPOUT` 并自动重排修复。
4. **严格区分离线验证与客户端复核**：本地校验通过格式规范、ERC、网表一致性和几何 DRC，但实际叠层阻抗、实时铺铜孤岛与 Gerber 最终签核必须在最新版嘉立创 EDA 专业版客户端中完成。
