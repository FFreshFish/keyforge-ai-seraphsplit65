# KeyForge AI — 赛事目标验收表

> 赛事话题：`#嘉立创EDA AI生态热身赛`
> 赛道选择：**AI Agent 赛道**（独立 Agent Skill + Workflow + 多模型验证）
> 接入方式：直接读写嘉立创 EDA 专业版 `.eprj3` 目录化工程格式（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）+ 嘉立创 EDA 专业版内置 CLI（`lceda-pro` / `easyeda-pro` v4.1.70+）桥接驱动。

## 一、核心目标与权重验收清单

| 编号 | 验收目标 | 权重 | 正常 / 异常验收标准 | 自动化核验命令 | 状态 |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **G1** | **嘉立创 `.eprj3` 原生工程生成与格式零错** | 20% | 生成的所有 `.eprj3` 工程完整包含索引、`.ecfg`、`.evar`、`.esch2`、`.epcb2`，并通过自研校验器、嘉立创官方 `easyeda-eprj3-skill/scripts/validate.js` 及真机 **嘉立创 EDA 专业版 `v4.1.128.eafc08c8` 原生 `lceda-pro format validate`** 零 Error / 零 Warning 校验。 | `npm test` | 已通过（6/6 工程、12/12 源文件真机原生校验 0错0警） |
| **G2** | **Case 1 旗舰成品：SeraphSplit-65 天使之翼分体键盘 + 独立无线魔法棒旋钮 + 圣羽 2.4G 接收器** | 25% | 一次输出 4 套紧凑倒角矩形哑光白沉金 `.eprj3` 工程（左翼 29 键单大空格 + OLED、右翼 37 键单大空格无旋钮、含 5 组 Cherry 2U/3U 卫星轴开孔与全外设布线、独立无线魔法棒 EC11+6LED 星环板、圣羽四节点 2.4G Dongle），BOM/CPL 与工程级 4 层叠层中文蓝图全自动输出（炸鸡翅旧版已备份至 `backup/crispy-wingsplit65`）。 | `npm run case1` | 已通过（左126/右148/魔法棒44/圣羽15件，0错） |
| **G3** | **Case 2 轻量快速复现案例：CrispyPad-12 四模小键盘** | 10% | 输出 100mm×100mm 以内 12 键 + EC11 旋钮四模小键盘 `.eprj3` 工程，便于评委与社区用户在嘉立创免费打样复现，0 ERC / 0 DRC。 | `npm run case2` | 已通过（92×96mm，74件，0错） |
| **G4** | **Case 3 增量改版（ECO）与 4 类硬件异常自动修复闭环** | 15% | 在已有工程上增量追加 OLED 并升级 4 层板，锁定既有轴位；主动注入 ① USB-C 缺少 5.1kΩ CC 下拉、② 2.4GHz RF 天线净空区被侵犯、③ 矩阵二极管极性反接、④ GPIO 与 Octal PSRAM 冲突 4 类故障，校验器 100% 检出并由自愈引擎原地修复至 0 Error，输出量化 Diff 报告。 | `npm run case3` | 已通过（检出7错 → 修复至0错） |
| **G5** | **板壳 3D 结构协同（矩形内胆定位板 × 精雕多层羽翼 & 12 棱柱魔法棒外壳）** | 10% | 从 `geometry_manifest.json` 同源生成左右对称 4 羽瓣浮雕珠光白上下壳（内置矩形板仓）、1.5mm 紧凑矩形玫瑰金定位板、12 棱柱独立魔法棒权杖壳与 36 齿星环旋钮帽、圣羽 Dongle 外壳共 9 份二进制 `STL`/`OBJ`（16,954 面）及 27,750 面多材质 PBR `.glb` 与 4 视角自检图。 | `npm run cad:case1` | 已通过（9份STL + 27.7k面PBR GLB，0退化） |
| **G6** | **网表同步四节点四模嵌入式固件 + 协议单测** | 10% | 直接从 `.epcb2` 网表自动生成 4 份 `keyforge_pins_*.h`（含 `keyforge_pins_wand.h`），配套完整的 ESP32-S3 四节点固件源码（`main_wing.cpp` / `main_wand.cpp` / `main_dongle.cpp`），并通过宿主端协议帧、CRC16 与 EC11 正交解码单测。 | `python firmware/tests/test_firmware_logic.py` | 已通过（4节点逻辑与网表头校验全绿；待PIO实机编译） |
| **G7** | **嘉立创 EDA CLI 桥接检测 + 多模型验证框架 + 纯中文 48s 导演精修动效片** | 10% | 提供 `lceda-pro`/`easyeda-pro` CLI 自动探测与一键会话同步脚本、多厂商大模型统一评测 Harness、以及真实渲染产出的 48 秒 7 幕 1080p 30fps 纯中文导演精修动效 MP4 视频（含实测 3D 网格实时动态组装幕）。 | `npm run eda:detect && npm run eval:models` | 已通过（CLI桥接+多模型框架+48s纯中文MP4就绪） |

## 二、验证边界声明（严格诚实原则）
- **本地已自动化实测（含真机原生 CLI 格式校验）**：6 套 `.eprj3` 全部通过 **嘉立创 EDA 专业版 `v4.1.128.eafc08c8` 原生 `lceda-pro format validate`（12/12 源文件 0 Error / 0 Warning）**、官方 `validate.js` 交叉校验、原理图 ERC、原理图↔PCB 网表逐脚一致、键盘领域 DRC（RF 净空区、USB-C CC、Strapping/PSRAM 脚位安全、器件间距与矩形板框包含性）、9 组 3D STL 网格拓扑与尺寸、4 节点固件协议逻辑测试、48s 纯中文 1080p 视频成片渲染与逐幕抽帧核查。
- **需打开嘉立创 EDA 专业版 GUI 会话后复核**：本地启动嘉立创 EDA 专业版窗口后，通过 `node keyforge/cli.js eda-sync` 拉起会话执行客户端原生铺铜填充、立创商城真实 `C` 编号绑定、官方叠层阻抗复核及最终 Gerber 一键导出。
- **需线下物理打板后实测**：JLCPCB 矩形四层白沉金打板/SMT 贴片、3D 打印天使之翼与魔法棒外壳装配、PlatformIO 固件烧录及上电四节点无线射频实测。
