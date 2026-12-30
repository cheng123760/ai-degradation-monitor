---
name: ai-degradation-monitor
description: Assess conversation context burden and answer-quality degradation risk （降智预警 / context-rot check). Use when the user says 「状态检测」「测一下」「你降智了吗」, "are you degrading", "context check", or asks whether the conversation is getting too long, mixed, or error-prone. Scores 0-100, explains the basis, suggests next steps, and outputs a filled HTML dashboard plus handover memo when possible. Unknown data stays unknown, never fabricated.
---

# AI 降智预警器 / AI Degradation Monitor

> English instructions: see `references/en.md`. Assessment format: `assessment.schema.json`.

评估当前对话的上下文负担与回答质量下降风险。分数是自定义风险参考，**不是**官方模型智力指标。

## 触发

用户说「状态检测」「测一下」「你降智了吗」，或问对话是不是太长/太杂/开始出错时，执行本技能。

## 第一步：收集四项数据（禁止虚构）

1. **上下文 Token 使用率**（%）：只有当运行环境真实提供时才填；读不到就标 `null`（未知），不要估一个数冒充真实值。可以基于对话长度给出粗估，但必须标注为估算并降低置信度。
2. **交互轮数**：当前对话的用户消息轮数，能数就数，数不清标未知。
3. **混杂话题数量**：当前对话里互相独立的话题个数。
4. **异常表现**（六项，每项 0=无 / 1=轻微 / 2=明显，据实自评并举例）：
   - `forgot` 忘记之前明确交代的要求
   - `repeat_error` 重复犯相同的错误
   - `contradiction` 前后回答自相矛盾
   - `uncorrected` 被纠正后仍未改进
   - `drift` 偏离当前任务
   - `perfunctory` 回答明显敷衍或遗漏要求

## 第二步：评分（百分制）

- 上下文占用 **50 分**，非线性：70% 以下平缓上升，超过 70% 后加速逼近满分。
- 异常表现 **30 分**：六项严重度之和（满分 12）按比例折算。
- 长度与话题 **20 分**：轮数（对数增长，上限约 12 分）+ 话题数（上限 8 分）。
- 模式系数：宽松 ×0.85 / 普通 ×1.0 / 严格 ×1.15，封顶 100。默认普通，用户可指定。
- 有未知项时：只对已知项计分并按已知满分等比放大到百分制，同时标明**置信度**（高/中/低）。

风险等级：

| 分数 | 等级 | 建议 |
|---|---|---|
| 0–24 | 🟢 状态良好 | 正常使用，继续当前任务 |
| 25–44 | 🟡 轻度疲劳 | 重新确认关键要求 |
| 45–64 | 🟠 需要注意 | 整理重要信息，准备交接 |
| 65–84 | 🔴 高风险 | 拆分任务或开启新对话 |
| 85–100 | ⚫ 极限状态 | 优先生成交接文档，切换新对话 |

## 第三步：输出

**有 shell / 文件能力的 agent**（Codex、WorkBuddy、Muse 等）：把评估写成 JSON（格式见 `examples/assessment.json`），运行：

```bash
python3 scripts/render_dashboard.py assessment.json -o degradation-report.html
```

上下文占用读不到时**不要直接标未知就完事**：有 shell 的 agent 先跑 `scripts/analyze_transcript.py --find-latest --window <窗口大小>`，它会自动定位 WorkBuddy（`~/.workbuddy/projects/`）、Codex、Claude 的最新会话记录，算真实轮数并粗估 token 量（估算须标注、置信度降为中）。窗口大小不知道时，从系统提示的模型名（如 powered by X）查 `references/model-windows.json`：`--model <模型名>` 自动匹配原生窗口；表里没有就问用户一次，并存到 `~/.config/ai-degradation-monitor.json` 以后免问。注意平台可能把窗口压得比原生小，界面上能看到上限时以平台为准。

把生成的 HTML 文件交给用户（附上或给出路径），并在对话里用三五句话汇报总分、等级、主要扣分项和建议。脚本零依赖（Python 3 标准库），所有计算本地完成。

**没有 shell 的 agent**（纯聊天环境）：直接在对话里输出评分、等级、依据和建议，并附一行可导入仪表盘的检测结果：

```
上下文占用:43%; 轮数:58; 话题:4; 异常:忘记要求(轻微),重复错误(轻微); 总分:32; 等级:🟡轻度疲劳; 置信度:中
```

未知项写 `未知`，不要编造。

## 第四步：交接备忘录（等级 ≥🟠 或用户要求时）

生成可直接粘贴到新对话的备忘录，包含七项：当前任务及最终目标、已完成的工作、尚未完成的事项、用户偏好和硬性要求、重要数据/链接/文件、已经踩过的坑及解决方案、下一步操作。HTML 报告里带一键复制按钮；纯聊天时用代码块输出全文。

## 原则

- 读不到的数据标未知，禁止虚构；估算必须标注。
- 自评异常要举具体例子，不许笼统说"没有异常"；每项标为轻微/明显的异常，必须附对话证据（原话引用或轮次），写成结构化格式 `{"severity": 1, "evidence": "第12轮把已确认的门店又问了一遍"}`；没证据的异常报告里会标⚠，没有证据就标 0 并说明未观察到。
- 金丝雀模式（静默版，默认建议开启，用户可关）：agent 内部自评 ctx ok / aging / thin。ok 时不显示任何标记，正常聊天；变 aging/thin 时在回复末尾加一行小字提醒并主动跑一次完整评估。评估后：🟢🟡 复述当前任务与关键要求后继续；🟠 及以上生成交接备忘录、建议换窗口。代价：没有可见标记，「标记消失」信号不存在，靠状态变差时主动出声。
- 每次评估说明评分依据和具体改善建议。
- 不向外部发送、不持久保存用户的输入数据。

---

v1.2.0 · MIT © Steven Cen (stevencen) · https://github.com/cheng123760/ai-degradation-monitor
