# SeraphSplit-65 天使之翼分体四模机械键盘 — 嘉立创下单与实体装机指南

> 珠光釉白 × 玫瑰金羽脉 × 哑光白沉金 PCB × 樱粉/冰蓝光晕羽尖

---

## 第一步：在嘉立创 EDA 专业版中复核并导出 Gerber

1. 安装最新版 **嘉立创 EDA 专业版（v4.1.70+）**：`https://lceda.cn/page/download`
2. 打开以下 3 份四羽瓣天使之翼 `.eprj3` 工程：
   - 左天使翼主控板：`outputs/case1-seraphsplit65/seraphsplit65-left/seraphsplit65-left.eprj3`
   - 右天使翼从控板：`outputs/case1-seraphsplit65/seraphsplit65-right/seraphsplit65-right.eprj3`
   - 圣羽水晶 2.4G 接收器：`outputs/case1-seraphsplit65/seraphsplit65-dongle/seraphsplit65-dongle.eprj3`
3. 在客户端完成铺铜（保留 `RF_ANT_KEEPOUT_L*` 禁止区）、客户端原生 DRC 及 Gerber 导出，并在嘉立创 SMT 匹配界面按 `BOM.csv` 中的 `MPN` 一键绑定立创商城料号。

---

## 第二步：嘉立创 PCB 打板与 SMT 推荐工艺（雪白沉金美学）

| 板卡 | 尺寸 (mm) | 层数 | 推荐阻焊 & 表面工艺 | 备注 |
| :--- | :--- | :---: | :--- | :--- |
| **左天使翼 (`seraphsplit65-left`)** | `259.94 × 164.98` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG**（纯净白金质感） | `ESP32-S3-WROOM-1-N16R8` + 0.96" OLED + 30 键热插拔 RGB |
| **右天使翼 (`seraphsplit65-right`)** | `259.94 × 164.98` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG**（严格镜像对称） | `ESP32-S3-WROOM-1-N16R8` + 玫瑰金 EC11 + 38 键热插拔 RGB |
| **圣羽 Dongle (`seraphsplit65-dongle`)** | `64.02 × 25.07` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG** | 15 颗器件，USB-C 直插免驱 2.4G 接收器 |

---

## 第三步：嘉立创三维猴 3D 打印 / CNC 外壳与定位板

直接上传 `outputs/case1-seraphsplit65/cad/` 中的 7 份二进制 `.stl`：
- **上下羽翼外壳 & 圣羽接收器壳**：推荐使用 **8001/9600 哑光白树脂 / 珍珠珠光喷涂**，搭配 **半透磨砂光敏树脂（UTR-8100 透明喷磨砂）** 制作底层副羽导光片，可完美透出樱粉渐变冰蓝的底灯柔光；
- **1.5mm 轴体定位板**：推荐使用 **CNC 玫瑰金阳极铝合金** 或 **白色沉金 FR4**；
- **外采件**：68 颗轻压力少女感线性轴 + 云朵白/樱花粉/半透雾面冰晶球帽 + 玫瑰金滚花旋钮帽 + 2 块 `3.7V 3000mAh` JST-PH 锂电池 + `0.96"` 暖白/双色 OLED。

---

## 第四步：编译烧录四模固件（PlatformIO）

```bash
cd firmware
pio run -e left_wing  -t upload
pio run -e right_wing -t upload
pio run -e dongle_24g -t upload
```
- `Fn + 1`：有线 USB-C 1000Hz · `Fn + 2/3`：蓝牙 BLE 5.0 · `Fn + 4`：2.4G 圣羽接收器 · `Fn + 5`：按需开启 WiFi Web 改键与 OTA · `Fn + Q`：硬件级 P-MOSFET 切断/开启 RGB。
