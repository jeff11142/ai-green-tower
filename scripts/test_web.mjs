// AI Green Tower V3.1 — Phase 8 web regression (real GPU headless Chrome via DevTools Protocol)
//
//   node scripts/test_web.mjs [--url http://localhost:8765/v3/index.html]
//   → validation/WEB_REGRESSION_PHASE8.md／.json, renders/phase8/regress_*.png  (the ai-tower dev server must be running)
//
// Re-checks the Phase 5/6 viewer rules after the Phase 8 changes (far-floor batching, plant LOD, warm-up):
// exterior shows every floor (full or batched, never both, never neither), single-floor views never draw batches,
// first-person restores all floors, cutaway still cuts at most two sides, scenarios rebuild, no console errors.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const arg = (k, d) => { const i = process.argv.indexOf("--" + k); return i < 0 ? d : process.argv[i + 1]; };
const URL0 = arg("url", "http://localhost:8765/v3/index.html"), PORT = 9334, REPORT = arg("report", "WEB_REGRESSION_PHASE8");
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const prof = fs.mkdtempSync(path.join(os.tmpdir(), "agt-web-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, "--window-size=1600,900",
  "--enable-gpu", "--ignore-gpu-blocklist", "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
  "--disable-backgrounding-occluded-windows", "about:blank"], { stdio: "ignore" });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, seq = 0; const pend = new Map(), consoleErr = [];
async function connect() {
  for (let k = 0; k < 100; k++) { try { const L = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const p = L.find((t) => t.type === "page"); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch {} await wait(150); }
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  ws.addEventListener("message", (m) => { const d = JSON.parse(m.data);
    if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
    if (d.method === "Runtime.exceptionThrown") consoleErr.push(d.params.exceptionDetails?.exception?.description || d.params.exceptionDetails?.text);
    if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") consoleErr.push(d.params.args.map((a) => a.value ?? a.description).join(" ")); });
}
const cdp = (method, params = {}) => new Promise((r) => { const id = ++seq; pend.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
async function ev(expr) {
  const r = await cdp("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || "eval error");
  return r.result?.result?.value;
}
const settle = async () => { for (let k = 0; k < 60; k++) { if (!(await ev("window.app.busy()"))) break; await wait(100); } await wait(700); };
const shot = async (name) => { const r = await cdp("Page.captureScreenshot", { format: "png" }); fs.mkdirSync(path.join(ROOT, "renders/phase8"), { recursive: true });
  fs.writeFileSync(path.join(ROOT, "renders/phase8", `${REPORT === "WEB_REGRESSION_PHASE8" ? "regress" : REPORT}_${name}.png`), Buffer.from(r.result.data, "base64")); return name; };

const res = [];
const check = (id, ok, detail) => { res.push({ id, result: ok ? "PASS" : "FAIL", detail }); console.log(ok ? "PASS" : "FAIL", id, "—", detail); };
const FL = "window.app.floors()", BV = "window.app.batchVisible()";

try {
  await connect(); await cdp("Page.enable"); await cdp("Runtime.enable");
  await cdp("Page.navigate", { url: URL0 });
  for (let k = 0; k < 600; k++) { if (await ev("!!(window.app && !document.querySelector('#load') && window.app.perf().floors)").catch(() => false)) break; await wait(200); }
  await wait(1500);

  // ---- scenarios rebuild (§44) and batches are rebuilt with them
  for (const [k, n] of [["S0_empty", 5], ["S3_3p_5e", 9], ["S10_10p_25e", 26]]) {
    await ev(`window.app.scenario("${k}")`); await wait(1200);
    const f = await ev(FL), p = await ev("window.app.perf()");
    check(`SCN.${k.split("_")[0]}`, f.length === n && p.batches > 0, `${f.length} 層（應為 ${n}），batch 物件 ${p.batches}`);
  }

  // ---- exterior: every floor shown exactly once (full objects or the far-floor batch) at every quality
  for (const q of ["low", "medium", "high", "ultra"]) {
    await ev(`window.app.setQuality("${q}")`); await ev(`window.app.setMode("exterior")`); await settle();
    const f = await ev(FL), bv = await ev(BV);
    const once = f.every((x) => x.visible !== x.batched), nb = f.filter((x) => x.batched).length;
    const ceil = f.filter((x) => x.visible).every((x) => x.ceilVisible);
    check(`EXT.ALL_FLOORS.${q}`, once && (nb === 0 || bv > 0), `26 層中完整 ${f.length - nb}、合批 ${nb}，每層只出現一次；可見合批物件 ${bv}`);
    check(`EXT.CEILINGS.${q}`, ceil, "完整顯示的樓層天花板全部可見（合批樓層的天花板在合批幾何內）");
    const cut = await ev("window.app.cut()");
    check(`EXT.NO_CUT.${q}`, Object.values(cut).every((c) => !c.on), "整棟模式不剖切");
    if (q === "high") await shot("exterior_high");
  }
  // low quality: every floor far → all batched; ultra: near floors (≤140 m) full
  await ev(`window.app.setQuality("low")`); await ev(`window.app.setMode("exterior")`); await settle();
  { const f = await ev(FL); check("EXT.LOW_ALL_BATCHED", f.every((x) => x.batched), `Low：${f.filter((x) => x.batched).length}／${f.length} 層使用合批`); }

  // mixed: S10 at medium, camera 40 m from the target — near floors full, far floors batched, still each exactly once
  await ev(`window.app.setQuality("medium")`); await ev(`window.app.setMode("exterior")`); await settle();
  await ev("window.app.orbit(32, 80, 40)"); for (let k = 0; k < 4; k++) await ev("window.app.advance(0)");
  { const f = await ev(FL), nb = f.filter((x) => x.batched).length;
    check("EXT.MIXED_NEAR_FAR", nb < f.length && f.every((x) => x.visible !== x.batched), `S10 Medium、相機距中心 40 m：完整 ${f.length - nb} 層、合批 ${nb} 層，每層只出現一次`); await shot("exterior_mixed"); }
  // ---- single-floor views: only the selected floor, no batch drawn
  await ev(`window.app.setQuality("high")`);
  for (const i of [0, 1, 2, 5, 12, 25]) {
    await ev(`window.app.gotoFloor(${i})`); await settle();
    const f = await ev(FL), bv = await ev(BV), vis = f.filter((x) => x.visible).map((x) => x.idx);
    check(`FLOOR.${f[i].label}.ISOLATED`, vis.length === 1 && vis[0] === i && bv === 0 && !f[i].ceilVisible, `可見樓層 [${vis.map((j) => f[j].label)}]，合批 ${bv}，天花板隱藏 ${!f[i].ceilVisible}`);
  }
  await ev(`window.app.gotoFloor(2)`); await settle(); await shot("floor_3F");
  // ---- cutaway still works on a single floor
  for (const az of [0, 90, 180, 270]) {
    await ev(`window.app.orbit(${az}, 50)`); for (let k = 0; k < 20; k++) await ev("window.app.advance(0.05)");
    const c = await ev("window.app.cut()"), on = Object.entries(c).filter(([, v]) => v.on).map(([s]) => s);
    check(`CUT.AZ${az}`, on.join() === "R,F" || on.sort().join() === "F,R", `鏡頭方位 ${az}°：隱藏 ${on.join("、") || "無"}（應固定為前 F、右 R；左、後全高）`);
  }
  // ---- top, room, follow, first person
  await ev(`window.app.setMode("top")`); await settle();
  { const f = await ev(FL); check("TOP.ISOLATED", f.filter((x) => x.visible).length === 1 && (await ev(BV)) === 0, "俯視只顯示單層、無合批"); }
  await ev(`window.app.setMode("follow")`); await settle();
  { const f = await ev(FL); check("FOLLOW.ISOLATED", f.filter((x) => x.visible).length === 1 && (await ev(BV)) === 0, "跟隨模式只顯示 Agent 所在樓層、無合批"); }
  await ev(`window.app.gotoFloor(2)`); await settle(); await ev(`window.app.setMode("fp")`); await settle();
  { const f = await ev(FL); check("FP.WALLS_RESTORED", f.every((x) => x.visible && x.ceilVisible) && (await ev(BV)) === 0, `第一人稱：${f.filter((x) => x.visible).length}／${f.length} 層完整可見、天花板可見、無合批`); }
  // ---- back to exterior: batches return
  await ev(`window.app.setMode("exterior")`); await settle();
  { const f = await ev(FL); check("EXT.RETURN", f.every((x) => x.visible !== x.batched) && (await ev(BV)) > 0, "回到整棟模式後合批重新啟用，每層只出現一次"); }
  // ---- night
  await ev("window.app.setNight(true)"); await settle(); await shot("exterior_night");
  check("NIGHT.ON", (await ev("window.app.state.night")) === true, "夜間模式開啟");
  await ev("window.app.setNight(false)");
  // ---- plant LOD present on the roof
  { const p = await ev("window.app.perf()"); check("LOD.PLANTS", p.plant_lods > 0, `屋頂植栽距離 LOD 物件 ${p.plant_lods}`); }
  // ---- test characters remain labelled as test characters
  { const a = await ev("window.app.agents()"); check("AGENTS.TEST_LABEL", a.length > 0 && a.every((x) => !x.real), `${a.length} 個測試角色，皆無真實狀態欄位`); }
  // ---- people are visible from outside (exterior mode), not only inside a floor
  await ev(`window.app.setMode("exterior")`); await settle(); await ev("window.app.advance(0.1)");
  { const n = await ev("window.app.agentsVisible()"), a = await ev("window.app.agents()");
    check("EXT.AGENTS_VISIBLE", n > 0 && n === a.length, `整棟模式可見人物 ${n}／${a.length}`); }
  { const a = await ev("window.app.agents()"), z = a.map((x) => x.z).sort((p, q) => p - q)[a.length >> 1] || 0;   // aim at the busiest floor
    await ev(`window.app.controls.target.set(0, ${z + 1.2}, 0)`); await ev("window.app.orbit(20, 84, 24)"); await ev("window.app.advance(0.05)"); await shot("exterior_people"); }
  // ---- doors: landing doors open from the centre, sliding glass doors are closed at rest and part to both sides
  await ev("window.app.population(0)"); await ev(`window.app.gotoFloor(0)`); await settle();
  for (const id of ["D.LIFT.A", "D.LIFT.B", "D.MAIN"]) {
    await ev(`window.app.doorPose(0, "${id}", 0)`); const c = (await ev("window.app.doors(0)")).find((d) => d.id === id);
    await ev(`window.app.doorPose(0, "${id}", 1)`); const o = (await ev("window.app.doors(0)")).find((d) => d.id === id);
    const dx = o?.shift.map((s) => s[0]) || [];
    check(`DOOR.${id}.CENTRE_OPENING`, c?.leaves === 2 && c.shift.every((s) => s[0] === 0 && s[1] === 0) && dx.length === 2 && Math.sign(dx[0]) === -Math.sign(dx[1]) && Math.min(...dx.map(Math.abs)) > 0.5,
      `${c?.leaves} 扇；關門位移 0；全開時兩扇往反方向各移 ${dx.map((v) => v.toFixed(2)).join("、")} m`);
  }
  await ev(`window.app.controls.target.set(0, 1.3, -3.6)`); await ev("window.app.orbit(0, 82, 7)");
  await ev(`window.app.doorPose(0, "D.LIFT.A", 0)`); await ev(`window.app.doorPose(0, "D.LIFT.B", 0.6)`); await shot("lift_doors");
  { const ri = (await ev(FL)).length - 1; await ev(`window.app.gotoFloor(${ri})`); await settle();
    await ev(`window.app.doorPose(${ri}, "D.PH.E", 0)`); const c = (await ev(`window.app.doors(${ri})`)).find((d) => d.id === "D.PH.E");
    await ev(`window.app.doorPose(${ri}, "D.PH.E", 1)`); const o = (await ev(`window.app.doors(${ri})`)).find((d) => d.id === "D.PH.E");
    const dz = o?.shift.map((s) => s[1]) || [];
    check("DOOR.ROOF_GARDEN.DOUBLE", c?.leaves === 2 && dz.length === 2 && Math.sign(dz[0]) === -Math.sign(dz[1]) && Math.min(...dz.map(Math.abs)) > 0.4, `花園玻璃門 ${c?.leaves} 扇，全開時兩扇往反方向滑 ${dz.join("、")} m`);
    await ev(`window.app.doorPose(${ri}, "D.PH.E", 0.7)`); await shot("roof_garden_door"); await ev(`window.app.doorPose(0, "", null)`); }
  { const d = await ev("window.app.texStats()");                // texture sharing: every distinct image decoded / uploaded once
    check("TEX.SHARED", d.textures <= 120 && d.gpu_mb < 1000, `不重複貼圖 ${d.textures} 張，估計顯示記憶體 ${d.gpu_mb} MB（共用前 372 張、約 3,060 MB）`); }
  { const e0 = consoleErr.length;                                // phone profile: 390×844 touch screen, Android UA → reduced textures, no MSAA
    await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 3, mobile: true });
    await cdp("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
    await cdp("Emulation.setUserAgentOverride", { userAgent: "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36" });
    const m0 = Date.now(); await cdp("Page.navigate", { url: URL0 });
    let ok = false; for (let k = 0; k < 450; k++) { if (await ev("!!(window.app && !document.querySelector('#load') && window.app.perf().floors)").catch(() => false)) { ok = true; break; } await wait(200); }
    const p = ok ? await ev("window.app.perf()") : {}, d = ok ? await ev("window.app.texStats()") : {};
    check("MOBILE.PROFILE", ok && p.mobile === true && p.quality === "medium" && d.over1k === 0 && d.gpu_mb < 400 && consoleErr.length === e0,
      ok ? `手機模擬載入 ${((Date.now() - m0) / 1000).toFixed(1)} s；貼圖 ${d.textures} 張、最大 1K、估計 ${d.gpu_mb} MB；畫質 ${p.quality}；${p.floors} 層` : "手機模擬 90 s 內未載入完成");
    if (ok) { await ev("window.app.gotoFloor(2)"); await settle(); await shot("mobile_floor"); }
    await cdp("Emulation.clearDeviceMetricsOverride"); await cdp("Emulation.setTouchEmulationEnabled", { enabled: false }); }
  check("CONSOLE.NO_ERRORS", consoleErr.length === 0, consoleErr.length ? consoleErr.slice(0, 3).join(" | ") : "無 console error／例外");
} finally {
  try { ws?.close(); } catch {} chrome.kill(); await wait(500); fs.rmSync(prof, { recursive: true, force: true });
}
const tally = res.reduce((s, r) => ((s[r.result] = (s[r.result] || 0) + 1), s), {});
fs.writeFileSync(path.join(ROOT, `validation/${REPORT}.json`), JSON.stringify({ generated: new Date().toISOString().slice(0, 16), url: URL0, tally, results: res }, null, 1));
fs.writeFileSync(path.join(ROOT, `validation/${REPORT}.md`),
  `# Phase 8 網頁回歸測試\n\n產生：\`node scripts/test_web.mjs\`（真 GPU headless Chrome，遠距樓層合批開啟）。\n\n網址：${URL0}\n\n` +
  `合計：${Object.entries(tally).map(([k, v]) => `${v} ${k}`).join("／")}。\n\n| 項目 | 結果 | 說明 |\n|---|---|---|\n` +
  res.map((r) => `| ${r.id} | ${r.result} | ${r.detail.replace(/\|/g, "／")} |`).join("\n") + "\n");
console.log(tally);
