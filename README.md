# 🧠 AI 降智预警器 · AI Degradation Monitor

![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Python 3](https://img.shields.io/badge/python-3.x-blue.svg)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)
![Agent Skill](https://img.shields.io/badge/agent-skill-purple.svg)

**中文** | [English](#english)

![仪表盘预览](assets/preview.svg)

▶ **[在线体验仪表盘](https://cheng123760.github.io/ai-degradation-monitor/)**（示例数据，可拖滑杆）· [评分依据](docs/SCORING.md)

一个给 AI agent 用的 skill：评估当前对话的上下文负担与回答质量下降风险，百分制打分，自动输出带半圆形仪表盘的 HTML 报告和一键交接备忘录。

> 分数是自定义风险参考，不是官方模型智力指标。读不到的数据标未知，禁止虚构；所有计算本地完成，不联网、不保存输入。

## ✨ 特点

- 🎯 **四维评估**：上下文 Token 使用率、交互轮数、混杂话题数、已出现的异常表现（忘记要求 / 重复错误 / 自相矛盾 / 纠正未改 / 偏离任务 / 敷衍遗漏）
- 📊 **百分制非线性评分**：上下文 50 分（超过 70% 后加速）+ 异常表现 30 分 + 长度与话题 20 分；宽松 / 普通 / 严格三档
- 🚦 **五档预警**：🟢 0–24 状态良好 · 🟡 25–44 轻度疲劳 · 🟠 45–64 需要注意 · 🔴 65–84 高风险 · ⚫ 85–100 极限状态
- 🧾 **一键无损交接**：七项交接备忘录（任务目标 / 已完成 / 未完成 / 偏好与硬性要求 / 重要数据 / 踩过的坑 / 下一步），HTML 内一键复制
- 🙈 **不编数据**：未知项标未知并降低置信度，绝不虚构 Token 占用
- 🪶 **零依赖**：Python 3 标准库；生成的 HTML 单文件、离线可开、深色模式、手机自适应

## 🚀 怎么用

**给 agent 用**：把仓库链接发给支持 skill 的 agent（Muse、Codex、WorkBuddy 等），让它按 `SKILL.md` 安装到用户级技能目录：

> 安装这个 skill：https://github.com/cheng123760/ai-degradation-monitor ，装到用户级技能目录。之后我说「你降智了吗」时按它执行，生成 HTML 仪表盘给我。

之后在对话里说 **「状态检测」「测一下」或「你降智了吗」**，它会自评打分；有 shell 时自动生成填好分数的 HTML 仪表盘，纯聊天环境（豆包等）则输出一行可导入的检测结果。

**手动跑**：

```bash
python3 scripts/render_dashboard.py examples/assessment.json -o report.html
```

`assessment.json` 字段：`context_percent`（未知填 `null`）、`turns`、`topics`、`mode`（loose/normal/strict）、`anomalies`（六项 0/1/2）、`notes`、`handover`（七项交接内容，可选）。

---

<a id="english"></a>

## English

An agent skill that scores how much context burden a conversation is carrying and how likely answer quality is to degrade — on a 0–100 scale — then auto-generates an HTML dashboard (semicircular gauge, breakdown bars, rationale) plus a one-click handover memo for starting a fresh conversation.

> The score is a custom risk reference, not an official model-intelligence metric. Unreadable data is marked unknown, never fabricated. All computation is local; nothing is sent or stored.

### Features

- 🎯 **Four inputs**: context-token usage, turn count, mixed-topic count, and observed anomalies (forgotten requirements / repeated errors / contradictions / uncorrected mistakes / task drift / perfunctory answers)
- 📊 **Non-linear 100-point score**: context 50 (accelerates past 70%) + anomalies 30 + length/topics 20; loose / normal / strict modes
- 🚦 **Five risk bands**: 🟢 0–24 Healthy · 🟡 25–44 Mild fatigue · 🟠 45–64 Caution · 🔴 65–84 High risk · ⚫ 85–100 Limit
- 🧾 **Lossless handover**: seven-part memo (goal / done / pending / preferences & hard requirements / key data / pitfalls / next steps) with one-click copy
- 🙈 **No fabricated numbers**: unknown inputs stay unknown and lower the stated confidence
- 🪶 **Zero dependencies**: Python 3 stdlib only; single-file HTML, works offline, dark mode, mobile-friendly

### Usage

Send the repo link to any skill-capable agent (Muse, Codex, WorkBuddy, …) and ask it to install per `SKILL.md` at user level:

> Install this skill: https://github.com/cheng123760/ai-degradation-monitor at user level. When I ask "are you degrading?" or "context check", run it and give me the HTML dashboard.

Agents with a shell auto-generate the filled HTML dashboard; chat-only environments output a one-line importable result instead.

Manual run:

```bash
python3 scripts/render_dashboard.py examples/assessment.json -o report.html
```

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

## License

MIT © Steven Cen (stevencen). Attribution appreciated. / 转载请保留署名。
