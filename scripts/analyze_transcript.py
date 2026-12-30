#!/usr/bin/env python3
"""Estimate turns and token volume from a Codex/Claude session transcript (.jsonl).
Stdlib only, local, read-only. Token figure is a rough character-based ESTIMATE
(~4 chars/token EN, ~1.5 chars/token CJK) — label it as such; it is not a real
context-window reading. Output: an assessment skeleton JSON for render_dashboard.py.
Usage: python3 analyze_transcript.py session.jsonl [--window 200000]
"""
import argparse, json, re, sys
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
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
    real_tokens = real_window = None  # provider-recorded usage, when present
    for line in Path(args.transcript).read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        payload = rec.get("payload") if isinstance(rec.get("payload"), dict) else {}
        # Codex: token_count events carry real usage + window. Prefer them.
        if payload.get("type") == "token_count":
            info = payload.get("info") or {}
            last = info.get("last_token_usage") or {}
            if last.get("total_tokens"):
                real_tokens = last["total_tokens"]
            if info.get("model_context_window"):
                real_window = info["model_context_window"]
        # Claude: assistant messages carry usage; last one ~= current context.
        msg = rec.get("message") if isinstance(rec.get("message"), dict) else {}
        usage = msg.get("usage") or {}
        if usage.get("input_tokens"):
            real_tokens = (usage["input_tokens"]
                           + usage.get("cache_read_input_tokens", 0)
                           + usage.get("cache_creation_input_tokens", 0))
        # Turns: count human messages only, not tool results / system injections.
        if payload.get("type") == "user_message":
            turns += 1  # Codex event
        elif rec.get("type") == "user" and not rec.get("isMeta"):
            content = msg.get("content")
            if isinstance(content, str) and content.strip():
                turns += 1
            elif isinstance(content, list) and any(
                    isinstance(b, dict) and b.get("type") == "text" for b in content):
                turns += 1
        elif rec.get("role") == "user" and not payload:
            turns += 1  # generic chat format
        for t in texts(rec):
            chars += len(t)
            est += estimate_tokens(t)
    if real_window and not args.window:
        args.window = real_window
    if real_tokens:
        est, estimated = real_tokens, False
    else:
        estimated = True
    if est == 0:
        sys.exit("error: no readable message text or usage data in transcript; "
                 "refusing to report 0% (would be a false green light). "
                 "Check the file is the right session transcript.")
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
        "context_percent": pct, "context_estimated": estimated,
        "turns": turns or None, "topics": None,
        "mode": "normal", "anomalies": None,
        "notes": (f"轮数与 token 量来自会话记录解析：约 {est:,} tokens"
                  + ("（字符粗估下限：不含系统提示/工具定义/图片，真实占用只会更高）" if estimated
                     else "（会话记录中的真实用量）")
                  + (f"，按 {args.window:,} 窗口{'估算占用至少' if estimated else '占用'} {pct}%" + ("，置信度中；若平台窗口小于原生值，占用与分数都会更高。" if estimated else "。") if pct is not None
                     else "，未提供窗口大小，占用率未知。")
                  + "话题数与异常表现需 agent 自评补充。"),
    }, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
