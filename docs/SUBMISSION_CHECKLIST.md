# 嘉立创 EDA AI 驱动硬件开发工具生态热身赛 — 最终交稿操作清单

> 截止时间：`2027年2月12日` · 官网入口：`https://oshwhub.com/activities/ai-hardware-tool-ecosystem`
> 本地全部代码、工程、3D 模型、验收测试、纯中文演示视频与申报文案已 100% 准备完毕；以下仅余 **5 项必须由你本人账号操作的外部步骤**。

---

## 本地已 100% 自动验收完成的交付清单
- [x] **开源协议**：[`LICENSE`](../LICENSE)（MIT）
- [x] **AI Agent Skill 规范**：[`SKILL.md`](../SKILL.md)
- [x] **中文 README（含 `#嘉立创EDA AI生态热身赛`、安装步骤、命令与预期输出）**：[`README.md`](../README.md)
- [x] **带权重目标验收表（G1–G7 合计 100%）**：[`ACCEPTANCE.md`](../ACCEPTANCE.md)
- [x] **真实连续 Git Commit 开发记录**：本地仓库已积累 14+ 条按开发阶段演进的真实 Commit
- [x] **≥3 个可运行测试案例（实为 4 项：Case 1 四板旗舰 + Case 2 免费打样小键盘 + Case 3 ECO 与 7 错自愈 + 自然语言 `wish` 正常与异常拦截）**：`npm test` 一键全绿（退出码 `0`）
- [x] **模型接入与兼容性验证报告（含 Google Antigravity 宿主实测记录 + 12 家厂商适配器）**：[`docs/MODEL_COMPATIBILITY.md`](MODEL_COMPATIBILITY.md) & [`outputs/model-eval-report.json`](../outputs/model-eval-report.json)
- [x] **实测运行存证日志**：[`outputs/repro-logs/acceptance_run.log`](../outputs/repro-logs/acceptance_run.log)
- [x] **48 秒 7 幕纯中文 1080p 项目演示视频**：[`video/out/KeyForge_SeraphSplit65_AngelWings.mp4`](../video/out/KeyForge_SeraphSplit65_AngelWings.mp4)
- [x] **一键可复制立项申报稿 & 视频发布文案包**：[`docs/PROPOSAL_SUBMISSION.md`](PROPOSAL_SUBMISSION.md) & [`docs/VIDEO_PUBLISH_KIT.md`](VIDEO_PUBLISH_KIT.md)

---

## 你本人只需完成的 5 个外部操作步骤

### 步骤 1：报名前必做（安装嘉立创 EDA 专业版并测试 CLI）
- 按 [`docs/CLI_WARMUP_GUIDE.md`](CLI_WARMUP_GUIDE.md) 安装打开最新版嘉立创 EDA 专业版（`https://lceda.cn/page/download`），跑完官方 555 呼吸灯热身提示词并可执行 `npm run eda:detect` 确认本机联调就绪。

### 步骤 2：在 GitHub 新建公开仓库并推送全部连续 Commit
1. 登录 GitHub，新建一个 **Public（公开）** 空仓库（例如 `keyforge-ai-seraphsplit65`，不要勾选初始化 README / LICENSE，以免冲突）。
2. 在 `f:\AI\PCB` 目录执行：
   ```bash
   git remote add origin https://github.com/<你的GitHub用户名>/keyforge-ai-seraphsplit65.git
   git branch -M main
   git push -u origin main
   git push origin backup/crispy-wingsplit65 --tags
   ```
   > 确认评审期间仓库保持 **Public** 可公开访问，GitHub 上能清晰看到全部连续 Commit 历史。

### 步骤 3：上传 48 秒纯中文演示视频（B 站 / 抖音 / 开源广场任选）
1. 上传 [`video/out/KeyForge_SeraphSplit65_AngelWings.mp4`](../video/out/KeyForge_SeraphSplit65_AngelWings.mp4)，封面可选 [`outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg`](../outputs/case1-seraphsplit65/cad/studio_angel_hero.jpg)。
2. 标题与简介直接从 [`docs/VIDEO_PUBLISH_KIT.md`](VIDEO_PUBLISH_KIT.md) 复制（确保完整保留 **`#嘉立创EDA AI生态热身赛`**，并将简介中的 `<REPO_URL>` 替换为步骤 2 的 GitHub 地址）。

### 步骤 4：登录官网「报名立项」→「提交作品」
1. 打开 `https://oshwhub.com/activities/ai-hardware-tool-ecosystem`，用**本人嘉立创账号**点击「报名立项」（选择 **AI Agent 赛道**）。
2. 表单内容直接从 [`docs/PROPOSAL_SUBMISSION.md`](PROPOSAL_SUBMISSION.md) 复制填入。
3. 立项通过后，在官网「提交作品」填入：
   - **GitHub 公开仓库地址**（步骤 2）
   - **项目演示视频链接**（步骤 3）

### 步骤 5（可选 · 冲刺最高兼容性加分 & 领 50 元彩券）
- **叠加多厂商模型兼容性加分**：如果你手头有 DeepSeek / 通义千问 / Kimi / 智谱 / 豆包 / Gemini / Claude / OpenAI 等任意 API Key，在 PowerShell 中填入后跑一行：
  ```powershell
  $env:DEEPSEEK_API_KEY="sk-..."; $env:DASHSCOPE_API_KEY="sk-..."; npm run eval:models
  git add outputs/model-eval-report.json && git commit -m "chore(eval): record multi-vendor live API benchmark pass" && git push
  ```
- **参与配套活动「全民传播有礼」**：前往 `https://oshwhub.com/activities/ai-hardware-tool-ecosystem/share`，用 [`docs/VIDEO_PUBLISH_KIT.md`](VIDEO_PUBLISH_KIT.md) 第三节现成文案分享赛事，可领 50 元 PCB 彩色券并参与最高 ¥2,000 京东 E 卡评奖。
