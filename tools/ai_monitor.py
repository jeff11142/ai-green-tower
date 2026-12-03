"""AI 綠建築辦公大樓 — Claude Code 工作狀態監看伺服器（只在本機執行）

讀取 ~/.claude/projects 底下的 Claude Code 對話紀錄，整理出每個工作階段（員工）與子代理的狀態，
並同時提供網頁：

    python tools/ai_monitor.py            # 開啟 http://127.0.0.1:8770
    python tools/ai_monitor.py --days 3   # 只顯示最近 3 天有活動的工作階段
    python tools/ai_monitor.py --lan      # 讓同一個 Wi-Fi 的手機也能看（會公開任務內容給區網）

API：GET /api/status 回傳 JSON（格式見 web/index.html 的 normalize()）。
資料只在這台電腦上讀取與提供，不會上傳到任何地方。
"""
import argparse, glob, json, os, re, sys, threading, time
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.join(os.path.expanduser("~"), ".claude", "projects")
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

WORKING_WINDOW = 10 * 60     # 回合進行中、這段時間內有動靜 → 工作中
OFFLINE_AFTER = 6 * 3600     # 超過這段時間沒動靜 → 下班
ASK_TOOLS = {"AskUserQuestion", "ExitPlanMode"}
TAG_RE = re.compile(r"<([a-zA-Z_-]+)[^>]*>.*?</\1>", re.S)


def ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def clean_prompt(text):
    """Drop system reminders and other tagged blocks the app injects; keep what the user typed."""
    t = TAG_RE.sub("", text or "").strip()
    t = re.sub(r"\s+", " ", t)
    return t[:240]


def tool_hint(block):
    inp = block.get("input") or {}
    for k in ("description", "action_summary", "file_path", "url", "pattern", "query", "command", "prompt"):
        v = inp.get(k)
        if isinstance(v, str) and v.strip():
            return re.sub(r"\s+", " ", v.strip())[:120]
    return ""


class Transcript:
    """Incrementally parsed state of one .jsonl transcript."""

    def __init__(self, path):
        self.path = path
        self.offset = 0
        self.rest = b""
        self.reset()

    def reset(self):
        self.offset = 0; self.rest = b""
        self.title = None; self.cwd = None; self.first = None; self.last = None
        self.last_prompt = None; self.cost = None; self.model = None
        self.tokens = 0; self.cache_read = 0; self.msg_ids = set()
        self.active = 0.0; self.prev_t = None
        self.tail = None              # ("user"|"assistant", detail dict)
        self.pending = {}             # tool_use id -> (name, hint)
        self.err_streak = 0; self.api_error = None; self.turns = 0

    def update(self):
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return
        if size < self.offset:
            self.reset()
        if size == self.offset:
            return
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            data = self.rest + f.read(size - self.offset)
        self.offset = size
        lines = data.split(b"\n")
        self.rest = lines.pop()
        for raw in lines:
            if not raw.strip():
                continue
            try:
                self.feed(json.loads(raw))
            except Exception:
                continue

    def feed(self, d):
        t = d.get("type")
        if t == "custom-title" and d.get("customTitle"):
            self.title = d["customTitle"]; return
        if t == "agent-name" and d.get("agentName") and not self.title:
            self.title = d["agentName"]; return
        if t == "last-prompt" and d.get("lastPrompt"):
            self.last_prompt = clean_prompt(d["lastPrompt"]); return
        if t == "cost-state":
            try: self.cost = float(d.get("totalCostUSD"))
            except Exception: pass
            return
        if t not in ("user", "assistant"):
            return
        when = ts(d.get("timestamp", ""))
        if when:
            if self.first is None: self.first = when
            if self.prev_t and 0 < when - self.prev_t < 300:
                self.active += when - self.prev_t
            self.prev_t = when; self.last = when
        if d.get("cwd") and not self.cwd: self.cwd = d["cwd"]   # the folder the session started in = its team
        m = d.get("message") or {}
        content = m.get("content")
        if t == "assistant":
            self.model = m.get("model") or self.model
            mid = m.get("id")
            u = m.get("usage") or {}
            if mid and mid not in self.msg_ids and u:
                self.msg_ids.add(mid)
                self.tokens += (u.get("input_tokens") or 0) + (u.get("output_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
                self.cache_read += u.get("cache_read_input_tokens") or 0
            texts = []
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "tool_use":
                    name = b.get("name") or "tool"
                    if name.startswith("mcp__"):          # mcp__server__tool -> tool
                        name = name.split("__")[-1]
                    self.pending[b.get("id")] = (name, tool_hint(b))
                elif b.get("type") == "text":
                    texts.append(b.get("text") or "")
            text = " ".join(texts)
            if d.get("isApiErrorMessage") or text.startswith("API Error"):
                self.api_error = text[:200] or "API 錯誤"
            elif m.get("stop_reason") == "refusal":
                self.api_error = "模型拒絕回應"
            elif texts or m.get("stop_reason"):
                self.api_error = None
            self.tail = ("assistant", {"stop": m.get("stop_reason")})
            return
        # user entry: a typed prompt or tool results
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content or ""}]
        prompt = None; interrupted = False
        for b in blocks:
            if b.get("type") == "tool_result":
                self.pending.pop(b.get("tool_use_id"), None)
                self.err_streak = self.err_streak + 1 if b.get("is_error") else 0
            elif b.get("type") == "text":
                txt = b.get("text") or ""
                if "[Request interrupted" in txt: interrupted = True
                c = clean_prompt(txt)
                if c and not d.get("isMeta"): prompt = c
        if interrupted:
            self.pending.clear()
        if prompt and not d.get("isCompactSummary") and not interrupted:
            self.last_prompt = prompt
            self.turns += 1; self.api_error = None; self.err_streak = 0
        self.tail = ("user", {"interrupted": interrupted})

    def state(self, now, finished=None):
        if self.last is None:
            return "offline", ""
        age = now - self.last
        tool = next(reversed(self.pending.values()), None) if self.pending else None
        in_turn = bool(self.tail) and not (self.tail[0] == "user" and self.tail[1].get("interrupted")) and \
            (self.tail[0] == "user" or self.tail[1].get("stop") in (None, "tool_use"))
        if finished is True:
            in_turn = False
        doing = ""
        if tool:
            doing = f"{tool[0]}：{tool[1]}" if tool[1] else tool[0]
        if age > OFFLINE_AFTER:
            return "offline", ""
        if self.api_error:
            return "error", self.api_error
        if self.err_streak >= 3:
            return "error", f"連續 {self.err_streak} 次工具錯誤" + (f"（{doing}）" if doing else "")
        if in_turn and tool and tool[0] in ASK_TOOLS:
            return "waiting", "等你回答問題" if tool[0] == "AskUserQuestion" else "等你核准計畫"
        if in_turn and age <= WORKING_WINDOW:
            return "working", doing or "思考中"
        if in_turn:
            return "waiting", "等待權限核准或卡住了" + (f"（{doing}）" if doing else "")
        return "idle", "回合結束，等待下一個指令"


def team_of(cwd, folder):
    if cwd:
        if "scratch-workspaces" in cwd.replace("\\", "/"):
            return "scratch", "未指定資料夾"
        name = os.path.basename(cwd.rstrip("\\/")) or cwd
        return cwd.lower(), name
    return folder, folder


class Monitor:
    def __init__(self, days):
        self.days = days
        self.files = {}
        self.lock = threading.Lock()

    def scan(self):
        now = time.time()
        horizon = now - self.days * 86400
        out = []
        with self.lock:
            for path in glob.glob(os.path.join(ROOT, "*", "*.jsonl")):
                if os.path.getmtime(path) < horizon:
                    continue
                tr = self.files.get(path) or self.files.setdefault(path, Transcript(path))
                tr.update()
                if tr.last is None or tr.last < horizon:
                    continue
                sid = os.path.splitext(os.path.basename(path))[0]
                folder = os.path.basename(os.path.dirname(path))
                key, team = team_of(tr.cwd, folder)
                st, doing = tr.state(now)
                out.append(self.row(sid, None, key, team, tr.title or (tr.last_prompt or "未命名工作階段")[:24],
                                    st, doing, tr, now))
                # sub-agents spawned by this session
                for sp in glob.glob(os.path.join(os.path.dirname(path), sid, "subagents", "agent-*.jsonl")):
                    if os.path.getmtime(sp) < now - OFFLINE_AFTER:
                        continue
                    sub = self.files.get(sp) or self.files.setdefault(sp, Transcript(sp))
                    sub.update()
                    meta = {}
                    try:
                        meta = json.load(open(sp[:-6] + ".meta.json", encoding="utf-8"))
                    except Exception:
                        pass
                    finished = meta.get("finished")
                    if finished and sub.last and now - sub.last > 15 * 60:
                        continue
                    sst, sdoing = sub.state(now, finished)
                    if finished and sst == "idle":
                        sst, sdoing = "idle", "已完成，交回主工作階段"
                    aid = os.path.basename(sp)[6:-6]
                    out.append(self.row(aid, sid, key, team, meta.get("description") or meta.get("agentType") or "子代理",
                                        sst, sdoing, sub, now, kind=meta.get("agentType")))
        return {"generated": now, "source": "live", "agents": out}

    @staticmethod
    def row(aid, parent, key, team, title, st, doing, tr, now, kind=None):
        return {
            "id": aid, "parent": parent, "team": key, "teamName": team, "title": title,
            "kind": kind or "session", "state": st, "doing": doing, "task": tr.last_prompt or "",
            "tokens": tr.tokens, "cacheRead": tr.cache_read, "cost": tr.cost, "model": tr.model,
            "started": tr.first, "last": tr.last, "active": round(tr.active), "turns": tr.turns,
        }


def make_handler(mon):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=WEB, **k)

        def do_GET(self):
            if self.path.split("?")[0] == "/api/status":
                body = json.dumps(mon.scan(), ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body); return
            return super().do_GET()

        def end_headers(self):
            if not self.path.startswith("/api/"):
                self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def log_message(self, *a):
            pass
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--days", type=float, default=7, help="顯示最近幾天有活動的工作階段（預設 7）")
    ap.add_argument("--lan", action="store_true", help="開放給區網（手機）連線")
    ap.add_argument("--dump", action="store_true", help="只印出一次狀態 JSON 後結束")
    a = ap.parse_args()
    mon = Monitor(a.days)
    if a.dump:
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(mon.scan(), ensure_ascii=False, indent=1)); return
    host = "0.0.0.0" if a.lan else "127.0.0.1"
    srv = ThreadingHTTPServer((host, a.port), make_handler(mon))
    print(f"AI 監看大樓：http://127.0.0.1:{a.port}/  （Ctrl+C 結束）")
    if a.lan:
        print("已開放區網連線：同一個 Wi-Fi 的手機請開 http://<這台電腦的 IP>:%d/" % a.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
