// AI Green Tower V3.1 — Phase 8 GitHub Pages deployment package (local build only; does NOT deploy, push or touch `main`)
//
//   node scripts/build_pages.mjs            → dist/pages/  (git-ignored)
//   node scripts/build_pages.mjs --serve    → also serves it at http://localhost:8790/ai-green-tower/  (Pages-like sub-path)
//
// Layout (same root as the current v1 site, so existing links keep working):
//   /              v1 page (web/index.html …, copied from the `main` branch with `git show`, exactly what Pages serves today)
//   /v3/           V3.1 viewer: index.html, *.js, data/*.json, assets/*.glb
// Writes dist/pages/MANIFEST.json (file list, sizes, sha256) so a deployment can be verified and rolled back.
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUT = path.join(ROOT, "dist", "pages"), MAIN = "origin/main";
fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(path.join(OUT, "v3"), { recursive: true });

// ---- v1 root: byte-identical to what the current Pages workflow publishes from `main`
const show = (p) => execFileSync("git", ["show", `${MAIN}:${p}`], { cwd: ROOT, maxBuffer: 1 << 28 });
for (const f of ["web/index.html", "web/people.json", "web/tower.gltf.json", "web/tower_raw.gltf.json"]) fs.writeFileSync(path.join(OUT, path.basename(f)), show(f));
fs.writeFileSync(path.join(OUT, "offline.html"), show("AI綠建築辦公大樓_離線版.html"));
fs.writeFileSync(path.join(OUT, "index.html"), "<!doctype html>\n" + fs.readFileSync(path.join(OUT, "index.html"), "utf8"));
fs.writeFileSync(path.join(OUT, ".nojekyll"), "");

// ---- v3 viewer
const V3 = path.join(ROOT, "web", "v3");
for (const f of ["index.html", "app.js", "sim.js", "behavior.js", "ecosystem.js"]) fs.copyFileSync(path.join(V3, f), path.join(OUT, "v3", f));
for (const d of ["data", "assets"]) fs.cpSync(path.join(V3, d), path.join(OUT, "v3", d), { recursive: true });
const RT = JSON.parse(fs.readFileSync(path.join(V3, "data", "runtime.json"), "utf8"));
for (const m of Object.values(RT.modules)) if (!fs.existsSync(path.join(OUT, "v3", m.glb))) throw new Error("missing asset " + m.glb + " — run scripts/export_runtime.py");

// ---- manifest
const files = [];
const walk = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) walk(p); else files.push(p); } };
walk(OUT);
const list = files.sort().map((p) => { const b = fs.readFileSync(p); return { path: path.relative(OUT, p).replaceAll("\\", "/"), bytes: b.length, sha256: crypto.createHash("sha256").update(b).digest("hex") }; });
const commit = execFileSync("git", ["rev-parse", "--short", "HEAD"], { cwd: ROOT }).toString().trim();
const mainSha = execFileSync("git", ["rev-parse", "--short", MAIN], { cwd: ROOT }).toString().trim();
const total = list.reduce((s, f) => s + f.bytes, 0);
fs.writeFileSync(path.join(OUT, "MANIFEST.json"), JSON.stringify({ built: new Date().toISOString().slice(0, 16), source_commit: commit, v1_from: `${MAIN} ${mainSha}`,
  runtime_version: RT.version, total_bytes: total, files: list }, null, 1));
console.log(`dist/pages: ${list.length} files, ${(total / 1048576).toFixed(1)} MB (v1 from ${MAIN} ${mainSha}, v3 from ${commit})`);
const big = list.filter((f) => f.bytes > 100 * 1048576); if (big.length) console.log("WARNING: files over the 100 MB GitHub limit:", big.map((f) => f.path));

// ---- optional: serve under a sub-path like https://<user>.github.io/ai-green-tower/
if (process.argv.includes("--serve")) {
  const BASE = "/ai-green-tower/", TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".json": "application/json", ".glb": "model/gltf-binary", ".png": "image/png" };
  http.createServer((q, r) => {
    let u = decodeURIComponent(q.url.split("?")[0]);
    if (!u.startsWith(BASE)) { r.writeHead(404); return r.end("outside base path"); }
    u = u.slice(BASE.length); if (u === "" || u.endsWith("/")) u += "index.html";
    const p = path.join(OUT, u); if (!p.startsWith(OUT) || !fs.existsSync(p)) { r.writeHead(404); return r.end("404"); }
    r.writeHead(200, { "content-type": TYPES[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
  }).listen(8790, () => console.log("serving http://localhost:8790" + BASE));
}
