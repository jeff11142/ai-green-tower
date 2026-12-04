// AI Green Tower V3.1 — Phase 7: real status → visual behaviour (shared by the viewer and scripts/test_ecosystem.mjs)
//
// The ecosystem view (relay) says what an Agent is REALLY doing; this module only decides where its character walks.
//   working / waiting / error → its desk from the Desk Registry, on the floor of its current project (sits indefinitely)
//   idle                      → life simulation (recreation, roof, home, lobby) — always labelled as simulation (§36)
//   offline / disconnected    → home (bed); Subagents without housing → lobby lounge
//   unknown (device silent)   → stays where it is; the card says the state is unknown
//   ended                     → leaves for the lobby; removed once archived
// A change of real status re-plans immediately (interrupting a walk / ride); the real status itself is never delayed.
import { lifeTask } from "./sim.js";

export const ACT_PREFIX = "生活模擬：";
const anchorOf = (deskId) => deskId ? deskId.split("/")[1].split("#")[0] : null;
const floorOfDesk = (deskId) => deskId ? deskId.split("/")[0] : null;

function idx(sim, stableId) { return stableId ? sim.floors.findIndex((f) => f.id === stableId) : -1; }
function homeTarget(sim, r) {
  if (!r.dormRoomId) return null;
  const fi = idx(sim, r.dormRoomId.slice(0, 10)), unit = r.dormRoomId.slice(11);
  return fi < 0 ? null : { floor: fi, unit };
}
// what the character should be doing for this record: {key, target, why}
export function intent(sim, r) {
  const st = r.realStatus;
  if (["working", "waiting", "error"].includes(st)) {
    const fl = r.temporaryDeskId ? floorOfDesk(r.temporaryDeskId) : r.currentFloorId;
    const fi = idx(sim, fl || r.currentFloorId);
    const why = st === "working" ? `工作中：${r.currentTask || "思考中"}` : st === "waiting" ? "工作中：等待使用者回覆" : "工作中：發生錯誤，等待處理";
    if (fi >= 0) {
      const desk = r.temporaryDeskId || (r.assignedDeskId && floorOfDesk(r.assignedDeskId) === sim.floors[fi].id ? r.assignedDeskId : null);
      if (desk) return { key: `work:${desk}`, target: { floor: fi, anchor: anchorOf(desk), dur: Infinity }, why };
      return { key: `work:${fi}:nodesk`, target: { floor: fi, anchor: "ANC.COL.1", dur: Infinity }, why: why + "（座位不足）" };
    }
    return { key: "work:unknown-floor", target: { floor: 0, anchor: "ANC.TMP.D1", dur: Infinity }, why: why + "（專案未知，於大廳臨時工作區）" };
  }
  if (st === "idle") return { key: "life", target: null, why: null };
  if (st === "unknown") return { key: "unknown", target: null, why: "狀態未知（裝置暫時沒有回報）" };
  const h = homeTarget(sim, r);
  if (st === "ended") return { key: "ended", target: { floor: 0, x: 0, y: 1.2 }, why: "已結束工作，離開大樓" };
  if (h) return { key: "home", target: { floor: h.floor, anchor: `ANC.${h.unit}.BED`, dur: Infinity }, why: `離線：回住處休息（${sim.floors[h.floor].label} ${h.unit} 戶）` };
  return { key: "lobby", target: { floor: 0, x: 0, y: 1.2 }, why: "離線：在大廳等候" };
}
// life simulation for idle real Agents: like the TEST routine, but never uses office desks (those belong to the registry)
export function lifeReal(sim, a, r) {
  const h = homeTarget(sim, r);
  const save = a.home; a.home = h; const before = a.task;
  for (let k = 0; k < 4; k++) { lifeTask(sim, a); if (!(a.task && a.task.anchor && /^ANC\.DSK|^ANC\.FOCUS|^ANC\.COL/.test(a.task.anchor))) break; }
  a.home = save || h;
  if (a.task && a.task !== before) { a.act = ACT_PREFIX + a.act; a.actPrefix = ACT_PREFIX; }
}
// keep one character per live Agent identity (§30: never two instances); spawn at the lobby, remove when archived
export function syncAgents(sim, view, chars, hooks = {}) {
  const live = new Map(view.agents.map((r) => [r.agentId, r]));
  for (const [id, a] of chars) if (!live.has(id)) { removeAgent(sim, a); chars.delete(id); hooks.onRemove?.(a); }
  for (const r of view.agents) {
    let a = chars.get(r.agentId);
    if (!a) {
      a = sim.addAgent({ id: r.agentId, name: r.displayName, floor: 0, kind: "real", home: homeTarget(sim, r) });
      a.intentKey = null; chars.set(r.agentId, a); hooks.onAdd?.(a, r);
    }
    a.rec = r; a.home = homeTarget(sim, r);
  }
}
export function removeAgent(sim, a) {
  if (a.car) { a.car.pass = a.car.pass.filter((x) => x !== a); a.car = null; }
  sim.leaveQueue(a); if (a.anchor) sim.release(a.anchor);
  sim.agents = sim.agents.filter((x) => x !== a);
}
export function drive(sim, a) {
  const r = a.rec; if (!r) return;
  const it = intent(sim, r);
  if (it.key === "life") {
    if (a.intentKey !== "life") { a.intentKey = "life"; a.cancelLife = true; }
    if (!a.task && a.mode === "idle" && sim.time > 1) lifeReal(sim, a, r);
    else if (a.cancelLife && a.task && !String(a.act).startsWith(ACT_PREFIX)) lifeReal(sim, a, r);   // leave the desk right away
    a.cancelLife = false; return;
  }
  if (it.key === "unknown") { a.intentKey = "unknown"; a.act = it.why; return; }
  if (a.intentKey !== it.key) {
    a.intentKey = it.key;
    a.goTo(it.target, it.why); a.act = it.why;            // the label changes now, even if the body finishes a link first
  } else if (!a.task && a.mode === "idle" && it.target.anchor && !a.anchor && sim.time > (a.retryAt || 0)) {   // no free seat → try again later
    a.retryAt = sim.time + 20; a.goTo(it.target, it.why);
  }
}
