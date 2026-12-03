// AI Green Tower V3.1 — Phase 7 Agent ecosystem (pure ES module, shared by the web viewer, the local relay and the tests)
//
// Holds the *real-work* side of the tower, driven only by Collector events (spec §29–§32, §36, §37):
//   identity registry (one record per provider Session / Subagent), project mapping (projectKey → projectId → office floor),
//   cross-project state (visit / collaboration / assignment / permanent / return), Desk Registry, housing allocation,
//   lifecycle (New … Archived), device heartbeat → Offline / Unknown, and the dynamic floor stack.
// Life simulation (walking to the pantry, sleeping …) is NOT decided here; the viewer derives a visual behaviour from
// `realStatus` and labels it as simulation. Nothing in this module invents events: no event → no state change.
//
// Time is always passed in explicitly (seconds, unix), so the tests can run days of lifecycle in milliseconds.

export const SCHEMA_VERSION = 1;
export const PROVIDERS = {                       // support claims must come from verified event sources (§37)
  claude_code: { name: "Claude Code", verified: true, source: "本機 Claude Code 對話紀錄（tools/tower_collector.py）" },
  codex: { name: "Codex", verified: false, source: "尚未取得真實事件來源" },
  gemini: { name: "Gemini", verified: false, source: "尚未取得真實事件來源" },
};
export const T = {                               // policy constants (seconds)
  NEW_WINDOW: 60,                                // first 60 s after first sighting → New
  VISIT_DWELL: 90, VISIT_MIN_EVENTS: 2,          // other-project events must persist this long before the character moves
  RETURN_DWELL: 60,                              // hysteresis for going back home (no elevator ping-pong)
  ASSIGN_AFTER: 30 * 60,                         // a visit that lasts this long becomes a Temporary Assignment
  HB_TEMP: 90, HB_DISCONNECT: 15 * 60,           // device heartbeat missing → Temporarily Offline → Disconnected
  HOUSE_ELIGIBLE_AFTER: 5 * 60,                  // a Session must exist this long before it gets housing (short sessions never do)
  ARCHIVE_AFTER: 7 * 86400,                      // Ended → Archived (only then is housing released, unless held)
};
export const STATUS = ["working", "waiting", "idle", "error", "offline", "unknown"];
export const STATUS_NAME = { working: "工作中", waiting: "等待使用者", idle: "閒置", error: "錯誤", offline: "離線", unknown: "未知", ended: "已結束" };
export const LIFE_NAME = { New: "新加入", Active: "工作中", Idle: "閒置", TemporarilyOffline: "暫時離線", Disconnected: "連線中斷", Ended: "已結束", Archived: "已封存" };
export const REL_NAME = { home: "本專案", visit: "短暫拜訪", collaboration: "跨專案協作", assignment: "臨時支援", permanent: "已轉調", unknown: "未知" };
export const DESK_KIND_NAME = { assigned: "固定座位", temporary: "臨時座位", visitor: "訪客座位", shared: "共用座位" };
export const APPEARANCES = 25;

const ID_RE = /^[A-Za-z0-9_.:-]{1,80}$/, TOOL_RE = /^[A-Za-z0-9_.-]{1,40}$/;
export function hashId(s, n = 8) {               // FNV-1a 32 ×2 → base36 (stable, non-cryptographic: only for display ids)
  let h1 = 0x811c9dc5, h2 = 0x01000193 ^ 0x5bd1e995;
  for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); h1 = Math.imul(h1 ^ c, 16777619) >>> 0; h2 = Math.imul(h2 ^ c, 2246822519) >>> 0; }
  return (h1.toString(36) + h2.toString(36)).padStart(n, "0").slice(0, n);
}

// ---------------------------------------------------------------- event validation (privacy whitelist, §37)
// Only these fields survive. Anything else (prompts, paths, file contents, tokens) is dropped and counted.
const FIELDS = ["v", "id", "device", "epoch", "seq", "ts", "type", "provider", "session", "agent", "parent", "kind", "project", "alias", "status", "tool", "relation", "ended"];
export function sanitizeEvent(e) {
  if (!e || typeof e !== "object") return { error: "not an object" };
  const out = {}, dropped = Object.keys(e).filter((k) => !FIELDS.includes(k));
  for (const k of FIELDS) if (e[k] != null) out[k] = e[k];
  if (out.v !== SCHEMA_VERSION) return { error: "schema version" };
  if (!["heartbeat", "agent", "agent.end"].includes(out.type)) return { error: "type" };
  for (const k of ["id", "device", "session", "agent", "parent", "project"]) {
    if (out[k] == null) continue;
    if (typeof out[k] !== "string" || !ID_RE.test(out[k])) return { error: `${k}: must be an opaque id (no paths)` };
  }
  if (!out.id || !out.device || !Number.isFinite(out.seq) || !Number.isFinite(out.epoch) || !Number.isFinite(out.ts)) return { error: "id/device/epoch/seq/ts" };
  if (out.type !== "heartbeat") {
    if (!PROVIDERS[out.provider] && !/^[a-z0-9_]{2,24}$/.test(out.provider || "")) return { error: "provider" };
    if (!out.session) return { error: "session" };
    if (out.kind && !["session", "subagent"].includes(out.kind)) return { error: "kind" };
    if (out.status && !STATUS.includes(out.status)) return { error: "status" };
    if (out.tool != null && !TOOL_RE.test(out.tool)) return { error: "tool" };
    if (out.alias != null && (typeof out.alias !== "string" || out.alias.length > 40 || /[\\/:]/.test(out.alias))) return { error: "alias (no paths)" };
    if (out.relation != null && !["collab"].includes(out.relation)) return { error: "relation" };
  }
  return { event: out, dropped };
}

// ---------------------------------------------------------------- dynamic floor stack (same rule as blueprint_v3.floor_stack)
// office floors = max(1, projects); residential floors = max(1, ceil(housed/2), highest allocated floor) — never compacted.
const MODULE_OF = { LOBBY: "LobbyModule", REC: "RecreationModule", OFFICE: "OfficeModule", RES: "ResidentialModule", ROOF: "RooftopModule" };
export function towerStack(floorTypes, projectIds, resCount) {
  const off = Math.max(1, projectIds.length), stack = [["FL-LOBBY", "LOBBY", null], ["FL-REC", "REC", null]];
  for (let i = 0; i < off; i++) { const pid = projectIds[i] ?? null; stack.push([pid ? `FL-OFF-${pid}` : "FL-OFF-VACANT-01", "OFFICE", pid]); }
  for (let i = 0; i < Math.max(1, resCount); i++) stack.push([`FL-RES-${String(i + 1).padStart(3, "0")}`, "RES", null]);
  const floors = []; let z = 0;
  stack.forEach(([sid, t, pid], n) => {
    floors.push({ stable_id: sid, module: MODULE_OF[t], module_id: `MOD.${t}`, z: +z.toFixed(3), height: floorTypes[t].h, label: `${n + 1}F`, project_id: pid, units: t === "RES" ? ["A", "B"] : [] });
    z += floorTypes[t].h;
  });
  floors.push({ stable_id: "FL-ROOF", module: MODULE_OF.ROOF, module_id: "MOD.ROOF", z: +z.toFixed(3), height: floorTypes.ROOF.h, label: "RF", project_id: null, units: [] });
  return { floors, core: { pit_z: 0, overrun_z: +z.toFixed(3), cabins_parked: "FL-LOBBY" }, roof_top_z: +(z + floorTypes.ROOF.h).toFixed(3) };
}
// desk pool of one office floor, from the nav anchors (interaction kind decides the registry type; no hard-coded ids)
export function deskPool(officeAnchors) {
  const pool = [];
  const kindOf = { lead_work: "assigned", agent_work: "assigned", visitor_work: "visitor", focus_work: "temporary", collaborate: "shared" };
  for (const a of officeAnchors) {
    const k = kindOf[a.interaction]; if (!k) continue;
    for (let s = 0; s < (a.capacity || 1); s++) pool.push({ anchor: a.id, slot: s, kind: k, lead: a.interaction === "lead_work", key: (a.capacity || 1) > 1 ? `${a.id}#${s}` : a.id });
  }
  return pool;
}

// ---------------------------------------------------------------- the registry
export class Ecosystem {
  constructor(opts) {
    this.floorTypes = opts.floorTypes;           // RT.floor_registry.floor_types
    this.pool = deskPool(opts.officeAnchors);    // nav.floors.OFFICE.anchors
    this.reset();
    if (opts.state) this.load(opts.state);
  }
  reset() {
    this.version = 0; this.now = 0;
    this.projects = {};      // projectId → {id, name, keys:[], createdAt, order}
    this.keyMap = {};        // projectKey → projectId (Project Mapping; set by first sighting or by the admin)
    this.agents = {};        // agentKey → identity record (§29)
    this.devices = {};       // deviceId → {id, lastHb, lastEvent, epoch, seq}
    this.housing = {};       // dormRoomId ("FL-RES-001-A") → employeeId
    this.holds = {};         // employeeId → true (retention hold: never released automatically)
    this.desks = {};         // `${floorId}/${deskKey}` → {assignedTo, holder, holderKind}
    this.seen = [];          // recent event ids (dedup ring)
    this.log = [];           // ecosystem decisions (audit trail, kept short)
    this.stats = { events: 0, duplicates: 0, stale: 0, rejected: 0, dropped_fields: 0, blips: 0 };
    this.nextProject = 1; this.nextAppearance = {};
  }
  // ---------- persistence: the relay saves this after every change; reloading must not move anyone (§31)
  save() { const { floorTypes, pool, ...s } = this; return JSON.parse(JSON.stringify(s)); }
  load(s) { Object.assign(this, JSON.parse(JSON.stringify(s))); }
  note(msg) { this.log.push([+this.now.toFixed(1), msg]); if (this.log.length > 400) this.log.splice(0, this.log.length - 400); }

  // ---------- event ingestion
  ingest(raw, now) {
    const r = sanitizeEvent(raw);
    if (r.error) { this.stats.rejected++; return { ok: false, error: r.error }; }
    const e = r.event; this.stats.dropped_fields += r.dropped.length;
    if (this.seen.includes(e.id)) { this.stats.duplicates++; return { ok: true, duplicate: true }; }
    this.seen.push(e.id); if (this.seen.length > 5000) this.seen.splice(0, 1000);
    this.tick(now);
    const ts = Math.min(e.ts, now);                                  // device clocks may run ahead: never accept the future
    const d = this.devices[e.device] ||= { id: e.device, lastHb: 0, lastEvent: 0, epoch: 0, seq: -1, first: ts };
    d.lastHb = Math.max(d.lastHb, ts); d.lastEvent = Math.max(d.lastEvent, ts);
    if (e.epoch > d.epoch || (e.epoch === d.epoch && e.seq > d.seq)) { d.epoch = e.epoch; d.seq = e.seq; }
    this.stats.events++;
    if (e.type === "heartbeat") { this.tick(now); return { ok: true }; }
    const key = `${e.provider}:${e.device}:${e.session}` + (e.agent ? `:${e.agent}` : "");
    let a = this.agents[key];
    if (a && (e.epoch < a.order[0] || (e.epoch === a.order[0] && e.seq <= a.order[1]))) { this.stats.stale++; return { ok: true, stale: true }; }
    if (!a) a = this.agents[key] = this.newAgent(key, e, ts);
    if (a.archived) { this.stats.stale++; return { ok: true, archived: true }; }
    a.order = [e.epoch, e.seq]; a.lastSeenAt = Math.max(a.lastSeenAt, ts); a.events++;
    if (e.type === "agent.end" || e.ended) { if (!a.ended) { a.ended = true; a.endedAt = ts; a.status = "offline"; this.note(`${a.agentId} 結束`); } }
    else {
      if (a.ended) { a.ended = false; a.endedAt = null; this.note(`${a.agentId} 重新出現`); }
      if (e.status) a.status = e.status;
      a.currentTool = e.status === "working" ? e.tool || null : null;
      a.currentTask = e.status === "working" ? (e.tool ? `使用工具 ${e.tool}` : "思考中") : STATUS_NAME[a.status] || a.status;
    }
    if (e.project) this.projectEvent(a, e, ts);
    this.tick(now); this.version++;
    return { ok: true };
  }
  newAgent(key, e, ts) {
    const sub = e.kind === "subagent" || !!e.agent;
    const parentKey = sub ? `${e.provider}:${e.device}:${e.session}` : null;
    const app = this.pickAppearance(key);
    const rec = {
      key, provider: e.provider, deviceId: e.device, sessionId: e.session, agentId: (sub ? "SA-" : "S-") + hashId(key, 8),
      parentAgentId: parentKey ? "S-" + hashId(parentKey, 8) : null, parentKey, kind: sub ? "subagent" : "session",
      employeeId: "E-" + hashId("emp|" + key, 8), appearanceId: app,
      homeProjectId: null, currentProjectId: null, relation: "unknown", relSince: ts, candidate: null,
      homeFloorId: null, currentFloorId: null, targetFloorId: null,
      assignedDeskId: null, temporaryDeskId: null, dormRoomId: null,
      currentTask: null, currentTool: null, status: e.status || "unknown", lastSeenAt: ts, firstSeenAt: ts,
      movementState: null, lifecycle: "New", ended: false, endedAt: null, archived: false, events: 0, order: [-1, -1],
    };
    this.note(`${rec.agentId} 新加入（${PROVIDERS[e.provider]?.name || e.provider}，${rec.kind === "session" ? "組長" : "組員"}）`);
    return rec;
  }
  pickAppearance(key) {                          // least-used look first; ties broken by the identity hash (stable)
    const used = new Array(APPEARANCES).fill(0);
    for (const a of Object.values(this.agents)) if (!a.archived) used[+a.appearanceId.slice(4) - 1]++;
    const h = parseInt(hashId("look|" + key, 6), 36), min = Math.min(...used);
    for (let k = 0; k < APPEARANCES; k++) { const i = (h + k) % APPEARANCES; if (used[i] === min) return `APP-${String(i + 1).padStart(2, "0")}`; }
  }
  projectOf(key, alias) {
    let pid = this.keyMap[key];
    if (!pid) {
      pid = `P${String(this.nextProject++).padStart(3, "0")}`;
      this.keyMap[key] = pid; this.projects[pid] = { id: pid, name: alias || `專案 ${pid}`, keys: [key], order: this.nextProject, mapped: false, pinned: false };
      this.note(`新專案 ${pid}（${alias || "未命名"}）`);
    } else if (alias && this.projects[pid] && !this.projects[pid].mapped && this.projects[pid].name.startsWith("專案 ")) this.projects[pid].name = alias;
    return pid;
  }
  // cross-project logic (§30): a single short event in another project never moves anyone
  projectEvent(a, e, ts) {
    const pid = this.projectOf(e.project, e.alias);
    if (!a.homeProjectId) {                      // first project seen = home (a Subagent working for its parent's project too)
      const parent = a.parentKey && this.agents[a.parentKey];
      a.homeProjectId = parent?.homeProjectId || pid; a.currentProjectId = pid;
      a.relation = pid === a.homeProjectId ? "home" : "collaboration"; a.relSince = ts; return;
    }
    if (pid === a.currentProjectId) { a.candidate = null; return; }
    const c = a.candidate;
    if (!c || c.pid !== pid) { a.candidate = { pid, since: ts, n: 1, collab: e.relation === "collab" }; return; }
    c.n++; c.collab ||= e.relation === "collab";
    const need = pid === a.homeProjectId ? T.RETURN_DWELL : T.VISIT_DWELL;
    if (ts - c.since >= need && c.n >= T.VISIT_MIN_EVENTS) this.moveProject(a, pid, ts, c.collab);
  }
  moveProject(a, pid, ts, collab) {
    const from = a.currentProjectId; a.currentProjectId = pid; a.candidate = null; a.relSince = ts;
    const parent = a.parentKey && this.agents[a.parentKey];
    if (pid === a.homeProjectId) a.relation = "home";
    else a.relation = collab || (parent && parent.currentProjectId === pid && parent.homeProjectId !== pid) ? "collaboration" : "visit";
    this.note(`${a.agentId}：${from} → ${pid}（${REL_NAME[a.relation]}）`);
  }
  // explicit admin / task information (the only way to change the home project or release housing)
  admin(cmd, now) {
    this.tick(now);
    const a = cmd.agent && Object.values(this.agents).find((x) => x.agentId === cmd.agent);
    if (cmd.op === "reassign" && a && this.projects[cmd.project]) {
      const old = a.homeProjectId; a.homeProjectId = cmd.project; a.currentProjectId = cmd.project; a.relation = "home"; a.relSince = now;
      this.freeDesk(a, "assigned"); this.note(`${a.agentId} 永久轉調 ${old} → ${cmd.project}`);
    } else if (cmd.op === "map" && cmd.key && this.projects[cmd.project]) {          // project mapping: merge a key into a project
      const old = this.keyMap[cmd.key]; this.keyMap[cmd.key] = cmd.project; this.projects[cmd.project].keys.push(cmd.key); this.projects[cmd.project].mapped = true;
      if (cmd.name) this.projects[cmd.project].name = cmd.name;
      if (old && old !== cmd.project) {
        this.projects[old].keys = this.projects[old].keys.filter((k) => k !== cmd.key);
        for (const x of Object.values(this.agents)) { if (x.homeProjectId === old) x.homeProjectId = cmd.project; if (x.currentProjectId === old) x.currentProjectId = cmd.project; }
        if (!this.projects[old].keys.length) { delete this.projects[old]; this.dropFloorDesks(`FL-OFF-${old}`); }
      }
      this.note(`專案對應：${cmd.key} → ${cmd.project}`);
    } else if (cmd.op === "pin" && this.projects[cmd.project]) this.projects[cmd.project].pinned = !!cmd.on;
    else if (cmd.op === "name" && this.projects[cmd.project]) { this.projects[cmd.project].name = String(cmd.name).slice(0, 40); this.projects[cmd.project].mapped = true; }
    else if (cmd.op === "hold" && a) this.holds[a.employeeId] = true;
    else if (cmd.op === "release" && a) { delete this.holds[a.employeeId]; this.releaseHousing(a, "使用者明確釋放"); a.housingReleased = true; }
    else if (cmd.op === "archive_project" && this.projects[cmd.project]) {
      if (Object.values(this.agents).some((x) => !x.archived && (x.homeProjectId === cmd.project || x.currentProjectId === cmd.project))) return { ok: false, error: "project still has agents" };
      delete this.projects[cmd.project]; this.dropFloorDesks(`FL-OFF-${cmd.project}`);
    } else return { ok: false, error: "bad admin command" };
    this.tick(now); this.version++; return { ok: true };
  }

  // ---------- time-driven state: lifecycle, housing, desks (idempotent; call as often as you like)
  tick(now) {
    if (now < this.now) now = this.now; this.now = now;
    for (const a of Object.values(this.agents)) {
      if (a.archived) continue;
      const d = this.devices[a.deviceId], hb = d ? now - d.lastHb : Infinity;
      if (a.ended && now - a.endedAt >= T.ARCHIVE_AFTER) { a.archived = true; a.lifecycle = "Archived"; this.freeDesk(a, "all"); this.releaseHousing(a, "封存"); this.note(`${a.agentId} 封存`); continue; }
      a.lifecycle = a.ended ? "Ended" : hb > T.HB_DISCONNECT ? "Disconnected" : hb > T.HB_TEMP || a.status === "offline" ? "TemporarilyOffline"
        : now - a.firstSeenAt < T.NEW_WINDOW ? "New" : ["working", "waiting", "error"].includes(a.status) ? "Active" : a.status === "idle" ? "Idle" : "Idle";
      // realStatus = what the tower may claim; never "working" once the agent ended or its device went silent (§36)
      a.realStatus = a.ended ? "ended" : hb > T.HB_DISCONNECT ? "offline" : hb > T.HB_TEMP ? "unknown" : a.status;
      if (a.candidate && now - a.candidate.since > T.ASSIGN_AFTER) a.candidate = null;   // stale candidate (single blip) expires
      if (a.relation === "visit" && now - a.relSince >= T.ASSIGN_AFTER) { a.relation = "assignment"; this.note(`${a.agentId} 拜訪轉為臨時支援`); }
      if (a.candidate && a.candidate.n === 1 && now - a.candidate.since > T.VISIT_DWELL * 2) { this.stats.blips++; a.candidate = null; }
    }
    this.allocateHousing(now); this.allocateDesks();
    for (const a of Object.values(this.agents)) {
      a.homeFloorId = a.homeProjectId && this.projects[a.homeProjectId] ? `FL-OFF-${a.homeProjectId}` : null;
      a.currentFloorId = a.currentProjectId && this.projects[a.currentProjectId] ? `FL-OFF-${a.currentProjectId}` : a.homeFloorId;
    }
  }
  housingEligible(a, now) {                      // stable employees only: Sessions that existed for a while; Subagents never
    return a.kind === "session" && !a.archived && !a.ended && !a.housingReleased && now - a.firstSeenAt >= T.HOUSE_ELIGIBLE_AFTER;
  }
  allocateHousing(now) {
    for (const a of Object.values(this.agents).sort((p, q) => p.firstSeenAt - q.firstSeenAt || (p.key < q.key ? -1 : 1))) {
      if (a.dormRoomId || !this.housingEligible(a, now)) continue;
      for (let f = 1; ; f++) {                   // lowest free unit; floors above are created only when all lower units are taken
        const u = ["A", "B"].map((x) => `FL-RES-${String(f).padStart(3, "0")}-${x}`).find((r) => !this.housing[r]);
        if (u) { this.housing[u] = a.employeeId; a.dormRoomId = u; this.note(`${a.agentId} 分配住宅 ${u}`); break; }
      }
    }
  }
  releaseHousing(a, why) {
    if (!a.dormRoomId || this.holds[a.employeeId]) return;
    delete this.housing[a.dormRoomId]; this.note(`${a.agentId} 釋放住宅 ${a.dormRoomId}（${why}）`); a.dormRoomId = null;
  }
  resFloorCount() {
    let top = 0; for (const r of Object.keys(this.housing)) top = Math.max(top, +r.slice(7, 10));
    return Math.max(1, Math.ceil(Object.keys(this.housing).length / 2), top);
  }
  // a project gets an office floor only while a live agent belongs to / works in it (or the admin pinned it):
  // a single blip into another folder registers the key but never creates a floor (§30)
  projectIds() {
    const live = new Set(); for (const a of Object.values(this.agents)) if (!a.archived) { live.add(a.homeProjectId); live.add(a.currentProjectId); }
    return Object.values(this.projects).filter((p) => p.pinned || live.has(p.id)).sort((a, b) => a.order - b.order).map((p) => p.id);
  }
  stack() { return towerStack(this.floorTypes, this.projectIds(), this.resFloorCount()); }

  // ---------- Desk Registry (§32): one occupant per desk; visitors use visitor desks first; temporary desks are released
  deskId(floorId, d) { return `${floorId}/${d.key}`; }
  freeDesk(a, which) {
    for (const [id, s] of Object.entries(this.desks)) {
      if ((which === "all" || which === "assigned") && s.assignedTo === a.agentId) s.assignedTo = null;
      if (s.holder === a.agentId) s.holder = null;
    }
    if (which === "all" || which === "assigned") a.assignedDeskId = null;
    a.temporaryDeskId = null;
  }
  dropFloorDesks(fid) { for (const id of Object.keys(this.desks)) if (id.startsWith(fid + "/")) delete this.desks[id];
    for (const a of Object.values(this.agents)) { if (a.assignedDeskId?.startsWith(fid + "/")) a.assignedDeskId = null; if (a.temporaryDeskId?.startsWith(fid + "/")) a.temporaryDeskId = null; } }
  allocateDesks() {
    const live = Object.values(this.agents).filter((a) => !a.archived).sort((p, q) => p.firstSeenAt - q.firstSeenAt || (p.key < q.key ? -1 : 1));
    const act = new Set(this.projectIds().map((p) => `FL-OFF-${p}`));
    for (const id of Object.keys(this.desks)) if (!act.has(id.split("/")[0])) this.dropFloorDesks(id.split("/")[0]);
    for (const fid of act) for (const d of this.pool) this.desks[this.deskId(fid, d)] ||= { assignedTo: null, holder: null };
    // 1) assigned desks: Sessions on their home floor (leads first on lead desks); kept while not archived — also while away
    for (const a of live) {
      if (a.kind !== "session" || !a.homeProjectId || !act.has(`FL-OFF-${a.homeProjectId}`)) continue;
      const fid = `FL-OFF-${a.homeProjectId}`;
      if (a.assignedDeskId && !a.assignedDeskId.startsWith(fid + "/")) { this.desks[a.assignedDeskId] && (this.desks[a.assignedDeskId].assignedTo = null); a.assignedDeskId = null; }
      if (a.assignedDeskId) continue;
      const cand = this.pool.filter((d) => d.kind === "assigned").sort((p, q) => q.lead - p.lead);
      const d = cand.find((x) => { const s = this.desks[this.deskId(fid, x)]; return !s.assignedTo && !s.holder; });
      if (d) { a.assignedDeskId = this.deskId(fid, d); this.desks[a.assignedDeskId].assignedTo = a.agentId; }
    }
    // 2) where does each agent sit right now? (only agents doing real work hold a desk; idle ones leave temporary desks)
    for (const a of live) {
      const working = ["working", "waiting", "error"].includes(a.realStatus) && a.currentProjectId && act.has(`FL-OFF-${a.currentProjectId}`);
      const fid = working ? `FL-OFF-${a.currentProjectId}` : null;
      const own = a.assignedDeskId && fid && a.assignedDeskId.startsWith(fid + "/") ? a.assignedDeskId : null;
      if (a.temporaryDeskId && (!working || own || !a.temporaryDeskId.startsWith(fid + "/"))) { this.desks[a.temporaryDeskId] && (this.desks[a.temporaryDeskId].holder = null); a.temporaryDeskId = null; }
      if (own) { const s = this.desks[own]; if (!s.holder || s.holder === a.agentId) s.holder = a.agentId; continue; }
      if (a.assignedDeskId && this.desks[a.assignedDeskId]?.holder === a.agentId) this.desks[a.assignedDeskId].holder = null;
      if (!working || a.temporaryDeskId) continue;
      const visitor = a.currentProjectId !== a.homeProjectId;
      const order = visitor ? ["visitor", "temporary", "shared"] : ["temporary", "shared", "visitor"];
      let got = null;
      for (const k of order) {
        got = this.pool.find((d) => { if (d.kind !== k) return false; const s = this.desks[this.deskId(fid, d)]; return !s.holder && !s.assignedTo; });
        if (got) break;
      }
      if (got) { a.temporaryDeskId = this.deskId(fid, got); this.desks[a.temporaryDeskId].holder = a.agentId; }
      else if (!a.noDeskNoted) { a.noDeskNoted = true; this.note(`${a.agentId} 座位不足（仍顯示人物）`); }
    }
  }
  deskTable() {                                  // Assigned / Temporary / Visitor / Shared × Reserved / Occupied / Available
    const out = [];
    for (const [id, s] of Object.entries(this.desks)) {
      const key = id.split("/")[1], d = this.pool.find((x) => x.key === key);
      out.push({ id, floor: id.split("/")[0], anchor: d.anchor, slot: d.slot, kind: d.kind, assignedTo: s.assignedTo, holder: s.holder,
        status: s.holder ? "occupied" : s.assignedTo ? "reserved" : "available" });
    }
    return out;
  }
  // ---------- what the viewer needs (no device / session ids leave the relay except as opaque hashes)
  view() {
    const agents = Object.values(this.agents).filter((a) => !a.archived).map((a) => {
      const { key, parentKey, sessionId, order, candidate, noDeskNoted, ...pub } = a;
      return { ...pub, deviceId: "D-" + hashId(a.deviceId, 6), displayName: `${PROVIDERS[a.provider]?.name || a.provider} ${a.kind === "session" ? "組長" : "組員"} ${a.agentId.slice(-4).toUpperCase()}` };
    });
    const devices = Object.values(this.devices).map((d) => ({ id: "D-" + hashId(d.id, 6), lastHb: d.lastHb, state: this.now - d.lastHb > T.HB_DISCONNECT ? "offline" : this.now - d.lastHb > T.HB_TEMP ? "unknown" : "online" }));
    return { schema: SCHEMA_VERSION, version: this.version, now: this.now, stack: this.stack(), projects: this.projectIds().map((p) => ({ ...this.projects[p], keys: undefined, keyCount: this.projects[p].keys.length })),
      agents, devices, desks: this.deskTable(), housing: { ...this.housing }, stats: { ...this.stats }, log: this.log.slice(-30), providers: PROVIDERS };
  }
}
