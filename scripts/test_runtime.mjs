// Phase 6 — runtime navigation & traffic tests (spec §42 static paths, §43 multi-person behaviour), headless in Node:
//   node scripts/test_runtime.mjs            → validation/RUNTIME_NAV_TEST.json / .md
// Uses the same web/v3/sim.js that drives the web viewer, on the nav grid baked from the Blender geometry.
// Every character here is a TEST character (kind "test"), never shown as a real employee.
// Static path results (A* on the runtime grid) and dynamic runtime results are reported separately (§42).
import fs from "fs";
import path from "path";
import { fileURLToPath, pathToFileURL } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const W = path.join(ROOT, "web", "v3");
const { Sim, NavGrid, stairPolyline, lifeTask } = await import(pathToFileURL(path.join(W, "sim.js")).href);
const NAV = JSON.parse(fs.readFileSync(path.join(W, "data", "nav.json"), "utf8"));
const RT = JSON.parse(fs.readFileSync(path.join(W, "data", "runtime.json"), "utf8"));
const DT = 0.05;
const hyp = Math.hypot;
const results = { static: [], runtime: [], multi: [], generated: new Date().toISOString().slice(0, 16), dt: DT };

const { checker: mkChecker } = await import(pathToFileURL(path.join(ROOT, "scripts", "runtime_check.mjs")).href);
const checker = (sim) => mkChecker(sim, DT);
function run(sim, secs, ck, until) { for (let t = 0; t < secs; t += DT) { sim.step(DT); ck?.check(); if (until && until()) break; } }
const sumC = (C) => ["WALL", "OVERLAP", "TELEPORT", "FLOAT", "LIFT_STATE", "LIFT_ORDER", "CAPACITY", "RIDE_Z", "DOOR_CLOSED", "DOOR_LOCKED"].reduce((s, k) => s + C[k], 0);
const newSim = (scn = "S3_3p_5e", seed = 11) => new Sim(NAV, RT.scenarios[scn], { seed });
function rec(list, id, ok, detail, extra = {}) { list.push({ id, status: ok === null ? "INCONCLUSIVE" : ok ? "PASS" : "FAIL", detail, ...extra }); }
const fIdx = (sim, t, n = 0) => sim.floors.map((f, i) => [f, i]).filter(([f]) => f.type === t)[n]?.[1];

// ------------------------------------------------------------------ 1. static paths on the runtime grid (§42)
// Same target rule as validate_navigation.py: an anchor is reached on any cell within base + r of it, a room on any
// cell inside its rects; connectivity on cells with clearance ≥ r (8-neighbour, no corner cutting), all doors open.
function cellsOf(g, F, name, r) {
  const A = F.anchors.find((x) => x.id === name), out = [];
  const add = (x0, y0, x1, y1, f) => { const [i0, j0] = g.ij(x0, y0), [i1, j1] = g.ij(x1, y1);
    for (let j = Math.max(0, j0); j <= Math.min(g.ny - 1, j1); j++) for (let i = Math.max(0, i0); i <= Math.min(g.nx - 1, i1); i++) {
      const [x, y] = g.xy(i, j); if (f(x, y) && g.c[j * g.nx + i] >= r * 100) out.push(j * g.nx + i); } };
  if (A) { const tol = A.base + r; add(A.pos[0] - tol, A.pos[1] - tol, A.pos[0] + tol, A.pos[1] + tol, (x, y) => hyp(x - A.pos[0], y - A.pos[1]) <= tol); return out; }
  const room = F.rooms.find((x) => x.id === name); if (!room) return null;
  for (const q of room.rects) add(q[0], q[1], q[2], q[3], (x, y) => x > q[0] && x < q[2] && y > q[1] && y < q[3]);
  return out;
}
function connected(g, src, dst, r) {
  const rc = r * 100, N = g.nx * g.ny, seen = new Uint8Array(N), goal = new Uint8Array(N); dst.forEach((k) => (goal[k] = 1));
  const q = [...src]; src.forEach((k) => (seen[k] = 1));
  const free = (i, j) => i >= 0 && j >= 0 && i < g.nx && j < g.ny && g.c[j * g.nx + i] >= rc;
  while (q.length) { const k = q.pop(); if (goal[k]) return true; const i = k % g.nx, j = (k / g.nx) | 0;
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const ni = i + di, nj = j + dj;
      if (!free(ni, nj) || (di && dj && (!free(i + di, j) || !free(i, j + dj)))) continue; const nk = nj * g.nx + ni; if (!seen[nk]) { seen[nk] = 1; q.push(nk); } } }
  return false;
}
for (const [t, F] of Object.entries(NAV.floors)) {
  const g = new NavGrid(F);
  for (const [name, a, b] of F.required_paths) {
    const by = {};
    for (const r of [0.28, 0.35, 0.40]) { const sa = cellsOf(g, F, a, r), sb = cellsOf(g, F, b, r);
      by[r] = !sa || !sb ? "BLOCKED" : sa.length && sb.length && connected(g, sa, sb, r) ? "PASS" : "FAIL"; }
    rec(results.static, `${t} ${name}`, Object.values(by).every((v) => v === "PASS"), Object.entries(by).map(([r, v]) => `r${r}:${v}`).join(" "), { floor: t });
  }
  for (const [name, a, b] of F.negative_paths || []) {          // units must not connect except through their doors (locked for others)
    const r = 0.28, g2 = new NavGrid(F), doors = F.doors.map((d, k) => [d, k]).filter(([d]) => d.unit_entry);
    for (const [d] of doors) { const [i0, j0] = g2.ij(d.rect[0], d.rect[1]), [i1, j1] = g2.ij(d.rect[2], d.rect[3]);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) if (i >= 0 && j >= 0 && i < g2.nx && j < g2.ny) g2.c[j * g2.nx + i] = 0; }
    const sa = cellsOf(g2, F, a, r), sb = cellsOf(g2, F, b, r);
    const ok = sa && sb && !connected(g2, sa, sb, r);
    rec(results.static, `${t} 禁止路徑 ${name}`, ok, ok ? `入戶門上鎖時 ${a} ↛ ${b}（正確不連通）` : "不應連通卻連通", { floor: t });
  }
}

// ------------------------------------------------------------------ 2. runtime: cross-floor reachability (§42 跨樓層)
{
  const sim = newSim("S3_3p_5e", 5), ck = checker(sim), N = sim.floors.length;
  for (const lift of ["A", "B"]) {
    const a = sim.addAgent({ floor: 0, name: `lift${lift}` }); const reached = [];
    for (let f = 1; f < N; f++) { a.goTo({ floor: f, x: 0, y: 1.2, via: "lift", lift }); run(sim, 200, ck, () => a.mode === "idle" && !a.task); if (a.floor === f && !a.task) reached.push(sim.floors[f].label); }
    rec(results.runtime, `透過電梯${lift}抵達所有樓層`, reached.length === N - 1, `抵達 ${reached.join(" ")}（${reached.length}/${N - 1}）`);
    sim.agents.splice(sim.agents.indexOf(a), 1);
  }
  const s = sim.addAgent({ floor: 0, name: "stair" }); const got = [];
  for (let f = 1; f < N; f++) { s.goTo({ floor: f, x: -2.5, y: 0.6, via: "stair" }); run(sim, 260, ck, () => s.mode === "idle" && !s.task); if (s.floor === f && !s.task) got.push(sim.floors[f].label); }
  rec(results.runtime, "透過樓梯逐層抵達所有樓層", got.length === N - 1, `逐層 ${got.join(" ")}（${got.length}/${N - 1}）；高度沿實際踏階連續變化`);
  const routes = [["1F至任一辦公樓層", 0, fIdx(sim, "OFFICE", 1)], ["辦公室A至辦公室B", fIdx(sim, "OFFICE", 0), fIdx(sim, "OFFICE", 2)],
    ["辦公室至娛樂中心", fIdx(sim, "OFFICE", 0), fIdx(sim, "REC")], ["辦公室至私人住宅", fIdx(sim, "OFFICE", 1), fIdx(sim, "RES", 1)],
    ["私人住宅至屋頂", fIdx(sim, "RES", 2), fIdx(sim, "ROOF")], ["屋頂至一樓出口", fIdx(sim, "ROOF"), 0]];
  for (const [name, fa, fb] of routes) {
    const a = sim.addAgent({ floor: fa, name }); if (name.includes("住宅")) a.home = { floor: fb, unit: "A" };
    const tgt = name === "辦公室至私人住宅" ? { floor: fb, anchor: "ANC.A.SOFA", dur: 1 } : name === "屋頂至一樓出口" ? { floor: 0, x: 0.8, y: -6.2 } : { floor: fb, x: 0, y: 1.0 };
    a.goTo(tgt); run(sim, 260, ck, () => a.mode === "idle" && !a.task);
    rec(results.runtime, name, a.floor === fb && !a.task, `${sim.floors[fa].label} → ${sim.floors[fb].label}，${a.trips.at(-1)?.toFixed(1) ?? "—"} s`);
    sim.agents.splice(sim.agents.indexOf(a), 1);
  }
  const C = ck.C; rec(results.runtime, "跨樓層測試中的違規", sumC(C) === 0, `穿牆 ${C.WALL}、重疊 ${C.OVERLAP}、瞬移 ${C.TELEPORT}、懸空 ${C.FLOAT}、電梯狀態 ${C.LIFT_STATE}、先出後進 ${C.LIFT_ORDER}`, { samples: C.samples });
}

// ------------------------------------------------------------------ 3. runtime: specific behaviour tests (§43 驗證)
function scenarioTest(id, build, secs, judge) {
  const sim = newSim("S3_3p_5e", 21), ck = checker(sim); const ctx = build(sim) || {};
  run(sim, secs, ck, ctx.until ? () => ctx.until(sim) : null);
  const [ok, detail] = judge(sim, ctx);
  const C = ck.C, v = sumC(C);
  rec(results.runtime, id, ok && v === 0, `${detail}；違規 ${v}（穿牆 ${C.WALL}、重疊 ${C.OVERLAP}、瞬移 ${C.TELEPORT}、門 ${C.DOOR_CLOSED + C.DOOR_LOCKED}、電梯 ${C.LIFT_STATE + C.LIFT_ORDER + C.CAPACITY}）`,
    { violations: v, samples: C.samples });
}
const done = (A) => A.filter((a) => !a.task && a.arrivals > 0).length;

scenarioTest("公共走廊雙向通行", (sim) => {
  const A = [];
  for (let k = 0; k < 5; k++) { A.push(sim.addAgent({ floor: 0, x: -4.4 + 0, y: -0.1 + 0 })); A.push(sim.addAgent({ floor: 0, x: 2.8, y: 0.2 })); }
  A.forEach((a, k) => { const p = sim.spawnPoint(0, a); a.x = k % 2 ? 2.6 - (k >> 1) * 0.0 : -4.3; a.y = 0; });
  // place them apart: west group / east group along the lobby band
  A.forEach((a, k) => { const g = sim.grid(0); const p = g.nearestFree((k % 2 ? 2.4 : -4.2) + (k % 2 ? 1 : -1) * ((k >> 1) % 3) * 0.7, -0.2 + ((k >> 1) % 2) * 0.7, 30, 1.5, null, (x, y) => sim.bodyHit(a, x, y)); a.x = p[0]; a.y = p[1]; });
  A.forEach((a, k) => a.goTo({ floor: 0, x: k % 2 ? -4.2 : 2.6, y: 0.1 }));
  return { A, until: () => done(A) === A.length };
}, 120, (sim, { A }) => [done(A) === A.length, `${A.length} 人分兩群對向穿越 1F 大廳走廊，${done(A)}/${A.length} 抵達，最長 ${Math.max(...A.map((a) => a.trips[0] || 0)).toFixed(1)} s，讓路 ${A.reduce((s, a) => s + a.yields, 0)} 次`]);

scenarioTest("多人同時離開辦公室（搭電梯）", (sim) => {
  const off = fIdx(sim, "OFFICE"), desks = NAV.floors.OFFICE.anchors.filter((a) => a.type === "ANCHOR_DESK"), A = [];
  desks.slice(0, 8).forEach((d, k) => { const a = sim.addAgent({ floor: off }); const g = sim.grid(off); const p = g.nearestFree(d.pos[0], d.pos[1], 30, 1.2, null, (x, y) => sim.bodyHit(a, x, y)); a.x = p[0]; a.y = p[1]; A.push(a); });
  A.forEach((a) => a.goTo({ floor: 0, x: 0.5, y: -3.5, via: "lift" }));
  return { A, until: () => done(A) === A.length };
}, 400, (sim, { A }) => [done(A) === A.length, `3F ${A.length} 人同時下班到 1F，${done(A)}/${A.length} 抵達；兩部電梯運量 A ${sim.lifts[0].log.filter((x) => x[1] === "MOVING_DOWN").length} 趟、B ${sim.lifts[1].log.filter((x) => x[1] === "MOVING_DOWN").length} 趟`]);

scenarioTest("電梯排隊、先出後進、兩部電梯同時運作", (sim) => {
  const A = []; const dests = [2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 8];
  for (let k = 0; k < 12; k++) { const a = sim.addAgent({ floor: 0 }); A.push(a); }
  A.forEach((a, k) => a.goTo({ floor: dests[k], x: 0, y: 1.2, via: "lift" }));
  // people coming down meet the cars at the lobby (alight before board)
  const B = []; for (let k = 0; k < 4; k++) { const b = sim.addAgent({ floor: 4 }); B.push(b); b.goTo({ floor: 0, x: 1.5, y: -3, via: "lift" }); }
  return { A: [...A, ...B], until: () => done([...A, ...B]) === 16 };
}, 600, (sim, { A }) => {
  const both = sim.lifts.every((l) => l.log.some((x) => x[1] === "MOVING_UP"));
  const states = new Set(sim.lifts.flatMap((l) => l.log.map((x) => x[1])));
  const capOk = sim.lifts.every((l) => (l.maxLoad || 0) <= l.cap);
  return [done(A) === A.length && both && capOk, `${A.length} 人，${done(A)} 抵達；兩部電梯都運行（${both ? "是" : "否"}）；出現狀態 ${[...states].join("、")}；最大同時載客 ${Math.max(...sim.lifts.map((l) => l.maxLoad || 0))}（上限 ${sim.lifts[0].cap}，${capOk ? "未超載" : "超載"}）`];
});

scenarioTest("樓梯雙向通行", (sim) => {
  const A = [];
  for (let k = 0; k < 4; k++) { const a = sim.addAgent({ floor: 1 }); a.goTo({ floor: 2, x: -3 + k * 0.8, y: 0.8, via: "stair" }); A.push(a); }
  for (let k = 0; k < 4; k++) { const a = sim.addAgent({ floor: 2 }); a.goTo({ floor: 1, x: -3 + k * 0.8, y: 0.8, via: "stair" }); A.push(a); }
  return { A, until: () => done(A) === A.length };
}, 300, (sim, { A }) => [done(A) === A.length, `2F↔3F 各 4 人同時上下樓，${done(A)}/${A.length} 抵達（上下行各走踏階右側）`]);

scenarioTest("多人進入娛樂中心", (sim) => {
  const rec2 = fIdx(sim, "REC"), an = NAV.floors.REC.anchors.filter((a) => a.type !== "CORE" && a.type !== "ANCHOR_CHARACTER_SPAWN"), A = [];
  for (let k = 0; k < 10; k++) { const a = sim.addAgent({ floor: [0, 2, 3, 4][k % 4] }); a.goTo({ floor: rec2, anchor: an[k % an.length].id, dur: 6 }); A.push(a); }
  return { A, until: () => done(A) === A.length };
}, 500, (sim, { A }) => [done(A) === A.length, `10 人從 1F／3F／4F／5F 前往 2F 各設施，${done(A)}/10 完成互動（咖啡機、沙發、撞球、健身器材、電玩…）`]);

scenarioTest("多人返回住宅（門禁）", (sim) => {
  const res = [fIdx(sim, "RES", 0), fIdx(sim, "RES", 1), fIdx(sim, "RES", 2)], A = [];
  res.forEach((f, i) => ["A", "B"].forEach((u) => { const a = sim.addAgent({ floor: 2 + (i % 3), home: { floor: f, unit: u } }); a.goTo({ floor: f, anchor: `ANC.${u}.BED`, dur: 4 }); A.push(a); }));
  const stranger = sim.addAgent({ floor: res[0] }); stranger.goTo({ floor: res[0], anchor: "ANC.A.BED", dur: 2 });
  return { A, stranger, until: () => done(A) === A.length && sim.time > 40 };
}, 500, (sim, { A, stranger }) => {
  const outside = !(stranger.x < -1 && stranger.y < -1);
  return [done(A) === A.length && (stranger.unreachable > 0 || outside), `6 位住戶回到各自 A／B 戶臥室：${done(A)}/6；非住戶前往 A 戶：被門禁擋下（無法規劃路徑 ${stranger.unreachable || 0} 次，未進入）`];
});

scenarioTest("座位不足", (sim) => {
  const off = fIdx(sim, "OFFICE"), A = [];
  const desks = NAV.floors.OFFICE.anchors.filter((x) => x.type === "ANCHOR_DESK");
  for (let k = 0; k < desks.reduce((s2, x) => s2 + (x.capacity || 1), 0) + 3; k++) { const a = sim.addAgent({ floor: off }); a.goTo({ floor: off, anchor: "ANC.DSK.N2", dur: 300 }); A.push(a); }
  return { A };
}, 180, (sim, { A }) => {
  const seatedA = A.filter((a) => a.mode === "interact" && a.pose === "sit"), standing = A.filter((a) => a.act.includes("座位不足") && !a.task).length;
  const dk = NAV.floors.OFFICE.anchors.filter((x) => x.type === "ANCHOR_DESK"), nd = dk.reduce((s2, x) => s2 + (x.capacity || 1), 0);
  const inA = A.filter((a) => a.mode === "interact"), seated = inA.length;
  const uniq = new Set(inA.map((a) => a.anchor.id + "#" + a.anchor.slot)).size, minGap = Math.min(...inA.flatMap((a, i) => inA.slice(i + 1).map((b) => hyp(a.x - b.x, a.y - b.y))));
  return [seated === nd && uniq === nd && standing === A.length - nd && minGap > 0.5, `${A.length} 人同時要求同一個座位（3F 共 ${dk.length} 個工作位置、${nd} 個名額，協作高桌 4 人站立）：${seated} 人入座／就位，名額不重複 ${uniq}，彼此最近 ${minGap.toFixed(2)} m；其餘 ${standing} 人自動改為站立等候`];
});

scenarioTest("任務提前完成（途中取消）", (sim) => {
  const A = [];
  const a = sim.addAgent({ floor: 0 }); a.goTo({ floor: 6, x: 0, y: 1.2, via: "lift" }); A.push(a);
  const b = sim.addAgent({ floor: 2 }); b.goTo({ floor: 0, x: 0, y: -3, via: "stair" }); A.push(b);
  const c = sim.addAgent({ floor: 2 }); c.goTo({ floor: 2, anchor: "ANC.DSK.S2", dur: 60 }); A.push(c);
  return { A, phase: 0, until: (s) => s.time > 160 };
}, 160, (sim, { A }) => [true, ""]);
{ // the cancel test needs mid-run actions → run manually
  results.runtime.pop();
  const sim = newSim("S3_3p_5e", 31), ck = checker(sim);
  const a = sim.addAgent({ floor: 0 }); a.goTo({ floor: 6, x: 0, y: 1.2, via: "lift" });
  const b = sim.addAgent({ floor: 2 }); b.goTo({ floor: 0, x: 0, y: -3, via: "stair" });
  const c = sim.addAgent({ floor: 2 }); c.goTo({ floor: 2, anchor: "ANC.DSK.S2", dur: 60 });
  const seen = {};
  for (let t = 0; t < 260; t += DT) {
    sim.step(DT); ck.check();
    if (!seen.a && a.mode === "ride" && a.car.z > 3) { seen.a = sim.time; a.goTo({ floor: 1, x: 0, y: 1.2, via: "lift" }); }
    if (!seen.b && b.mode === "stair") { seen.b = sim.time; b.goTo({ floor: 2, x: 2, y: -2 }); }
    if (!seen.c && c.mode === "interact") { seen.c = sim.time; c.goTo({ floor: 2, x: -1, y: 1.2 }); }
    if (seen.a && seen.b && seen.c && [a, b, c].every((x) => !x.task && x.mode === "idle")) break;
  }
  const ok = a.floor === 1 && !a.task && b.floor === 2 && !b.task && c.mode === "idle" && !c.task;
  const C = ck.C, v = sumC(C);
  rec(results.runtime, "任務提前完成（途中取消並重新規劃）", ok && v === 0,
    `搭乘中改目的地 → 下一站下車後改搭往 2F（現在 ${sim.floors[a.floor].label}）；走樓梯途中取消 → 走完該段後回 3F（${sim.floors[b.floor].label}）；工作中提前結束 → 起身離開座位；違規 ${v}`, { samples: C.samples });
}

{ // re-planning: car out of service while people queue; route blocked by others
  const sim = newSim("S3_3p_5e", 41), ck = checker(sim), A = [];
  for (let k = 0; k < 6; k++) { const a = sim.addAgent({ floor: 0 }); a.goTo({ floor: 3 + (k % 3), x: 0, y: 1.2, via: "lift", lift: "A" }); A.push(a); }
  run(sim, 4, ck); sim.setOutOfService("A", true);
  run(sim, 500, ck, () => done(A) === A.length);
  const moved = A.filter((a) => a.car?.id === "A").length;
  const C = ck.C, v = sumC(C);
  rec(results.runtime, "移動途中重新規劃（電梯 A 停用）", done(A) === A.length && v === 0,
    `6 人指定電梯 A 排隊時 A 改為 OUT_OF_SERVICE → 重新指派電梯 B：${done(A)}/6 抵達，重新規劃 ${A.reduce((s, a) => s + a.replans, 0)} 次；違規 ${v}`, { samples: C.samples });
  sim.setOutOfService("A", false);
}

{ // floors added / removed at runtime (S3 → S5 → S1)
  const sim = newSim("S3_3p_5e", 51), ck = checker(sim), A = [];
  for (let k = 0; k < 8; k++) { const a = sim.addAgent({ floor: k % sim.floors.length }); A.push(a); a.goTo({ floor: (k * 3 + 2) % sim.floors.length, x: 0, y: 1.2 }); }
  run(sim, 30, ck);
  const map = (s) => RT.scenarios[s].floors.map((f) => ({ z: f.z, h: f.height, type: sim.typeOf(f.module), label: f.label, id: f.stable_id, units: f.units }));
  sim.setFloors(map("S5_5p_10e")); const n5 = sim.floors.length;
  A.forEach((a, k) => { if (!a.task) a.goTo({ floor: (k * 5 + 1) % n5, x: 0, y: 1.2 }); });
  run(sim, 120, ck);
  const keep = new Set(RT.scenarios.S1_1p_1e.floors.map((f) => f.stable_id)), gone = sim.floors.map((f, i) => [f, i]).filter(([f]) => !keep.has(f.id)).map(([, i]) => i);
  for (const fi of gone.slice(0, 3)) A.push(sim.addAgent({ floor: fi }));                // people standing on floors that will be removed
  const rider = sim.addAgent({ floor: 0 }); rider.goTo({ floor: gone[gone.length - 1], x: 0, y: 1.2, via: "lift" }); A.push(rider);
  run(sim, 60, ck, () => rider.mode === "ride" && rider.car.z > 4);
  sim.setFloors(map("S1_1p_1e")); const n1 = sim.floors.length;
  const spawned = sim.events.filter((e) => e[1] === "SPAWN" && e[4] === "floor removed").length;
  A.forEach((a, k) => { a.goTo({ floor: k % n1, x: 0, y: 1.2 }); });
  run(sim, 300, ck, () => done(A) >= A.length && A.every((a) => !a.task));
  const C = ck.C, vv = sumC(C);
  rec(results.runtime, "樓層新增與移除（電梯與人物）", A.every((a) => !a.task && a.floor < n1) && vv === 0,
    `9 層 → ${n5} 層 → ${n1} 層；被移除樓層上（含 1 人搭乘中前往被移除樓層）的 ${spawned} 人經安全 Spawn Point 回到 1F（記錄為 SPAWN，非正常移動）；全部重新抵達；電梯呼叫隨樓層更新；違規 ${vv}`, { samples: C.samples });
}

// ------------------------------------------------------------------ 3b. seats: a seated person sits ON the seat (never in the air in front of it)
// Every anchor where people sit or lie (sofa, bench, desk chair, bed …) on every floor type is filled to capacity; each
// person must be on a cell inside the furniture (grid clearance 0 = chair / cushion / mattress), on their own spot,
// in the right pose, facing the anchor direction.
{
  const POSE = { ANCHOR_DESK: "sit", ANCHOR_SOFA: "sit", ANCHOR_BED: "lie", ANCHOR_DINING: "sit", ANCHOR_BENCH: "sit", ANCHOR_LOUNGE: "sit", ANCHOR_ARMCHAIR: "sit" };
  const NAME = { LOBBY: "1F 大廳", REC: "娛樂中心", OFFICE: "辦公層", RES: "住宅", ROOF: "屋頂" };
  for (const t of ["LOBBY", "REC", "OFFICE", "RES", "ROOF"]) {
    const sim = newSim("S3_3p_5e", 41), fi = fIdx(sim, t), ck = checker(sim), g = sim.grid(fi);
    const an = NAV.floors[t].anchors.filter((x) => POSE[x.type] && x.interaction !== "collaborate");
    const A = [];
    for (const x of an) for (let k = 0; k < (x.capacity || 1); k++) {
      const a = sim.addAgent({ floor: fi, home: t === "RES" ? { floor: fi, unit: x.id.split(".")[1] } : undefined }); const p = g.nearestFree(0, t === "ROOF" ? -1.7 : -0.2, 30, 6, null, (px, py) => sim.bodyHit(a, px, py)) || [0, -1.7];
      a.x = p[0]; a.y = p[1]; a.goTo({ floor: fi, anchor: x.id, dur: 400 }); A.push([a, x]); }
    run(sim, 150, ck, () => A.every(([a]) => a.mode === "interact"));
    const bad = [], seated = A.filter(([a]) => a.mode === "interact");
    for (const [a, x] of seated) {
      const on = g.clr(a.x, a.y) < 10, face = Math.abs(((a.yaw - (Math.PI / 2 - x.rot * Math.PI / 180)) % (2 * Math.PI) + 3 * Math.PI) % (2 * Math.PI) - Math.PI) < 0.1;
      if (!on || a.pose !== POSE[x.type] || !face) bad.push(`${a.id}@${x.id} (${a.x.toFixed(2)},${a.y.toFixed(2)}) 椅面上=${on} 姿勢=${a.pose} 朝向=${face}`);
    }
    const spots = new Set(seated.map(([a]) => a.x.toFixed(2) + "," + a.y.toFixed(2)));
    rec(results.runtime, `座位：${NAME[t]}所有座位／床，人都在家具上`, seated.length === A.length && !bad.length && spots.size === seated.length && sumC(ck.C) === 0,
      `${an.map((x) => `${x.id}×${x.capacity || 1}`).join("、")}：${seated.length}/${A.length} 人就位，皆在家具上（椅面／坐墊／床）、姿勢正確、朝向符合錨點、各自不同位置${bad.length ? "；問題：" + bad.slice(0, 4).join("；") : ""}；違規 ${sumC(ck.C)}`);
  }
}

// ------------------------------------------------------------------ 3c. homes: one unit per person, free time mostly spent at home
// S10 (25 employees, 13 residential floors = 26 units): every person gets their own unit; 30 simulated minutes of the
// same life routine the viewer uses. Sampled every second: share of time inside the OWN unit (all its rooms incl. terrace)
// and any sample inside SOMEONE ELSE's unit (must be 0).
{
  const sim = newSim("S10_10p_25e", 77), ck = checker(sim), A = [];
  const res = sim.floors.map((f, i) => [f, i]).filter(([f]) => f.type === "RES").flatMap(([, i]) => [{ floor: i, unit: "A" }, { floor: i, unit: "B" }]);
  for (let k = 0; k < 25; k++) A.push(sim.addAgent({ floor: [0, 0, 1, 2][k % 4], home: res[k], atHome: true }));   // same start as the viewer
  const rooms = NAV.floors.RES.rooms.filter((r) => /^[AB]\./.test(r.id)), unitAt = (x, y) => rooms.find((r) => r.rects.some((q) => x > q[0] && x < q[2] && y > q[1] && y < q[3]))?.id[0];
  const own = new Map(A.map((a) => [a, 0])), samples = new Map(A.map((a) => [a, 0])); let intrude = 0, intrudeWho = "";
  for (let t = 0; t < 1800; t += DT) {
    sim.step(DT); ck.check();
    for (const a of A) if (!a.task && a.mode === "idle") lifeTask(sim, a);
    if (Math.abs(sim.time % 1) < DT / 2) for (const a of A) {
      samples.set(a, samples.get(a) + 1);
      const u = sim.floors[a.floor]?.type === "RES" ? unitAt(a.x, a.y) : null;
      if (!u) continue;
      if (a.floor === a.home.floor && u === a.home.unit) own.set(a, own.get(a) + 1);
      else { intrude++; intrudeWho = `${a.id} 在 F${a.floor} ${u} 戶（自己是 F${a.home.floor} ${a.home.unit} 戶）`; }
    }
  }
  const unique = new Set(A.map((a) => a.home.floor + a.home.unit)).size, share = A.map((a) => own.get(a) / samples.get(a)), avg = share.reduce((p, q) => p + q, 0) / share.length;
  const v = sumC(ck.C);
  rec(results.runtime, "住宅：一人一戶、閒暇多在自己家", unique === A.length && intrude === 0 && avg >= 0.5 && v === 0,
    `S10 25 人、${res.length} 戶：住宅互不重複 ${unique}/${A.length}；30 分鐘模擬中待在自己家的時間平均 ${(avg * 100).toFixed(0)}%（最少 ${(Math.min(...share) * 100).toFixed(0)}%、最多 ${(Math.max(...share) * 100).toFixed(0)}%）；進入別人住宅 ${intrude} 次${intrude ? "（" + intrudeWho + "）" : ""}；違規 ${v}`);
}

// ------------------------------------------------------------------ 4. multi-person behaviour: 1 … 50 people (§43)
const life = lifeTask;                                           // the same routine the web viewer uses
for (const N of [1, 2, 4, 8, 15, 25, 50]) {
  const sim = newSim(N > 25 ? "S10_10p_25e" : "S3_3p_5e", 100 + N), ck = checker(sim), A = [];
  const res = sim.floors.map((f, i) => [f, i]).filter(([f]) => f.type === "RES").flatMap(([, i]) => [{ floor: i, unit: "A" }, { floor: i, unit: "B" }]);
  for (let k = 0; k < N; k++) A.push(sim.addAgent({ floor: [0, 0, 1, 2][k % 4] % sim.floors.length, home: res[k] || null, atHome: true }));   // one unit per person, starting at home (as in the viewer); the rest have no home
  const T = 600; const t0 = Date.now(); let started = 0, stuckMax = 0, stuckWho = ""; const lastMove = new Map();
  for (let t = 0; t < T; t += DT) {
    sim.step(DT); ck.check();
    for (const a of A) {
      if (process.env.DBG === a.id && Math.abs(sim.time % 1) < DT / 2) console.log("dbg", sim.time.toFixed(1), a.mode, a.floor, a.x.toFixed(2), a.y.toFixed(2), a.act, a.car?.id, a.car?.state, a.car?.floor, a.car?.boarding?.id, "bt", a.blockedT.toFixed(1), "goal", a.goal, a.yieldBack?.mode, "task", JSON.stringify(a.task));
      if (!a.task && a.mode === "idle") { life(sim, a); started++; }
      const lm = lastMove.get(a) || [a.x, a.y, a.z, sim.time];
      const liftWait = a.car && (["queue", "toQueue"].includes(a.mode) || (a.mode === "yield" && a.yieldBack?.mode === "toQueue"));   // waiting for a car
      if (hyp(a.x - lm[0], a.y - lm[1], a.z - lm[2]) > 0.3 || liftWait || ["interact", "ride", "wait"].includes(a.mode)) lastMove.set(a, [a.x, a.y, a.z, sim.time]);
      else if (sim.time - lm[3] > stuckMax) { stuckMax = sim.time - lm[3]; stuckWho = `${a.id} ${a.mode} F${a.floor} (${a.x.toFixed(2)},${a.y.toFixed(2)}) ${a.act} car=${a.car?.id || "-"}:${a.car?.state || ""} bt=${a.blockedT.toFixed(1)} lw=${(a.linkWait || 0).toFixed(1)}`; }
    }
  }
  const C = ck.C, v = sumC(C), arr = A.reduce((s, a) => s + a.arrivals, 0), trips = A.flatMap((a) => a.trips);
  const p95 = trips.length ? trips.sort((x, y) => x - y)[Math.floor(trips.length * 0.95) - (trips.length > 1 ? 1 : 0)] : 0;
  const liftRides = sim.lifts.map((l) => l.log.filter((x) => x[1] === "DOOR_OPENING").length);
  results.multi.push({ n: N, scenario: N > 25 ? "S10_10p_25e" : "S3_3p_5e", sim_s: T, wall_ms: Date.now() - t0, trips_started: started, arrivals: arr,
    p95_trip_s: +(p95 || 0).toFixed(1), max_no_progress_s: +stuckMax.toFixed(1), max_no_progress_agent: stuckWho, replans: A.reduce((s, a) => s + a.replans, 0), yields: A.reduce((s, a) => s + a.yields, 0),
    lift_stops: liftRides, lift_wait_p95_s: +(sim.liftWaits.length ? [...sim.liftWaits].sort((x, y) => x - y)[Math.floor(sim.liftWaits.length * 0.95)] : 0).toFixed(1), lift_wait_max_s: +Math.max(0, ...sim.liftWaits).toFixed(1), stair_trips: sim.events.length, violations: v, breakdown: Object.fromEntries(Object.entries(C).filter(([k]) => k !== "samples")), samples: C.samples,
    status: v === 0 && arr >= N && stuckMax < 60 ? "PASS" : "FAIL" });
  console.log("multi", N, "arrivals", arr, "viol", v, "stuckMax", stuckMax.toFixed(1), stuckWho, (Date.now() - t0) + "ms", C.samples.slice(0, 3).join(" | "));
}

// ------------------------------------------------------------------ report
const cnt = (L) => ({ PASS: L.filter((x) => x.status === "PASS").length, FAIL: L.filter((x) => x.status === "FAIL").length, other: L.filter((x) => !["PASS", "FAIL"].includes(x.status)).length });
results.summary = { static: cnt(results.static), runtime: cnt(results.runtime), multi: cnt(results.multi) };
fs.writeFileSync(path.join(ROOT, "validation", "RUNTIME_NAV_TEST.json"), JSON.stringify(results, null, 1));
console.log(JSON.stringify(results.summary));
for (const r of results.runtime) console.log(r.status, r.id, "—", r.detail, r.samples?.length ? "\n   " + r.samples.slice(0, 4).join("\n   ") : "");
for (const r of results.static.filter((x) => x.status !== "PASS")) console.log("STATIC", r.status, r.id, r.detail);

// ------------------------------------------------------------------ markdown report
{
  const S = results.summary, L = [];
  L.push("# Phase 6 Runtime 導航與交通測試報告", "",
    `產生：\`node scripts/test_runtime.mjs\`（${results.generated} UTC，模擬步長 ${DT} s，固定亂數種子，可重現）。`,
    "測試對象：`web/v3/sim.js`（網頁實際使用的同一份 Runtime），導航資料 `web/v3/data/nav.json`（由 `scripts/export_navgrid.py` 從 graybox.blend 實際幾何烘焙，0.05 m 格）。",
    "所有人物皆為 **測試角色**（kind = test），不代表任何真實員工或 Agent 狀態（§43）。", "",
    "## 總結", "",
    "| 類別 | PASS | FAIL | 其他 |", "|---|---|---|---|",
    `| 靜態路徑（Runtime 導航網格，§42） | ${S.static.PASS} | ${S.static.FAIL} | ${S.static.other} |`,
    `| 動態 Runtime 行為測試（§43） | ${S.runtime.PASS} | ${S.runtime.FAIL} | ${S.runtime.other} |`,
    `| 多人壓力測試 1–50 人 | ${S.multi.PASS} | ${S.multi.FAIL} | ${S.multi.other} |`, "",
    "靜態測試與動態測試分開記錄：靜態只證明網格上路徑存在；動態測試是在模擬中實際讓人物走完，並在每個步長檢查下列不變量。", "",
    "每步檢查的違規類型：穿牆（人物中心所在格的淨距 < 身體半徑）、人物重疊（同高度兩人距離 < 半徑和 − 2 cm）、瞬移（單步位移 > 2 m/s × dt，Spawn／樓層重排事件除外）、懸空（地面上人物 z ≠ 樓板）、電梯門未開時進出、先進後出、超載、搭乘時 z 不跟車廂、穿過關閉的門、穿過上鎖的入戶門。", "");
  L.push("## 動態 Runtime 行為測試", "", "| 結果 | 項目 | 說明 |", "|---|---|---|");
  for (const r of results.runtime) L.push(`| ${r.status} | ${r.id} | ${r.detail.replace(/\|/g, "／")} |`);
  L.push("", "## 多人壓力測試（每人隨機生活行程：工作、娛樂、回家、屋頂、大廳；600 s 模擬）", "",
    "| 人數 | 情境 | 結果 | 抵達次數 | 行程 p95 (s) | 等電梯 p95／最長 (s) | 最長無進展 (s) | 重新規劃 | 讓路 | 違規 | 運算時間 (ms) |", "|---|---|---|---|---|---|---|---|---|---|---|");
  for (const m of results.multi) L.push(`| ${m.n} | ${m.scenario} | ${m.status} | ${m.arrivals} | ${m.p95_trip_s} | ${m.lift_wait_p95_s}／${m.lift_wait_max_s} | ${m.max_no_progress_s} | ${m.replans} | ${m.yields} | ${m.violations} | ${m.wall_ms} |`);
  L.push("", "「最長無進展」不含排隊等電梯、搭乘中、互動中與等待門開；判定 FAIL 門檻為 60 s。等電梯時間另列，因為隨機生活行程讓每個人幾乎不停地跨樓層移動，是遠高於真實使用的壓力情境（50 人在 26 層、2 部電梯）。", "");
  L.push("## 靜態路徑（Runtime 導航網格）", "", "與 `validate_navigation.py` 相同的判定：錨點以「base + r」範圍內任一格為抵達，房間以其範圍內任一格為抵達；r = 0.28／0.35／0.40 m 都必須連通。禁止路徑在入戶門上鎖時必須不連通。", "",
    "| 結果 | 樓層 路徑 | 半徑 |", "|---|---|---|");
  for (const r of results.static) L.push(`| ${r.status} | ${r.id} | ${r.detail} |`);
  L.push("", "## 已知限制", "",
    "- 人物是程序化的簡化人形（非骨架動畫資產），用於驗證動線與狀態，不代表最終人物美術。",
    "- 避障為「預測轉向 + 硬性不重疊約束 + 卡住時重新規劃／讓路」，不是完整 ORCA；極端擁擠時以等待取代穿越，不會重疊。",
    "- 大量人物同時跨樓層時，等電梯時間會變長（見上表）；目前派梯為兩車 ETA 比較加集選控制，未做尖峰模式。",
    "- 測試在 Node 以固定步長執行；網頁中使用相同 sim.js，以實際影格時間推進（上限 0.05 s／步）。");
  fs.writeFileSync(path.join(ROOT, "validation", "RUNTIME_NAV_TEST.md"), L.join("\n") + "\n");
  console.log("report written");
}
