# SeraphSplit-65 天使之翼分体四模机械键盘 & 独立魔法棒无线旋钮 — 嘉立创下单与实体装机指南

> 紧凑矩形白沉金 PCB / 矩形玫瑰金定位板（降本增韧） × 珠光釉白雕塑天使之翼与独立无线魔法棒外壳

---

## 第一步：在嘉立创 EDA 专业版中复核并导出 Gerber

1. 安装最新版 **嘉立创 EDA 专业版（v4.1.70+）**：`https://lceda.cn/page/download`
2. 打开以下 **4 份紧凑矩形 `.eprj3` 工程**（零异形板框废料，易于标准拼板与 SMT 贴片）：
   - 左翼主板：`outputs/case1-seraphsplit65/seraphsplit65-left/seraphsplit65-left.eprj3`
   - 右翼主板：`outputs/case1-seraphsplit65/seraphsplit65-right/seraphsplit65-right.eprj3`
   - 独立无线魔法棒旋钮主板：`outputs/case1-seraphsplit65/seraphsplit65-wand/seraphsplit65-wand.eprj3`
   - 圣羽 2.4G 四节点接收器主板：`outputs/case1-seraphsplit65/seraphsplit65-dongle/seraphsplit65-dongle.eprj3`
3. 在客户端完成铺铜（保留 `RF_ANT_KEEPOUT_L*` 禁止区）、客户端原生 DRC 及 Gerber 导出，并在嘉立创 SMT 匹配界面按 `BOM.csv` 中的 `MPN` 一键绑定立创商城料号。

---

## 第二步：嘉立创 PCB 打板与 SMT 推荐工艺（紧凑矩形降本方案）

| 板卡 | 矩形 PCB 尺寸 (mm) | 外壳包络 (mm) | 层数 | 推荐阻焊 & 表面工艺 | 核心配置 |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **左翼主板 (`seraphsplit65-left`)** | `156.0 × 126.0` | `259.94 × 164.98` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG** | `ESP32-S3-N16R8` + 0.96" OLED + 29 键（含 3.25u 单大空格） |
| **右翼主板 (`seraphsplit65-right`)** | `190.0 × 126.0` | `259.94 × 164.98` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG** | `ESP32-S3-N16R8` + 37 键（含 3.75u 单大空格，无旋钮） |
| **独立魔法棒 (`seraphsplit65-wand`)** | `30.0 × 148.0` | `92.0 × 168.0` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG** | `ESP32-S3-N16R8` + EC11 编码器 + 6 颗 SK6812 星环灯 + 锂电/USB-C |
| **圣羽 Dongle (`seraphsplit65-dongle`)** | `48.0 × 18.0` | `66.0 × 24.0` | 4 层 (1.6mm) | **哑光白阻焊 + 沉金 ENIG** | 15 颗器件，USB-C 免驱 1000Hz 四节点 2.4G 中枢 |

---

## 第三步：嘉立创三维猴 3D 打印 / CNC 外壳与矩形定位板

直接上传 `outputs/case1-seraphsplit65/cad/` 中的 **9 份二进制 `.stl`**：
- **雕塑天使之翼上下壳、魔法棒权杖壳 & 圣羽接收器壳**：推荐使用 **8001/9600 哑光白树脂 + 珍珠珠光喷涂**，羽尖副羽导光片使用 **半透磨砂光敏树脂（UTR-8100）** 透出樱粉/冰蓝柔光；底壳内自带精确矩形内仓与 M2.5 定位柱，矩形 PCB 直接落座锁固；
- **1.5mm 紧凑矩形轴体定位板（左右各 1 块）**：纯倒角矩形无异形翅膀废边，CNC **玫瑰金阳极铝合金** 或 **白沉金 FR4** 加工成本大幅降低；
- **魔法棒星环旋钮帽 (`seraphsplit65-wand_star_dial.stl`)**：推荐 **CNC 玫瑰金阳极铝合金** 搭配中心蛋白石/半透树脂按压键帽；
- **外采件**：66 颗轻压力少女感线性轴 + 云朵白/樱花粉/半透蛋白石单大空格键帽 + 2 块键盘 `3.7V 3000mAh` + 1 块魔法棒长条 `3.7V 600mAh` JST-PH 锂电池 + `0.96"` OLED。

---

## 第四步：编译烧录四节点固件（PlatformIO）

```bash
cd firmware
pio run -e left_wing  -t upload
pio run -e right_wing -t upload
pio run -e magic_wand -t upload
pio run -e dongle_24g -t upload
```
- `Fn + 1`：有线 USB-C 1000Hz · `Fn + 2/3`：蓝牙 BLE 5.0 · `Fn + 4`：2.4G 圣羽四节点组网 · `Fn + 5`：按需开启 WiFi Web 改键与 OTA · 魔法棒中心蛋白石按键短按播放/暂停、长按 0.6s 切换 **音量（樱粉）/ 画笔缩放（冰蓝）/ 时间轴（香槟金）/ 氛围亮度（星紫）** 四种魔杖模式。
