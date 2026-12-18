# KeyForge AI × SeraphSplit-65：天使之翼分体四模键盘全栈 AI 硬件开发引擎

> `#嘉立创EDA AI生态热身赛`
> **参赛赛道**：AI Agent 赛道（独立 Agent Skill + Workflow + 多模型验证）
> **EDA 接入方式**：原生读写嘉立创 EDA 专业版 `.eprj3` 目录化工程（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）+ 嘉立创 EDA 专业版内置 CLI（`lceda-pro` / `easyeda-pro` v4.1.70+）桥接驱动。
> *注：上一代「炸鸡翅造型 WingSplit-65」已完整备份于 Git 分支 `backup/crispy-wingsplit65`、标签 `v1-crispy-wingsplit65` 及目录 [`backups/v1-crispy-wingsplit65/`](backups/v1-crispy-wingsplit65/)。*

![SeraphSplit-65 Angel Wings CMF Hero](outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg)
> *上图为 SeraphSplit-65 天使之翼 CMF 工业设计棚拍渲染；真实多材质 3D 装配体（[SeraphSplit65_AngelWings.glb](outputs/case1-seraphsplit65/cad/SeraphSplit65_AngelWings.glb) / 7 份 STL）与嘉立创原生 `.eprj3` 工程见下文。*

---

## 一、旗舰成品：SeraphSplit-65 少女感天使之翼分体四模机械键盘

- **雕塑美学与 CMF**：严格**左右镜像对称**的 4 羽瓣多层天使之翼轮廓（`259.94 × 164.98 mm` 双翼同模），**珠光釉白陶瓷外甲 × 拉丝玫瑰金羽脉镶边 × 底层半透乳白水晶副羽导光片（樱粉渐变冰蓝柔光光晕）**，配云朵白 / 樱花粉 / 磨砂冰晶三色微凹球帽，以及正中呼应的**珠光玫瑰金欧泊宝石圣羽 2.4G USB 接收器**。
- **哑光雪白 + 沉金 ENIG 4 层 PCB**：
  - **左天使翼（Master，30 键 + 0.96" 曲框 OLED）**：`259.94 × 164.98 mm`，127 颗器件，左翼尖嵌入玫瑰金框星辉波形 OLED。
  - **右天使翼（Slave，38 键 + 玫瑰金光环 EC11 旋钮）**：`259.94 × 164.98 mm`，152 颗器件，右翼尖对称嵌入 CNC 玫瑰金滚花旋钮。
  - **圣羽水晶 2.4G 接收器（Dongle）**：`64.02 × 25.07 mm`，15 颗器件，USB-C 免驱 1000Hz HID。
- **单主控原生四模（`ESP32-S3-WROOM-1-N16R8`）**：有线 USB-C 1000Hz NKRO + 蓝牙 BLE 5.0 三主机 + 2.4GHz 加密 CRC16 **ESP-NOW** 三节点分体直连 + 按需唤醒 WiFi Web 改键与 OTA。

![SeraphSplit-65 Snow-White ENIG PCB Blueprint](outputs/case1-seraphsplit65/previews/pcb_angel_wings_hd.png)

![SeraphSplit-65 Angel Wing Exploded Stackup](outputs/case1-seraphsplit65/cad/studio_angel_exploded.jpg)

![SeraphSplit-65 Angel Wing Macro Craft](outputs/case1-seraphsplit65/cad/studio_angel_macro.jpg)

---

## 二、一键复现命令与 3 大赛事测试案例

```bash
# 1. 一键生成全部 3 个可运行测试案例（含 5 份原生 .eprj3、BOM/CPL 及网表同步固件头文件）
npm run generate:all

# 2. 生成 SeraphSplit-65 天使之翼 7 份 3D 打印 STL/OBJ、多材质 PBR .glb 及白金 PCB 蓝图
npm run cad:case1

# 3. 运行全套自动化验收测试（.eprj3 格式校验 + ERC/DRC + 嘉立创官方 validate.js + STL/GLB + 固件单测）
npm test

# 4. 探测本地嘉立创 EDA 专业版 CLI & 运行多厂商模型评测框架
npm run eda:detect
npm run eval:models

# 5. 一键渲染 42 秒 1080p 天使之翼动效发布大片（含竖琴电子配乐）
python video/render_angel_video.py --out video/out/KeyForge_SeraphSplit65_AngelWings.mp4
```

| 案例 | 运行命令 | 核心产物 | 验收结果 |
| :--- | :--- | :--- | :--- |
| **Case 1：SeraphSplit-65 天使之翼旗舰成品** | `npm run case1 && npm run cad:case1` | 3 份白金 `.eprj3`（左 127 / 右 152 / 圣羽 Dongle 15 件）、6 份 BOM/CPL、7 份 STL + `3.08 MB` PBR `.glb`、3 份 `.epcb2` 网表同步固件头文件 | 自研 ERC/DRC **0 Error**；官方 `validate.js` **0 errors, 0 warnings** |
| **Case 2：CrispyPad-12 轻量复现小键盘** | `npm run case2` | `92×96mm`（`<100×100mm` 免费打样级）12 键 + EC11 四模 `.eprj3`（74 件） | 自研 ERC/DRC **0 Error**；官方 `validate.js` **0 errors, 0 warnings** |
| **Case 3：增量 ECO 改版 + 4 类硬件故障自愈** | `npm run case3` | 追加 OLED + 升级 4 层板（12/12 轴位零偏移）→ 注入 4 类致命故障触发 7 项错误 → 自动修复闭环 | 7 项注入错误 100% 检出并原地自愈至 **0 Error**，通过官方 `validate.js` |

![Case 3 ECO and Self-Healing](outputs/case3-eco-fault-heal/render_drc_before_after.png)

---

## 三、全过程动效视频与文档入口

- **天使之翼 42s 1080p 动效成片**：[KeyForge_SeraphSplit65_AngelWings.mp4](video/out/KeyForge_SeraphSplit65_AngelWings.mp4)（立体声空灵竖琴配乐 + 6 幕柔滑叠化）
- **交互式 3D PBR 装配体**：[SeraphSplit65_AngelWings.glb](outputs/case1-seraphsplit65/cad/SeraphSplit65_AngelWings.glb)
- **嘉立创下单与真机装机手册**：[JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md](outputs/case1-seraphsplit65/manufacturing/JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md)
- **赛事目标验收表**：[ACCEPTANCE.md](ACCEPTANCE.md)
- **炸鸡翅旧版完整备份**：`backups/v1-crispy-wingsplit65/` & Git `backup/crispy-wingsplit65` / `v1-crispy-wingsplit65`

`#嘉立创EDA AI生态热身赛`
