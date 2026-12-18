# KeyForge AI × SeraphSplit-65：天使之翼分体四模键盘 & 独立无线魔法棒旋钮全栈 AI 硬件开发引擎

> `#嘉立创EDA AI生态热身赛`
> **参赛赛道**：AI Agent 赛道（独立 Agent Skill + Workflow + 多模型验证）
> **EDA 接入方式**：原生读写嘉立创 EDA 专业版 `.eprj3` 目录化工程（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）+ 嘉立创 EDA 专业版内置 CLI（`lceda-pro` / `easyeda-pro` v4.1.70+）桥接驱动。
> *注：上一代「炸鸡翅造型 WingSplit-65」已完整备份于 Git 分支 `backup/crispy-wingsplit65`、标签 `v1-crispy-wingsplit65` 及目录 [`backups/v1-crispy-wingsplit65/`](backups/v1-crispy-wingsplit65/)。*

![SeraphSplit-65 Angel Wings + Magic Wand CMF Hero](outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg)
> *上图为 SeraphSplit-65 天使之翼 + 独立魔法棒旋钮 CMF 工业设计棚拍渲染；真实多材质 3D 装配体（[SeraphSplit65_AngelWings.glb](outputs/case1-seraphsplit65/cad/SeraphSplit65_AngelWings.glb) / 9 份 STL）与嘉立创原生 `.eprj3` 工程见下文。*

---

## 一、旗舰成品：SeraphSplit-65 少女天使之翼四模键盘 + 独立无线魔法棒旋钮

- **雕塑外壳 × 矩形内胆 DFM 分离设计**：
  - **PCB 与 1.5mm 定位板采用紧凑倒角矩形**，无需异形翅膀切割，大幅降低嘉立创打样与 CNC 废料成本、提升结构强度；
  - **仅 3D 外壳模型独立雕琢**严格左右镜像对称的 4 羽瓣珠光釉白天使之翼（`259.94 × 164.98 mm`）、独立天使羽翼星环魔法棒（`92 × 168 mm`）与圣羽 2.4G 接收器（`66 × 24 mm`），底壳内含精确矩形板仓与 M2.5 定位柱。
- **左右单大空格 + 独立无线魔法棒旋钮（SeraphWand）**：
  - **左翼矩形主板（Master，29 键单大空格 + 0.96" OLED）**：`156 × 126 mm`，126 颗器件（含 2U/3U Cherry PCB 卫星轴开孔），底排合并为单颗连续 `3.25u` 蛋白石大空格，顶眉嵌入烟熏玻璃星辉 OLED。
  - **右翼矩形主板（Slave，37 键单大空格，彻底剥离机身旋钮）**：`190 × 126 mm`，148 颗器件（含 2U/3U Cherry PCB 卫星轴开孔），底排合并为单颗连续 `3.75u` 蛋白石大空格，顶眉改以平面拉丝玫瑰金五星象饰徽与左翼完美对称。
  - **独立无线魔法棒旋钮（`seraphsplit65-wand`）**：`30 × 148 mm` 纤薄矩形主板，内置独立 `ESP32-S3-WROOM-1-N16R8` + 顶冠 `EC11` 旋转编码器 + 6 颗 `SK6812MINI-E` 魔法光环 + 锂电/USB-C 充放电系统；12 棱柱珠光白权杖柄 + 36 齿玫瑰金滚花星环旋钮 + 多切面蛋白石按压宝石，长按切换音量 / 画笔 / 时间轴 / 亮度四模式。
  - **圣羽水晶 2.4G 四节点接收器（`seraphsplit65-dongle`）**：`48 × 18 mm` 迷你矩形板，15 颗器件，同时汇合左翼、右翼与魔法棒无线数据直出 1000Hz 免驱 USB HID。
- **单主控原生四模（`ESP32-S3-WROOM-1-N16R8`）**：有线 USB-C 1000Hz NKRO + 蓝牙 BLE 5.0 三主机 + 2.4GHz 加密 CRC16 **ESP-NOW** 四节点星型直连 + 按需唤醒 WiFi Web 改键与 OTA。

![SeraphSplit-65 4-Board Snow-White ENIG PCB Blueprint](outputs/case1-seraphsplit65/previews/pcb_angel_wings_hd.png)

![SeraphSplit-65 3D CAD 4-Angle Mesh Inspection Sheet](outputs/case1-seraphsplit65/cad/cad_3d_inspection_sheet.png)

![SeraphSplit-65 Rectangular PCB Inside Angel Wing Exploded Stackup](outputs/case1-seraphsplit65/cad/studio_angel_exploded.jpg)

![SeraphWand Standalone Magic Wand Rotary Knob Macro](outputs/case1-seraphsplit65/cad/studio_angel_macro.jpg)

---

## 二、一键复现命令与 3 大赛事测试案例

```bash
# 1. 一键生成全部 3 个可运行测试案例（含 6 份原生 .eprj3、10 份 BOM/CPL 及 4 份网表同步固件头文件）
npm run generate:all

# 2. 生成 SeraphSplit-65 天使之翼 + 独立魔法棒 9 份 3D 打印 STL/OBJ、多材质 PBR .glb 及中文四板 PCB 蓝图
npm run cad:case1

# 3. 运行全套自动化验收测试（6 套 .eprj3 格式校验 + ERC/DRC + 官方 validate.js + 9 STL/GLB + 4 节点固件单测）
npm test

# 4. 探测本地嘉立创 EDA 专业版 CLI & 运行多厂商模型评测框架
npm run eda:detect
npm run eval:models

# 5. 一键渲染 48 秒 7 幕纯中文 1080p 导演精修版动效介绍大片（含 27.7k 面 3D 工程网格实时动态装配）
python video/render_angel_video.py --out video/out/KeyForge_SeraphSplit65_AngelWings.mp4
```

| 案例 | 运行命令 | 核心产物 | 验收结果 |
| :--- | :--- | :--- | :--- |
| **Case 1：SeraphSplit-65 天使之翼 + 独立魔法棒旋钮** | `npm run case1 && npm run cad:case1` | 4 份紧凑矩形白沉金 `.eprj3`（左 126 / 右 148 / 魔法棒 44 / 圣羽 15 件，含 5 组 2U/3U 卫星轴）、8 份 BOM/CPL、9 份精雕 STL（16,954 面）+ `27,750` 面 PBR `.glb` + 4 视角 3D 自检图、4 份网表同步固件头 | 自研 ERC/DRC **0 Error**；官方 `validate.js` **0 errors, 0 warnings** |
| **Case 2：CrispyPad-12 轻量复现小键盘** | `npm run case2` | `92×96mm`（`<100×100mm` 免费打样级）12 键 + EC11 四模 `.eprj3`（74 件） | 自研 ERC/DRC **0 Error**；官方 `validate.js` **0 errors, 0 warnings** |
| **Case 3：增量 ECO 改版 + 4 类硬件故障自愈** | `npm run case3` | 追加 OLED + 升级 4 层板（12/12 轴位零偏移）→ 注入 4 类致命故障触发 7 项错误 → 自动修复闭环 | 7 项注入错误 100% 检出并原地自愈至 **0 Error**，通过官方 `validate.js` |

![Case 3 ECO and Self-Healing](outputs/case3-eco-fault-heal/render_drc_before_after.png)

---

## 三、全中文过程动效视频与文档入口

- **纯中文 48s 7 幕导演精修版 1080p 动效成片**：[KeyForge_SeraphSplit65_AngelWings.mp4](video/out/KeyForge_SeraphSplit65_AngelWings.mp4)（思源黑体全中文 + 27.7k 面 3D 工程网格实时动态装配 + 多抽头混响天籁竖琴配乐）
- **交互式 3D PBR 装配体 & 4 视角自检图**：[SeraphSplit65_AngelWings.glb](outputs/case1-seraphsplit65/cad/SeraphSplit65_AngelWings.glb) / [cad_3d_inspection_sheet.png](outputs/case1-seraphsplit65/cad/cad_3d_inspection_sheet.png)
- **嘉立创下单与真机装机手册**：[JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md](outputs/case1-seraphsplit65/manufacturing/JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md)
- **赛事目标验收表**：[ACCEPTANCE.md](ACCEPTANCE.md)
- **炸鸡翅旧版完整备份**：`backups/v1-crispy-wingsplit65/` & Git `backup/crispy-wingsplit65` / `v1-crispy-wingsplit65`

`#嘉立创EDA AI生态热身赛`
