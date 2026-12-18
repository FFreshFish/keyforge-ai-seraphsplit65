# KeyForge AI × WingSplit-65：客制化多模无线机械键盘全栈 AI 硬件开发引擎

> `#嘉立创EDA AI生态热身赛`
> **参赛赛道**：AI Agent 赛道（独立 Agent Skill + Workflow + 多模型验证）
> **EDA 接入方式**：原生读写嘉立创 EDA 专业版 `.eprj3` 目录化工程（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）+ 嘉立创 EDA 专业版内置 CLI（`lceda-pro` / `easyeda-pro` v4.1.70+）桥接驱动。

![WingSplit-65 CMF Studio Hero](outputs/case1-wingsplit65/cad/studio_cmf_hero.jpg)
> *上图为 WingSplit-65 工业设计 CMF 视觉渲染（Studio Concept Render）；实测可投产 3D 装配体（[WingSplit65_FullAssembly.glb](outputs/case1-wingsplit65/cad/WingSplit65_FullAssembly.glb) / 7 份 STL）及嘉立创 `.eprj3` 工程见下文。*

---

## 一、项目定位与解决的核心工程问题

客制化无线机械键盘是开源硬件社区最活跃的细分场景之一，但从想法到可投产真机存在五道极高门槛：
1. **异形板框与精密轴距约束**：任意有机造型（如本项目的**炸鸡翅分体 65% 造型**）必须严守 `19.05mm` Cherry MX 键距与最小板边安全距；
2. **主控引脚暗坑**：`ESP32-S3-WROOM-1-N16R8` 若误将矩阵接到内部 Octal PSRAM 脚（`IO35/36/37`）或 Strapping 脚（`IO0/3/45/46`），或把电池采样放到 WiFi 冲突的 `ADC2`，会导致整板打样直接报废；
3. **射频与接口规范**：USB-C 漏掉双 `5.1kΩ` CC 下拉电阻会导致 C-to-C 线无法供电；2.4GHz 天线下方未设置 `PROHIBIT` 净空区会彻底毁掉蓝牙/WiFi/2.4G 通信距离；
4. **板壳与固件脱节**：PCB 改一毫米，3D 外壳开孔与嵌入式引脚头文件就会错位返工。

**KeyForge AI** 打通了「**自然语言/规格 JSON → 异形板框与安全引脚求解 → 嘉立创原生 `.eprj3` 原理图与 PCB 生成 → 增量 ECO 与故障自愈闭环 → 同源 3D 外壳 STL/OBJ → 网表同步四模固件**」的全链路自动化。

![PCB Blueprint](outputs/case1-wingsplit65/previews/pcb_dual_wings_hd.png)

---

## 二、旗舰实测成品：WingSplit-65 酥脆双翼四模分体机械键盘

- **外观形态**：左右**严格镜像对称**人体工学 65%（总计 **68 键**标准键帽兼容）+ **黄金飞翼酥脆炸鸡翅轮廓**（`250.0 × 160.0 mm` 双翼同模对称）+ 香槟金外框倒角与暖琥珀底灯缝 + **白骨迷你小鸡腿 2.4G USB 接收器**。
- **左翼（Master，30 键 + 0.96" OLED）**：`250.0 × 160.0 mm`，4 层哑光黑沉金板，127 颗器件，左翼尖嵌入式烟熏玻璃 OLED 实时显示四模状态与双翼电量。
- **右翼（Slave，38 键 + EC11 金属旋钮）**：`250.0 × 160.0 mm`，4 层哑光黑沉金板，152 颗器件，右翼尖对称嵌入式滚花香槟金旋钮支持音量/滚动与静音按压。
- **单主控原生四模架构（`ESP32-S3-WROOM-1-N16R8`）**：
  - **有线 USB-C**：原生 USB OTG 1000Hz NKRO + `USBLC6-2SC6` ESD + 双 `5.1kΩ` CC 下拉
  - **蓝牙 BLE 5.0**：NimBLE 多主机三通道切换
  - **2.4GHz 私有无线**：32 字节 CRC16-CCITT 校验 **ESP-NOW** 三节点组网（右翼 → 左翼合并 → 小鸡腿 USB 接收器免驱 1000Hz HID）
  - **WiFi Studio**：按需唤醒 SoftAP Web 改键/电量仪表盘与无线 OTA 升级（日常关闭 WiFi + `SI2301` P-MOSFET 切断 RGB 静态漏电）

![Exploded CMF Stackup](outputs/case1-wingsplit65/cad/studio_cmf_exploded.jpg)

![Macro CMF Craft](outputs/case1-wingsplit65/cad/studio_cmf_macro.jpg)

---

## 三、快速安装与复现运行

### 环境依赖
- **Node.js** `>= 18`（零第三方 npm 运行依赖，核心工具链纯标准库即可秒级运行）
- **Python 3.10+**（含 `numpy`、`Pillow`，用于参数化 3D STL/OBJ 生成、固件逻辑单测与动效渲染）
- **嘉立创 EDA 专业版 v4.1.70+**（用于打开生成的 `.eprj3`、执行客户端原生铺铜/DRC 与 Gerber 导出，下载地址：`https://lceda.cn/page/download`）
- **FFmpeg**（用于视频合成编码）

### 一键命令
```bash
# 1. 一键生成全部 3 个可运行测试案例（含 .eprj3、BOM/CPL、SVG 预览及网表同步固件引脚头文件）
npm run generate:all

# 2. 生成 Case 1 炸鸡翅双翼 + 小鸡腿 2.4G 接收器的 7 份 3D 可打印 STL/OBJ 与 1080p 渲染图
npm run cad:case1

# 3. 运行全套自动化验收测试（含 .eprj3 格式校验、ERC/DRC、官方 validate.js 交叉验证、STL 二进制校验及固件协议单测）
npm test

# 4. 检测本机嘉立创 EDA 专业版 CLI（安装客户端后可用 eda-sync 直接驱动会话）
npm run eda:detect

# 5. 运行多模型厂商兼容性评测 Harness（配置对应 API Key 即可实测各厂商）
npm run eval:models

# 6. 一键渲染 40 秒 1080p 全过程动效演示视频（含 3D 实时旋转爆炸动画与合成配乐）
python video/render_motion_video.py --out video/out/KeyForge_WingSplit65_Showcase.mp4
```

---

## 四、至少 3 个可运行测试案例与预期验收结果

| 案例 | 运行命令 | 生成产物 | 预期与实测验收结果 |
| :--- | :--- | :--- | :--- |
| **Case 1：WingSplit-65 旗舰四模分体炸鸡翅键盘 + 小鸡腿 Dongle** | `npm run case1 && npm run cad:case1` | 3 套 `.eprj3`（左翼 127 件 / 右翼 152 件 / Dongle 15 件）、6 份 BOM/CPL、7 份 STL/OBJ、3 份 `.epcb2` 网表同步固件引脚头 | KeyForge ERC/DRC **0 Error**；嘉立创官方 `validate.js` **0 errors, 0 warnings**；7 份 STL **0 退化三角面** |
| **Case 2：CrispyPad-12 轻量复现四模小键盘** | `npm run case2` | `92×96mm`（`<100×100mm` 免费打样级）`.eprj3`（74 件，12 键 + EC11 + RGB + 四模）及 BOM/CPL | KeyForge ERC/DRC **0 Error**；嘉立创官方 `validate.js` **0 errors, 0 warnings** |
| **Case 3：增量 ECO 改版 + 4 类硬件致命故障自愈闭环** | `npm run case3` | Stage 1 ECO（追加 OLED + 升级 4 层板，12/12 既有轴位 100% 锁定）→ Stage 2 故障注入 → Stage 3 自愈 `.eprj3` + `eco_repair_report.json` | Stage 2 精准捕获 **7 项注入错误**（USB-C CC 缺失、RF 净空区器件与走线违规、二极管 D1-D3 反接、IO35 Octal PSRAM 冲突）；Stage 3 自动修复至 **0 Error** 并通过官方 `validate.js` |

![Case 3 ECO and Self-Healing](outputs/case3-eco-fault-heal/render_drc_before_after.png)

---

## 五、全过程动效演示视频与多模型兼容性验证

- **全过程动效视频**：[KeyForge_WingSplit65_Showcase.mp4](video/out/KeyForge_WingSplit65_Showcase.mp4)（1920×1080 30fps H.264 + AAC 合成配乐，另附完整 Remotion TypeScript 工程于 [video/src/KeyForgeShowcase.tsx](video/src/KeyForgeShowcase.tsx)）。
- **多模型评测框架**：[keyforge/lib/model-eval.js](keyforge/lib/model-eval.js) 覆盖 Google Gemini / Anthropic Claude / OpenAI GPT / DeepSeek / Alibaba Qwen / Moonshot Kimi / Zhipu GLM 统一基准测试集，严格区分实测 `PASS_LIVE` 与未配置密钥 `SKIPPED_NO_API_KEY`，绝不虚构跑分。
- **目标验收表**：详见 [ACCEPTANCE.md](ACCEPTANCE.md)。
- **嘉立创下单与真机组装手册**：详见 [JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md](outputs/case1-wingsplit65/manufacturing/JLCPCB_ORDER_AND_ASSEMBLY_GUIDE.md)。

---

## 六、验证边界诚实声明

- **已本地自动化实测通过**：全部 5 份 `.eprj3` 工程经 KeyForge 校验器与嘉立创官方 `validate.js` 交叉验证 0 Error / 0 Warning；7 份二进制 STL 网格完整无退化；ESP-NOW CRC16 分体协议、EC11 正交解码及网表引脚头文件全部单测通过；1080p 过程动效视频真实渲染完成。
- **待客户端联调签核**：因当前开发机尚未安装嘉立创 EDA 专业版客户端，客户端实时铺铜填充、官方叠层阻抗复核与最终 Gerber 导出需在安装 `lceda-pro v4.1.70+` 后运行 `npm run eda:detect` 与 `node keyforge/cli.js eda-sync` 完成。
- **待线下物理打板实测**：PCB 打样/SMT、3D 打印外壳装配、PlatformIO 烧录及真机无线吞吐测试需按装机手册完成物理组装后实测。

`#嘉立创EDA AI生态热身赛`
