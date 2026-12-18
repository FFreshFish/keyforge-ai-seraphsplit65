---
name: keyforge-ai
description: >-
  Full-stack AI hardware engineering Agent Skill for custom quad-mode wireless
  (USB-C 1kHz / BLE 5.0 / 2.4GHz ESP-NOW / WiFi WebUI+OTA) mechanical keyboards
  and companion wireless rotary controllers targeting JLCEDA Pro / EasyEDA Pro
  (嘉立创EDA专业版) native `.eprj3` folder projects and CLI workflows. Supports
  natural-language wish-to-PCB synthesis, rectangular DFM PCB + sculpted 3D
  enclosure co-design, incremental ECO, 4-class hardware fault self-healing,
  and `.epcb2` netlist-derived ESP32-S3 firmware header generation.
---

# KeyForge AI — 客制化多模无线键盘全栈 AI 硬件工程 Skill

> 赛事话题：`#嘉立创EDA AI生态热身赛` · 赛道：**AI Agent 赛道（独立 Agent Skill + Workflow + 多模型验证）**
> 兼容宿主：Google Antigravity / Claude Code / Codex / Trae / QoderWork / WorkBuddy / 嘉立创专用 Agent / 本地 Node.js CLI。

## 1. 适用场景与用户痛点
- **目标用户**：客制化机械键盘创客、硬件开发者、桌面外设工业设计师与嵌入式初学者。
- **核心痛点**：
  1. 四模无线键盘电路极易踩坑（ESP32-S3-N16R8 八线 PSRAM `IO35–37` 冲突、Strapping 脚误用、USB-C 漏 `5.1kΩ` CC 下拉、矩阵二极管反接、2.4GHz 板载天线净空区铜皮入侵）。
  2. 异形外观（如分体天使之翼、独立魔法棒旋钮）直接切异形 PCB 会大幅拉高拼板废料成本与折断风险，但改为「矩形低成本 PCB + 雕塑 3D 外壳」又极难手工保证键帽、卫星轴、定位板与外壳内仓 0.00mm 坐标对齐。
  3. 原理图改引脚后固件引脚表容易漂移，导致烧录后按键错乱或电源异常。

## 2. 端到端标准工作流（Workflow）
1. **自然语言意图解析与工程红线检查**：调用 `node keyforge/cli.js wish --prompt "<中文构想>" --out <dir>`（支持云端大模型 API / Agent 宿主 / 确定性规则回退三模），自动拦截非法引脚/超限矩阵约束并输出结构化规格。
2. **电路架构与 `.eprj3` 原生合成**：调用 `generate` / `generate-all` 输出符合嘉立创 EDA 专业版 v4.1.70+ 规范的目录化工程（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）、Cherry 2U/3U PCB 卫星轴开孔、四层哑光白沉金规则、JLCPCB BOM/CPL 及 `.epcb2` 网表同步的 C++ 引脚头文件。
3. **双引擎校验与闭环自愈**：执行自研 ERC/DRC（`eprj3-validator.js`）+ 官方 `easyeda-eprj3-skill/scripts/validate.js` 零错交叉核验；对存量工程支持 `eco-demo` 增量改版与 4 类致命故障自动修复。
4. **板壳 3D 协同建模**：调用 `python keyforge/cad/generate_angel_enclosure.py` 同源读取 `geometry_manifest.json`，输出 9 组可 3D 打印 / CNC 二进制 `.stl` / `.obj`、27,750 面多材质 PBR `.glb`、4 视角实测 3D 自检图与工程级中文 4 层叠层 PCB 蓝图。
5. **嘉立创 EDA 客户端联调**：执行 `eda-detect` 探测本机 `lceda-pro` / `easyeda-pro` CLI，客户端就绪后执行 `eda-sync` 自动拉起编辑器复核铺铜、绑定立创料号与导出 Gerber。

## 3. 核心命令速查
```bash
# 1. 一句话自然语言许愿式生成（自动支持云端模型 API 或本地确定性回退）
node keyforge/cli.js wish --prompt "帮我做一把少女天使之翼四模分体键盘，左右单大空格，独立魔法棒无线旋钮" --out outputs/wish-demo

# 2. 一键复现全部 3 大赛事标准案例（6 套 .eprj3 + 10 份 BOM/CPL + 4 份固件引脚头）
npm run generate:all

# 3. 单独生成旗舰案例 SeraphSplit-65（左翼 29 键 + 右翼 37 键 + 独立无线魔法棒 + 圣羽 2.4G 中枢）
npm run case1

# 4. 生成与 .epcb2 坐标完全锁死的 9 组 3D STL/OBJ、27.7k 面 PBR .glb、4 视角自检图与中文 PCB 蓝图
npm run cad:case1

# 5. 运行增量改版 (ECO) 与 4 类 7 项硬件故障注入—闭环自愈演示（Case 3）
npm run case3

# 6. 运行全套自动化验收测试（含官方 validate.js、STL/GLB、固件协议与异常约束拦截）
npm test

# 7. 探测本地嘉立创 EDA 专业版 CLI & 同步至客户端
npm run eda:detect
node keyforge/cli.js eda-sync --project outputs/case1-seraphsplit65/seraphsplit65-left

# 8. 运行多厂商大模型兼容性评测（支持 12 家主流厂商 + 本地 Ollama + Agent 宿主记录）
npm run eval:models
```

## 4. 不可违背的硬件红线与诚实边界
1. **ESP32-S3-WROOM-1-N16R8 安全引脚隔离**：严禁把 Octal PSRAM 专用脚（`IO35/IO36/IO37`）与关键 Strapping 脚（`IO0/IO3/IO45/IO46`）分配给按键矩阵；电池采样强制使用 `ADC1`（`IO1`，WiFi 开启时无冲突）。
2. **USB-C 规范**：强制配置 `CC1`/`CC2` 双 `5.1kΩ` 下拉电阻、`USBLC6-2SC6` 差分 ESD 及 `IO19(D-)/IO20(D+)` 极性核对。
3. **2.4GHz 射频净空区**：在 `.epcb2` 全层写入 `RF_ANT_KEEPOUT`（`PROHIBIT: COPPER/TRACK/VIA/FILL/PLANE`），严禁任何器件或走线穿越。
4. **验证边界诚实原则**：严禁伪造立创商城 `C` 编号（统一标为 `VERIFY_IN_LCSC_BY_MPN`），严禁将离线校验冒充嘉立创客户端实测或物理实机焊接测试；最终铺铜、立创料号绑定、Gerber 导出与 PlatformIO 实机烧录均明确标注为客户端/实机复核环节。
