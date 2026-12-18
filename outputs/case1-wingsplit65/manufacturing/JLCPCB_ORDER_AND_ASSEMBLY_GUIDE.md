# WingSplit-65 炸鸡翅四模分体机械键盘 — 嘉立创下单与实体装机指南

> 本指南用于把 KeyForge AI 生成的 `.eprj3` 工程、3D 外壳 STL 与四模固件，一步步落地为**可日常使用的真机成品**。

---

## 第一步：在嘉立创 EDA 专业版中复核并导出 Gerber（必做）

1. 下载并安装最新版 **嘉立创 EDA 专业版（v4.1.70+）**：`https://lceda.cn/page/download`
2. 启动桌面客户端，打开以下 3 个目录化 `.eprj3` 工程（或运行 `npm run eda:detect` 后用 CLI 桥接自动打开）：
   - 左翼主控板：`outputs/case1-wingsplit65/wingsplit65-left/wingsplit65-left.eprj3`
   - 右翼从控板：`outputs/case1-wingsplit65/wingsplit65-right/wingsplit65-right.eprj3`
   - 小鸡腿 2.4G 接收器：`outputs/case1-wingsplit65/wingsplit65-dongle/wingsplit65-dongle.eprj3`
3. 在客户端 PCB 界面执行三项最终投产前签核：
   - **布线与铺铜**：保留 `RF_ANT_KEEPOUT_L*` 禁止区域，在顶/底/内层执行完整铺铜与重建（Inner1 = GND，Inner2 = 3V3/VSYS），并补充剩余矩阵/RGB 走线或调用客户端自动布线。
   - **客户端原生 DRC**：点击「设计 → 检查 DRC」，确认 0 间距违例、USB 差分对（90Ω）与电源线宽符合嘉立创 4 层板工艺。
   - **导出制造文件**：导出 `Gerber`、`钻孔文件`、以及与本目录 `*_BOM.csv` / `*_CPL.csv` 核对无误的贴片坐标（注意：BOM 中 `LCSC Part #` 列标记为 `VERIFY_IN_LCSC_BY_MPN`，请在嘉立创 SMT 物料匹配界面按精确 `MPN` 型号一键匹配立创商城现货编号）。

---

## 第二步：嘉立创 PCB 打板与 SMT 推荐工艺

| 板卡 | 尺寸 (mm) | 层数 | 推荐阻焊颜色 & 表面工艺 | 备注 |
| :--- | :--- | :---: | :--- | :--- |
| **左翼 PCB (`wingsplit65-left`)** | `250.0 × 160.0` | 4 层 (1.6mm) | **哑光黑阻焊 + 沉金 ENIG**（严格镜像对称双翼） | 含 `ESP32-S3-WROOM-1-N16R8` + USB-C + TP4056 + 30 颗热插拔轴座 + 30 颗 RGB |
| **右翼 PCB (`wingsplit65-right`)** | `250.0 × 160.0` | 4 层 (1.6mm) | **哑光黑阻焊 + 沉金 ENIG**（严格镜像对称双翼） | 含 `ESP32-S3-WROOM-1-N16R8` + EC11 旋钮 + 38 颗热插拔轴座 + 38 颗 RGB |
| **小鸡腿 Dongle (`wingsplit65-dongle`)** | `56.7 × 28.9` | 4 层 (1.6mm) | **哑光黑阻焊 + 沉金 ENIG** | 极简 15 颗器件，USB-C 直插免驱 2.4G 接收器 |

> **SMT 省钱技巧**：`Kailh CPG151101S11` 热插拔轴座、JST-PH 2.0 电池座、0.96 寸 OLED 排针与 EC11 编码器可选择**手焊**，其余 0603 阻容、1N4148W 二极管、SK6812MINI-E、USB-C、USBLC6、TP4056、AP2112K-3.3 与 ESP32-S3 模组交给嘉立创单面/双面 SMT 一次贴齐。

---

## 第三步：嘉立创三维猴 3D 打印外壳清单

直接上传 `outputs/case1-wingsplit65/cad/` 目录下的 7 个二进制 `.stl` 文件：
1. `wingsplit65-left_bottom_case.stl` & `wingsplit65-left_top_shell.stl`（左炸鸡翅上下壳）
2. `wingsplit65-right_bottom_case.stl` & `wingsplit65-right_top_shell.stl`（右炸鸡翅上下壳）
3. `wingsplit65-dongle_drumstick_shell.stl`（迷你小鸡腿 2.4G 接收器壳）
   - **推荐材质**：9600 光敏树脂或尼龙 MJF（表面自带程序化酥脆面衣微浮雕，到手后喷一层金黄/焦糖哑光丙烯漆即可高度还原炸鸡翅质感！）。
4. `wingsplit65-left_switch_plate.stl` & `wingsplit65-right_switch_plate.stl`（1.5mm 轴体定位板）
   - **推荐材质**：FR4 沉金玻纤板、PC 磨砂板或 CNC 阳极香槟金铝合金。

---

## 第四步：外采组装散件清单

- **机械轴体**：68 颗标准 Cherry MX 兼容 5 脚轴（推荐线性麻将音轴，契合炸鸡酥脆主题）
- **键帽**：任意支持 65% 分裂空格（`2.25U` 左空格 + `2.75U` 右空格）的奶油/芝麻色 PBT 键帽套装
- **锂电池**：2 块 `3.7V 3000mAh` 带保护板聚合物锂电池（配 `JST-PH 2.0mm` 插头，实测确认红正黑负与 `J2` 极性一致！）
- **外设**：1 块 `0.96寸 SSD1306 I2C 4P OLED`（GND/VCC/SCL/SDA 线序）、1 颗 `EC11` 旋钮 + 滚花黄铜旋钮帽
- **紧固件**：M2.5×6mm 螺丝 8 颗、Poron 夹心棉/底棉与硅胶脚垫

---

## 第五步：编译并烧录四模固件

安装 VS Code + PlatformIO 后，在 `firmware/` 目录执行：

```bash
# 1. 插上左翼 USB-C（按住 BOOT 再按 RESET 进入下载模式）
pio run -e left_wing -t upload

# 2. 插上右翼 USB-C
pio run -e right_wing -t upload

# 3. 插上小鸡腿 2.4G 接收器 USB-C
pio run -e dongle_24g -t upload
```

### 四模快捷键一览
- `Fn + 1`：有线 USB-C 1000Hz NKRO 模式
- `Fn + 2` / `Fn + 3`：蓝牙 BLE 5.0 主机通道 1 / 2
- `Fn + 4`：2.4GHz 私有低延迟 ESP-NOW（直连小鸡腿 USB 接收器）
- `Fn + 5`：按需开启 **WiFi Studio**（手机/电脑连 `WingSplit65-CrispyWing` 访问 `http://192.168.4.1` 查看双翼电量、切换模式、无线 OTA 升级）
- `Fn + Q`：硬件级 P-MOSFET 切断/开启全键 RGB 供电（极致省电）
