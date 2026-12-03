// AI Green Tower V3.1 — Phase 8 web performance benchmark (real GPU, Chrome DevTools Protocol)
//
//   node scripts/bench_web.mjs [--label before|after] [--url http://localhost:8765/v3/index.html]
//   → validation/PERF_<label>.json  (the ai-tower dev server must be running)
//
// Measures (spec §40): cold load time, FPS / frame time per quality × view, draw calls, triangles, JS heap,
// transferred bytes, and how frame time changes with the number of characters. GPU memory is not exposed to
// WebGL → reported as "不可測量". Frames are counted with requestAnimationFrame in a visible headless window;
// the browser caps rAF at the display rate, so FPS ≥ ~60 means "at the cap", not the true ceiling.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const arg = (k, d) => { const i = process.argv.indexOf("--" + k); return i < 0 ? d : process.argv[i + 1]; };
const LABEL = arg("label", "run"), URL0 = arg("url", "http://localhost:8765/v3/index.html"), PORT = 9333;
const CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const prof = fs.mkdtempSync(path.join(os.tmpdir(), "agt-bench-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, "--window-size=1600,900",
  "--enable-gpu", "--ignore-gpu-blocklist", "--enable-precise-memory-info", "--disable-background-timer-throttling",
  "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", "about:blank"], { stdio: "ignore" });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let ws, seq = 0; const pend = new Map();
async function connect() {
  for (let k = 0; k < 100; k++) { try { const L = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); const p = L.find((t) => t.type === "page"); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch {} await wait(150); }
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  ws.addEventListener("message", (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); } });
}
const cdp = (method, params = {}) => new Promise((r) => { const id = ++seq; pend.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
async function ev(expr, timeout = 120000) {
  const r = await cdp("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true, timeout });
  if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || "eval error");
  return r.result?.result?.value;
}
const FPS = (sec) => `new Promise((res) => { let n = 0, t0 = performance.now(), worst = 0, last = t0; const ts = [];
  function f(t) { n++; worst = Math.max(worst, t - last); ts.push(t - last); last = t; if (t - t0 < ${sec * 1000}) requestAnimationFrame(f); else {
    ts.sort((a, b) => a - b); res({ fps: +(n / ((t - t0) / 1000)).toFixed(1), p95_ms: +ts[Math.floor(ts.length * 0.95)].toFixed(1), worst_ms: +worst.toFixed(1), perf: window.app.perf() }); } }
  requestAnimationFrame(f); })`;

const out = { label: LABEL, generated: new Date().toISOString().slice(0, 16), url: URL0, runs: [] };
try {
  await connect(); await cdp("Page.enable"); await cdp("Runtime.enable"); await cdp("Network.enable");
  await cdp("Network.setCacheDisabled", { cacheDisabled: true });
  // ---- cold load
  const t0 = Date.now();
  await cdp("Page.navigate", { url: URL0 });
  for (let k = 0; k < 600; k++) { if (await ev("!!(window.app && !document.querySelector('#load') && window.app.perf().floors)").catch(() => false)) break; await wait(200); }
  const wall = Date.now() - t0; await wait(1500);
  out.load = { wall_ms: wall, app: await ev("window.app.perf().load_ms"), timeline: await ev("window.app.perf().timeline_ms"), detail: await ev("(({ textures, warm_render_ms, first_render_ms, first_loop_ms }) => ({ textures, warm_render_ms, first_render_ms, first_loop_ms }))(window.app.perf())"),
    bytes: await ev("Math.round(performance.getEntriesByType('resource').reduce((s, e) => s + (e.transferSize || e.encodedBodySize || 0), 0))"),
    first_view_ms: await ev("window.__firstView || null") };
  out.gpu = await ev(`(() => { const c = document.createElement("canvas").getContext("webgl2"); const e = c.getExtension("WEBGL_debug_renderer_info"); return e ? c.getParameter(e.UNMASKED_RENDERER_WEBGL) : "unknown"; })()`);
  // ---- quality × view (scenario S10: 26 floors, the largest)
  if (process.argv.includes("--quick")) throw Object.assign(new Error("quick"), { quick: true });
  await ev(`window.app.scenario("S10_10p_25e")`); await wait(1500);
  for (const q of ["low", "medium", "high", "ultra"]) {
    await ev(`window.app.setQuality("${q}")`);
    for (const view of ["exterior", "floor", "follow"]) {
      await ev(view === "floor" ? `window.app.gotoFloor(2)` : `window.app.setMode("${view}")`); await wait(2500);
      const r = await ev(FPS(4));
      out.runs.push({ kind: "view", scenario: "S10", quality: q, view, ...r });
      console.log(q.padEnd(6), view.padEnd(8), r.fps, "fps", "p95", r.p95_ms, "ms", "draw", r.perf.draw_calls, "tri", (r.perf.triangles / 1e6).toFixed(2), "M", "heap", r.perf.js_heap_mb);
    }
  }
  // ---- characters: frame time vs population (test mode, high, 1F floor view of S10; every character is simulated every frame)
  await ev(`window.app.setQuality("high")`); await ev(`window.app.gotoFloor(0)`);
  for (const n of [0, 12, 25, 50, 100]) {
    await ev(`window.app.population(${n})`); await wait(2500);
    const r = await ev(FPS(4)); const sim = await ev("(() => { const t = performance.now(); window.app.advance(1); return +(performance.now() - t).toFixed(1); })()");
    out.runs.push({ kind: "people", agents: n, ...r, sim_1s_ms: sim });
    console.log("people", String(n).padStart(3), r.fps, "fps", "p95", r.p95_ms, "ms", "sim+render 1 s:", sim, "ms");
  }
  // ---- visual A/B: the same exterior frame with and without far-floor batching (pixels compared in the page)
  await ev(`window.app.population(0)`); await ev(`window.app.setQuality("low")`); await ev(`window.app.setMode("exterior")`); await wait(3000);
  out.batch_visual = await ev(`(() => { const grab = () => { window.app.advance(0); const c = document.querySelector("#view canvas"), k = document.createElement("canvas");
      k.width = c.width; k.height = c.height; const x = k.getContext("2d"); x.drawImage(c, 0, 0); return x.getImageData(0, 0, k.width, k.height).data; };
    window.app.batching(true); window.app.advance(0); const A = grab(), dA = window.app.perf().draw_calls;
    window.app.batching(false); window.app.advance(0); const B = grab(), dB = window.app.perf().draw_calls; window.app.batching(true);
    let diff = 0, n = A.length / 4; for (let i = 0; i < A.length; i += 4) if (Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]) > 24) diff++;
    return { draw_batched: dA, draw_unbatched: dB, pixels: n, diff_pixels: diff, diff_pct: +(100 * diff / n).toFixed(3) }; })()`);
  console.log("batch visual", out.batch_visual);
  out.gpu_memory = "不可測量（WebGL 未提供）";
} catch (e) { if (!e.quick) throw e; } finally {
  try { ws?.close(); } catch {} chrome.kill(); await wait(500); fs.rmSync(prof, { recursive: true, force: true });
}
fs.writeFileSync(path.join(ROOT, "validation", `PERF_${LABEL}.json`), JSON.stringify(out, null, 1));
console.log("load", out.load, "gpu", out.gpu);
