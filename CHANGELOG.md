# Changelog

## v1.5.0 — 2026-12-30
- 解析器读 Codex token_count / Claude usage 真实用量与窗口；轮数只数真人消息
- 读不到数据时报错退出，拒绝 0% 假绿灯
- Windows GBK 控制台 UTF-8 输出修复
- 缺项放大封顶；估算占用置信度上限中；英文 basis 修复

## v1.4.0 — 2026-12-30
- 异常结构化证据 {severity, evidence}，未附证据报告标⚠
- --save-window 持久化平台确认窗口，读取优先于原生表
- 金丝雀模式默认建议开启

## v1.3.0 — 2026-12-30
- 长度与话题分按上下文压力折算（占用低时只算 35%），防与上下文重复计分；大窗口下不再虚高
- token 粗估明确标注为下限；模型窗口对照表 + --model 自动查表

## v1.2.0 — 2026-12-30
- 在线演示（GitHub Pages，docs/index.html）
- 英文版指令 references/en.md；assessment.schema.json
- scripts/analyze_transcript.py：从会话记录解析真实轮数、粗估 token
- 报告新增分享卡片下载、中英切换、打印样式
- docs/SCORING.md 评分依据与局限说明；SECURITY.md

## v1.1.0 — 2026-12-30
- 修复 HTML 注入；输入校验友好报错
- 报告可手动修正数据实时重算；自动化测试
- README 预览图；SKILL.md 头部瘦身；异常必须附证据；可选金丝雀模式

## v1.0.0 — 2026-12-30
- 首发：百分制评分、HTML 仪表盘、交接备忘录、中英双语 README
