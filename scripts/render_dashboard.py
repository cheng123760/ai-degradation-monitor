#!/usr/bin/env python3
"""AI 降智预警器: score an assessment JSON and render a standalone HTML dashboard.
Stdlib only, local computation, no network, no persistence.
Usage: python3 render_dashboard.py assessment.json [-o report.html]
Unknown fields: use null. They are excluded and the score is rescaled,
with confidence lowered accordingly. Never fabricate values.
"""
import argparse, json, math, sys
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
from datetime import datetime
from pathlib import Path

ANOMALIES = {
    "forgot": "忘记之前明确交代的要求", "repeat_error": "重复犯相同的错误",
    "contradiction": "前后回答自相矛盾", "uncorrected": "被纠正后仍未改进",
    "drift": "偏离当前任务", "perfunctory": "回答明显敷衍或遗漏要求",
}
MODES = {"loose": (0.85, "宽松"), "normal": (1.0, "普通"), "strict": (1.15, "严格")}
LEVELS = [(24, "🟢", "状态良好", "正常使用，继续当前任务。"),
          (44, "🟡", "轻度疲劳", "重新确认关键要求。"),
          (64, "🟠", "需要注意", "整理重要信息，准备交接。"),
          (84, "🔴", "高风险", "建议拆分任务或开启新对话。"),
          (100, "⚫", "极限状态", "优先生成交接文档，切换新对话。")]
HANDOVER_KEYS = [("task", "当前任务及最终目标"), ("done", "已完成的工作"),
                 ("pending", "尚未完成的事项"), ("preferences", "我的个人偏好和硬性要求"),
                 ("data", "重要数据、链接和文件"), ("pitfalls", "已经踩过的坑及解决方案"),
                 ("next", "下一步应该执行的操作")]

def context_score(pct):  # 0-50, non-linear, accelerates after 70%
    x = max(0.0, min(100.0, pct)) / 100.0
    if x <= 0.7:
        return 50 * (x / 0.7) ** 1.6 * 0.62
    return 50 * (0.62 + 0.38 * ((x - 0.7) / 0.3) ** 0.75)

def _num(a, key, lo, hi):
    v = a.get(key)
    if v is None: return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        sys.exit(f"error: {key} must be a number or null, got {v!r}")
    if not lo <= v <= hi:
        sys.exit(f"error: {key} must be between {lo} and {hi}, got {v}")
    return v

def assess(a):
    if not isinstance(a, dict): sys.exit("error: assessment must be a JSON object")
    a = dict(a)
    a["context_percent"] = _num(a, "context_percent", 0, 100)
    a["turns"] = _num(a, "turns", 0, 100000)
    a["topics"] = _num(a, "topics", 0, 1000)
    if a.get("mode", "normal") not in MODES:
        sys.exit(f"error: mode must be one of {list(MODES)}")
    an = a.get("anomalies")
    if an is not None:
        if not isinstance(an, dict): sys.exit("error: anomalies must be an object or null")
        for k, v in an.items():
            if k not in ANOMALIES: sys.exit(f"error: unknown anomaly {k!r}")
            sev = v.get("severity") if isinstance(v, dict) else v
            if isinstance(sev, bool) or not isinstance(sev, int) or sev not in (0, 1, 2):
                sys.exit(f"error: anomalies.{k} must be 0, 1, 2 or "
                         f"{{severity, evidence}}, got {v!r}")
    parts, basis, known_max, raw = [], [], 0, 0.0
    pct = a.get("context_percent")
    if pct is None:
        parts.append({"label": "上下文占用", "score": 0, "max": 50, "unknown": True})
        basis.append("上下文占用：未知（环境未提供真实读数，未虚构）。")
    else:
        s = context_score(pct); raw += s; known_max += 50
        parts.append({"label": f"上下文占用 {pct:g}%", "score": round(s, 1), "max": 50, "unknown": False})
        basis.append(f"上下文占用 {pct:g}%，非线性计分 {s:.1f}/50" + ("，已进入 70% 后加速区。" if pct > 70 else "，未到 70% 加速区。"))
    an = a.get("anomalies")
    if an is None:
        parts.append({"label": "异常表现", "score": 0, "max": 30, "unknown": True})
        basis.append("异常表现：未评估。")
    else:
        def _sev(v): return v.get("severity", 0) if isinstance(v, dict) else (v or 0)
        sev = sum(_sev(an.get(k)) for k in ANOMALIES)
        s = 30 * sev / 12; raw += s; known_max += 30
        hit = []
        for k in ANOMALIES:
            v = an.get(k)
            if _sev(v):
                ev = v.get("evidence") if isinstance(v, dict) else None
                hit.append(f"{ANOMALIES[k]}({'明显' if _sev(v)==2 else '轻微'}"
                           + (f"，证据：{ev}" if ev else "，⚠未附证据") + ")")
        parts.append({"label": "异常表现", "score": round(s, 1), "max": 30, "unknown": False})
        basis.append(f"异常表现 {s:.1f}/30：" + ("、".join(hit) if hit else "六项均未出现") + "。")
    turns, topics = a.get("turns"), a.get("topics")
    if turns is None and topics is None:
        parts.append({"label": "长度与话题", "score": 0, "max": 20, "unknown": True})
        basis.append("对话长度与话题：未知。")
    else:
        s = 0.0; desc = []
        if turns is not None:
            s += 12 * min(1.0, math.log1p(turns) / math.log1p(200)); desc.append(f"{turns} 轮")
        if topics is not None:
            s += 8 * min(1.0, max(0, topics - 1) / 7); desc.append(f"{topics} 个话题")
        # Dampen by context pressure: length/topics partly duplicates context
        # occupancy, so at low occupancy it counts at 35%, rising to full at 100%.
        if pct is not None:
            factor_lt = 0.35 + 0.65 * min(1.0, pct / 100)
            s *= factor_lt
            desc.append(f"按上下文压力×{factor_lt:.2f}折算，防重复计分")
        raw += s; known_max += 20
        parts.append({"label": "长度与话题", "score": round(s, 1), "max": 20, "unknown": False})
        basis.append(f"长度与话题 {s:.1f}/20（{'，'.join(desc)}）。")
    if known_max == 0:
        sys.exit("error: all inputs unknown, nothing to score")
    mode = a.get("mode", "normal"); factor, mode_label = MODES.get(mode, MODES["normal"])
    # Cap rescaling: with little known, full proportional amplification is
    # extreme (length-only used to reach 100). Scale against at least 50.
    total = min(100, round(raw / max(known_max, 50) * 100 * factor))
    confidence = "高" if known_max == 100 else ("中" if known_max >= 50 else "低")
    if a.get("context_estimated") and confidence == "高":
        confidence = "中"  # estimated context percent is never high confidence
    if known_max < 100:
        basis.append(f"已知项满分 {known_max}/100，总分按已知项等比放大，置信度{confidence}。")
    if a.get("notes"):
        basis.append(a["notes"])
    emoji, level, advice = next((e, l, adv) for cap, e, l, adv in LEVELS if total <= cap)
    basis_en = []
    for part in parts:
        label = part["label"].replace("上下文占用", "Context usage").replace("异常表现", "Anomalies").replace("长度与话题", "Length & topics")
        basis_en.append(f"{label}: {'unknown' if part['unknown'] else str(part['score']) + '/' + str(part['max'])}")
    conf_en = {"高": "High", "中": "Medium", "低": "Low"}[confidence]
    basis_en.append(f"Confidence: {conf_en}. Unknown inputs are excluded and the score rescaled (capped); nothing is fabricated.")
    handover_text = ""
    if a.get("handover"):
        h = a["handover"]
        handover_text = f"【交接备忘录】降智预警 {total} 分 {emoji}{level}\n\n" + "\n\n".join(
            f"## {label}\n{h.get(k, '（待补充）')}" for k, label in HANDOVER_KEYS)
    return {"total": total, "emoji": emoji, "level": level, "advice": advice,
            "confidence": confidence, "mode_label": mode_label, "parts": parts,
            "basis": "\n".join(basis), "basis_en": "\n".join(basis_en),
            "handover_text": handover_text,
            "inputs": {"context_percent": pct, "turns": turns, "topics": topics,
                       "mode_factor": factor},
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M")}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("assessment"); ap.add_argument("-o", "--out", default="degradation-report.html")
    args = ap.parse_args()
    data = assess(json.loads(Path(args.assessment).read_text(encoding="utf-8")))
    template = (Path(__file__).parent.parent / "assets" / "dashboard-template.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    html = template.replace("/*__ASSESSMENT__*/null", payload)
    Path(args.out).write_text(html, encoding="utf-8")
    print(f"{data['emoji']} {data['total']} 分｜{data['level']}（置信度{data['confidence']}）→ {args.out}")

if __name__ == "__main__":
    main()
