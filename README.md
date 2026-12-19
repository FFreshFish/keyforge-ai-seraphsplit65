# KeyForge AI × SeraphSplit-65：天使之翼分体四模键盘 & 独立无线魔法棒旋钮全栈 AI 硬件开发引擎

> `#嘉立创EDA AI生态热身赛`
> **参赛赛道**：AI Agent 赛道（独立 Agent Skill + Workflow + 多模型验证）
> **EDA 接入方式**：原生读写嘉立创 EDA 专业版 `.eprj3` 目录化工程（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）+ 嘉立创 EDA 专业版内置 CLI（`lceda-pro` / `easyeda-pro` v4.1.70+）桥接驱动。
> **开源协议**：[MIT License](LICENSE) · **Agent Skill 规范**：[SKILL.md](SKILL.md)
> *注：上一代「炸鸡翅造型 WingSplit-65」已完整备份于 Git 分支 `backup/crispy-wingsplit65`、标签 `v1-crispy-wingsplit65` 及本地目录 `backups/v1-crispy-wingsplit65/`。*

![SeraphSplit-65 Angel Wings + Magic Wand CMF Hero](outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg)
> *上图为 SeraphSplit-65 天使之翼 + 独立魔法棒旋钮 CMF 工业设计棚拍概念图；真实多材质 3D 装配体（[SeraphSplit65_AngelWings.glb](outputs/case1-seraphsplit65/cad/SeraphSplit65_AngelWings.glb) / 9 份二进制 STL / 4 视角实测自检图）与嘉立创原生 `.eprj3` 工程见下文。*

---

## 一、使用场景与解决的真实工程痛点

- **目标用户**：客制化机械键盘创客、硬件开发者、桌面外设工业设计师及电子工程初学者。
- **解决的三大核心痛点**：
  1. **ESP32-S3 四模键盘电路高发陷阱**：自动隔离八线 Octal PSRAM 专用脚（`IO35–37`）与 Strapping 启动脚（`IO0/3/45/46`），强制校验 USB-C 双 `5.1kΩ` CC 下拉、矩阵二极管极性与全层 2.4GHz 射频天线净空区（`RF_ANT_KEEPOUT`）。
  2. **异形外观高打样成本与板壳难对孔**：采用**「紧凑矩形 PCB / 矩形定位板 + 雕塑 3D 外壳」DFM 分离方案**——PCB 与 1.5mm 定位板无异形翅膀废料、内置 Cherry 2U/3U 卫星轴开孔；仅 3D 外壳雕琢天使羽翼与独立魔法棒，底壳内仓、M2.5 定位柱与 `.epcb2` 坐标 100% 同源锁死。
  3. **原理图改板与嵌入式固件漂移**：由 `firmware-gen.js` 直接读取生成的 `.epcb2` 中 `U1` 的 `PAD_NET` 记录反向生成 4 份 C++ 引脚头文件，杜绝改脚漏改代码。

---

## 二、旗舰成品：SeraphSplit-65 天使之翼 + 独立无线魔法棒旋钮

- **左翼矩形主板（Master，29 键单大空格 + 0.96" OLED）**：`156 × 126 mm`（外壳包络 `259.94 × 164.98 mm`），126 颗器件（含 2U/3U Cherry PCB 卫星轴开孔），底排合并为单颗连续 `3.25u` 蛋白石大空格，顶眉嵌入烟熏玻璃星辉 OLED。
- **右翼矩形主板（Slave，37 键单大空格，彻底剥离机身旋钮）**：`190 × 126 mm`（外壳包络 `259.94 × 164.98 mm`），148 颗器件（含 2U/3U Cherry PCB 卫星轴开孔），底排合并为单颗连续 `3.75u` 蛋白石大空格，顶眉改为平面拉丝玫瑰金五星象饰徽与左翼完美对称。
- **独立无线魔法棒旋钮（`seraphsplit65-wand`）**：`30 × 148 mm` 纤薄矩形主板（外壳包络 `92 × 168 mm`），独立 `ESP32-S3-WROOM-1-N16R8` + 顶冠 `EC11` 编码器 + 6 颗 `SK6812MINI-E` 魔法光环 + 锂电/USB-C；12 棱柱珠光白权杖柄 + 36 齿玫瑰金滚花星环旋钮 + 多切面蛋白石按压宝石，长按切换音量 / 画笔 / 时间轴 / 亮度四模式。
- **圣羽水晶 2.4G 四节点接收器（`seraphsplit65-dongle`）**：`48 × 18 mm` 迷你矩形板，15 颗器件，汇合左翼、右翼与魔法棒无线数据直出 1000Hz 免驱 USB HID。
- **单主控原生四模（`ESP32-S3-WROOM-1-N16R8`）**：有线 USB-C 1000Hz NKRO + 蓝牙 BLE 5.0 三主机 + 2.4GHz 加密 CRC16 **ESP-NOW** 四节点星型直连 + 按需唤醒 WiFi Web 改键与 OTA。

![SeraphSplit-65 4-Board Snow-White ENIG PCB Blueprint](outputs/case1-seraphsplit65/previews/pcb_angel_wings_hd.png)

![SeraphSplit-65 3D CAD 4-Angle Mesh Inspection Sheet](outputs/case1-seraphsplit65/cad/cad_3d_inspection_sheet.png)

![SeraphSplit-65 Rectangular PCB Inside Angel Wing Exploded Stackup](outputs/case1-seraphsplit65/cad/studio_angel_exploded.jpg)

![SeraphWand Standalone Magic Wand Rotary Knob Macro](outputs/case1-seraphsplit65/cad/studio_angel_macro.jpg)

---

## 三、环境安装与一键复现步骤

### 3.1 环境要求
- **必装（核心 `.eprj3` 生成、校验与单测）**：`Node.js >= 18`（零第三方 npm 依赖，开箱即跑）、`Python >= 3.10`（需 `numpy`、`pillow` 用于 3D CAD / 蓝图 / 视频渲染）。
- **可选（实机客户端联调与固件烧录）**：[嘉立创 EDA 专业版 v4.1.70+](https://lceda.cn/page/download)、`PlatformIO`、`FFmpeg`（重新渲染宣传片用）。

```bash
# 1. 克隆仓库并安装 Python 轻量绘图依赖（Node.js 端零外部依赖）
git clone https://github.com/FFreshFish/keyforge-ai-seraphsplit65.git
cd keyforge-ai-seraphsplit65
pip install numpy pillow

# 2. 一键运行全部 8 项自动化验收测试（涵盖 3 大标准案例 + 自然语言许愿正常/异常测试 + STL/GLB + 固件单测）
npm test
```

### 3.2 分步运行命令与各案例预期结果

| 测试案例 / 场景 | 运行命令 | 核心产物 | 预期验证结果 |
| :--- | :--- | :--- | :--- |
| **Case 1：SeraphSplit-65 天使之翼 + 独立魔法棒旋钮（正常 · 复杂旗舰）** | `npm run case1 && npm run cad:case1` | 4 套矩形白沉金 `.eprj3`（左 126 / 右 148 / 魔法棒 44 / 圣羽 15 件，含 5 组 2U/3U 卫星轴）、8 份 BOM/CPL、9 份精雕 STL（`16,954` 面）+ `27,750` 面 PBR `.glb` + 4 视角 3D 自检图 + 4 份固件引脚头 | 退出码 `0`；自研 ERC/DRC **0 Error**；官方 `validate.js` **0 errors, 0 warnings** |
| **Case 2：CrispyPad-12 轻量复现小键盘（正常 · 免费打样级）** | `npm run case2` | `92×96mm`（`<100×100mm`）12 键 + EC11 四模 `.eprj3`（74 件）+ BOM/CPL | 退出码 `0`；自研 ERC/DRC **0 Error**；官方 `validate.js` **0 errors, 0 warnings** |
| **Case 3：增量 ECO 改版 + 4 类硬件故障闭环自愈（异常恢复）** | `npm run case3` | 既有 12 键工程追加 OLED + 升级 4 层板（12/12 轴位 `0.00mm` 漂移）→ 注入 4 类 7 项致命故障 → 自愈引擎闭环修复 | 退出码 `0`；7 项注入错误 100% 检出并原地自愈至 **0 Error**，通过官方 `validate.js` |
| **Case 4：自然语言「许愿式」生成与违规硬件约束拦截（正常 + 异常）** | `npm run wish` | 自动解析中文需求为 `planned_spec.json` 并直出 4 套零错 `.eprj3`；对违规提示词（`IO35` 接矩阵 / 删 `5.1k` CC / `12×12` 超限矩阵）以退出码 `2` 拦截并返回 3 项中文纠偏诊断 | 正常提示词退出码 `0`（4 板全过）；违规提示词退出码 `2`（精确拦截 3 项红线） |

![Case 3 ECO and Self-Healing](outputs/case3-eco-fault-heal/render_drc_before_after.png)

```bash
# 探测本地嘉立创 EDA 专业版 CLI & 同步打开工程
npm run eda:detect
node keyforge/cli.js eda-sync --project outputs/case1-seraphsplit65/seraphsplit65-left

# 运行 12 厂商模型兼容评测（输出 outputs/model-eval-report.json）
npm run eval:models

# 一键重渲 48 秒 7 幕纯中文 1080p 导演精修版动效大片
python video/render_angel_video.py --out video/out/KeyForge_SeraphSplit65_AngelWings.mp4
```

---

## 四、模型接入、兼容性记录与现有限制（诚实边界）

- **模型接入方式**：支持 **Agent 宿主**（`Google Antigravity` / `Claude Code` / `Codex` / `Trae` / 嘉立创专用 Agent 加载 [`SKILL.md`](SKILL.md)）、**11 家云端模型 API** 与 **本地 Ollama**。
- **已验证厂商记录**：详见 [`docs/MODEL_COMPATIBILITY.md`](docs/MODEL_COMPATIBILITY.md) 与实时评测 JSON [`outputs/model-eval-report.json`](outputs/model-eval-report.json)（已记录 `Google Antigravity` 宿主实测通过全部 3 大基准样例与 8 步验收；云端 API 厂商未配置密钥时诚实标注 `SKIPPED_NO_API_KEY`，配置环境变量即可一键实测并追加多厂商兼容性加分）。
- **现有限制与验证边界**：
  - 本机已通过 **嘉立创 EDA 专业版 `v4.1.128.eafc08c8` 原生 CLI `format validate`**（12/12 份 `.esch2`/`.epcb2` 全部 **0 Error / 0 Warning**）以及 `easyeda-eprj3-skill/scripts/validate.js`、自研 ERC/DRC、9 组 3D STL / PBR `.glb` 拓扑校验、4 节点固件协议/CRC16/正交解码/网表引脚安全单测与自然语言异常拦截（存证见 [`outputs/repro-logs/acceptance_run.log`](outputs/repro-logs/acceptance_run.log)）。
  - BOM 中的立创商城料号统一保留 `VERIFY_IN_LCSC_BY_MPN` 占位（绝不杜撰 `C` 编号）；最终客户端实时铺铜、立创料号一键绑定与 Gerber 导出在打开嘉立创 EDA 专业版后运行 `node keyforge/cli.js eda-sync` 即可完成，固件 `.bin` 烧录与实机射频联调需 **PlatformIO** 与实体打样硬件。

---

## 五、全套评审与参赛材料索引

- **48 秒纯中文 1080p 演示大片**：[`video/out/KeyForge_SeraphSplit65_AngelWings.mp4`](video/out/KeyForge_SeraphSplit65_AngelWings.mp4)
- **交互式 3D PBR 装配体 & 4 视角自检图**：[`SeraphSplit65_AngelWings.glb`](outputs/case1-seraphsplit65/cad/SeraphSplit65_AngelWings.glb) / [`cad_3d_inspection_sheet.png`](outputs/case1-seraphsplit65/cad/cad_3d_inspection_sheet.png)
- **目标验收表（G1–G7 权重清单）**：[`ACCEPTANCE.md`](ACCEPTANCE.md)
- **AI Agent Skill 定义**：[`SKILL.md`](SKILL.md)
- **报名立项一键填报稿**：[`docs/PROPOSAL_SUBMISSION.md`](docs/PROPOSAL_SUBMISSION.md)
- **模型兼容报告与复现命令**：[`docs/MODEL_COMPATIBILITY.md`](docs/MODEL_COMPATIBILITY.md)
- **视频发布文案与全民传播素材**：[`docs/VIDEO_PUBLISH_KIT.md`](docs/VIDEO_PUBLISH_KIT.md)
- **报名前 CLI 热身与最终交稿 5 步清单**：[`docs/CLI_WARMUP_GUIDE.md`](docs/CLI_WARMUP_GUIDE.md) / [`docs/SUBMISSION_CHECKLIST.md`](docs/SUBMISSION_CHECKLIST.md)
- **嘉立创下单与真机装机手册**：[`JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md`](outputs/case1-seraphsplit65/manufacturing/JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md)

`#嘉立创EDA AI生态热身赛`
