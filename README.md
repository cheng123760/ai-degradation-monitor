# AI 降智预警器 / AI Degradation Monitor

一个给 AI agent 用的 skill：评估当前对话的上下文负担与回答质量下降风险，百分制打分，自动输出带半圆形仪表盘的 HTML 报告和一键交接备忘录。

分数是自定义风险参考，不是官方模型智力指标。读不到的数据标未知，禁止虚构；所有计算本地完成，不联网、不保存输入。

## 评分

- 上下文占用 50 分（非线性，超过 70% 后加速）
- 异常表现 30 分（忘记要求 / 重复错误 / 自相矛盾 / 纠正未改 / 偏离任务 / 敷衍遗漏，各分轻微、明显）
- 对话长度与话题复杂程度 20 分
- 宽松 ×0.85 / 普通 ×1.0 / 严格 ×1.15；数据不足时按已知项放大并标明置信度

🟢 0–24 状态良好 · 🟡 25–44 轻度疲劳 · 🟠 45–64 需要注意 · 🔴 65–84 高风险 · ⚫ 85–100 极限状态

## 怎么用

**给 agent 用**：把本仓库链接发给支持 skill 的 agent（Muse、Codex、WorkBuddy 等），让它按 `SKILL.md` 安装到用户级技能目录。之后在对话里说「状态检测」「测一下」或「你降智了吗」，它会自评打分；有 shell 时自动生成填好分数的 HTML 仪表盘，纯聊天环境则输出可导入的检测结果一行。

**手动跑**：

```bash
python3 scripts/render_dashboard.py examples/assessment.json -o report.html
```

assessment.json 字段：`context_percent`（未知填 null）、`turns`、`topics`、`mode`（loose/normal/strict）、`anomalies`（六项 0/1/2）、`notes`、`handover`（七项交接内容，可选）。

零依赖，Python 3 标准库即可；生成的 HTML 单文件、离线可开、深色模式跟随系统、手机自适应。

## License

MIT © Steven Cen (stevencen)。转载请保留署名与本说明。
