# AI Degradation Monitor — English Instructions

Assess the current conversation's context burden and answer-quality degradation risk. The score is a custom risk reference, **not** an official model-intelligence metric.

## Trigger

The user says "are you degrading", "context check", 「状态检测」「测一下」「你降智了吗」, or asks whether the conversation is getting too long, mixed, or error-prone.

## Step 1: Collect four inputs (never fabricate)

1. **Context-token usage %** — only if the runtime actually exposes it; otherwise `null` (unknown). A rough estimate is allowed if labeled as an estimate with lowered confidence.
2. **Turn count** — user messages in this conversation; unknown if uncountable.
3. **Mixed-topic count** — independent topics in this conversation.
4. **Anomalies** (each 0 = none / 1 = mild / 2 = clear, self-assessed honestly):
   `forgot` (forgot explicit requirements), `repeat_error`, `contradiction`,
   `uncorrected` (still wrong after correction), `drift` (off-task),
   `perfunctory` (perfunctory or missing requirements).
   Every anomaly scored above 0 must cite conversation evidence (quote or turn number) in structured form `{"severity": 1, "evidence": "turn 12 re-asked a confirmed detail"}`; evidence-free anomalies are flagged ⚠ in the report.

## Step 2: Score (0–100)

- Context usage **50 pts**, non-linear: gentle below 70%, accelerating past it.
- Anomalies **30 pts**: severity sum (max 12) scaled proportionally.
- Length & topics **20 pts**: turns (log growth, ~12 max) + topics (8 max).
- Mode factor: loose ×0.85 / normal ×1.0 / strict ×1.15, capped at 100.
- Unknown inputs are excluded and the score rescaled over known maxima, with stated **confidence** (high/medium/low).

| Score | Band | Advice |
|---|---|---|
| 0–24 | 🟢 Healthy | Continue as normal |
| 25–44 | 🟡 Mild fatigue | Re-confirm key requirements |
| 45–64 | 🟠 Caution | Organize key info, prepare handover |
| 65–84 | 🔴 High risk | Split the task or start a new conversation |
| 85–100 | ⚫ Limit | Generate handover memo first, switch conversations |

## Step 3: Output

**Agents with a shell**: write the assessment JSON (schema: `assessment.schema.json`, example: `examples/assessment.json`) and run

```bash
python3 scripts/render_dashboard.py assessment.json -o degradation-report.html
```

Hand the HTML file to the user and summarize score, band, main deductions, and advice in a few sentences. Zero dependencies (Python 3 stdlib), fully local.

If context usage is not exposed, do not just mark it unknown: agents with a shell first run `scripts/analyze_transcript.py --find-latest --window <window-size>`, which auto-locates the newest WorkBuddy (`~/.workbuddy/projects/`), Codex, or Claude session transcript, counts real turns, and estimates tokens (label the estimate, confidence medium). If the window size is unknown, take the model name from the system prompt (e.g. 'powered by X') and pass `--model <name>`; it matches native windows in `references/model-windows.json`. If unlisted, ask the user once and save to `~/.config/ai-degradation-monitor.json`. Platforms may cap below native; a visible platform limit wins. Only mark unknown if no transcript is found.

**Chat-only agents**: output score, band, rationale, advice, plus one importable line:

```
context:43%; turns:58; topics:4; anomalies:forgot(mild),repeat_error(mild); total:32; band:🟡Mild fatigue; confidence:medium
```

Unknowns are written as `unknown`, never invented.

## Step 4: Handover memo (band ≥ 🟠 or on request)

Seven parts, paste-ready for a new conversation: current task & goal, done, pending, user preferences & hard requirements, key data/links/files, pitfalls & solutions, next steps. The HTML report includes a one-click copy button.

## Principles

- Unknown stays unknown; estimates are labeled.
- Anomaly self-assessment cites evidence; no blanket "no anomalies".
- Every assessment explains its basis and concrete next steps.
- Nothing is sent externally or persistently stored.
- Canary mode is recommended on by default (user can opt out): prefix each reply with a fixed marker (`ctx ok / ctx aging / ctx thin`); if it disappears or turns thin, run a full assessment proactively.

---
v1.2.0 · MIT © Steven Cen (stevencen) · https://github.com/cheng123760/ai-degradation-monitor
