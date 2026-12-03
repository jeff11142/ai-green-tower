// AI Green Tower V3.1 — Phase 5 web viewer (spec §18 Smart Cutaway, §19 wall rules, §38 interaction, §40 performance).
// Assets: web/v3/assets/*.glb + data/runtime.json, built by scripts/export_runtime.py from the Blender module master.
// Coordinates: blueprints are Blender (x, y, z); three.js is (x, z, -y).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const $ = (s) => document.querySelector(s);
const FT_NAME = { LOBBY: "接待中心", REC: "娛樂中心", OFFICE: "專案辦公室", RES: "員工住宅", ROOF: "空中花園" };
const USE_NAME = { core: "垂直核心", public: "公共空間", wc: "衛浴", service: "服務", recreation: "娛樂", terrace: "露台",
  office: "辦公", meeting: "會議", residential: "住宅", garden: "花園" };
const CUT_H = 1.15;              // exterior walls facing the camera are cut to this height (m above the slab)
const HYST_ON = 0.3, HYST_OFF = 0.12;
const EYE = 1.6, RADIUS = 0.3;
const t0 = performance.now();

// ---------------------------------------------------------------- renderer / scene
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.localClippingEnabled = true;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
$("#view").appendChild(renderer.domElement);
const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 2000);
camera.rotation.order = "YXZ";
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = THREE.MathUtils.degToRad(88);
controls.minDistance = 2; controls.maxDistance = 260; controls.zoomSpeed = 0.9;

const hemi = new THREE.HemisphereLight(0xdfeeff, 0x8a8f7a, 0.6); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff1dc, 2.4); sun.position.set(30, 60, 40); scene.add(sun, sun.target);
sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
const ground = new THREE.Mesh(new THREE.CircleGeometry(160, 64), new THREE.MeshStandardMaterial({ color: 0xc9d0c4, roughness: 0.95 }));
ground.rotation.x = -Math.PI / 2; ground.position.y = -0.31; ground.receiveShadow = true; scene.add(ground);
const plaza = new THREE.Mesh(new THREE.PlaneGeometry(34, 30), new THREE.MeshStandardMaterial({ color: 0xb8b3a8, roughness: 0.9 }));
plaza.rotation.x = -Math.PI / 2; plaza.position.set(0, -0.3, -1.5); plaza.receiveShadow = true; scene.add(plaza);
const POOL = 12;                 // fixed light pool (no shader recompiles when switching floors / day-night)
const pool = [...Array(POOL)].map(() => { const l = new THREE.PointLight(0xffd2a0, 0, 9, 2); scene.add(l); return l; });

// ---------------------------------------------------------------- Smart Cutaway materials (spec §18 / §19)
// Four side planes (world space). Each exterior element gets a per-side clone of its material that clips at the plane;
// back faces exposed by the cut are drawn as a solid section colour (poché) so the wall keeps its thickness.
const SIDES = { L: [-1, 0], R: [1, 0], F: [0, -1], B: [0, 1] };                  // outward normals, Blender xy
const planes = {}, capU = {}, cutState = {};
for (const s in SIDES) {
  planes[s] = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e5);
  capU[s] = { value: 0 }; cutState[s] = { on: false, c: 1e5 };
}
const cutCache = new Map();
function cutMat(m, side) {
  const key = m.uuid + side;
  if (cutCache.has(key)) return cutCache.get(key);
  const c = m.clone(); c.clippingPlanes = [planes[side]];
  if (!c.transparent) {
    c.side = THREE.DoubleSide;
    c.onBeforeCompile = (sh) => {
      sh.uniforms.uCap = capU[side];
      sh.fragmentShader = "uniform float uCap;\n" + sh.fragmentShader.replace("#include <dithering_fragment>",
        "#include <dithering_fragment>\n if (uCap > 0.5 && !gl_FrontFacing) gl_FragColor = vec4(0.27, 0.29, 0.28, 1.0);");
    };
    c.customProgramCacheKey = () => "cap" + side;
  }
  cutCache.set(key, c); return c;
}

// ---------------------------------------------------------------- data + templates
let RT, templates = {}, perf = { load_ms: {}, glb_mb: {} };
const tower = new THREE.Group(); scene.add(tower);
let floors = [];                 // [{rec, obj, y, h, type, ceil:[], ext:[], coll:[], idx}]
let cabins = {};
const state = { mode: "exterior", floor: -1, room: null, night: false, quality: "medium", scenario: "S3_3p_5e", follow: null };

function kindOf(u, ft) {
  const c = u.category || "", g = u.golden_part || "", w = u.wall_kind || "";
  if (c === "ARCH_CEILINGS" || (ft !== "ROOF" && (g === "light_fixture" || g === "pendant")) || (ft === "ROOF" && c === "ARCH_STRUCTURE")) return "ceil";
  if (w === "ext" || /^(WALL_EXTERIOR|ARCH_EXTERIOR|ARCH_WINDOWS)/.test(c) || g === "window_frame") return "ext";
  if (g === "door" || c === "ARCH_DOORS") return "door";
  if (w || c.startsWith("WALL_") || c.startsWith("CORE_") || g === "glass_frame" || g === "terrace_rail" || c === "ARCH_BALCONIES") return "wall";
  if (g === "furniture" || g === "seat_at_anchor" || g === "decor") return "furn";
  if (g === "plant" || g === "bed_plant") return "plant";
  return "other";
}
function sideOf(box) {             // three box → Blender side of the facade the element belongs to
  const x0 = box.min.x, x1 = box.max.x, y0 = -box.max.z, y1 = -box.min.z;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  if (x1 - x0 < y1 - y0) return cx < 0 ? "L" : "R";
  return cy < 0 ? "F" : "B";
}
function prepTemplate(root, ft) {
  root.updateMatrixWorld(true);
  const box = new THREE.Box3();
  root.traverse((o) => {
    const u = o.userData || {};
    const own = "category" in u || "golden_part" in u || "wall_kind" in u;
    if (own) { o.userData._k = kindOf(u, ft); if (o.userData._k === "ext") o.userData._s = sideOf(box.setFromObject(o)); }
    else if (o.parent && o.parent.userData._k) { o.userData._k = o.parent.userData._k; o.userData._s = o.parent.userData._s; }
    if (!o.isMesh) return;
    o.castShadow = o.receiveShadow = true;
    const fix = (m) => {
      if (m.transmission > 0) { m = m.clone(); m.transmission = 0; m.transparent = true; m.opacity = 0.28; m.depthWrite = false; m.roughness = 0.05; m.metalness = 0; }
      if (m.transparent) o.castShadow = false;
      return o.userData._k === "ext" ? cutMat(m, o.userData._s) : m;
    };
    o.material = Array.isArray(o.material) ? o.material.map(fix) : fix(o.material);
  });
}

async function loadAll() {
  RT = await (await fetch("data/runtime.json")).json();
  const draco = new DRACOLoader().setDecoderPath("https://unpkg.com/three@0.170.0/examples/jsm/libs/draco/gltf/");
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const names = Object.keys(RT.modules); let done = 0;
  const total = names.reduce((a, n) => a + RT.modules[n].mb, 0); let got = 0;
  await Promise.all(names.map(async (n) => {
    const s = performance.now();
    const g = await loader.loadAsync(RT.modules[n].glb, (e) => { if (e.lengthComputable) { /* progress per file */ } });
    prepTemplate(g.scene, RT.modules[n].floor_type);
    templates[n] = g.scene; perf.load_ms[n] = Math.round(performance.now() - s); perf.glb_mb[n] = RT.modules[n].mb;
    got += RT.modules[n].mb; done++;
    $("#loadbar").style.width = (100 * got / total).toFixed(0) + "%";
    $("#loadmsg").textContent = `載入模組 ${done}/${names.length}（${got.toFixed(1)} / ${total.toFixed(1)} MB）`;
  }));
  perf.total_load_ms = Math.round(performance.now() - t0);
}

// ---------------------------------------------------------------- tower assembly (FloorRegistry scenario)
const b2t = (x, y, z = 0) => new THREE.Vector3(x, z, -y);
function buildTower(scn) {
  tower.clear(); floors = []; cabins = {};
  const S = RT.scenarios[scn];
  S.floors.forEach((rec, idx) => {
    const obj = templates[rec.module].clone(true);
    obj.position.y = rec.z; tower.add(obj);
    const f = { rec, obj, y: rec.z, h: rec.height, type: RT.modules[rec.module].floor_type, idx, ceil: [], coll: [], detail: [], label: rec.label };
    obj.traverse((o) => {
      const k = o.userData._k;
      if (k === "ceil" && o.parent.userData._k !== "ceil") f.ceil.push(o);
      if (o.isMesh && (k === "wall" || k === "ext" || k === "furn")) f.coll.push(o);
      const g = o.userData.golden_part;                // interior detail: dropped on far floors in the exterior view (§40)
      if (o.parent.userData._k !== k && (k === "furn" || k === "door" || (k === "plant" && f.type !== "ROOF") ||
          ["rug", "baseboard", "decor"].includes(g))) f.detail.push(o);
    });
    floors.push(f);
  });
  const lob = S.floors[0].z;
  for (const [n, y] of [["LiftPit", lob], ["LiftOverrun", S.core.overrun_z], ["ElevatorCabinModule.A", lob], ["ElevatorCabinModule.B", lob]]) {
    if (!templates[n]) continue;
    const o = templates[n].clone(true); o.position.y = y; o.userData.core = n; tower.add(o);
    if (n.startsWith("Elevator")) cabins[n.slice(-1)] = o;
  }
  state.top = S.roof_top_z;
  const H = S.roof_top_z;
  sun.shadow.camera.left = -30; sun.shadow.camera.right = 30; sun.shadow.camera.top = H + 10; sun.shadow.camera.bottom = -20;
  sun.shadow.camera.far = 300; sun.shadow.camera.updateProjectionMatrix();
  renderFloorList(); makeAgents();
}

// ---------------------------------------------------------------- UI: scenario, floors, modes
function initUI() {
  const sel = $("#scenario");
  for (const [k, s] of Object.entries(RT.scenarios)) {
    const o = document.createElement("option"); o.value = k;
    o.textContent = `情境 ${k.split("_")[0]}：${s.input.projects.length} 專案・${s.input.employees} 員工・${s.floors.length} 層`;
    sel.appendChild(o);
  }
  sel.value = state.scenario;
  sel.onchange = () => { state.scenario = sel.value; buildTower(sel.value); setMode("exterior"); };
  document.querySelectorAll("#tools [data-mode]").forEach((b) => b.onclick = () => setMode(b.dataset.mode));
  $("#night").onclick = () => setNight(!state.night);
  $("#full").onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
  $("#quality").onchange = (e) => setQuality(e.target.value);
  $("#allbtn").onclick = () => setMode("exterior");
  $("#fpup").onclick = () => fpClimb(1); $("#fpdown").onclick = () => fpClimb(-1);
  document.querySelectorAll("#pad [data-k]").forEach((b) => {
    b.onpointerdown = () => keys.add(b.dataset.k); b.onpointerup = b.onpointerleave = () => keys.delete(b.dataset.k);
  });
}
function renderFloorList() {
  const L = $("#flist"); L.innerHTML = "";
  [...floors].reverse().forEach((f) => {
    const b = document.createElement("button"); b.dataset.idx = f.idx;
    const extra = f.rec.project_id ? ` ${f.rec.project_id}` : f.rec.units.length ? ` ${f.rec.units.join("/")} 戶` : "";
    b.innerHTML = `<b>${f.label}</b><span>${FT_NAME[f.type]}${extra}</span>`;
    b.onclick = () => gotoFloor(f.idx);
    L.appendChild(b);
  });
}
function syncUI() {
  document.querySelectorAll("#tools [data-mode]").forEach((b) => b.classList.toggle("on", b.dataset.mode === state.mode ||
    (state.mode === "room" && b.dataset.mode === "floor")));
  document.querySelectorAll("#flist button").forEach((b) => b.classList.toggle("on", +b.dataset.idx === state.floor && state.mode !== "exterior"));
  $("#night").classList.toggle("on", state.night);
  $("#fpbar").style.display = state.mode === "fp" ? "flex" : "none";
  $("#pad").style.display = state.mode === "fp" && matchMedia("(pointer:coarse)").matches ? "grid" : "none";
  const H = { exterior: "拖曳旋轉 360° · 滾輪縮放 · 點建築任一層進入樓層",
    floor: "點房間查看 · 牆體依視角自動剖切 · Esc 返回", room: "拖曳 360° 旋轉 · Esc 回樓層",
    top: "俯視格局 · 點房間或 Agent", fp: "WASD／方向鍵移動 · 拖曳轉頭 · 在樓梯或電梯廳按 ▲▼ 換樓層 · Esc 離開",
    follow: "跟隨示範 Agent（跨樓層）· 拖曳旋轉 · Esc 停止" };
  $("#hint").textContent = H[state.mode] || "";
}

// ---------------------------------------------------------------- camera tween
let tween = null;
const ease = (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
function sph(target, dist, polar, az) {
  return target.clone().add(new THREE.Vector3(dist * Math.sin(polar) * Math.sin(az), dist * Math.cos(polar), dist * Math.sin(polar) * Math.cos(az)));
}
function fitDist(halfH, halfW, fov, margin = 9) {           // distance so that a box of half-size (halfW, halfH) fits the viewport
  const t = Math.tan(D2R(fov) / 2);
  return Math.max(halfH / t, halfW / (t * camera.aspect)) + margin;
}
function flyTo(pos, target, fov, dur = 0.9) {
  tween = { t0: performance.now(), dur, p0: camera.position.clone(), p1: pos, q0: controls.target.clone(), q1: target, f0: camera.fov, f1: fov };
}
const D2R = THREE.MathUtils.degToRad;

// ---------------------------------------------------------------- modes
function visibility() {
  const m = state.mode, one = m === "floor" || m === "room" || m === "top" || m === "follow";
  for (const f of floors) {
    f.obj.visible = !one || f.idx === state.floor;
    for (const c of f.ceil) c.visible = !one;
  }
  for (const o of tower.children) if (o.userData.core) o.visible = !one;
  ground.visible = plaza.visible = !one || state.floor === 0;
  for (const f of floors) { f._det = true; for (const d of f.detail) d.visible = true; }
  detailT = 1e9;
  if (!one) for (const s in SIDES) { cutState[s].on = false; cutState[s].c = 1e5; planes[s].constant = 1e5; capU[s].value = 0; }
  outline.visible = m === "room";
}
// exterior LOD: interior detail only on floors near the camera (distance per quality level)
const DETAIL_DIST = { low: 0, medium: 60, high: 95, ultra: Infinity };
let detailT = 0;
function updateDetail(dt) {
  if (state.mode !== "exterior" || (detailT += dt) < 0.25) return; detailT = 0;
  const D = DETAIL_DIST[state.quality], c = camera.position;
  for (const f of floors) {
    const v = Math.hypot(c.x, c.y - (f.y + f.h / 2), c.z) < D;
    if (f._det !== v) { f._det = v; for (const d of f.detail) d.visible = v; }
  }
}
function setMode(m) {
  if (m === "fp" && state.floor < 0) state.floor = Math.min(2, floors.length - 1);
  if ((m === "floor" || m === "top") && state.floor < 0) state.floor = 0;
  if (m === "follow" && !state.follow) state.follow = agents[0];
  if (state.mode === "fp" && m !== "fp") { controls.enabled = true; }
  const prev = state.mode; state.mode = m;
  if (m !== "room") state.room = null;
  visibility();
  const H = state.top || 40, az = controls.getAzimuthalAngle();
  if (m === "exterior") {
    const tg = new THREE.Vector3(0, H * 0.47, 0);
    flyTo(sph(tg, fitDist(H * 0.6, 15, 35), D2R(76), prev === "exterior" ? az : D2R(32)), tg, 35);
    controls.minPolarAngle = 0; showCard(null);
  } else if (m === "floor" || m === "follow") {
    const f = floors[m === "follow" ? state.follow.floor : state.floor]; state.floor = f.idx;
    visibility();
    const tg = new THREE.Vector3(0, f.y + 1.0, 1.0);
    flyTo(sph(tg, m === "follow" ? fitDist(6, 8, 30, 2) : fitDist(8.5, 12.5, 30, 3), D2R(50), az), tg, 30);
    controls.minPolarAngle = 0;
    if (m === "floor") showFloorCard(f); else showAgentCard(state.follow);
  } else if (m === "top") {
    const f = floors[state.floor]; const tg = new THREE.Vector3(0, f.y, 1.0);
    flyTo(sph(tg, fitDist(9.5, 10, 16, 2), 0.0008, 0), tg, 16); showFloorCard(f);
  } else if (m === "fp") {
    const f = floors[state.floor];
    controls.enabled = false;
    const p = b2t(0, 1.4, f.y + EYE);
    fp.yaw = Math.PI; fp.pitch = -0.05;
    tween = { t0: performance.now(), dur: 0.9, p0: camera.position.clone(), p1: p, q0: controls.target.clone(), q1: p.clone().add(new THREE.Vector3(0, 0, 1)), f0: camera.fov, f1: 70, fp: true };
    showFloorCard(f);
  }
  syncUI();
}
function gotoFloor(i) { state.floor = i; setMode(state.mode === "top" || state.mode === "fp" ? state.mode : "floor"); }
function roomsOf(f) { return (RT.rooms[f.type] || []); }
function roomAt(f, bx, by) {
  return roomsOf(f).filter((r) => r.rects.some((q) => bx >= q[0] && bx <= q[2] && by >= q[1] && by <= q[3]))
    .sort((a, b) => a.area_m2 - b.area_m2)[0] || null;
}
function roomCenter(r) {
  const q = r.rects.reduce((a, b) => (b[2] - b[0]) * (b[3] - b[1]) > (a[2] - a[0]) * (a[3] - a[1]) ? b : a);
  return [(q[0] + q[2]) / 2, (q[1] + q[3]) / 2, Math.max(q[2] - q[0], q[3] - q[1])];
}
const outline = new THREE.Group(); scene.add(outline);
function gotoRoom(r) {
  const f = floors[state.floor]; state.room = r; state.mode = "room"; visibility();
  outline.clear();
  for (const q of r.rects) {
    const pts = [[q[0], q[1]], [q[2], q[1]], [q[2], q[3]], [q[0], q[3]], [q[0], q[1]]].map(([x, y]) => b2t(x, y, f.y + 0.06));
    outline.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x2c9a5b, linewidth: 2 })));
  }
  const [cx, cy, sz] = roomCenter(r); const tg = b2t(cx, cy, f.y + 0.9);
  flyTo(sph(tg, Math.max(11, sz * 2.6), D2R(52), controls.getAzimuthalAngle()), tg, 30);
  showRoomCard(f, r); syncUI();
}

// ---------------------------------------------------------------- info card
function card(html) { const c = $("#card"); c.innerHTML = html; c.style.display = html ? "block" : "none"; }
function showCard(x) { if (!x) card(""); }
function showFloorCard(f) {
  const rooms = roomsOf(f).filter((r) => r.use !== "core");
  card(`<h3>${f.label} ${FT_NAME[f.type]}${f.rec.project_id ? " · " + f.rec.project_id : ""}</h3>
    <div class="k">${f.rec.stable_id} · 模組 ${f.rec.module}</div>
    <dl><dt>樓高</dt><dd>${f.h.toFixed(1)} m（樓板頂 ${f.y.toFixed(1)} m）</dd><dt>房間</dt><dd>${rooms.length} 間</dd>
    ${f.rec.units.length ? `<dt>住宅</dt><dd>${f.rec.units.join("、")} 兩戶</dd>` : ""}
    <dt>外牆剖切</dt><dd id="cutinfo">—</dd></dl>`);
}
function showRoomCard(f, r) {
  card(`<h3>${r.name}</h3><div class="k">${f.label} · ${r.id}</div>
    <dl><dt>用途</dt><dd>${USE_NAME[r.use] || r.use}${r.unit ? `（${r.unit} 戶）` : ""}</dd>
    <dt>面積</dt><dd>${r.area_m2} m²（${r.area_ping} 坪）</dd></dl>
    <div class="acts"><button class="pri" id="cb_back">回樓層</button></div>`);
  $("#cb_back").onclick = () => setMode("floor");
}
function showAgentCard(a) {
  const f = floors[a.floor];
  card(`<h3>${a.name}<span class="demo">示範</span></h3><div class="k">${a.role}</div>
    <dl><dt>位置</dt><dd id="ag_where">${f ? f.label + " " + FT_NAME[f.type] : "—"}</dd><dt>動作</dt><dd id="ag_act">${a.act}</dd>
    <dt>資料來源</dt><dd>示範路線（真實 Agent 事件於 Phase 6–7 接入）</dd></dl>
    <div class="acts"><button class="pri" id="cb_follow">${state.mode === "follow" && state.follow === a ? "停止跟隨" : "跟隨"}</button>
    ${agents.filter((x) => x !== a).map((x) => `<button data-ag="${x.id}">${x.name}</button>`).join("")}</div>`);
  $("#cb_follow").onclick = () => { if (state.mode === "follow" && state.follow === a) setMode("floor"); else { state.follow = a; setMode("follow"); } };
  document.querySelectorAll("[data-ag]").forEach((b) => b.onclick = () => { state.follow = agents.find((x) => x.id === b.dataset.ag); setMode("follow"); });
}

// ---------------------------------------------------------------- demo agents (camera follow basics; real states in Phase 6–7)
let agents = [];
const agentGroup = new THREE.Group(); scene.add(agentGroup);
const PT = { LA: [-1.6, 2.2], LB: [1.6, 2.2], C: [0, 1.4], W: [-2.7, 1.2], E: [2.7, 1.2], CA: [-1.6, 5.3], CB: [1.6, 5.3] };
function makeAgents() {
  agentGroup.clear(); agents = [];
  const idx = (t) => floors.findIndex((f) => f.type === t);
  const lob = idx("LOBBY"), off = idx("OFFICE") >= 0 ? idx("OFFICE") : idx("REC"), rec = idx("REC"), res = idx("RES"), roof = idx("ROOF");
  const walk = (f, p, act) => ({ k: "walk", f, p: PT[p], act }), wait = (s, act) => ({ k: "wait", s, act }), ride = (lift, to) => ({ k: "ride", lift, to });
  const defs = [
    { id: "ag1", name: "Agent Atlas", role: "專案 Agent · 程式撰寫", color: 0x0f9fb0, f: off,
      route: [walk(off, "W", "走向工作區"), wait(3, "整理工作"), walk(off, "E", "前往茶水"), wait(2, "休息"), walk(off, "C", "回到電梯廳")] },
    { id: "ag2", name: "Agent Beacon", role: "跨專案 Agent · 搭電梯", color: 0xe0864a, f: lob,
      route: [walk(lob, "C", "大廳"), walk(lob, "LA", "等電梯 A"), walk(lob, "CA", "進入電梯 A"), ride("A", off), walk(off, "LA", "出電梯"),
        walk(off, "W", "前往專案辦公室"), wait(4, "開會"), walk(off, "LA", "回電梯廳"), walk(off, "CA", "進入電梯 A"), ride("A", lob), walk(lob, "LA", "出電梯")] },
    { id: "ag3", name: "Agent Cedar", role: "員工 · 下班回住宅／上屋頂", color: 0x8a6bd1, f: res >= 0 ? res : lob,
      route: res >= 0 && roof >= 0 ? [walk(res, "C", "住宅樓電梯廳"), walk(res, "CB", "進入電梯 B"), ride("B", roof), walk(roof, "LB", "抵達屋頂"),
        walk(roof, "E", "散步"), wait(4, "看風景"), walk(roof, "CB", "進入電梯 B"), ride("B", res), walk(res, "LB", "回住宅層")] : [wait(5, "待命")] },
    { id: "ag4", name: "Agent Delta", role: "員工 · 娛樂層", color: 0x4c9a3c, f: rec >= 0 ? rec : lob,
      route: [walk(rec >= 0 ? rec : lob, "W", "交誼廳"), wait(3, "喝咖啡"), walk(rec >= 0 ? rec : lob, "E", "前往閱讀區"), wait(3, "閱讀")] },
  ];
  defs.forEach((d, n) => {                         // small per-agent offset so two agents never share a waypoint
    const off = [[0, 0], [0.55, -0.35], [-0.5, 0.3], [0.35, 0.5]][n];
    d.route = d.route.map((s) => s.p ? { ...s, p: [s.p[0] + off[0], s.p[1] + off[1]] } : s);
    const m = new THREE.Group();
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.22, 1.05, 4, 12), new THREE.MeshStandardMaterial({ color: d.color, roughness: 0.5 }));
    body.position.y = 0.75; const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 16, 12), new THREE.MeshStandardMaterial({ color: 0xf1d6be, roughness: 0.6 }));
    head.position.y = 1.58; const ring = new THREE.Mesh(new THREE.RingGeometry(0.32, 0.4, 32), new THREE.MeshBasicMaterial({ color: d.color, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = 0.03; m.add(body, head, ring); body.castShadow = true;
    m.traverse((o) => o.userData.agent = d.id);
    const start = d.route.find((s) => s.p) || { p: PT.C };
    const a = { ...d, mesh: m, floor: d.f, x: start.p[0], y: start.p[1], z: floors[d.f].y, step: 0, t: 0, act: d.route[0].act || "" };
    agentGroup.add(m); agents.push(a);
  });
}
function stepAgents(dt) {               // runs every frame regardless of which floor or camera mode is shown
  for (const a of agents) {
    const s = a.route[a.step % a.route.length];
    if (s.k === "walk") {
      a.floor = s.f; a.act = s.act; a.z = floors[s.f].y;
      const dx = s.p[0] - a.x, dy = s.p[1] - a.y, d = Math.hypot(dx, dy), v = 1.2 * dt;
      if (d <= v) { a.x = s.p[0]; a.y = s.p[1]; a.step++; } else { a.x += dx / d * v; a.y += dy / d * v; a.mesh.rotation.y = Math.atan2(dx, -dy) + Math.PI; }
    } else if (s.k === "wait") { a.act = s.act; a.t += dt; if (a.t >= s.s) { a.t = 0; a.step++; } }
    else if (s.k === "ride") {
      const ty = floors[s.to].y; a.act = `搭電梯 ${s.lift} 往 ${floors[s.to].label}`;
      const dz = ty - a.z, v = 2.0 * dt;
      if (Math.abs(dz) <= v) { a.z = ty; a.floor = s.to; a.step++; } else { a.z += Math.sign(dz) * v; a.floor = floors.reduce((b, f) => (f.y <= a.z + 0.1 ? f.idx : b), 0); }
      if (cabins[s.lift]) cabins[s.lift].position.y = a.z;
    }
    a.mesh.position.copy(b2t(a.x, a.y, a.z));
    const one = ["floor", "room", "top", "follow"].includes(state.mode);
    a.mesh.visible = state.mode !== "exterior" && (!one || a.floor === state.floor || (s.k === "ride" && state.mode === "follow" && a === state.follow));
  }
}

// ---------------------------------------------------------------- first-person (walls + ceilings restored, simple collision)
const fp = { yaw: 0, pitch: 0, drag: null };
const keys = new Set();
addEventListener("keydown", (e) => {
  if (e.target.tagName === "SELECT") return;
  keys.add(e.code);
  if (e.code === "Escape") { if (state.mode === "room" || state.mode === "follow") setMode("floor"); else if (state.mode !== "exterior") setMode("exterior"); }
  if (e.code === "KeyN" && state.mode !== "fp") setNight(!state.night);
});
addEventListener("keyup", (e) => keys.delete(e.code));
const ray = new THREE.Raycaster();
function blocked(f, from, dir) {
  for (const h of [0.35, 1.2]) {
    ray.set(new THREE.Vector3(from.x, f.y + h, from.z), dir); ray.far = RADIUS + 0.05;
    if (ray.intersectObjects(f.coll, false).length) return true;
  }
  return false;
}
function fpStep(dt) {
  const f = floors[state.floor]; if (!f || fp.anim) return;
  const fw = (keys.has("KeyW") || keys.has("ArrowUp") ? 1 : 0) - (keys.has("KeyS") || keys.has("ArrowDown") ? 1 : 0);
  const st = (keys.has("KeyD") ? 1 : 0) - (keys.has("KeyA") ? 1 : 0);
  if (keys.has("ArrowLeft")) fp.yaw += 1.8 * dt; if (keys.has("ArrowRight")) fp.yaw -= 1.8 * dt;
  if (fw || st) {
    const v = new THREE.Vector3(-Math.sin(fp.yaw) * fw + Math.cos(fp.yaw) * st, 0, -Math.cos(fp.yaw) * fw - Math.sin(fp.yaw) * st).normalize();
    const d = 2.2 * dt;
    for (const ax of [new THREE.Vector3(v.x, 0, 0), new THREE.Vector3(0, 0, v.z)]) {   // slide along walls
      if (ax.lengthSq() < 1e-6) continue; const dir = ax.clone().normalize();
      if (!blocked(f, camera.position, dir)) camera.position.addScaledVector(ax, d);
    }
    const B = RT.body.outer; const p = camera.position;
    p.x = THREE.MathUtils.clamp(p.x, B[0] - 2.6, B[2] + 2.6); p.z = THREE.MathUtils.clamp(p.z, -B[3] - 2.6, -B[1] + 2.6);
  }
  camera.position.y = f.y + EYE;
  camera.rotation.set(fp.pitch, fp.yaw, 0);
  const bx = camera.position.x, by = -camera.position.z;
  const r = roomAt(f, bx, by);
  $("#fpwhere").textContent = `${f.label} · ${r ? r.name : "戶外／露台"}`;
}
function inCore(bx, by) {
  const st = RT.core.stair, A = RT.core.lifts.A, B = RT.core.lifts.B;
  const inR = (q) => bx >= q[0] && bx <= q[2] && by >= q[1] && by <= q[3];
  if (inR(st)) return "樓梯";
  if (inR(A) || inR(B) || inR([-3.2, 0.3, 3.2, 3.75])) return "電梯";
  return null;
}
function fpClimb(d) {
  const f = floors[state.floor], to = floors[state.floor + d];
  const how = inCore(camera.position.x, -camera.position.z);
  if (!to) { $("#fpwhere").textContent = d > 0 ? "已是頂樓" : "已是 1F"; return; }
  if (!how) { $("#fpwhere").textContent = "請先走到樓梯間或電梯廳"; return; }
  fp.anim = { t0: performance.now(), dur: how === "電梯" ? 1.6 : 2.2, y0: camera.position.y, y1: to.y + EYE, to: to.idx, how };
  state.floor = to.idx; syncUI();
}

// ---------------------------------------------------------------- day / night, quality
function setNight(on) {
  state.night = on; document.documentElement.dataset.night = on ? "1" : "";
  scene.background = new THREE.Color(on ? 0x0b1220 : 0xcfdee8);
  scene.fog = new THREE.Fog(on ? 0x0b1220 : 0xcfdee8, 140, 520);
  scene.environmentIntensity = on ? 0.06 : 1.0;
  sun.intensity = on ? 0.35 : 2.4; sun.color.set(on ? 0x9fb4e0 : 0xfff1dc);   // moonlight keeps the facade readable hemi.intensity = on ? 0.12 : 0.6; hemi.color.set(on ? 0x7090c0 : 0xdfeeff);
  renderer.toneMappingExposure = on ? 1.25 : 1.0;
  ground.material.color.set(on ? 0x2a2f2a : 0xc9d0c4);
  lightsDirty = true; syncUI();
}
let lightsDirty = true, lightsKey = "";
function assignLights() {
  const key = state.night + state.mode + state.floor;
  if (!lightsDirty && key === lightsKey) return; lightsDirty = false; lightsKey = key;
  pool.forEach((l) => l.intensity = 0);
  if (!state.night) return;
  const one = state.mode !== "exterior";
  let picks = [];
  if (one && floors[state.floor]) {
    const f = floors[state.floor];
    const ls = RT.modules[f.rec.module].lights.filter((l) => l.group !== "bath" && l.group !== "closet");
    // spread: greedy farthest-point on the brightest fixtures so the whole floor is lit
    const cand = [...ls].sort((a, b) => b.power - a.power).slice(0, 60);
    while (picks.length < POOL && cand.length) {
      let bi = 0, bd = -1;
      cand.forEach((l, i) => { const d = Math.min(...picks.map((p) => Math.hypot(p.pos[0] - l.pos[0], p.pos[1] - l.pos[1])), 99); if (d > bd) { bd = d; bi = i; } });
      picks.push(cand.splice(bi, 1)[0]);
    }
    picks = picks.map((l) => ({ p: b2t(l.pos[0], l.pos[1], f.y + Math.min(l.pos[2], f.h - 0.9)), c: l.color, i: f.type === "ROOF" ? 6 : 9, d: f.type === "ROOF" ? 7 : 9 }));
  } else {
    const step = Math.max(1, Math.ceil(floors.length / POOL));
    picks = floors.filter((f, i) => i % step === 0 && f.type !== "ROOF").map((f) => ({ p: b2t(0, -2.5, f.y + 2.0), c: [1, 0.78, 0.55], i: 60, d: 16 }));
  }
  picks.slice(0, POOL).forEach((q, i) => { const l = pool[i]; l.position.copy(q.p); l.color.setRGB(...q.c); l.intensity = q.i; l.distance = q.d; });
}
function setQuality(q) {
  state.quality = q; for (const f of floors) f._det = undefined; detailT = 1e9;
  const dpr = devicePixelRatio || 1;
  renderer.setPixelRatio({ low: 1, medium: Math.min(dpr, 1.5), high: Math.min(dpr, 2), ultra: dpr }[q]);
  const sh = q === "high" || q === "ultra";
  if (renderer.shadowMap.enabled !== sh) {
    renderer.shadowMap.enabled = sh; sun.castShadow = sh;
    scene.traverse((o) => { if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.needsUpdate = true); });
  }
  if (q === "ultra") sun.shadow.mapSize.set(4096, 4096);
  resize();
}

// ---------------------------------------------------------------- picking
const pick = new THREE.Raycaster(), ndc = new THREE.Vector2();
let down = null;
renderer.domElement.addEventListener("pointerdown", (e) => {
  down = { x: e.clientX, y: e.clientY };
  if (state.mode === "fp") { fp.drag = { x: e.clientX, y: e.clientY, yaw: fp.yaw, pitch: fp.pitch }; renderer.domElement.setPointerCapture(e.pointerId); }
});
renderer.domElement.addEventListener("pointermove", (e) => {
  if (state.mode === "fp" && fp.drag) {
    fp.yaw = fp.drag.yaw - (e.clientX - fp.drag.x) * 0.004;
    fp.pitch = THREE.MathUtils.clamp(fp.drag.pitch - (e.clientY - fp.drag.y) * 0.004, -1.2, 1.2);
  }
});
renderer.domElement.addEventListener("pointerup", (e) => {
  fp.drag = null;
  if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) return;
  const r = renderer.domElement.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  pick.setFromCamera(ndc, camera); onClick();
});
function onClick() {
  if (state.mode === "fp") return;
  const ah = pick.intersectObjects(agentGroup.children.filter((m) => m.visible), true)[0];
  if (ah) { const a = agents.find((x) => x.id === ah.object.userData.agent); state.follow = a; showAgentCard(a); return; }
  if (state.mode === "exterior") {
    const hit = pick.intersectObjects(tower.children, true)[0];
    if (!hit) return;
    const f = floors.reduce((b, f) => (hit.point.y >= f.y - 0.05 ? f : b), floors[0]);
    state.floor = f.idx; setMode("floor"); return;
  }
  const f = floors[state.floor];
  const p = new THREE.Vector3(); if (!pick.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), -(f.y + 0.02)), p)) return;
  const room = roomAt(f, p.x, -p.z);
  if (room) gotoRoom(room);
}

// ---------------------------------------------------------------- room / agent labels
const labels = $("#labels"); let labelEls = [], labelKey = "";
function updateLabels() {
  const one = ["floor", "room", "top", "follow"].includes(state.mode);
  const key = one ? state.mode + state.floor + (state.room?.id || "") : "none";
  if (key !== labelKey) {
    labelKey = key; labels.innerHTML = ""; labelEls = [];
    if (one && floors[state.floor] && state.mode !== "follow") {
      const f = floors[state.floor];
      for (const r of roomsOf(f)) {
        if (r.use === "core" && state.mode !== "top") continue;
        const [cx, cy] = roomCenter(r); const el = document.createElement("div");
        el.className = "lab" + (r.use === "core" ? " core" : "") + (state.room?.id === r.id ? " sel" : "");
        el.textContent = r.name; labels.appendChild(el); labelEls.push({ el, p: b2t(cx, cy, f.y + 0.3) });
      }
    }
    for (const a of agents) {
      const el = document.createElement("div"); el.className = "lab agent"; el.textContent = a.name; labels.appendChild(el);
      labelEls.push({ el, a });
    }
  }
  const W = innerWidth, H = innerHeight, v = new THREE.Vector3();
  for (const L of labelEls) {
    if (L.a) { if (!L.a.mesh.visible) { L.el.style.display = "none"; continue; } v.copy(L.a.mesh.position); v.y += 2.05; }
    else v.copy(L.p);
    v.project(camera);
    const ok = v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05;
    L.el.style.display = ok ? "block" : "none";
    if (ok) L.el.style.left = ((v.x + 1) / 2 * W) + "px", L.el.style.top = ((1 - v.y) / 2 * H) + "px";
  }
}

// ---------------------------------------------------------------- per-frame cutaway update (hysteresis + transition)
function updateCutaway(dt) {
  if (!["floor", "room", "follow"].includes(state.mode)) return;
  const f = floors[state.floor]; if (!f) return;
  const off = camera.position.clone().sub(controls.target).normalize();
  const info = [];
  for (const [s, [nx, ny]] of Object.entries(SIDES)) {
    const n = new THREE.Vector3(nx, 0, -ny), d = off.dot(n), cs = cutState[s];
    if (!cs.on && d > HYST_ON) cs.on = true; else if (cs.on && d < HYST_OFF) cs.on = false;
    const want = cs.on ? f.y + CUT_H : f.y + f.h + 0.6;
    if (cs.c > 1e4) cs.c = f.y + f.h + 0.6;
    cs.c += (want - cs.c) * Math.min(1, dt * 7);
    planes[s].constant = cs.c; capU[s].value = cs.c < f.y + f.h ? 1 : 0;
    if (cs.on) info.push({ L: "左", R: "右", F: "前", B: "後" }[s]);
  }
  const ci = $("#cutinfo"); if (ci) ci.textContent = info.length ? `${info.join("、")}側降至 ${CUT_H} m` : "無（完整高度）";
}

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock(); let fpsEMA = 60, frameEMA = 16, perfT = 0;
function resize() {
  renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
function loop() {
  const dt = Math.min(clock.getDelta(), 0.1); const fs = performance.now();
  stepAgents(dt);
  if (tween) {
    const k = ease(Math.min(1, (performance.now() - tween.t0) / 1000 / tween.dur));
    camera.position.lerpVectors(tween.p0, tween.p1, k); controls.target.lerpVectors(tween.q0, tween.q1, k);
    camera.fov = THREE.MathUtils.lerp(tween.f0, tween.f1, k); camera.updateProjectionMatrix();
    if (tween.fp) { camera.rotation.set(fp.pitch, THREE.MathUtils.lerp(0, fp.yaw, k), 0); }
    else camera.lookAt(controls.target);
    if (k >= 1) tween = null;
  } else if (state.mode === "fp") {
    if (fp.anim) {
      const k = ease(Math.min(1, (performance.now() - fp.anim.t0) / 1000 / fp.anim.dur));
      camera.position.y = THREE.MathUtils.lerp(fp.anim.y0, fp.anim.y1, k);
      if (fp.anim.how === "電梯" && cabins.A) cabins.A.position.y = camera.position.y - EYE;
      $("#fpwhere").textContent = `${fp.anim.how}移動中… → ${floors[fp.anim.to].label}`;
      if (k >= 1) { fp.anim = null; showFloorCard(floors[state.floor]); }
      camera.rotation.set(fp.pitch, fp.yaw, 0);
    } else fpStep(dt);
  } else {
    if (state.mode === "follow" && state.follow) {
      const a = state.follow;
      if (a.floor !== state.floor) { state.floor = a.floor; visibility(); syncUI(); }
      const tgt = a.mesh.position.clone(); tgt.y += 1.0;
      const delta = tgt.sub(controls.target).multiplyScalar(Math.min(1, dt * 4));
      controls.target.add(delta); camera.position.add(delta);
      const w = $("#ag_where"), ac = $("#ag_act"); if (w) w.textContent = `${floors[a.floor].label} ${FT_NAME[floors[a.floor].type]}`; if (ac) ac.textContent = a.act;
    }
    controls.update();
  }
  updateCutaway(dt); updateDetail(dt); assignLights(); updateLabels();
  renderer.render(scene, camera);
  const ft = performance.now() - fs;
  fpsEMA = fpsEMA * 0.95 + (1 / Math.max(dt, 1e-3)) * 0.05; frameEMA = frameEMA * 0.95 + ft * 0.05;
  perfT += dt;
  if (perfT > 0.5) { perfT = 0; showPerf(); }
  requestAnimationFrame(loop);
}
function perfNow() {
  const i = renderer.info.render, mem = performance.memory;
  return { fps: +fpsEMA.toFixed(1), cpu_frame_ms: +frameEMA.toFixed(2), draw_calls: i.calls, triangles: i.triangles,
    geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures,
    js_heap_mb: mem ? +(mem.usedJSHeapSize / 1e6).toFixed(1) : "不可測量（瀏覽器未提供 performance.memory）",
    gpu_memory: "不可測量（WebGL 未提供）", load_ms: perf.total_load_ms, quality: state.quality, floors: floors.length };
}
function showPerf() {
  const p = perfNow();
  $("#perf").textContent = `${p.fps} fps · ${p.cpu_frame_ms} ms\n${p.draw_calls} draw · ${(p.triangles / 1e6).toFixed(2)} M tri\n` +
    `heap ${typeof p.js_heap_mb === "number" ? p.js_heap_mb + " MB" : "n/a"} · 載入 ${(p.load_ms / 1000).toFixed(1)} s`;
}

// ---------------------------------------------------------------- boot
(async () => {
  try { await loadAll(); }
  catch (e) { $("#loadmsg").textContent = "載入失敗：" + e.message + "（請先執行 scripts/export_runtime.py）"; throw e; }
  initUI(); setQuality(matchMedia("(pointer:coarse)").matches ? "medium" : "high"); $("#quality").value = state.quality;
  buildTower(state.scenario); setNight(false);
  const H = state.top; const tg = new THREE.Vector3(0, H * 0.45, 0);
  resize(); camera.position.copy(sph(tg, fitDist(H * 0.6, 15, 35), D2R(76), D2R(32))); controls.target.copy(tg); camera.lookAt(tg);
  setMode("exterior");
  $("#load").style.opacity = 0; setTimeout(() => $("#load").remove(), 450);
  loop();
})();

// test / validation hooks (Gate C evidence is collected through these; they change only the view, never agent state)
window.app = { state, camera, controls, busy: () => !!tween || !!fp.anim, setMode, gotoFloor, gotoRoom: (id) => gotoRoom(roomsOf(floors[state.floor]).find((r) => r.id === id)), setNight, setQuality,
  perf: perfNow, cut: () => Object.fromEntries(Object.entries(cutState).map(([s, c]) => [s, { on: c.on, plane: +c.c.toFixed(2) }])),
  floors: () => floors.map((f) => ({ idx: f.idx, label: f.label, type: f.type, visible: f.obj.visible, ceilVisible: f.ceil.every((c) => c.visible), ceil: f.ceil.length, coll: f.coll.length })),
  agents: () => agents.map((a) => ({ id: a.id, floor: a.floor, step: a.step, x: +a.x.toFixed(2), y: +a.y.toFixed(2) })),
  orbit: (azDeg, polDeg, dist) => { if (tween) { camera.position.copy(tween.p1); controls.target.copy(tween.q1); camera.fov = tween.f1; camera.updateProjectionMatrix(); tween = null; } const t = controls.target; camera.position.copy(sph(t, dist || camera.position.distanceTo(t), D2R(polDeg), D2R(azDeg))); camera.lookAt(t); },
  fpPose: (bx, by, yawDeg) => { camera.position.set(bx, floors[state.floor].y + EYE, -by); fp.yaw = D2R(yawDeg); fp.pitch = 0; },
  fpClimb, scenario: (k) => { $("#scenario").value = k; $("#scenario").onchange(); }, sides: () => {
    const c = { L: 0, R: 0, F: 0, B: 0 }; floors[0]?.obj.traverse((o) => { if (o.isMesh && o.userData._s) c[o.userData._s]++; }); return c; } };
