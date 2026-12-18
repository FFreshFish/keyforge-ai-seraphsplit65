# 报名前必做：嘉立创 EDA 专业版 CLI 热身与联调指南

> 对应官网参赛流程第一步 **「测试 CLI（报名前必做）」**。

---

## 一、安装与开启最新版嘉立创 EDA 专业版（v4.1.70+）
1. 访问官网下载并安装最新版客户端：`https://lceda.cn/page/download`
2. 启动 **嘉立创 EDA 专业版** 并登录本人嘉立创账号，保持客户端处于运行状态。

---

## 二、执行官网指定的报名前练习提示词
把以下官网原版练习提示词发给你的 AI Agent（支持 Google Antigravity / Claude Code / Codex / Trae 等，配合官方 `https://github.com/easyeda/easyeda-cli-skill`）：

```text
请先安装并使用嘉立创EDA CLI Skill，做一块锂电池供电的 555 呼吸灯板，要能 Type-C 充电。
```

---

## 三、一键联调 KeyForge AI 与本地嘉立创 EDA 专业版
安装好嘉立创 EDA 专业版后，在本仓库根目录运行：

```bash
# 1. 自动探测本地 lceda-pro / easyeda-pro CLI 版本与会话能力
npm run eda:detect

# 2. 自动打开 SeraphSplit-65 四块矩形主板并执行客户端实时桥接脚本
node keyforge/cli.js eda-sync --project outputs/case1-seraphsplit65/seraphsplit65-left
node keyforge/cli.js eda-sync --project outputs/case1-seraphsplit65/seraphsplit65-right
node keyforge/cli.js eda-sync --project outputs/case1-seraphsplit65/seraphsplit65-wand
node keyforge/cli.js eda-sync --project outputs/case1-seraphsplit65/seraphsplit65-dongle
```

3. 在嘉立创 EDA 专业版客户端内完成以下实机签核动作：
   - 对 4 块矩形主板执行全板铺铜（工程已内置 `RF_ANT_KEEPOUT_L1/L2/L15/L16` 禁止区，铺铜会自动避让天线）；
   - 按 `outputs/case1-seraphsplit65/manufacturing/*_BOM.csv` 中的 `MPN` 在立创商城绑定真实 `C` 料号；
   - 运行客户端原生 DRC 后一键导出 Gerber 与 SMT 贴片文件下单打样。
