# 嘉立创 EDA AI 驱动硬件开发工具生态热身赛 — 报名立项申报稿（可直接复制填报）

> 官网报名入口：`https://oshwhub.com/activities/ai-hardware-tool-ecosystem`（点击「报名立项」）
> 统一参赛话题：`#嘉立创EDA AI生态热身赛`

---

## 一、基础立项信息
- **项目名称**：`KeyForge AI` — 客制化多模无线机械键盘全栈 AI 硬件开发引擎（旗舰案例：SeraphSplit-65 天使之翼 + 独立无线魔法棒旋钮）
- **开源仓库**：`https://github.com/FFreshFish/keyforge-ai-seraphsplit65`
- **参赛赛道**：**AI Agent 赛道**（独立 Agent Skill + Workflow + 多模型验证）
- **对标选题灵感**：许愿式硬件开发 + AI 辅助工程改版（ECO）+ 板壳结构协同助手
- **开源协议**：MIT License

---

## 二、用户任务与真实痛点（为什么值得做）
- **目标用户**：客制化机械键盘创客、硬件开发者、桌面外设工业设计师及电子工程初学者。
- **核心任务**：用户只需用自然语言或轻量 JSON 规格描述客制化多模无线键盘（如分体配列、单/双空格、独立无线旋钮、OLED、四模通信等），Agent 即可端到端输出可直接导入嘉立创 EDA 专业版的 `.eprj3` 原理图与 PCB 工程、JLCPCB SMT 制造文件（BOM/CPL）、与 PCB 坐标零误差锁死的 3D 打印/CNC 外壳及定位板（STL/OBJ/GLB）、以及从 `.epcb2` 网表自动派生的 ESP32-S3 四模固件引脚表与源码。
- **解决的真实工程痛点**：
  1. **高频硬件踩坑**：ESP32-S3-N16R8 的八线 PSRAM 专用脚（`IO35–37`）与 Strapping 脚（`IO0/3/45/46`）极易被误用于矩阵；USB-C 漏 `5.1kΩ` CC 下拉导致 C-to-C 线无电；矩阵二极管反接；2.4GHz 天线净空区被铜线/器件侵入。
  2. **高成本异形板与板壳难对孔**：异形外观（如天使之翼、魔法棒）若直接切割异形 PCB 与定位板，打样废料率极高且易折断；改用「紧凑矩形 PCB/定位板 + 雕塑 3D 外壳」后，手工对齐键位、2U/3U 卫星轴、定位板与外壳内仓极易出错。
  3. **原理图、PCB 与固件三端漂移**：人工改板换引脚后固件未同步，导致焊接上电异常。

---

## 三、嘉立创 EDA CLI API / `.eprj3` 实质接入方式
1. **原生 `.eprj3` 目录化工程读写**：严格遵循官方 `easyeda/easyeda-eprj3-format` 与 `easyeda/easyeda-eprj3-skill` 规范，原生生成完整目录化工程（`<name>.eprj3`、`sch/Schematic1/Schematic1.ecfg`、`.evar`、`P1.esch2`、`pcb/PCB1.epcb2`），写入规范器件库、原理图连线与网络标签、PCB 板框、全层射频禁止区 `REGION (PROHIBIT)`、Cherry 2U/3U 卫星轴开孔、差分/电源/外设走线及 `D3_ATTRIBUTE` 哑光白沉金工艺属性。全部 6 套工程（12 份源文件）已实测通过 **嘉立创 EDA 专业版 `v4.1.128.eafc08c8` 原生 `lceda-pro format validate`** 与官方 `validate.js` 双重校验，**0 errors, 0 warnings**。
2. **嘉立创 EDA 专业版 CLI 桥接驱动**：内置 `keyforge/lib/eda-bridge.js`（对齐 `easyeda/easyeda-cli-skill`），支持自动探测本机 `lceda-pro` / `easyeda-pro` v4.1.70+ 客户端并执行 `doctor`、`open`、`invoke` 会话桥接，拉起客户端进行原生铺铜、立创商城料号绑定与 Gerber 签核导出。
3. **网表反向驱动嵌入式固件**：`keyforge/lib/firmware-gen.js` 直接解析生成的 `.epcb2` 中 `U1` 的 `PAD_NET` 记录反向生成 `firmware/include/keyforge_pins_*.h`，确保电路板与 C++ 固件引脚定义零漂移。

---

## 四、核心目标与权重验收表（合计 100%，满足 ≥80% 核验标准）
详见仓库根目录 `ACCEPTANCE.md`：
- **G1（20%）**：原生 `.eprj3` 工程生成并通过自研 ERC/DRC + 嘉立创官方 `validate.js` 零错零警告校验。
- **G2（25%）**：Case 1 旗舰四板成品 `SeraphSplit-65`（左翼 29 键单大空格+OLED、右翼 37 键单大空格无旋钮、独立无线魔法棒 `SeraphWand` EC11+6LED、圣羽 2.4G 四节点接收器；紧凑矩形 4 层白沉金 PCB + 2U/3U 卫星轴，333 颗器件）。
- **G3（10%）**：Case 2 轻量免费打样复现案例 `CrispyPad-12`（`92×96mm < 100×100mm`，12 键 + EC11 四模，74 颗器件）。
- **G4（15%）**：Case 3 增量工程改版（ECO）与 4 类 7 项致命硬件异常闭环自愈（12/12 轴位 0.00mm 漂移，7 错清零）。
- **G5（10%）**：板壳 3D 结构协同（9 组可打印/CNC 二进制 STL/OBJ + 27,750 面多材质 PBR `.glb` + 4 视角实测 3D 自检图）。
- **G6（10%）**：`.epcb2` 网表同步四节点四模固件 + 宿主端协议/CRC16/正交编码/引脚安全单测。
- **G7（10%）**：多厂商模型兼容评测框架（支持 12 家云端/本地模型适配器 + 已验证 `Google Antigravity` 宿主实测记录）+ 48 秒纯中文 1080p 全流程演示视频 + 自然语言 `wish` 异常拦截测试。

---

## 五、正常与异常场景验收样例（官方人工核验重点）
1. **正常场景 1（复杂旗舰多板协同）**：运行 `npm run case1 && npm run cad:case1`，输出 4 套独立矩形 `.eprj3` 工程（333 器件）、8 份 BOM/CPL、4 份网表同步引脚头、9 组 3D STL 与 `27,750` 面 PBR `.glb`，全部 0 ERC / 0 DRC 并通过官方 `validate.js`。
2. **正常场景 2（轻量百元内免费打样复现）**：运行 `npm run case2`，输出 `92×96mm` 12 键 + EC11 四模 `.eprj3`（74 器件），通过官方 `validate.js`。
3. **正常场景 3（一句话自然语言许愿生成）**：运行 `npm run wish`，将中文需求自动转为结构化规格并直出 4 套通过零错校验的 `.eprj3` 工程。
4. **异常场景 1（增量改板 + 4 类 7 项硬件故障闭环自愈）**：运行 `npm run case3`，在既有 12 键工程追加 OLED 与 4 层升级（锁死 12 颗轴体坐标），主动注入 ① Octal PSRAM `IO35` 引脚冲突、② USB-C 缺少 `5.1kΩ` CC 下拉、③ 矩阵二极管 D1–D3 反接、④ 退耦电容与 3V3 走线闯入 2.4GHz RF 天线净空区共 7 项错误；校验器 100% 检出后由自愈引擎原地修复至 **0 Error** 并再次通过官方 `validate.js`。
5. **异常场景 2（不合规自然语言需求安全拦截）**：向 `keyforge wish` 输入含「把 `IO35` 接到矩阵、去掉 USB-C `5.1k` CC 电阻、做 `12×12` 矩阵」的违规提示词，系统以退出码 `2` 精准拦截并返回 `KF_PLAN_FORBIDDEN_PSRAM`、`KF_PLAN_UNSAFE_USB_CC`、`KF_PLAN_MATRIX_EXCEEDS_SAFE_GPIO` 三项可执行中文纠偏建议，绝不产出危险电路。

---

## 六、对照「不予立项情形」自查声明
- **绝非静态单块 PCB 作品**：本项目交付的是可复用的全栈 AI 硬件工程工具链、Skill、Workflow、校验/自愈引擎与多模型评测框架，三套键盘工程仅为可复现验收样例。
- **绝非无实质接入的纯 Prompt 壳**：直接以代码级严格语法生成并双向解析 `.eprj3` / `.esch2` / `.epcb2` 并集成 `lceda-pro` CLI 桥接，全部工程经官方 `validate.js` 实测零错。
- **绝无虚假材料与编造料号**：BOM 料号诚实标注 `VERIFY_IN_LCSC_BY_MPN`，模型评测严格区分已实测通过宿主与未配置密钥的云厂商，清晰披露客户端铺铜/实机打板边界。
