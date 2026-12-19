# 项目演示视频发布文案包 & 配套活动「全民传播有礼」发帖素材

> 成片路径：[`video/out/KeyForge_SeraphSplit65_AngelWings.mp4`](../video/out/KeyForge_SeraphSplit65_AngelWings.mp4)（48 秒 · `1920×1080 @ 30fps` · H.264 + 立体声 AAC）
> 推荐封面图：[`outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg`](../outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg)（无水印 16:9 棚拍主图）

---

## 一、B 站 / 抖音 / 小红书 / 嘉立创开源广场发布标题（任选一条）
1. **【B 站极客向】** `我让 AI 全自动设计了一把「天使之翼」四模分体键盘 + 独立魔法棒无线旋钮！直出嘉立创 .eprj3 + 3D 打印外壳 + 固件 #嘉立创EDA AI生态热身赛`
2. **【简洁发布向】** `KeyForge AI × 天使之翼：一句话直出嘉立创 4 板矩形白沉金 PCB、27.7k 面 3D 外壳与四模固件 #嘉立创EDA AI生态热身赛`

---

## 二、视频简介（已强制包含官网必填话题，直接复制粘贴）

```text
#嘉立创EDA AI生态热身赛

这是我参加「嘉立创 EDA AI 驱动硬件开发工具生态热身赛（AI Agent 赛道）」的全栈开源作品 —— KeyForge AI。

【使用场景与解决痛点】
面向客制化机械键盘创客与硬件开发者，解决三大痛点：
1. 四模无线键盘极易踩坑（ESP32-S3-N16R8 八线 PSRAM IO35-37 冲突、USB-C 漏 5.1kΩ CC 电阻、二极管反接、2.4GHz 天线净空区被侵犯）；
2. 异形外观直接切异形 PCB 成本高且易折断，改用矩形内胆+雕塑外壳又难对齐键孔与卫星轴；
3. 原理图改引脚后固件容易漂移。

【旗舰成果：SeraphSplit-65 天使之翼 + 独立无线魔法棒旋钮】
- 四块紧凑倒角矩形 4 层哑光白沉金 PCB（左翼 29 键单大空格 + OLED、右翼 37 键单大空格无旋钮、独立无线魔法棒旋钮 EC11+6 珠光环、圣羽 2.4G 四节点接收器），含 5 组 Cherry 2U/3U 卫星轴开孔，全部通过嘉立创官方 validate.js 0 错误 0 警告校验；
- 仅 3D 外壳雕琢珠光白天使之翼与 12 棱柱魔法棒权杖，同源输出 9 组可 3D 打印/CNC 二进制 STL 与 27,750 面多材质 PBR .glb；
- 单颗 ESP32-S3 原生四模（USB-C 1000Hz / 蓝牙 5.0 / 2.4GHz ESP-NOW 四节点 / WiFi 网页改键+OTA），从 .epcb2 网表自动生成 4 份 C++ 引脚头文件。

【视频时间轴】
00:00 轻盈启幕：目标用户痛点、天使之翼键盘与独立魔法棒全景
00:06 魔法棒微距精工 × AI 自动生成 4 板 .eprj3 与官方 validate.js 零错校验
00:13 工程级四板矩形 PCB 蓝图（含 2U/3U 卫星轴与 4 层白沉金叠层）+ 2.4G 四节点流光组网
00:20 异常与条件变化处理：Case 3 增量改版 ECO 与 4 类 7 项硬件致命故障 AI 闭环自愈
00:27 矩形内胆内嵌雕塑羽翼与魔法棒 3D 爆炸结构拆解
00:34 实测 27,750 三角面 3D 工程网格（.glb/.stl）实时环绕与动态锁合装配演示
00:41 四模无线全景、立项目标 G1–G7 达成情况、现有限制与一键复现命令

【现有限制与开源复现】
- 本地已完成 6 套 .eprj3 官方格式/ERC/DRC 零错校验、9 组 STL/GLB 校验、4 节点固件协议单测与异常约束拦截；最终铺铜、立创料号绑定与 Gerber 导出需在最新版嘉立创 EDA 专业版客户端中完成，固件烧录需 PlatformIO。
- 开源仓库地址：https://github.com/FFreshFish/keyforge-ai-seraphsplit65
- 一键复现命令：git clone https://github.com/FFreshFish/keyforge-ai-seraphsplit65.git && cd keyforge-ai-seraphsplit65 && npm test
```

---

## 三、配套活动「全民传播有礼」顺手领券文案（可领 50 元 PCB 彩色券 / 冲 ¥2,000 京东 E 卡）
活动入口：`https://oshwhub.com/activities/ai-hardware-tool-ecosystem/share`

```text
参加了嘉立创 EDA 的 #嘉立创EDA AI生态热身赛！用自己写的 KeyForge AI 硬件开发 Agent，直接从一句话需求做出了「SeraphSplit-65 天使之翼四模分体机械键盘 + 独立无线魔法棒旋钮」全套嘉立创 .eprj3 工程、9 组 3D 打印外壳 STL、27.7k 面交互模型和四节点 ESP32-S3 固件！PCB 和定位板特意做成低成本紧凑矩形，只有外壳做天使翅膀和魔法棒造型，全部通过官方 validate.js 零错校验，开源代码已上传 GitHub 欢迎各位大佬一起玩！
```
