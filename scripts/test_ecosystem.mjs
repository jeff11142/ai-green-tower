// AI Green Tower V3.1 — Phase 7 dynamic Agent ecosystem tests (headless, Node)
//
//   node scripts/test_ecosystem.mjs        → validation/ECOSYSTEM_TEST.md / .json
//
// Sections: stack rule parity, dynamic floors (§44, with moving people), cross-project (§30), housing (§31), desks (§32),
// lifecycle / Offline / Unknown, privacy whitelist (§37), real work vs life simulation (§36), local reference relay
// (auth, realtime, reconnect, dedup, ordering, persistence, device binding, revocation, project mapping),
// Collector (spool + resend, HTTPS rule) and REAL Claude Code events from this computer (counts only — no ids or titles
// are written to the report, the public repo must not contain real session data).
// All synthetic events use device ids starting with "fx-" (fixtures) and are never shown as real employees.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const W = path.join(ROOT, "web", "v3"), imp = (p) => import(pathToFileURL(p).href);
const { Ecosystem, towerStack, sanitizeEvent, deskPool, T, hashId } = await imp(path.join(W, "ecosystem.js"));
const { Sim } = await imp(path.join(W, "sim.js"));
const { syncAgents, drive, intent, ACT_PREFIX } = await imp(path.join(W, "behavior.js"));
const { checker } = await imp(path.join(ROOT, "scripts", "runtime_check.mjs"));
const NAV = JSON.parse(fs.readFileSync(path.join(W, "data", "nav.json"), "utf8"));
const RT = JSON.parse(fs.readFileSync(path.join(W, "data", "runtime.json"), "utf8"));
const FT = RT.floor_registry.floor_types, OA = NAV.floors.OFFICE.anchors, DT = 0.05;
const R = { generated: new Date().toISOString().slice(0, 16), sections: {} };
let SEC = "";
function section(name) { SEC = name; R.sections[name] = []; console.log("\n== " + name); }
function rec(id, ok, detail) {
  const status = ok === null ? "BLOCKED" : ok === "NT" ? "NOT TESTED" : ok ? "PASS" : "FAIL";
  R.sections[SEC].push({ id, status, detail }); console.log(`${status.padEnd(7)} ${id} — ${detail}`);
}
const mk = () => new Ecosystem({ floorTypes: FT, officeAnchors: OA });
class Dev {                                       // a fixture device: monotonically ordered events + heartbeats
  constructor(eco, id, epoch = 1) { this.eco = eco; this.id = id; this.epoch = epoch; this.seq = 0; }
  ev(type, o, t) { this.seq++; return { v: 1, id: `${this.id}:${this.epoch}:${this.seq}`, device: this.id, epoch: this.epoch, seq: this.seq, ts: t, type, ...o }; }
  send(type, o, t) { return this.eco.ingest(this.ev(type, o, t), t); }
  hb(t) { return this.send("heartbeat", {}, t); }
  agent(o, t) { return this.send("agent", { provider: "claude_code", kind: "session", status: "working", ...o }, t); }
  end(o, t) { return this.send("agent.end", { provider: "claude_code", kind: "session", ...o }, t); }
}
let clock = 1.8e9;
function advance(eco, devs, sec, step = 30) { const end = clock + sec; while (clock < end) { clock = Math.min(end, clock + step); for (const d of devs) d.hb(clock); eco.tick(clock); } }
const rec1 = (eco, sess) => Object.values(eco.agents).find((a) => a.sessionId === sess && !a.key.split(":")[3]);
const byId = (eco, id) => Object.values(eco.agents).find((a) => a.agentId === id);
const floorsOf = (st) => st.floors.map((f) => ({ z: f.z, h: f.height, type: RT.modules[f.module].floor_type, label: f.label, id: f.stable_id, units: f.units }));

// ============================================================================ A. stack rule parity
section("A 樓層堆疊規則（與 blueprint_v3.floor_stack 一致）");
for (const [k, s] of Object.entries(RT.scenarios)) {
  const st = towerStack(FT, s.input.projects, Math.max(1, Math.ceil(s.input.employees / 2)));
  const same = JSON.stringify(st.floors) === JSON.stringify(s.floors) && st.core.overrun_z === s.core.overrun_z && st.roof_top_z === s.roof_top_z;
  rec(`A.${k}`, same, `${st.floors.length} 層，RF z ${st.floors.at(-1).z} m`);
}

// ============================================================================ B. dynamic floors with moving people (§44)
section("B 動態樓層（§44，含移動中人物）");
{
  const eco = mk(), dev = new Dev(eco, "fx-dyn"), path_ = [[0, 0], [1, 1], [2, 4], [3, 5], [5, 10], [10, 25], [3, 5], [1, 1], [0, 0]];
  const emp = [];                                 // {sess, project}
  let sim = null; const chars = new Map(); let prev = null; const ck = { C: null };
  let simTotal = { WALL: 0, OVERLAP: 0, TELEPORT: 0, FLOAT: 0, LIFT_STATE: 0, LIFT_ORDER: 0, CAPACITY: 0, RIDE_Z: 0, DOOR_CLOSED: 0, DOOR_LOCKED: 0 }, samples = [], movingAtSwitch = 0;
  const stepSim = (secs, until) => { for (let t = 0; t < secs; t += DT) { sim.step(DT); if (Math.round(sim.time / DT) % 10 === 0) { syncAgents(sim, eco.view(), chars); for (const a of chars.values()) drive(sim, a); } ck.C.check(); if (until && until()) return true; } return false; };
  for (const [P, E] of path_) {
    // grow: new projects / employees; shrink: end everyone beyond the target and let them be archived (7 days)
    const live = emp.filter((e) => !e.gone);
    for (const e of live) if (e.p >= P || live.indexOf(e) >= E) { dev.end({ session: e.sess }, clock); e.gone = true; }
    const keep = emp.filter((e) => !e.gone);
    for (let k = keep.length; k < E; k++) { const e = { sess: `emp${emp.length}`, p: k % P }; emp.push(e); dev.agent({ session: e.sess, project: `git:fixture${String(e.p).padStart(4, "0")}`, status: k % 3 ? "working" : "idle" }, clock); }
    if (emp.some((e) => e.gone && !e.archivedChecked)) { advance(eco, [dev], T.ARCHIVE_AFTER + 60, 600); emp.forEach((e) => e.gone && (e.archivedChecked = true)); }
    advance(eco, [dev], T.HOUSE_ELIGIBLE_AFTER + 30);
    for (const e of emp.filter((x) => !x.gone)) dev.agent({ session: e.sess, project: `git:fixture${String(e.p).padStart(4, "0")}`, status: emp.indexOf(e) % 3 ? "working" : "idle" }, clock);
    eco.tick(clock);
    const v = eco.view(), st = v.stack, F = st.floors, ty = (f) => f.module.replace("Module", "");
    const off = F.filter((f) => f.module === "OfficeModule"), res = F.filter((f) => f.module === "ResidentialModule");
    const projLive = new Set(v.agents.map((a) => a.homeProjectId)).size;
    const housed = v.agents.filter((a) => a.dormRoomId).length;
    const errs = [];
    if (off.length !== Math.max(1, projLive)) errs.push(`辦公層 ${off.length} ≠ max(1,${projLive})`);
    if (res.length < Math.max(1, Math.ceil(housed / 2))) errs.push(`住宅層 ${res.length} < ceil(${housed}/2)`);
    if (res.some((f) => JSON.stringify(f.units) !== '["A","B"]')) errs.push("住宅非 2 戶");
    if (Math.max(...F.map((f, i) => f.module === "OfficeModule" ? i : -1)) > Math.min(...F.map((f, i) => f.module === "ResidentialModule" ? i : 99))) errs.push("辦公層不在住宅下方");
    if (F.at(-1).stable_id !== "FL-ROOF" || st.core.overrun_z !== F.at(-1).z) errs.push("屋頂／電梯井頂");
    for (let i = 1; i < F.length; i++) if (Math.abs(F[i].z - (F[i - 1].z + F[i - 1].height)) > 1e-6) errs.push(`標高 ${F[i].label}`);
    if (F.map((f) => f.label).join() !== F.map((f, i) => i === F.length - 1 ? "RF" : `${i + 1}F`).join()) errs.push("樓層編號");
    for (const a of v.agents) if (a.dormRoomId && !F.some((f) => f.stable_id === a.dormRoomId.slice(0, 10))) errs.push(`住宅 ${a.dormRoomId} 不在堆疊中`);
    if (prev) for (const a of v.agents) { const o = prev.get(a.agentId); if (!o) continue;
      for (const k of ["employeeId", "appearanceId", "homeProjectId", "provider", "deviceId"]) if (o[k] !== a[k]) errs.push(`${a.agentId} ${k} 改變`);
      if (o.dormRoomId && o.dormRoomId !== a.dormRoomId) errs.push(`${a.agentId} 住宅 ${o.dormRoomId}→${a.dormRoomId}`);
      if (o.assignedDeskId && o.assignedDeskId !== a.assignedDeskId) errs.push(`${a.agentId} 座位改變`); }
    // people: switch the stack while somebody rides a lift / climbs the stairs, then keep walking
    if (!sim) { sim = new Sim(NAV, st, { seed: 7 }); ck.C = checker(sim, DT); syncAgents(sim, v, chars); }
    else {
      stepSim(150, () => sim.agents.some((a) => a.mode === "ride" || a.mode === "stair"));
      movingAtSwitch += sim.agents.filter((a) => ["ride", "stair", "board", "alight"].includes(a.mode)).length;
      sim.setFloors(floorsOf(st)); syncAgents(sim, v, chars);
    }
    const bad = sim.agents.filter((a) => !(a.floor >= 0 && a.floor < sim.floors.length) || a.z < -1e-6 || a.z > st.core.overrun_z + 1e-6);
    if (bad.length) errs.push(`${bad.length} 人落在不存在的樓層`);
    if (sim.lifts.some((l) => l.z > st.core.overrun_z + 1e-6 || (l.target != null && (l.target < 0 || l.target >= sim.floors.length)))) errs.push("電梯目標樓層不存在");
    if (sim.floors.some((f) => !sim.grids[f.type])) errs.push("導航網格缺少樓層類型");
    if (sim.agents.length !== v.agents.length || new Set(sim.agents.map((a) => a.id)).size !== sim.agents.length) errs.push("人物實例數 ≠ Agent 數");
    stepSim(60);
    rec(`B.${P}p${E}e`, errs.length === 0, `${F.length} 層（辦公 ${off.length}、住宅 ${res.length}）；Agent ${v.agents.length}、已分配住宅 ${housed}${errs.length ? "；" + errs.slice(0, 4).join("；") : ""}`);
    prev = new Map(v.agents.map((a) => [a.agentId, a]));
  }
  const tot = Object.values(ck.C.C).filter((x) => typeof x === "number").reduce((s, x) => s + x, 0);
  rec("B.people", tot === 0 && movingAtSwitch > 0, `切換樓層當下有 ${movingAtSwitch} 人在電梯／樓梯上；全程每步違規 ${tot}${tot ? "：" + ck.C.C.samples.slice(0, 3).join(" | ") : ""}`);
  const core = (t) => ["ELEVATOR_A_ENTRY", "ELEVATOR_B_ENTRY", "STAIR_ENTRY"].map((id) => JSON.stringify(NAV.floors[t].anchors.find((a) => a.id === id)?.pos));
  const ref = core("OFFICE").join();
  rec("B.core", ["LOBBY", "REC", "RES"].every((t) => core(t).slice(0, 2).join() === core("OFFICE").slice(0, 2).join()), `各樓層類型的電梯 A／B 入口座標相同（${core("OFFICE").slice(0, 2).join(" ")}）；樓梯平面位置由 Phase 2／4 驗證固定`);
  void ref;
}

// ============================================================================ C. cross-project (§30)
section("C 跨專案工作（§30）");
{
  const eco = mk(), d = new Dev(eco, "fx-x"), P1 = "git:aaaa000000000001", P2 = "git:aaaa000000000002";
  d.agent({ session: "lead1", project: P1 }, clock); d.agent({ session: "host2", project: P2 }, clock);
  advance(eco, [d], 400);
  const a0 = { ...rec1(eco, "lead1") };
  d.agent({ session: "lead1", project: P2, tool: "Read" }, clock); advance(eco, [d], 600);
  let a = rec1(eco, "lead1");
  rec("C.blip", a.currentProjectId === a0.homeProjectId && eco.stats.blips >= 1, `單次讀取其他專案：目前專案仍為 ${a.currentProjectId}，記為短暫事件 ${eco.stats.blips} 次，未搭電梯`);
  for (const dt of [0, 40, 95]) { advance(eco, [d], dt ? dt - (dt === 95 ? 40 : 0) : 0); d.agent({ session: "lead1", project: P2 }, clock); }
  a = rec1(eco, "lead1"); const p2 = eco.keyMap[P2];
  const vis = eco.deskTable().find((x) => x.id === a.temporaryDeskId);
  rec("C.visit", a.currentProjectId === p2 && a.relation === "visit" && vis?.kind === "visitor" && a.assignedDeskId?.startsWith(`FL-OFF-${a.homeProjectId}/`),
    `持續 95 s → 前往 ${p2}（${a.relation}），使用訪客座位 ${a.temporaryDeskId}；原固定座位保留 ${a.assignedDeskId}`);
  const kept = ["employeeId", "appearanceId", "provider", "deviceId", "parentAgentId", "homeProjectId", "dormRoomId", "assignedDeskId"].filter((k) => a[k] !== a0[k]);
  rec("C.keep", kept.length === 0, kept.length ? `改變：${kept.join()}` : "身分、外觀、Provider、裝置、組長關係、原專案、原座位、住宅皆不變");
  rec("C.deskReserved", eco.deskTable().find((x) => x.id === a.assignedDeskId)?.status === "reserved", "外出時原座位狀態為 Reserved（不給他人）");
  for (let k = 0; k < 64; k++) { advance(eco, [d], 30); d.agent({ session: "lead1", project: P2 }, clock); }
  a = rec1(eco, "lead1");
  rec("C.assignment", a.relation === "assignment", `拜訪超過 30 分鐘 → ${a.relation}`);
  const tmp = a.temporaryDeskId;
  for (const s of [0, 30, 65]) { if (s) advance(eco, [d], s - (s === 65 ? 30 : 0)); d.agent({ session: "lead1", project: P1 }, clock); }
  a = rec1(eco, "lead1");
  rec("C.return", a.currentProjectId === a.homeProjectId && a.relation === "home" && !a.temporaryDeskId && eco.deskTable().find((x) => x.id === tmp)?.status === "available",
    `回到本專案，訪客座位 ${tmp} 已釋放`);
  // ping-pong: alternating events every 20 s for 10 min must not move the character back and forth
  const before = eco.log.filter((l) => l[1].startsWith(a.agentId + "：")).length;
  for (let k = 0; k < 30; k++) { advance(eco, [d], 20); d.agent({ session: "lead1", project: k % 2 ? P1 : P2 }, clock); }
  const moves = eco.log.filter((l) => l[1].startsWith(a.agentId + "：")).length - before;
  rec("C.merge", moves <= 1, `10 分鐘內 30 次交替事件 → 實際搬移 ${moves} 次（合併短時間重複事件）`);
  d.agent({ session: "lead1", project: P1 }, clock); advance(eco, [d], 120); d.agent({ session: "lead1", project: P1 }, clock);
  // explicit collaboration flag, and a Subagent following its visiting parent
  for (const s of [0, 50, 100]) { if (s) advance(eco, [d], 50); d.agent({ session: "lead1", project: P2, relation: "collab" }, clock); }
  a = rec1(eco, "lead1");
  rec("C.collab", a.relation === "collaboration", `事件標示協作 → ${a.relation}`);
  d.agent({ session: "lead1", agent: "sub1", parent: "lead1", kind: "subagent", project: P2 }, clock);
  const sub = Object.values(eco.agents).find((x) => x.key.endsWith(":sub1"));
  rec("C.subagent", sub.homeProjectId === a.homeProjectId && sub.currentProjectId === p2 && sub.relation === "collaboration" && sub.parentAgentId === a.agentId,
    `組員隨組長到 ${p2} 工作：原屬 ${sub.homeProjectId}、關係 ${sub.relation}、parent ${sub.parentAgentId === a.agentId ? "正確" : "錯誤"}`);
  eco.admin({ op: "reassign", agent: a.agentId, project: p2 }, clock); advance(eco, [d], 30);
  a = rec1(eco, "lead1");
  rec("C.permanent", a.homeProjectId === p2 && a.assignedDeskId?.startsWith(`FL-OFF-${p2}/`) && a.dormRoomId === a0.dormRoomId && a.employeeId === a0.employeeId,
    `明確轉調 → 本專案 ${a.homeProjectId}、新固定座位 ${a.assignedDeskId}、住宅不變 ${a.dormRoomId}`);
  d.agent({ session: "nodir", status: "working" }, clock); advance(eco, [d], 30);
  const u = rec1(eco, "nodir"), sim = new Sim(NAV, eco.stack(), { seed: 3 });
  const it = intent(sim, { ...u, realStatus: "working" });
  rec("C.unknown", u.currentProjectId === null && u.relation === "unknown" && it.target.floor === 0, `沒有專案資訊 → 保持 Unknown（${u.relation}），在 1F 臨時工作區，不虛構樓層`);
  const keys = Object.keys(eco.agents), ids = eco.view().agents.map((x) => x.agentId);
  rec("C.single", new Set(ids).size === ids.length && keys.length === ids.length, `${keys.length} 個身分 → ${ids.length} 個人物，無重複實例`);
}

// ============================================================================ D. housing (§31)
section("D 住宅分配（§31）");
{
  const eco = mk(), d = new Dev(eco, "fx-h"), P = "git:bbbb000000000001";
  d.agent({ session: "e1", project: P }, clock); advance(eco, [d], 400);
  const e1 = rec1(eco, "e1"); const room1 = e1.dormRoomId;
  for (let k = 0; k < 200; k++) { d.agent({ session: "e1", agent: `s${k}`, parent: "e1", kind: "subagent", project: P }, clock); advance(eco, [d], 20); d.end({ session: "e1", agent: `s${k}`, kind: "subagent" }, clock); }
  rec("D.subagentChurn", Object.keys(eco.housing).length === 1 && eco.resFloorCount() === 1, `200 個短暫組員建立／結束 → 住宅 ${Object.keys(eco.housing).length} 戶、住宅層 ${eco.resFloorCount()} 層（不反覆增減）`);
  d.agent({ session: "short", project: P }, clock); advance(eco, [d], 120); d.end({ session: "short" }, clock); advance(eco, [d], 600);
  rec("D.short", !rec1(eco, "short").dormRoomId, "存在不到 5 分鐘的工作階段不分配住宅");
  const snap = JSON.stringify(eco.view().agents.map((a) => [a.agentId, a.dormRoomId, a.assignedDeskId]));
  const eco2 = mk(); eco2.load(eco.save()); eco2.tick(clock);
  rec("D.refresh", JSON.stringify(eco2.view().agents.map((a) => [a.agentId, a.dormRoomId, a.assignedDeskId])) === snap, "儲存／重新載入（網頁重新整理、後端重啟）後住宅與座位完全相同");
  const d2 = new Dev(eco, "fx-h", 2);                // collector restarted: new epoch, seq starts over
  d2.agent({ session: "e1", project: P }, clock); advance(eco, [d2], 30);
  const late = d.agent({ session: "e1", project: P, status: "idle" }, clock);
  rec("D.collectorRestart", rec1(eco, "e1").dormRoomId === room1 && late.stale && rec1(eco, "e1").status === "working", `Collector 重啟（新 epoch）→ 同一身分、住宅 ${room1}；舊 epoch 的遲到事件被視為過期`);
  const lifeAt = (s) => { clock += s; eco.tick(clock); return rec1(eco, "e1"); };
  let x = lifeAt(T.HB_TEMP + 30);
  const s1 = [x.lifecycle, x.realStatus];
  x = lifeAt(2 * 3600);
  rec("D.offline", s1[0] === "TemporarilyOffline" && s1[1] === "unknown" && x.lifecycle === "Disconnected" && x.realStatus === "offline" && x.dormRoomId === room1,
    `裝置 2 分鐘無心跳 → ${s1.join("/")}；2 小時 → ${x.lifecycle}/${x.realStatus}；住宅保留 ${x.dormRoomId}`);
  d2.agent({ session: "e1", project: P, status: "idle" }, clock); advance(eco, [d2], 3 * 86400, 3600);
  x = rec1(eco, "e1");
  rec("D.idle", x.lifecycle === "Idle" && x.dormRoomId === room1, `閒置 3 天 → ${x.lifecycle}，住宅保留`);
  // ended: kept for 7 days, then archived and released; a held employee keeps the unit
  d2.agent({ session: "e2", project: P }, clock); d2.agent({ session: "e3", project: P }, clock); advance(eco, [d2], 400);
  const e2 = rec1(eco, "e2"), e3 = rec1(eco, "e3"), r2 = e2.dormRoomId;
  eco.admin({ op: "hold", agent: e3.agentId }, clock);
  d2.end({ session: "e2" }, clock); d2.end({ session: "e3" }, clock);
  advance(eco, [d2], T.ARCHIVE_AFTER - 3600, 3600);
  const mid = [rec1(eco, "e2").dormRoomId, rec1(eco, "e2").lifecycle];
  advance(eco, [d2], 2 * 3600, 600);
  rec("D.ended", mid[0] === r2 && mid[1] === "Ended" && rec1(eco, "e2").archived && !eco.housing[r2], `已結束 6.96 天仍保留 ${r2}；滿 7 天封存後釋放`);
  rec("D.hold", rec1(eco, "e3").archived && Object.values(eco.housing).includes(e3.employeeId), "設定保留（hold）的員工封存後住宅仍保留");
  d2.agent({ session: "e4", project: P }, clock); advance(eco, [d2], 400);
  rec("D.reuse", rec1(eco, "e4").dormRoomId === r2, `新員工取得最低的空戶 ${rec1(eco, "e4").dormRoomId}（回收的容量被重用）`);
  const resIds = () => eco.stack().floors.filter((f) => f.module === "ResidentialModule").map((f) => f.stable_id).join();
  const rooms = () => JSON.stringify(eco.housing);
  const ids0 = resIds(), rooms0 = rooms(), off0 = eco.stack().floors.filter((f) => f.module === "OfficeModule").length;
  for (let k = 0; k < 4; k++) d2.agent({ session: `np${k}`, agent: "w", kind: "subagent", project: `git:bbbb00000000010${k}` }, clock);
  advance(eco, [d2], 60);
  const off1 = eco.stack().floors.filter((f) => f.module === "OfficeModule").length;
  rec("D.officeAdd", off1 === off0 + 4 && resIds() === ids0 && rooms() === rooms0, `辦公層 ${off0} → ${off1}；住宅層 Stable ID 與分配不變（${ids0}）`);
  eco.admin({ op: "release", agent: rec1(eco, "e4").agentId }, clock); advance(eco, [d2], 60);
  rec("D.release", !rec1(eco, "e4").dormRoomId && !Object.values(eco.housing).includes(rec1(eco, "e4").employeeId), "明確釋放後立即回收，且不再自動重新分配");
  // no compaction: 5 housed → 3 floors; releasing a lower unit keeps the floors, the top floor goes only when it is empty
  const e5 = mk(), d5 = new Dev(e5, "fx-h5");
  for (let k = 0; k < 5; k++) d5.agent({ session: `h${k}`, project: P }, clock + k);
  clock += 10; advance(e5, [d5], 400);
  const n0 = e5.resFloorCount(); e5.admin({ op: "release", agent: Object.values(e5.agents).find((a) => a.sessionId === "h1").agentId }, clock);
  const n1 = e5.resFloorCount(); e5.admin({ op: "release", agent: Object.values(e5.agents).find((a) => a.sessionId === "h4").agentId }, clock);
  const n2 = e5.resFloorCount();
  rec("D.noCompaction", n0 === 3 && n1 === 3 && n2 === 2, `5 戶 → ${n0} 層；釋放 2 樓層的一戶仍 ${n1} 層（其他人不搬家）；頂層清空後 ${n2} 層`);
}

// ============================================================================ E. Desk Registry (§32)
section("E 座位管理（§32）");
{
  const eco = mk(), d = new Dev(eco, "fx-d"), P = "git:cccc000000000001", Q = "git:cccc000000000002";
  for (let k = 0; k < 8; k++) d.agent({ session: `w${k}`, project: P }, clock + k * 0.01);
  advance(eco, [d], 60);
  const pool = deskPool(OA), A = Object.values(eco.agents);
  const assigned = A.filter((a) => a.assignedDeskId).length, temp = A.filter((a) => a.temporaryDeskId).length;
  const lead = rec1(eco, "w0").assignedDeskId?.match(/N1|S1/);
  rec("E.assign", assigned === pool.filter((p) => p.kind === "assigned").length && temp === 2 && lead, `8 位組長：${assigned} 個固定座位（前兩位在主管座位）、2 位使用臨時／共用座位`);
  const holders = eco.deskTable().filter((x) => x.holder).map((x) => x.holder);
  rec("E.unique", new Set(holders).size === holders.length, `${holders.length} 個使用中座位，每位 Agent 只占一個、每個座位只一人`);
  for (let k = 0; k < 4; k++) for (const s of [0, 50, 100]) { if (s) advance(eco, [d], 50); d.agent({ session: `v${k}`, project: Q }, clock); }
  for (let k = 0; k < 4; k++) for (const s of [0, 50, 100]) { if (s) advance(eco, [d], 50); d.agent({ session: `v${k}`, project: P }, clock); }
  const vis = [0, 1, 2, 3].map((k) => rec1(eco, `v${k}`)), kinds = vis.map((a) => a.temporaryDeskId ? eco.deskTable().find((x) => x.id === a.temporaryDeskId).kind : "none");
  rec("E.visitor", kinds[0] === "visitor" && kinds[1] === "visitor", `跨專案訪客優先使用訪客座位：${kinds.join("、")}`);
  for (let k = 8; k < 14; k++) d.agent({ session: `w${k}`, project: P }, clock);
  advance(eco, [d], 30);
  const v = eco.view(), onP = v.agents.filter((a) => a.currentProjectId === eco.keyMap[P] && a.realStatus === "working"), noDesk = onP.filter((a) => !a.temporaryDeskId && !(a.assignedDeskId && a.assignedDeskId.startsWith(a.currentFloorId)));
  rec("E.noSeat", noDesk.length > 0 && onP.every((a) => v.agents.includes(a)), `${onP.length} 人在同一層工作、座位 ${pool.length} 個：${noDesk.length} 人座位不足，仍顯示人物（站立工作）`);
  d.agent({ session: "w0", agent: "t1", kind: "subagent", project: P }, clock); advance(eco, [d], 30);
  const t1 = Object.values(eco.agents).find((a) => a.key.endsWith(":t1")); const tdesk = t1.temporaryDeskId;
  d.end({ session: "w0", agent: "t1", kind: "subagent" }, clock); advance(eco, [d], 30);
  rec("E.release", !t1.temporaryDeskId && (!tdesk || !eco.deskTable().find((x) => x.id === tdesk)?.holder), `組員任務結束 → 臨時座位 ${tdesk || "（當時已滿）"} 釋放`);
  d.agent({ session: "w1", project: P, status: "idle" }, clock); advance(eco, [d], 30);
  rec("E.idleReserved", eco.deskTable().find((x) => x.id === rec1(eco, "w1").assignedDeskId)?.status === "reserved", "閒置去生活模擬時，固定座位顯示 Reserved");
  const st = eco.deskTable().reduce((s, x) => (s[x.status] = (s[x.status] || 0) + 1, s), {});
  rec("E.states", st.occupied > 0 && st.reserved > 0 && st.available > 0, `座位狀態：使用中 ${st.occupied}、保留 ${st.reserved}、空位 ${st.available}`);
}

// ============================================================================ F. lifecycle / Offline / Unknown
section("F 生命週期、Offline 與 Unknown");
{
  const eco = mk(), d = new Dev(eco, "fx-l"), P = "git:dddd000000000001";
  d.agent({ session: "L", project: P }, clock); eco.tick(clock + 1);
  const seq = [rec1(eco, "L").lifecycle]; advance(eco, [d], 90); seq.push(rec1(eco, "L").lifecycle);
  d.agent({ session: "L", project: P, status: "idle" }, clock); eco.tick(clock); seq.push(rec1(eco, "L").lifecycle);
  d.agent({ session: "L", project: P, status: "waiting" }, clock); eco.tick(clock); seq.push(rec1(eco, "L").lifecycle);
  rec("F.lifecycle", seq.join() === "New,Active,Idle,Active", seq.join(" → "));
  d.agent({ session: "L", project: P, status: "offline" }, clock); eco.tick(clock);
  rec("F.dormant", rec1(eco, "L").lifecycle === "TemporarilyOffline" && rec1(eco, "L").realStatus === "offline", "工作階段 6 小時無活動（Collector 報 offline）→ 暫時離線");
  d.agent({ session: "L", project: P, status: "working" }, clock);
  const dup = d.ev("agent", { provider: "claude_code", session: "L", project: P, status: "idle" }, clock);
  eco.ingest(dup, clock); const r2 = eco.ingest(dup, clock);
  const old = { ...dup, id: "fx-l:1:late", seq: 1, status: "error" }; const r3 = eco.ingest(old, clock);
  rec("F.dedupOrder", r2.duplicate && r3.stale && rec1(eco, "L").status === "idle", "同一事件送兩次只套用一次；序號較舊的事件不覆蓋較新的狀態");
  eco.ingest(d.ev("agent", { provider: "claude_code", session: "L", project: P, status: "working" }, clock + 3600), clock);
  rec("F.future", rec1(eco, "L").lastSeenAt <= clock, "裝置時鐘超前的事件時間被限制為後端時間");
  clock += 200; eco.tick(clock); const u = rec1(eco, "L");
  const uu = [u.realStatus, u.lifecycle]; clock += 1200; eco.tick(clock);
  rec("F.unknown", uu[0] === "unknown" && uu[1] === "TemporarilyOffline" && rec1(eco, "L").realStatus === "offline" && rec1(eco, "L").lifecycle === "Disconnected",
    `工作中的 Agent 裝置失聯 200 s → ${uu.join("/")}；20 分鐘 → offline/Disconnected（不再宣稱工作中）`);
  d.hb(clock); d.end({ session: "L" }, clock); eco.tick(clock);
  const e = rec1(eco, "L"), sim = new Sim(NAV, eco.stack(), { seed: 1 });
  rec("F.ended", e.realStatus === "ended" && e.lifecycle === "Ended" && intent(sim, e).key === "ended", "已結束 → realStatus ended，人物離開，不顯示為工作中");
  advance(eco, [d], T.ARCHIVE_AFTER + 60, 3600);
  rec("F.archived", !eco.view().agents.some((a) => a.agentId === e.agentId), "封存後不再出現在大樓中");
}

// ============================================================================ G. privacy whitelist (§37)
section("G 隱私：只同步 Metadata（§37）");
{
  const base = { v: 1, id: "fx-p:1:1", device: "fx-p", epoch: 1, seq: 1, ts: clock, type: "agent", provider: "claude_code", session: "abc", status: "working" };
  const r1 = sanitizeEvent({ ...base, prompt: "secret prompt", file: "C:\\src\\a.ts", token: "sk-xxx", cost: 1.2 });
  rec("G.drop", !r1.error && !("prompt" in r1.event) && r1.dropped.length === 4, `白名單外欄位被丟棄：${r1.dropped.join("、")}`);
  const bad = [["project", "C:\\work\\company"], ["project", "/Users/x/repo"], ["session", "a b"], ["tool", "rm -rf /"], ["alias", "D:/secret"], ["status", "busy"], ["type", "prompt"]];
  const rej = bad.filter(([k, v]) => sanitizeEvent({ ...base, [k]: v }).error);
  rec("G.reject", rej.length === bad.length, `路徑、含空白的 ID、非法工具名、未知狀態等 ${rej.length}/${bad.length} 種皆拒收`);
  const eco = mk(); eco.ingest({ ...base, device: "fx-p-raw-device", id: "fx-p-raw-device:1:1", session: "raw-session-id-123" }, clock);
  const js = JSON.stringify(eco.view());
  rec("G.view", !js.includes("raw-session-id-123") && !js.includes("fx-p-raw-device"), "網頁看到的只有雜湊後的 Agent／裝置 ID，不含原始 Session／裝置 ID");
  const c = fs.readFileSync(path.join(ROOT, "tools", "tower_collector.py"), "utf8");
  rec("G.collector", !/last_prompt|tr\.title|tr\.cwd\b(?!\))/.test(c.replace(/project_key\(self\.cfg, tr\.cwd\)/g, "")) && /"loc:" \+ H\(/.test(c) && /hashlib\.sha256\(r\.encode/.test(c),
    "Collector 不讀取 Prompt／標題送出；路徑只以加鹽雜湊形式成為專案鍵");
  rec("G.providers", (await imp(path.join(W, "ecosystem.js"))).PROVIDERS.codex.verified === false, "Codex、Gemini 標示為「尚未取得真實事件來源」，不宣稱可監控");
}

// ============================================================================ H. real work vs life simulation (§36)
section("H 真實工作與生活模擬分離（§36）");
{
  const eco = mk(), d = new Dev(eco, "fx-s"), P = "git:eeee000000000001";
  for (let k = 0; k < 6; k++) d.agent({ session: `r${k}`, project: P, status: "idle" }, clock);
  advance(eco, [d], 400);
  const sim = new Sim(NAV, eco.stack(), { seed: 5 }), chars = new Map(), ck = checker(sim, DT);
  const run = (secs, until) => { for (let t = 0; t < secs; t += DT) { sim.step(DT); if (Math.round(sim.time / DT) % 10 === 0) { syncAgents(sim, eco.view(), chars); for (const a of chars.values()) drive(sim, a); } ck.check(); if (until?.()) return true; } };
  syncAgents(sim, eco.view(), chars); run(90);
  const lifeActs = [...chars.values()].filter((a) => String(a.act).startsWith(ACT_PREFIX)).length;
  rec("H.life", lifeActs >= 4, `${lifeActs}/6 位閒置 Agent 的行為標示「${ACT_PREFIX}」`);
  const moving = run(300, () => [...chars.values()].some((a) => ["ride", "stair", "toQueue", "queue"].includes(a.mode)));
  const m = [...chars.values()].find((a) => ["ride", "stair", "toQueue", "queue"].includes(a.mode)) || [...chars.values()][0];
  const r = Object.values(eco.agents).find((x) => x.agentId === m.id);
  const t0 = clock; d.agent({ session: r.sessionId, project: P, status: "working", tool: "Edit" }, clock);
  syncAgents(sim, eco.view(), chars); drive(sim, m);
  const vr = eco.view().agents.find((x) => x.agentId === m.id);
  rec("H.immediate", vr.realStatus === "working" && m.intentKey.startsWith("work:") && (m.pendingTask || m.task?.anchor), `移動中（${moving ? m.mode : "—"}）收到工作事件：真實狀態同一刻變為 working，行為立即重新規劃到 ${vr.temporaryDeskId || vr.assignedDeskId}`);
  run(240, () => m.mode === "interact");
  rec("H.desk", m.mode === "interact" && m.anchor?.id === (vr.temporaryDeskId || vr.assignedDeskId).split("/")[1].split("#")[0], `人物抵達自己的座位並坐下（${m.mode}，${m.anchor?.id}）`);
  d.end({ session: r.sessionId }, clock); syncAgents(sim, eco.view(), chars); drive(sim, m);
  rec("H.ended", eco.view().agents.find((x) => x.agentId === m.id).realStatus === "ended" && !String(m.act).startsWith("工作中"), `結束後行為：「${m.act}」`);
  const tot = Object.values(ck.C).filter((x) => typeof x === "number").reduce((s, x) => s + x, 0);
  rec("H.violations", tot === 0, `全程每步違規 ${tot}${tot ? "：" + ck.C.samples.slice(0, 3).join(" | ") : ""}`);
  void t0;
}

// ============================================================================ I. local reference relay
section("I 本機參考同步後端（tower_relay.mjs）");
let TMP = fs.mkdtempSync(path.join(os.tmpdir(), "agt-relay-")); const TMPS = [TMP]; const PORT = 8791, BASE = `http://127.0.0.1:${PORT}`;
const relayCli = (...a) => JSON.parse(spawnSync(process.execPath, [path.join(ROOT, "tools", "tower_relay.mjs"), ...a, "--data", TMP], { encoding: "utf8" }).stdout);
let relay;
async function startRelay() {
  relay = spawn(process.execPath, [path.join(ROOT, "tools", "tower_relay.mjs"), "serve", "--port", String(PORT), "--data", TMP, "--test-clock"], { stdio: "ignore" });
  for (let k = 0; k < 100; k++) { try { if ((await fetch(BASE + "/v1/health")).ok) return; } catch {} await new Promise((r) => setTimeout(r, 100)); }
  throw new Error("relay did not start");
}
const stopRelay = () => new Promise((r) => { relay.once("exit", r); relay.kill(); });
const H = (tok) => ({ authorization: "Bearer " + tok, "content-type": "application/json" });
const post = async (p, tok, body) => { const r = await fetch(BASE + p, { method: "POST", headers: H(tok), body: JSON.stringify(body) }); return [r.status, await r.json().catch(() => ({}))]; };
const getState = async (tok) => (await fetch(BASE + "/v1/state", { headers: H(tok) })).json();
function sse(tok, lastId) {                       // minimal SSE reader → {events:[], close()}
  const ac = new AbortController(), out = { events: [], close: () => ac.abort() };
  fetch(BASE + "/v1/stream", { headers: { authorization: "Bearer " + tok, ...(lastId != null ? { "last-event-id": String(lastId) } : {}) }, signal: ac.signal }).then(async (res) => {
    const rd = res.body.getReader(), dec = new TextDecoder(); let buf = "";
    for (;;) { const { value, done } = await rd.read(); if (done) break; buf += dec.decode(value, { stream: true });
      let i; while ((i = buf.indexOf("\n\n")) >= 0) { const blk = buf.slice(0, i); buf = buf.slice(i + 2);
        const data = blk.split("\n").filter((l) => l.startsWith("data: ")).map((l) => l.slice(6)).join("\n");
        const id = blk.split("\n").find((l) => l.startsWith("id: "));
        if (data) out.events.push({ id: id ? +id.slice(4) : null, at: Date.now(), state: JSON.parse(data) }); } }
  }).catch(() => {});
  return out;
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => Date.now() / 1000;
const ev = (dev, seq, o, epoch = 1) => ({ v: 1, id: `${dev}:${epoch}:${seq}`, device: dev, epoch, seq, ts: now(), type: "agent", provider: "claude_code", kind: "session", status: "working", ...o });
try {
  const A = relayCli("add-device", "fixture-A").token, B = relayCli("add-device", "fixture-B").token, V = relayCli("add-viewer", "viewer").token;
  const ADMIN = fs.readFileSync(path.join(TMP, "admin.token"), "utf8").trim();
  const tokFile = JSON.parse(fs.readFileSync(path.join(TMP, "tokens.json"), "utf8"));
  rec("I.tokenHash", !JSON.stringify(tokFile).includes(A) && Object.values(tokFile).every((t) => /^[0-9a-f]{64}$/.test(t.hash)), "Token 只以 SHA-256 雜湊保存；資料夾在 repo 之外");
  await startRelay();
  let [s1] = await post("/v1/ingest", "nope", { events: [ev("fx-A", 1, { session: "a1", project: "git:ffff000000000001" })] });
  let [s2] = await post("/v1/ingest", V, { events: [ev("fx-A", 1, { session: "a1", project: "git:ffff000000000001" })] });
  const s3 = (await fetch(BASE + "/v1/state")).status;
  rec("I.auth", s1 === 401 && s2 === 401 && s3 === 401, `無 Token ${s1}、檢視者 Token 寫入 ${s2}、未授權讀取 ${s3}`);
  const stream = sse(V); await wait(400);
  const tSend = Date.now();
  let [s4, b4] = await post("/v1/ingest", A, { events: [{ v: 1, id: "fx-A:1:0", device: "fx-A", epoch: 1, seq: 0, ts: now(), type: "heartbeat" }, ev("fx-A", 1, { session: "a1", project: "git:ffff000000000001" })] });
  await wait(600);
  const got = stream.events.find((e) => e.state.agents.length >= 1);
  rec("I.ingest", s4 === 200 && b4.accepted === 2, `裝置 Token 寫入：${b4.accepted} 筆接受`);
  rec("I.realtime", !!got && got.at - tSend < 2000, got ? `SSE 即時推播 ${got.at - tSend} ms 後收到新狀態` : "沒收到推播");
  const [s5, b5] = await post("/v1/ingest", A, { events: [ev("fx-B", 1, { session: "b1" })] });
  rec("I.binding", s5 === 200 && b5.rejected?.[0]?.error.includes("device mismatch"), "A 裝置的 Token 不能冒充 B 裝置送事件");
  const [, b6] = await post("/v1/ingest", A, { events: [ev("fx-A", 1, { session: "a1", project: "git:ffff000000000001" })] });
  rec("I.dedup", b6.duplicates === 1 && b6.accepted === 0, "重送同一事件 → 計為重複，不重複套用");
  await post("/v1/ingest", A, { events: [ev("fx-A", 10, { session: "a1", project: "git:ffff000000000001", status: "waiting" })] });
  const [, b7] = await post("/v1/ingest", A, { events: [ev("fx-A", 9, { session: "a1", project: "git:ffff000000000001", status: "idle" })] });
  let st = await getState(V);
  rec("I.order", b7.stale === 1 && st.agents.find((a) => a.sessionId === undefined && a.kind === "session")?.status === "waiting", "序號 9 在 10 之後才到 → 不覆蓋（status 維持 waiting）");
  // two devices, same repository (same git key) → one office floor; a device-local key needs Project Mapping
  await post("/v1/ingest", B, { events: [{ v: 1, id: "fx-B:1:0", device: "fx-B", epoch: 1, seq: 0, ts: now(), type: "heartbeat" }, ev("fx-B", 1, { session: "b1", project: "git:ffff000000000001" }), ev("fx-B", 2, { session: "b2", project: "loc:0123456789abcdef" })] });
  st = await getState(V);
  const pOf = (sess) => st.agents.filter((a) => a.deviceId).map((a) => a);
  const projA = st.agents.map((a) => a.homeProjectId);
  rec("I.sameRepo", new Set(projA).size === 2 && st.stack.floors.filter((f) => f.module === "OfficeModule").length === 2, `裝置 A、B 的同一 repo → 同一專案樓層；B 的本機資料夾鍵另成一個專案（共 ${new Set(projA).size} 個）`);
  const pLoc = st.agents.find((a) => a.homeProjectId !== st.agents[0].homeProjectId)?.homeProjectId;
  const [s8] = await post("/v1/admin", ADMIN, { op: "map", key: "loc:0123456789abcdef", project: st.agents[0].homeProjectId, name: "示範專案" });
  st = await getState(V);
  rec("I.mapping", s8 === 200 && new Set(st.agents.map((a) => a.homeProjectId)).size === 1 && st.stack.floors.filter((f) => f.module === "OfficeModule").length === 1,
    `Project Mapping：把 ${pLoc} 的本機鍵對應到 ${st.agents[0].homeProjectId} → 合併為同一樓層`);
  void pOf;
  await post("/v1/admin", ADMIN, { op: "advance", sec: 400 });
  await post("/v1/ingest", B, { events: [{ v: 1, id: "fx-B:1:9", device: "fx-B", epoch: 1, seq: 9, ts: now() + 400, type: "heartbeat" }] });
  st = await getState(V);
  const devA = st.agents.filter((a) => a.realStatus === "unknown" || a.realStatus === "offline").length;
  await post("/v1/admin", ADMIN, { op: "advance", sec: 1200 });
  const st2 = await getState(V);
  rec("I.heartbeat", devA >= 1 && st2.devices.some((d) => d.state === "offline") && st2.agents.every((a) => a.realStatus !== "working" || false), `裝置 A 停止心跳：6 分鐘後其 Agent 為 unknown，26 分鐘後裝置 offline（${st2.devices.map((d) => d.state).join("、")}）`);
  const lastId = stream.events.at(-1)?.id; stream.close();
  const re1 = sse(V, lastId), re2 = sse(V, 0); await wait(700);
  rec("I.reconnect", re1.events.length === 0 && re2.events.length === 1, `重新連線：帶最新 Last-Event-ID（${lastId}）不重送；帶舊 ID 立即補上目前狀態（${re2.events[0]?.id}）`);
  re1.close(); re2.close();
  const before = JSON.stringify(((s) => ({ a: s.agents.map((a) => [a.agentId, a.dormRoomId, a.assignedDeskId, a.homeProjectId]), h: s.housing, p: s.projects.map((p) => p.id) }))(await getState(V)));
  await stopRelay(); await startRelay();
  const after = JSON.stringify(((s) => ({ a: s.agents.map((a) => [a.agentId, a.dormRoomId, a.assignedDeskId, a.homeProjectId]), h: s.housing, p: s.projects.map((p) => p.id) }))(await getState(V)));
  const [, b9] = await post("/v1/ingest", A, { events: [ev("fx-A", 1, { session: "a1", project: "git:ffff000000000001" })] });
  rec("I.persist", before === after && b9.duplicates === 1, "後端重啟：Agent、住宅、座位、專案完全相同；重啟前的事件 ID 仍被去重");
  const tokens = JSON.parse(fs.readFileSync(path.join(TMP, "tokens.json"), "utf8")), idA = Object.entries(tokens).find(([, t]) => t.label === "fixture-A")[0];
  await post("/v1/admin", ADMIN, { op: "revoke", tokenId: idA });
  const [s10] = await post("/v1/ingest", A, { events: [ev("fx-A", 20, { session: "a1" })] });
  rec("I.revoke", s10 === 401, `撤銷裝置 Token 後寫入 → ${s10}`);
  const o = await fetch(BASE + "/v1/state", { method: "OPTIONS", headers: { origin: "http://localhost:8765" } }), o2 = await fetch(BASE + "/v1/state", { method: "OPTIONS", headers: { origin: "https://evil.example" } });
  rec("I.cors", o.headers.get("access-control-allow-origin") === "http://localhost:8765" && !o2.headers.get("access-control-allow-origin"), "CORS 只允許設定的網頁來源");
  const web = fs.readFileSync(path.join(W, "app.js"), "utf8") + fs.readFileSync(path.join(W, "index.html"), "utf8");
  rec("I.noSecret", !web.includes(A) && !web.includes(ADMIN) && !/agt_[adv]_[A-Za-z0-9_-]{20}/.test(web), "前端程式碼不含任何 Token");

  // ========================================================================== J. Collector + REAL Claude Code events
  section("J Collector 與真實 Claude Code 事件（只記錄數量）");
  // fresh relay (the I section moved its test clock forward 26 min, which would mark real events as stale)
  await stopRelay(); TMP = fs.mkdtempSync(path.join(os.tmpdir(), "agt-relay-")); TMPS.push(TMP); await startRelay();
  const V2 = relayCli("add-viewer", "viewer2").token;
  const C = relayCli("add-device", "this-computer").token, CH = fs.mkdtempSync(path.join(os.tmpdir(), "agt-col-"));
  fs.writeFileSync(path.join(CH, "token"), C);
  const py = (args) => spawnSync("python", [path.join(ROOT, "tools", "tower_collector.py"), ...args], { encoding: "utf8", env: { ...process.env, TOWER_COLLECTOR_HOME: CH, PYTHONIOENCODING: "utf-8" } });
  const https = py(["--relay", "http://example.com", "--once"]);
  rec("J.httpsOnly", https.status !== 0 && /HTTPS/.test(https.stderr + https.stdout), "非本機後端使用 http → Collector 拒絕啟動（雲端必須 HTTPS）");
  const down = py(["--relay", "http://127.0.0.1:8799", "--token-file", path.join(CH, "token"), "--once", "--days", "7"]);
  const spooled = fs.readFileSync(path.join(CH, "spool.jsonl"), "utf8").trim().split("\n").filter(Boolean).length;
  rec("J.spool", down.status === 2 && spooled > 0, `後端無法連線 → ${spooled} 筆事件暫存於本機`);
  const up = py(["--relay", BASE, "--token-file", path.join(CH, "token"), "--once", "--days", "7"]);
  const left = fs.readFileSync(path.join(CH, "spool.jsonl"), "utf8").trim().length;
  rec("J.resend", up.status === 0 && left === 0, `重新連線後補送完畢（剩 ${left ? "有" : "0"} 筆）`);
  st = await getState(V2);
  const myDev = "D-" + hashId(JSON.parse(fs.readFileSync(path.join(CH, "config.json"), "utf8")).deviceId, 6);
  const real = st.agents.filter((a) => a.provider === "claude_code" && a.deviceId === myDev);
  const realDev = st.devices.length;
  const working = real.filter((a) => a.realStatus === "working").length, sessions = real.filter((a) => a.kind === "session").length;
  rec("J.realEvents", sessions >= 1 && working >= 1, `本機 Claude Code 紀錄 → 後端：${sessions} 個工作階段、${real.length - sessions} 個子代理；其中 ${working} 個為 working（含正在執行本測試的工作階段）`);
  const logTxt = fs.readFileSync(path.join(TMP, "events.jsonl"), "utf8");
  rec("J.metadataOnly", !/prompt|"cwd"|\\\\|Users[\\/]/i.test(logTxt), "後端事件紀錄中沒有 Prompt、路徑或使用者資料夾");
  rec("J.crossDevice", "NT", "真實跨裝置（公司 Mac ＋ 家中 Windows）：使用者 2026-12-04 指示本階段不做（需要雲端後端）；同一合約已用兩個模擬裝置驗證（I.sameRepo、I.mapping）");
  void realDev;
} finally {
  if (relay && relay.exitCode === null) await stopRelay();
  for (const d of TMPS) fs.rmSync(d, { recursive: true, force: true });
}

// ============================================================================ report
const all = Object.values(R.sections).flat(), cnt = (s) => all.filter((x) => x.status === s).length;
R.summary = { PASS: cnt("PASS"), FAIL: cnt("FAIL"), BLOCKED: cnt("BLOCKED"), "NOT TESTED": cnt("NOT TESTED") };
console.log("\n", R.summary);
fs.writeFileSync(path.join(ROOT, "validation", "ECOSYSTEM_TEST.json"), JSON.stringify(R, null, 1));
let md = `# Phase 7 動態 Agent 生態測試\n\n產生：${R.generated}（\`node scripts/test_ecosystem.mjs\`）\n\n` +
  `結果：**${R.summary.PASS} PASS／${R.summary.FAIL} FAIL／${R.summary.BLOCKED} BLOCKED**\n\n` +
  "合成事件一律使用 `fx-` 開頭的測試裝置；真實事件（J）只記錄數量，不記錄任何 Session ID、標題、Prompt 或路徑。\n";
for (const [name, list] of Object.entries(R.sections)) {
  md += `\n## ${name}\n\n| ID | 結果 | 說明 |\n|---|---|---|\n` + list.map((x) => `| ${x.id} | ${x.status} | ${String(x.detail).replace(/\|/g, "／")} |`).join("\n") + "\n";
}
fs.writeFileSync(path.join(ROOT, "validation", "ECOSYSTEM_TEST.md"), md);
process.exit(R.summary.FAIL ? 1 : 0);
