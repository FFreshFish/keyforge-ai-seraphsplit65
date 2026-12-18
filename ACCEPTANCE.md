# KeyForge AI — 赛事目标验收表

> 赛事话题：`#嘉立创EDA AI生态热身赛`
> 赛道选择：**AI Agent 赛道**（独立 Agent Skill + Workflow + 多模型验证）
> 接入方式：直接读写嘉立创 EDA 专业版 `.eprj3` 目录化工程格式（`.eprj3` / `.esch2` / `.epcb2` / `.ecfg` / `.evar`）+ 嘉立创 EDA 专业版内置 CLI（`lceda-pro` / `easyeda-pro` v4.1.70+）桥接驱动。

## 一、核心目标与权重验收清单

| 编号 | 验收目标 | 权重 | 正常 / 异常验收标准 | 自动化核验命令 | 状态 |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **G1** | **嘉立创 `.eprj3` 原生工程生成与格式零错** | 20% | 生成的所有 `.eprj3` 工程完整包含索引、`.ecfg`、`.evar`、`.esch2`、`.epcb2`，并通过自研校验器及嘉立创官方 `easyeda-eprj3-skill/scripts/validate.js` 零 Error 校验。 | `npm test` | 已通过（5/5 零错零警告） |
| **G2** | **Case 1 旗舰成品：SeraphSplit-65 少女感天使之翼 65% 分体四模机械键盘 + 圣羽水晶 2.4G 接收器** | 25% | 一次输出 3 套可编辑哑光白沉金 `.eprj3` 工程（左天使翼 30 键 + OLED、右天使翼 38 键 + 玫瑰金 EC11、圣羽 2.4G Dongle）、4 羽瓣镜像对称板框 `BOARD_OUTLINE`、完整 68 键矩阵与四模电路、BOM/CPL 及高清蓝图（炸鸡翅旧版已备份至 `backup/crispy-wingsplit65`）。 | `npm run case1` | 已通过（左127/右152/圣羽15件，0错） |
| **G3** | **Case 2 轻量快速复现案例：CrispyPad-12 四模小键盘** | 10% | 输出 100mm×100mm 以内 12 键 + EC11 旋钮四模小键盘 `.eprj3` 工程，便于评委与社区用户在嘉立创免费打样复现，0 ERC / 0 DRC。 | `npm run case2` | 已通过（92×96mm，74件，0错） |
| **G4** | **Case 3 增量改版（ECO）与 4 类硬件异常自动修复闭环** | 15% | 在已有工程上增量追加 OLED 并升级 4 层板，锁定既有轴位；主动注入 ① USB-C 缺少 5.1kΩ CC 下拉、② 2.4GHz RF 天线净空区被侵犯、③ 矩阵二极管极性反接、④ GPIO 与 Octal PSRAM 冲突 4 类故障，校验器 100% 检出并由自愈引擎原地修复至 0 Error，输出量化 Diff 报告。 | `npm run case3` | 已通过（检出7错 → 修复至0错） |
| **G5** | **板壳 3D 结构协同（天使之翼多层羽片外壳 + 玫瑰金定位板 + 圣羽 Dongle 壳）** | 10% | 从 `geometry_manifest.json` 同源生成左右对称 4 羽瓣珠光白上下壳、1.5mm 玫瑰金轴体定位板、圣羽 Dongle 外壳的 7 份二进制 `STL`/`OBJ` 及多材质 PBR `.glb` 交互装配体。 | `npm run cad:case1` | 已通过（7份STL + 3.08MB PBR GLB，0退化） |
| **G6** | **网表同步四模嵌入式固件 + 协议单测** | 10% | 直接从 `.epcb2` 网表自动生成 `keyforge_pins_*.h`，配套完整的 ESP32-S3 USB-C / BLE 5.0 / ESP-NOW 2.4G / WiFi WebUI+OTA 分体固件源码，并通过宿主端矩阵扫描、CRC16 分体协议帧与四模切换状态机单测。 | `python firmware/tests/test_firmware_logic.py` | 已通过（逻辑与网表头校验全绿；待PIO实机编译） |
| **G7** | **嘉立创 EDA CLI 桥接检测 + 多模型验证框架 + 全过程动效演示视频** | 10% | 提供 `lceda-pro`/`easyeda-pro` CLI 自动探测与一键会话同步脚本、多厂商大模型统一评测 Harness、以及真实渲染产出的 1080p 30fps 全过程动效演示 MP4 视频。 | `npm run eda:detect && npm run eval:models` | 已通过（CLI桥接+多模型框架+1080p MP4就绪） |

## 二、验证边界声明（严格诚实原则）
- **本地离线已自动化实测**：`.eprj3` 语法与引用完整性（含官方 `validate.js` 交叉校验）、原理图 ERC、原理图↔PCB 网表逐脚一致、键盘领域 DRC（RF 净空区、USB-C CC、Strapping/PSRAM 脚位安全、器件间距与异形板框包含性）、3D STL 网格拓扑与尺寸、固件协议逻辑测试、Remotion 视频成片渲染。
- **需在用户安装嘉立创 EDA 专业版后复核**：本地打开 `.eprj3` 执行客户端原生铺铜填充、官方叠层阻抗复核及最终 Gerber 一键导出（通过 `node keyforge/cli.js eda-sync` 一键拉起）。
- **需线下物理打板后实测**：JLCPCB 打板/SMT 贴片、3D 打印外壳装配、轴体/电池焊接及上电射频吞吐量实测。
