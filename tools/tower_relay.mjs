#!/usr/bin/env node
// AI Green Tower V3.1 — Phase 7 local reference sync backend ("relay").
//
// The user chose (2026-12-04) to build the cross-device sync against a LOCAL reference backend first; no cloud service or
// account was created. This server implements the same contract a cloud backend must provide (spec §37):
//   HTTPS-style event ingestion (POST /v1/ingest), authentication (bearer tokens, stored only as SHA-256 hashes),
//   authorization (device / viewer / admin scopes, device binding, revocation), realtime subscription (SSE /v1/stream with
//   Last-Event-ID reconnect), event persistence (append-only log + state snapshot), device identity, project mapping,
//   heartbeat → Offline / Unknown, deduplication and per-device ordering (both enforced by web/v3/ecosystem.js).
//
//   node tools/tower_relay.mjs serve [--port 8780] [--host 127.0.0.1] [--data DIR] [--public-read] [--test-clock]
//   node tools/tower_relay.mjs add-device <label>      → prints a device token ONCE (store it in the collector config)
//   node tools/tower_relay.mjs add-viewer <label>      → read-only token for the web viewer
//   node tools/tower_relay.mjs revoke <tokenId> | list
//   node tools/tower_relay.mjs admin '<json>'          → e.g. {"op":"map","key":"git:…","project":"P001","name":"…"}
//
// Data lives outside the repository (default ~/.ai-green-tower-relay) so real session metadata never reaches Git.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import { Ecosystem, SCHEMA_VERSION } from "../web/v3/ecosystem.js";

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.dirname(HERE);
const argv = process.argv.slice(2), cmd = argv[0] || "serve";
const opt = (k, d) => { const i = argv.indexOf("--" + k); return i < 0 ? d : argv[i + 1]; };
const flag = (k) => argv.includes("--" + k);
const DATA = path.resolve(opt("data", path.join(os.homedir(), ".ai-green-tower-relay")));
fs.mkdirSync(DATA, { recursive: true });
const F = { tokens: path.join(DATA, "tokens.json"), state: path.join(DATA, "state.json"), log: path.join(DATA, "events.jsonl"), admin: path.join(DATA, "admin.token") };
const sha = (s) => crypto.createHash("sha256").update(s).digest("hex");
const readJSON = (p, d) => { try { return JSON.parse(fs.readFileSync(p, "utf8")); } catch { return d; } };
const writeJSON = (p, o) => { fs.writeFileSync(p + ".tmp", JSON.stringify(o)); fs.renameSync(p + ".tmp", p); };
let tokens = readJSON(F.tokens, {});                 // tokenId → {scope, label, hash, created, revoked, device}
function newToken(scope, label) {
  const raw = `agt_${scope[0]}_` + crypto.randomBytes(24).toString("base64url"), id = "T-" + crypto.randomBytes(4).toString("hex");
  tokens[id] = { scope, label: String(label || scope).slice(0, 40), hash: sha(raw), created: Date.now() / 1000, revoked: false, device: null };
  writeJSON(F.tokens, tokens); return { id, raw };
}
if (!fs.existsSync(F.admin)) { const t = newToken("admin", "local admin"); fs.writeFileSync(F.admin, t.raw); }

// ---------------------------------------------------------------- CLI
if (cmd !== "serve") {
  if (cmd === "add-device" || cmd === "add-viewer") {
    const t = newToken(cmd === "add-device" ? "device" : "viewer", argv[1]);
    console.log(JSON.stringify({ tokenId: t.id, token: t.raw, note: "只顯示這一次；請存到 Collector 設定（不要放進 Git）" }));
  } else if (cmd === "revoke") { if (tokens[argv[1]]) { tokens[argv[1]].revoked = true; writeJSON(F.tokens, tokens); console.log("revoked", argv[1]); } else console.log("no such token"); }
  else if (cmd === "list") for (const [id, t] of Object.entries(tokens)) console.log(id, t.scope, t.label, t.revoked ? "REVOKED" : "active", t.device || "");
  else if (cmd === "admin") {
    const port = +opt("port", 8780), body = argv[1];
    const r = await fetch(`http://127.0.0.1:${port}/v1/admin`, { method: "POST", headers: { authorization: "Bearer " + fs.readFileSync(F.admin, "utf8").trim(), "content-type": "application/json" }, body });
    console.log(r.status, await r.text());
  } else console.log("usage: serve | add-device <label> | add-viewer <label> | revoke <id> | list | admin '<json>'");
  process.exit(0);
}

// ---------------------------------------------------------------- server
const RT = JSON.parse(fs.readFileSync(path.join(ROOT, "web/v3/data/runtime.json"), "utf8"));
const NAV = JSON.parse(fs.readFileSync(path.join(ROOT, "web/v3/data/nav.json"), "utf8"));
const saved = readJSON(F.state, null);
const eco = new Ecosystem({ floorTypes: RT.floor_registry.floor_types, officeAnchors: NAV.floors.OFFICE.anchors, state: saved?.eco });
let clockOffset = saved?.clockOffset || 0;          // --test-clock: the admin "advance" command moves time forward
const now = () => Date.now() / 1000 + clockOffset;
const PORT = +opt("port", 8780), HOST = opt("host", "127.0.0.1"), PUBLIC_READ = flag("public-read"), TEST_CLOCK = flag("test-clock");
const ORIGINS = (opt("origins", "http://localhost:8765,http://127.0.0.1:8765")).split(",");
const clients = new Set();
let lastSig = "";

let tokMtime = 0;
function auth(req, scopes) {
  try { const m = fs.statSync(F.tokens).mtimeMs; if (m !== tokMtime) { tokMtime = m; tokens = readJSON(F.tokens, tokens); } } catch {}   // tokens added / revoked by the CLI while serving
  const m = /^Bearer\s+(\S+)$/.exec(req.headers.authorization || ""); if (!m) return null;
  const h = sha(m[1]);
  for (const [id, t] of Object.entries(tokens)) if (t.hash === h && !t.revoked && scopes.includes(t.scope)) return { id, ...t };
  return null;
}
function persist() { writeJSON(F.state, { schema: SCHEMA_VERSION, saved: now(), clockOffset, eco: eco.save() }); }
function sig(v) { const { now: _, log, stats, ...rest } = v; return JSON.stringify(rest); }
function broadcast(force) {
  const v = eco.view(), s = sig(v);
  if (!force && s === lastSig) return;
  if (s !== lastSig) { eco.version++; v.version = eco.version; }
  lastSig = s; persist();
  const msg = `id: ${v.version}\nevent: state\ndata: ${JSON.stringify(v)}\n\n`;
  for (const c of clients) c.write(msg);
}
function send(res, code, obj, req) {
  const body = JSON.stringify(obj);
  res.writeHead(code, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...cors(req) }); res.end(body);
}
function cors(req) {
  const o = req?.headers.origin;
  return o && ORIGINS.includes(o) ? { "access-control-allow-origin": o, "access-control-allow-headers": "authorization, content-type, last-event-id", "access-control-allow-methods": "GET, POST, OPTIONS", vary: "origin" } : {};
}
function readBody(req, limit = 512 * 1024) {
  return new Promise((ok, fail) => { let n = 0; const ch = [];
    req.on("data", (c) => { n += c.length; if (n > limit) { fail(new Error("too large")); req.destroy(); } else ch.push(c); });
    req.on("end", () => ok(Buffer.concat(ch).toString("utf8"))); req.on("error", fail); });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://x");
  try {
    if (req.method === "OPTIONS") { res.writeHead(204, cors(req)); return res.end(); }
    if (url.pathname === "/v1/health") return send(res, 200, { ok: true, schema: SCHEMA_VERSION, version: eco.version, agents: Object.keys(eco.agents).length }, req);
    if (url.pathname === "/v1/ingest" && req.method === "POST") {
      const tok = auth(req, ["device"]); if (!tok) return send(res, 401, { error: "device token required" }, req);
      const body = JSON.parse(await readBody(req)), evs = Array.isArray(body.events) ? body.events.slice(0, 500) : [];
      const out = { accepted: 0, duplicates: 0, stale: 0, rejected: [] }, t = now();
      for (const [i, e] of evs.entries()) {
        if (tok.device && e?.device !== tok.device) { out.rejected.push({ i, error: "device mismatch (token bound to another device)" }); continue; }
        const r = eco.ingest(e, t);
        if (!r.ok) { out.rejected.push({ i, error: r.error }); continue; }
        if (!tok.device) { tokens[tok.id].device = e.device; tok.device = e.device; writeJSON(F.tokens, tokens); }   // bind on first use
        if (r.duplicate) out.duplicates++; else if (r.stale) out.stale++; else { out.accepted++; fs.appendFileSync(F.log, JSON.stringify({ recv: t, ...e }) + "\n"); }
      }
      broadcast(); return send(res, 200, { ...out, version: eco.version }, req);
    }
    if (url.pathname === "/v1/admin" && req.method === "POST") {
      if (!auth(req, ["admin"])) return send(res, 401, { error: "admin token required" }, req);
      const c = JSON.parse(await readBody(req));
      if (c.op === "advance") { if (!TEST_CLOCK) return send(res, 403, { error: "--test-clock not enabled" }, req); clockOffset += +c.sec || 0; eco.tick(now()); broadcast(); return send(res, 200, { ok: true, now: now() }, req); }
      if (c.op === "revoke") { if (!tokens[c.tokenId]) return send(res, 404, { error: "no token" }, req); tokens[c.tokenId].revoked = true; writeJSON(F.tokens, tokens); return send(res, 200, { ok: true }, req); }
      const r = eco.admin(c, now()); broadcast(); return send(res, r.ok ? 200 : 400, r, req);
    }
    const reader = PUBLIC_READ || auth(req, ["viewer", "admin"]);
    if (url.pathname === "/v1/state" && req.method === "GET") { if (!reader) return send(res, 401, { error: "viewer token required" }, req); eco.tick(now()); return send(res, 200, eco.view(), req); }
    if (url.pathname === "/v1/stream" && req.method === "GET") {
      if (!reader) return send(res, 401, { error: "viewer token required" }, req);
      res.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store", connection: "keep-alive", ...cors(req) });
      res.write("retry: 3000\n\n"); clients.add(res); req.on("close", () => clients.delete(res));
      const last = +(req.headers["last-event-id"] || url.searchParams.get("since") || -1);
      eco.tick(now()); const v = eco.view();
      if (last !== v.version) res.write(`id: ${v.version}\nevent: state\ndata: ${JSON.stringify(v)}\n\n`);   // reconnect: catch up with the current state
      return;
    }
    send(res, 404, { error: "not found" }, req);
  } catch (err) { send(res, 400, { error: String(err.message || err) }, req); }
});
setInterval(() => { eco.tick(now()); broadcast(); for (const c of clients) c.write(": keepalive\n\n"); }, 5000).unref?.();
eco.tick(now()); lastSig = sig(eco.view());
server.listen(PORT, HOST, () => console.log(`tower relay http://${HOST}:${PORT}  data=${DATA}${PUBLIC_READ ? "  (public read)" : ""}${TEST_CLOCK ? "  (test clock)" : ""}`));
