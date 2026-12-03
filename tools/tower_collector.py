"""AI Green Tower V3.1 — Phase 7 Collector（本機 → 同步後端，只送出 Metadata）

讀取本機 Claude Code 對話紀錄（沿用 tools/ai_monitor.py 的解析），轉成事件，以「對外連線」送到同步後端
（目前為本機參考後端 tools/tower_relay.mjs；未來的雲端後端必須是 HTTPS）。不需要開放任何連入埠。

    python tools/tower_collector.py --relay http://127.0.0.1:8780 --token-file <檔案>      # 持續執行
    python tools/tower_collector.py --once --dry-run                                        # 只印出會送出的事件

送出的欄位（白名單，見 web/v3/ecosystem.js sanitizeEvent）：
  provider、裝置 ID（隨機產生）、Session／Subagent ID（加鹽雜湊，非原始 UUID）、專案鍵（git remote 的雜湊；
  沒有 remote 時為本機路徑加鹽雜湊）、狀態（working／waiting／idle／error／offline）、工具名稱（例如 Edit）。
不會送出：Prompt、檔案內容、路徑、工作階段標題、Token 用量、費用、憑證。
專案名稱預設不送；只有在設定檔 aliases 裡明確寫了名稱才會送出那個名稱。

設定與暫存都在 ~/.ai-green-tower-collector/（不在 Git 內）：
  config.json  {"deviceId": 隨機, "salt": 隨機, "aliases": {"<專案鍵>": "顯示名稱"}}
  state.json   序號、上次送出的狀態
  spool.jsonl  尚未送達的事件（重新連線後補送）
"""
import argparse, glob, hashlib, json, os, re, secrets, sys, time, urllib.request, urllib.error
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_monitor as M  # noqa: E402  (same folder; reuses the transcript parser and the state rules)

HOME = os.environ.get("TOWER_COLLECTOR_HOME") or os.path.join(os.path.expanduser("~"), ".ai-green-tower-collector")
HEARTBEAT = 30          # s
KEEPALIVE = 300         # s: re-send an unchanged agent this often
ENDED_AFTER = 72 * 3600 # a Session with no activity for 3 days is reported as ended (Subagents: when their meta says finished)
SCHEMA = 1


def H(salt, s, n=16):
    return hashlib.sha256((salt + "|" + s).encode("utf-8")).hexdigest()[:n]


def load(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def save(p, o):
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(o, f)
    os.replace(p + ".tmp", p)


def git_remote(cwd):
    """normalised origin URL of the repository that contains cwd (read from .git/config; nothing is executed)"""
    d = os.path.abspath(cwd or "")
    for _ in range(30):
        cfg = os.path.join(d, ".git", "config")
        if os.path.isfile(cfg):
            try:
                txt = open(cfg, encoding="utf-8", errors="ignore").read()
            except OSError:
                return None
            m = re.search(r'\[remote "origin"\][^\[]*?url\s*=\s*(\S+)', txt, re.S)
            if not m:
                return None
            u = m.group(1).strip().lower()
            u = re.sub(r"^(https?://|ssh://|git@)", "", u).replace(":", "/")
            u = re.sub(r"^[^@/]+@", "", u)            # drop credentials if any were embedded
            return re.sub(r"\.git$", "", u).rstrip("/")
        p = os.path.dirname(d)
        if p == d:
            return None
        d = p
    return None


def project_key(cfg, cwd):
    """same repository on two devices → same key (git remote hash); otherwise a device-local key (needs Project Mapping)"""
    if not cwd:
        return None
    r = git_remote(cwd)
    if r:
        return "git:" + hashlib.sha256(r.encode("utf-8")).hexdigest()[:16]
    return "loc:" + H(cfg["salt"], os.path.normcase(os.path.abspath(cwd)))


class Collector:
    def __init__(self, a):
        os.makedirs(HOME, exist_ok=True)
        self.a = a
        self.cfg_p, self.st_p, self.spool_p = (os.path.join(HOME, n) for n in ("config.json", "state.json", "spool.jsonl"))
        self.cfg = load(self.cfg_p, {})
        changed = False
        for k, v in (("deviceId", "dev-" + secrets.token_hex(4)), ("salt", secrets.token_hex(16)), ("aliases", {})):
            if k not in self.cfg:
                self.cfg[k] = v; changed = True
        if a.device:
            self.cfg["deviceId"] = a.device; changed = True
        if changed and not a.dry_run:
            save(self.cfg_p, self.cfg)
        self.st = load(self.st_p, {"epoch": int(time.time()), "seq": 0, "sent": {}})
        if a.dry_run:
            self.st = {"epoch": int(time.time()), "seq": 0, "sent": {}}
        self.mon = M.Monitor(a.days)
        self.token = None
        if a.token_file:
            self.token = open(a.token_file, encoding="utf-8").read().strip()
        u = urlparse(a.relay or "")
        if a.relay and u.scheme != "https" and u.hostname not in ("127.0.0.1", "localhost", "::1"):
            sys.exit("同步後端必須使用 HTTPS（只有本機參考後端 127.0.0.1／localhost 允許 http）")
        self.last_hb = 0

    def event(self, typ, **kw):
        self.st["seq"] += 1
        e = {"v": SCHEMA, "id": f'{self.cfg["deviceId"]}:{self.st["epoch"]}:{self.st["seq"]}', "device": self.cfg["deviceId"],
             "epoch": self.st["epoch"], "seq": self.st["seq"], "ts": round(time.time(), 3), "type": typ}
        e.update({k: v for k, v in kw.items() if v is not None})
        return e

    def scan(self):
        """→ list of (key, fields) for every live Session / Subagent, from the same parser as ai_monitor"""
        now = time.time(); horizon = now - self.mon.days * 86400; out = []
        salt = self.cfg["salt"]
        for path in glob.glob(os.path.join(M.ROOT, "*", "*.jsonl")):
            if os.path.getmtime(path) < horizon:
                continue
            tr = self.mon.files.get(path) or self.mon.files.setdefault(path, M.Transcript(path))
            tr.update()
            if tr.last is None or tr.last < horizon:
                continue
            sid = os.path.splitext(os.path.basename(path))[0]
            st, _ = tr.state(now)
            tool = next(reversed(tr.pending.values()), None) if tr.pending else None
            pk = project_key(self.cfg, tr.cwd)
            sess = H(salt, "session|" + sid)
            out.append((sess, dict(provider="claude_code", session=sess, kind="session", project=pk, alias=self.cfg["aliases"].get(pk),
                                   status=st, tool=tool[0] if tool and st == "working" else None, ended=(now - tr.last > ENDED_AFTER) or None)))
            for sp in glob.glob(os.path.join(os.path.dirname(path), sid, "subagents", "agent-*.jsonl")):
                if os.path.getmtime(sp) < now - M.OFFLINE_AFTER:
                    continue
                sub = self.mon.files.get(sp) or self.mon.files.setdefault(sp, M.Transcript(sp))
                sub.update()
                meta = load(sp[:-6] + ".meta.json", {})
                fin = meta.get("finished")
                sst, _ = sub.state(now, fin)
                stool = next(reversed(sub.pending.values()), None) if sub.pending else None
                aid = H(salt, "agent|" + os.path.basename(sp)[6:-6])
                out.append((sess + ":" + aid, dict(provider="claude_code", session=sess, agent=aid, parent=sess, kind="subagent", project=pk,
                                                   alias=self.cfg["aliases"].get(pk), status=sst,
                                                   tool=stool[0] if stool and sst == "working" else None, ended=True if fin else None)))
        return out

    def collect(self):
        now = time.time(); evs = []
        if now - self.last_hb >= HEARTBEAT:
            evs.append(self.event("heartbeat")); self.last_hb = now
        for key, f in self.scan():
            sig = json.dumps([f["status"], f["tool"], f["project"], f.get("ended"), f.get("alias")])
            prev = self.st["sent"].get(key)
            if prev and prev[0] == sig and (now - prev[1] < KEEPALIVE or f.get("ended")):
                continue
            evs.append(self.event("agent.end" if f.get("ended") else "agent", **f))
            self.st["sent"][key] = [sig, now]
        return evs

    def flush(self, evs):
        if self.a.dry_run:
            for e in evs:
                print(json.dumps(e, ensure_ascii=False))
            return True
        with open(self.spool_p, "a", encoding="utf-8") as f:
            for e in evs:
                f.write(json.dumps(e) + "\n")
        save(self.st_p, self.st)
        if not self.a.relay:
            return False
        try:
            pend = [json.loads(l) for l in open(self.spool_p, encoding="utf-8") if l.strip()]
        except OSError:
            pend = []
        for i in range(0, len(pend), 200):
            body = json.dumps({"events": pend[i:i + 200]}).encode("utf-8")
            req = urllib.request.Request(self.a.relay.rstrip("/") + "/v1/ingest", data=body, method="POST",
                                         headers={"content-type": "application/json", "authorization": "Bearer " + (self.token or "")})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    res = json.loads(r.read().decode("utf-8"))
                if res.get("rejected"):
                    print("後端拒收：", res["rejected"][:3], file=sys.stderr)
            except (urllib.error.URLError, OSError, ValueError) as err:   # keep the rest in the spool; retry next round
                with open(self.spool_p, "w", encoding="utf-8") as f:
                    for e in pend[i:]:
                        f.write(json.dumps(e) + "\n")
                print(f"暫存 {len(pend) - i} 筆，稍後補送（{err}）", file=sys.stderr)
                return False
        open(self.spool_p, "w").close()
        return True

    def run(self):
        delay = self.a.interval
        while True:
            ok = self.flush(self.collect())
            if self.a.once:
                return ok
            delay = self.a.interval if ok else min(delay * 2, 300)        # back-off while the backend is unreachable
            time.sleep(delay)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--relay", help="同步後端網址（雲端必須 https；本機參考後端 http://127.0.0.1:8780）")
    ap.add_argument("--token-file", help="裝置 Token 檔案（tower_relay.mjs add-device 產生；不要放進 Git）")
    ap.add_argument("--interval", type=float, default=5)
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--device", help="覆寫裝置 ID（測試用）")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="只印出事件，不送出、不寫狀態")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    ok = Collector(a).run()
    sys.exit(0 if ok or a.dry_run else 2)


if __name__ == "__main__":
    main()
