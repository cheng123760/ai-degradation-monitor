#!/usr/bin/env python3
"""Estimate turns and token volume from a Codex/Claude session transcript (.jsonl).
Stdlib only, local, read-only. Token figure is a rough character-based ESTIMATE
(~4 chars/token EN, ~1.5 chars/token CJK) — label it as such; it is not a real
context-window reading. Output: an assessment skeleton JSON for render_dashboard.py.
Usage: python3 analyze_transcript.py session.jsonl [--window 200000]
"""
import argparse, json, re, sys
from pathlib import Path

CJK = re.compile(r"[一-鿿぀-ヿ가-힯]")

def estimate_tokens(text):
    cjk = len(CJK.findall(text))
    return round(cjk / 1.5 + (len(text) - cjk) / 4)

def texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("text", "content", "message", "input", "output"):
                yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript", nargs="?", default=None,
                    help="session .jsonl; omit with --find-latest")
    ap.add_argument("--find-latest", action="store_true",
                    help="auto-locate newest session file under ~/.workbuddy/projects, "
                         "~/.codex/sessions, ~/.claude/projects")
    ap.add_argument("--window", type=int, default=None,
                    help="model context window in tokens, if known")
    ap.add_argument("--save-window", action="store_true",
                    help="persist --model + --window to ~/.config/ai-degradation-monitor.json "
                         "(platform-confirmed limit; read before the native table)")
    ap.add_argument("--model", default=None,
                    help="model name (e.g. from 'powered by X' line); window looked up "
                         "in references/model-windows.json and ~/.config/ai-degradation-monitor.json")
    args = ap.parse_args()
    if args.find_latest or not args.transcript:
        import glob, os
        cands = []
        for pat in ("~/.workbuddy/projects/**/*.jsonl", "~/.codex/sessions/**/*.jsonl",
                    "~/.claude/projects/**/*.jsonl"):
            cands += glob.glob(os.path.expanduser(pat), recursive=True)
        if not cands:
            sys.exit("error: no session transcript found in known locations; pass a path")
        args.transcript = max(cands, key=os.path.getmtime)
        print(f"# transcript: {args.transcript}", file=sys.stderr)
    turns, chars, est = 0, 0, 0
    for line in Path(args.transcript).read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        blob = json.dumps(rec, ensure_ascii=False)
        role = str(rec.get("role") or rec.get("type") or "")
        payload = rec.get("payload") or {}
        if isinstance(payload, dict):
            role += " " + str(payload.get("role") or payload.get("type") or "")
        if "user" in role:
            turns += 1
        for t in texts(rec):
            chars += len(t)
            est += estimate_tokens(t)
    if args.save_window:
        import os
        if not (args.model and args.window):
            sys.exit("error: --save-window needs --model and --window")
        cfg = Path(os.path.expanduser("~/.config/ai-degradation-monitor.json"))
        cfg.parent.mkdir(parents=True, exist_ok=True)
        data = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
        data.setdefault("model_windows", {})[args.model] = args.window
        cfg.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"# saved {args.model} -> {args.window} in {cfg}", file=sys.stderr)
    if not args.window and args.model:
        import os
        name = args.model.lower()
        cfg = Path(os.path.expanduser("~/.config/ai-degradation-monitor.json"))
        if cfg.exists():
            saved = json.loads(cfg.read_text(encoding="utf-8")).get("model_windows", {})
            args.window = saved.get(args.model) or saved.get(name)
        if not args.window:
            table = json.loads((Path(__file__).parent.parent / "references" /
                                "model-windows.json").read_text(encoding="utf-8"))
            for pat, win in table["patterns"]:
                if pat in name:
                    args.window = win
                    break
    pct = round(min(100, est / args.window * 100), 1) if args.window else None
    print(json.dumps({
        "context_percent": pct, "turns": turns or None, "topics": None,
        "mode": "normal", "anomalies": None,
        "notes": (f"轮数与 token 量来自会话记录解析：约 {est:,} tokens（字符粗估下限：不含系统提示/工具定义/图片，真实占用只会更高）"
                  + (f"，按 {args.window:,} 窗口估算占用至少 {pct}%，置信度中；若平台窗口小于原生值，占用与分数都会更高。" if pct is not None
                     else "，未提供窗口大小，占用率未知。")
                  + "话题数与异常表现需 agent 自评补充。"),
    }, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
