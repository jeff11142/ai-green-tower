// AI Green Tower V3.1 — Phase 5 web viewer + Phase 6 navigation / traffic runtime (sim.js) + Phase 7 live Agents (relay → ecosystem.js → behavior.js) (spec §18 Smart Cutaway, §19 wall rules, §38 interaction, §40 performance).
// Assets: web/v3/assets/*.glb + data/runtime.json, built by scripts/export_runtime.py from the Blender module master.
// Coordinates: blueprints are Blender (x, y, z); three.js is (x, z, -y).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Sim, lifeTask } from "./sim.js";
import { syncAgents, drive } from "./behavior.js";
import { STATUS_NAME, LIFE_NAME, REL_NAME, PROVIDERS } from "./ecosystem.js";

const $ = (s) => document.querySelector(s);
const FT_NAME = { LOBBY: "接待中心", REC: "娛樂中心", OFFICE: "專案辦公室", RES: "員工住宅", ROOF: "空中花園" };
const USE_NAME = { core: "垂直核心", public: "公共空間", wc: "衛浴", service: "服務", recreation: "娛樂", terrace: "露台",
  office: "辦公", meeting: "會議", residential: "住宅", garden: "花園" };
const EYE = 1.6, RADIUS = 0.3;
const t0 = performance.now();

// ---------------------------------------------------------------- renderer / scene
// phones / tablets: smaller textures, no MSAA (GPU memory per tab is ~1 GB on iOS Safari); ?mobile=1 / ?desktop=1 force a profile
const QS = new URLSearchParams(location.search);
const MOBILE = QS.has("mobile") || (!QS.has("desktop") && (matchMedia("(pointer:coarse)").matches || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent)
  || (navigator.maxTouchPoints > 1 && /Mac/.test(navigator.platform))));
const renderer = new THREE.WebGLRenderer({ antialias: !MOBILE, powerPreference: MOBILE ? "default" : "high-performance" });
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
const planes = {}, capU = {}, cutState = {}, CUT_SIDES = ["F", "R"];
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
let RT, NAV, templates = {}, perf = { load_ms: {}, glb_mb: {} };
const tower = new THREE.Group(); scene.add(tower);
let floors = [];                 // [{rec, obj, y, h, type, ceil:[], ext:[], coll:[], idx}]
let cabins = {};
const state = { mode: "exterior", floor: -1, room: null, night: false, quality: "medium", scenario: "S3_3p_5e", follow: null, source: "test" };

function kindOf(u, ft) {
  const c = u.category || "", g = u.golden_part || "", w = u.wall_kind || "";
  if (c === "ARCH_CEILINGS" || (ft !== "ROOF" && (g === "light_fixture" || g === "pendant")) || (ft === "ROOF" && c === "ARCH_STRUCTURE")) return "ceil";
  if (w === "ext" || /^(WALL_EXTERIOR|ARCH_EXTERIOR|ARCH_WINDOWS)/.test(c) || g === "window_frame") return "ext";
  if (g === "door" || g === "door_leaf" || g === "door_frame" || c === "ARCH_DOORS") return "door";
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

// Phase 8: distance LOD for large plants — export_runtime.py writes a decimated "<name>__LOD1" copy (extras lod_of)
const PLANT_LOD_DIST = 90;                         // LOD1 thins the foliage visibly at 40 m → switch only when the tree is a few pixels tall
function plantLOD(root) {
  root.updateMatrixWorld(true);
  const lows = []; root.traverse((o) => { if (o.userData.lod_of && o.parent?.userData.lod_of !== o.userData.lod_of) lows.push(o); });
  for (const low of lows) {
    const base = root.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(low.userData.lod_of)); if (!base || !base.parent) continue;
    const lod = new THREE.LOD(); lod.name = base.name + "_LOD"; lod.userData = { ...base.userData };
    lod.position.copy(base.position); base.parent.add(lod); lod.updateMatrixWorld(true);
    lod.attach(base); lod.attach(low); lod.addLevel(base, 0); lod.addLevel(low, PLANT_LOD_DIST);
    perf.plant_lods = (perf.plant_lods || 0) + 1;
  }
}
async function loadAll() {
  [RT, NAV] = await Promise.all([fetch("data/runtime.json").then((r) => r.json()), fetch("data/nav.json").then((r) => r.json())]);
  const draco = new DRACOLoader().setDecoderPath("https://unpkg.com/three@0.170.0/examples/jsm/libs/draco/gltf/");
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const names = Object.keys(RT.modules); let done = 0;
  const total = names.reduce((a, n) => a + RT.modules[n].mb, 0); let got = 0;
  await Promise.all(names.map(async (n) => {
    const s = performance.now();
    const g = await loader.loadAsync(RT.modules[n].glb, (e) => { if (e.lengthComputable) { /* progress per file */ } });
    plantLOD(g.scene); prepTemplate(g.scene, RT.modules[n].floor_type); rigDoors(g.scene);
    templates[n] = g.scene; perf.load_ms[n] = Math.round(performance.now() - s); perf.glb_mb[n] = RT.modules[n].mb;
    got += RT.modules[n].mb; done++;
    $("#loadbar").style.width = (100 * got / total).toFixed(0) + "%";
    $("#loadmsg").textContent = `載入模組 ${done}/${names.length}（${got.toFixed(1)} / ${total.toFixed(1)} MB）`;
  }));
  shareTextures();
  perf.total_load_ms = Math.round(performance.now() - t0);
}
// Every GLB carries its own copy of the same Poly Haven maps (372 textures, only 109 distinct images ≈ 3 GB of GPU memory).
// Textures with the same image name and size share ONE Source → one decoded image and one GPU upload per sampler setup
// (three.js caches GPU textures per Source). Texture objects stay separate, so per-material repeat / offset are unchanged.
// MOBILE: distinct images are also reduced (2K → 1K, others → 512 px) before upload.
function shareTextures() {
  const canon = new Map(), seen = new Set(); let shared = 0, scaled = 0;
  for (const r of Object.values(templates)) r.traverse((o) => { for (const m of [].concat(o.material || [])) for (const k in m) {
    const t = m[k]; if (!t?.isTexture || !t.image || seen.has(t)) continue; seen.add(t);
    const w = t.image.width || 0, h = t.image.height || 0, key = t.name && t.name.length > 3 ? t.name + "@" + w + "x" + h : null;
    if (key && canon.has(key)) { if (t.source !== canon.get(key)) { t.source = canon.get(key); shared++; } continue; }
    if (MOBILE && w && h) { const cap = Math.max(w, h) >= 2048 ? 1024 : 512;
      if (Math.max(w, h) > cap) { const f = cap / Math.max(w, h), c = document.createElement("canvas"); c.width = Math.round(w * f); c.height = Math.round(h * f);
        c.getContext("2d").drawImage(t.image, 0, 0, c.width, c.height); const old = t.image; t.image = c; t.needsUpdate = true; old.close?.(); scaled++; } }
    if (key) canon.set(key, t.source);
  } });
  perf.tex_shared = shared; perf.tex_scaled = scaled; perf.mobile = MOBILE;
}

// ---------------------------------------------------------------- tower assembly (FloorRegistry scenario)
const b2t = (x, y, z = 0) => new THREE.Vector3(x, z, -y);
function buildTower(scn, keepSim) { buildTowerFrom(RT.scenarios[scn], keepSim); }
const isDetailRoot = (o, ft) => { const k = o.userData._k, g = o.userData.golden_part;
  return o.parent?.userData._k !== k && (k === "furn" || k === "door" || (k === "plant" && ft !== "ROOF") || ["rug", "baseboard", "decor"].includes(g)); };

// ---- Phase 8: exterior far-floor batching. For every module, all static non-detail meshes with the same material are merged
// once (template space) and drawn as ONE InstancedMesh across every floor of that module. Floors near the camera keep their full
// per-element objects (furniture, doors, Smart Cutaway ids); single-floor views never use batches. Geometry is only re-packed,
// never simplified (spec §40: do not degrade the model for polygon counts).
const batchParts = {}; let batches = {};
function makeBatchParts(name) {
  if (batchParts[name]) return batchParts[name];
  const root = templates[name], ft = RT.modules[name].floor_type, groups = new Map();
  root.updateMatrixWorld(true);
  const walk = (o) => {
    if (!o.visible || isDetailRoot(o, ft)) return;
    if (o.isMesh && !o.isSkinnedMesh) {
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      const ranges = Array.isArray(o.material) ? o.geometry.groups : [{ start: 0, count: Infinity, materialIndex: 0 }];
      for (const r of ranges) {
        const m = mats[r.materialIndex]; if (!m) continue;
        let g = o.geometry.index ? o.geometry : o.geometry.clone().setIndex([...Array(o.geometry.attributes.position.count).keys()]);
        const idx = g.index.array, end = Math.min(idx.length, r.start + r.count);
        const part = new THREE.BufferGeometry();
        for (const a of ["position", "normal", "uv"]) if (g.attributes[a]) part.setAttribute(a, g.attributes[a].clone());
        if (!part.attributes.normal) part.computeVertexNormals();
        if (!part.attributes.uv) part.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array(part.attributes.position.count * 2), 2));
        for (const a of ["position", "normal", "uv"]) { const at = part.attributes[a]; if (at.isInterleavedBufferAttribute || at.normalized || !(at.array instanceof Float32Array)) {
          const n = at.count, sz = at.itemSize, f32 = new Float32Array(n * sz); for (let i = 0; i < n; i++) for (let c = 0; c < sz; c++) f32[i * sz + c] = at.getComponent(i, c); part.setAttribute(a, new THREE.BufferAttribute(f32, sz)); } }
        part.setIndex(Array.from(idx.slice(r.start, end)));
        part.applyMatrix4(o.matrixWorld);
        const key = m.uuid + (o.castShadow ? "s" : "");
        (groups.get(key) || groups.set(key, { mat: m, cast: o.castShadow, geos: [] }).get(key)).geos.push(part);
      }
    }
    for (const c of o.isLOD ? [o.levels.at(-1).object] : o.children) walk(c);   // far batches use the lowest plant LOD
  };
  walk(root);
  return (batchParts[name] = [...groups.values()].map((g) => ({ mat: g.mat, cast: g.cast, geom: mergeGeometries(g.geos, false) })).filter((x) => x.geom));
}
function buildBatches() {
  batches = {};
  for (const name of new Set(floors.map((f) => f.rec.module))) {
    const fl = floors.filter((f) => f.rec.module === name); fl.forEach((f, i) => (f.bi = i));
    const ims = makeBatchParts(name).map((p) => { const im = new THREE.InstancedMesh(p.geom, p.mat, fl.length);
      im.castShadow = p.cast; im.receiveShadow = true; im.frustumCulled = false; im.userData.batch = name;
      im.count = 0; im.visible = false; tower.add(im); return im; });
    batches[name] = ims;
  }
  perf.batches = Object.values(batches).reduce((s, l) => s + l.length, 0); batchDirty = true;
}
function setBatch(f, on) { if (f._bat !== on) { f._bat = on; batchDirty = true; } }
let batchDirty = true;
function flushBatches() {                              // only the batched floors are packed in front: count = k (no hidden instances drawn)
  if (!batchDirty) return; batchDirty = false;
  const M = new THREE.Matrix4();
  for (const [name, ims] of Object.entries(batches)) {
    const on = floors.filter((f) => f.rec.module === name && f._bat);
    for (const im of ims) { on.forEach((f, j) => im.setMatrixAt(j, M.makeTranslation(0, f.y, 0))); im.count = on.length; im.visible = on.length > 0; im.instanceMatrix.needsUpdate = true; }
  }
}
function buildTowerFrom(S, keepSim) {                 // S = FloorRegistry scenario, or the live ecosystem stack (same format)
  tower.clear(); floors = []; cabins = {};
  S.floors.forEach((rec, idx) => {
    const obj = templates[rec.module].clone(true);
    obj.position.y = rec.z; tower.add(obj);
    const f = { rec, obj, y: rec.z, h: rec.height, type: RT.modules[rec.module].floor_type, idx, ceil: [], coll: [], detail: [], label: rec.label, doorRig: {} };
    obj.traverse((o) => {
      const k = o.userData._k;
      if (o.userData.rig) (f.doorRig[o.userData.rig.id] ||= []).push(o);
      if (o.isInstancedMesh) return;
      if (k === "ceil" && o.parent.userData._k !== "ceil") f.ceil.push(o);
      if (o.isMesh && (k === "wall" || k === "ext" || k === "furn")) f.coll.push(o);
      const g = o.userData.golden_part;                // interior detail: dropped on far floors in the exterior view (§40)
      if (isDetailRoot(o, f.type)) f.detail.push(o);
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
  buildBatches();
  renderFloorList(); if (state.source === "live") liveFloors(); else makeAgents(keepSim, S); navDbg.group.clear();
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
  sel.onchange = () => { state.scenario = sel.value; buildTower(sel.value, true); setMode("exterior"); };
  $("#source").onchange = (e) => setSource(e.target.value);
  document.querySelectorAll("#tools [data-mode]").forEach((b) => b.onclick = () => setMode(b.dataset.mode));
  $("#night").onclick = () => setNight(!state.night);
  $("#full").onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
  $("#quality").onchange = (e) => setQuality(e.target.value);
  $("#allbtn").onclick = () => setMode("exterior");
  $("#navdbg").onclick = () => { navDbg.on = !navDbg.on; $("#navdbg").classList.toggle("on", navDbg.on); drawNavDebug(); };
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
    floor: "點房間查看 · 前、右外牆隱藏 · Esc 返回", room: "拖曳 360° 旋轉 · Esc 回樓層",
    top: "俯視格局 · 點房間或 Agent", fp: "WASD／方向鍵移動 · 拖曳轉頭 · 在樓梯或電梯廳按 ▲▼ 換樓層 · Esc 離開",
    follow: "跟隨測試角色（跨樓層、搭電梯、走樓梯）· 拖曳旋轉 · Esc 停止" };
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
  for (const f of floors) { f._det = true; for (const d of f.detail) d.visible = true; setBatch(f, false); }
  flushBatches();
  detailT = 1e9;
  if (!one) for (const s in SIDES) { cutState[s].on = false; cutState[s].c = 1e5; planes[s].constant = 1e5; capU[s].value = 0; }
  outline.visible = m === "room";
}
// exterior LOD: interior detail only on floors near the camera (distance per quality level)
const DETAIL_DIST = { low: 0, medium: 60, high: 95, ultra: 140 };   // Phase 8: ultra was Infinity (15 fps on an RTX 4070 at 26 floors)
let batchOK = !new URLSearchParams(location.search).has("nobatch");   // ?nobatch → Phase 5/6 behaviour (A/B comparison)
let detailT = 0;
function updateDetail(dt) {
  if (state.mode !== "exterior" || (detailT += dt) < 0.25) return; detailT = 0;
  const D = DETAIL_DIST[state.quality], c = camera.position;
  for (const f of floors) {                           // near: full per-element floor; far: the shared instanced batch
    const v = Math.hypot(c.x, c.y - (f.y + f.h / 2), c.z) < D;
    if (f._det !== v) { f._det = v; for (const d of f.detail) d.visible = v; }
    f.obj.visible = v || !batchOK; setBatch(f, !v && batchOK);
  }
  flushBatches();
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
function card(html) { if (!html) live.cardAgent = null; cardRaw(html); }
function cardRaw(html) { const c = $("#card"); c.innerHTML = html; c.style.display = html ? "block" : "none"; }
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
  if (a.kind === "real") return showRealCard(a);
  live.cardAgent = null;
  const f = floors[a.floor], dest = a.task ? `${floors[a.task.floor]?.label || "—"} ${a.task.anchor || ""}` : "—";
  card(`<h3>${a.name}<span class="demo">測試角色</span></h3><div class="k">${a.id} · 非真實員工／Agent</div>
    <dl><dt>位置</dt><dd id="ag_where">${f ? f.label + " " + FT_NAME[f.type] : "—"}</dd><dt>行動</dt><dd id="ag_act">${a.act}</dd>
    <dt>狀態</dt><dd id="ag_mode">${MODE_NAME[a.mode] || a.mode} · ${POSE_NAME[a.pose] || a.pose}</dd><dt>目的地</dt><dd id="ag_dest">${dest}</dd>
    <dt>住處</dt><dd>${a.home ? floors[a.home.floor].label + " " + a.home.unit + " 戶" : "—"}</dd>
    <dt>資料來源</dt><dd>sim.js 測試行為模擬（真實 Agent 請將左上角資料來源切換為「即時 Agent」）</dd></dl>
    <div class="acts"><button class="pri" id="cb_follow">${state.mode === "follow" && state.follow === a ? "停止跟隨" : "跟隨"}</button>
    <select id="cb_pick" aria-label="其他角色" style="border:1px solid var(--line);background:transparent;border-radius:8px;font-size:12.5px">
    <option value="">切換角色…</option>${agents.filter((x) => x !== a).map((x) => `<option value="${x.id}">${x.name}</option>`).join("")}</select></div>`);
  $("#cb_follow").onclick = () => { if (state.mode === "follow" && state.follow === a) setMode("floor"); else { state.follow = a; setMode("follow"); } };
  $("#cb_pick").onchange = (e) => { const x = agents.find((y) => y.id === e.target.value); if (x) { state.follow = x; setMode("follow"); } };
}

// ---------------------------------------------------------------- Phase 6: navigation & traffic runtime (sim.js) — TEST characters only (§43)
// Every character below is a 測試角色 driven by the same sim.js the headless tests use; none represents a real employee or Agent.
let sim = null, agents = [], simAcc = 0, simFrozen = false, doorHold = false;   // doorHold: test hook doorPose() owns the leaves
const agentGroup = new THREE.Group(); scene.add(agentGroup);
const AG_COLORS = [0x0f9fb0, 0xe0864a, 0x8a6bd1, 0x4c9a3c, 0xc0505a, 0x3f6fd8, 0xb08a2e, 0x2e9c80, 0x9a4fa8, 0x6a7f3a, 0xd2702e, 0x4a8fb8];
// default TEST population = the scenario's employees: one person per home unit, never shared (§14, §31)
const POSE_NAME = { walk: "行走", stand: "站立", sit: "坐下", lie: "躺下", climb: "爬樓梯" };
const MODE_NAME = { idle: "待命", wait: "等待", walk: "行走", toQueue: "前往電梯廳排隊", queue: "排隊等電梯", toCar: "走向電梯門", board: "進入電梯",
  alight: "走出電梯", ride: "搭乘電梯", stair: "走樓梯", interact_go: "走向家具", seat_in: "就座", interact: "互動中", seat_out: "起身離開", yield: "讓路" };
function makeHuman(color, skinColor = 0xf1d6be, look = null) {                          // procedural humanoid: hips → torso/head/arms, two legs (animated by pose)
  const M = (c, r = 0.6) => new THREE.MeshStandardMaterial({ color: c, roughness: r });
  const skin = M(skinColor), cloth = M(color, 0.55), pants = M(0x34404a, 0.7);
  const root = new THREE.Group(), hips = new THREE.Group(); hips.position.y = 0.92; root.add(hips);
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.17, 0.4, 4, 10), cloth); torso.position.y = 0.3; hips.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.12, 14, 10), skin); head.position.y = 0.73; hips.add(head);
  const limb = (r, len, mat, x, y) => { const p = new THREE.Group(); p.position.set(x, y, 0); const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 3, 8), mat);
    m.position.y = -(len / 2 + r); p.add(m); hips.add(p); return p; };
  const legL = limb(0.075, 0.68, pants, -0.09, 0), legR = limb(0.075, 0.68, pants, 0.09, 0);
  const armL = limb(0.05, 0.48, cloth, -0.23, 0.52), armR = limb(0.05, 0.48, cloth, 0.23, 0.52);
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.3, 0.37, 28), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
  ring.rotation.x = -Math.PI / 2; ring.position.y = 0.03; root.add(ring);
  if (look) {                                         // Phase 7 looks: hair style / colour, accessory, skirt (front = +z)
    const hm = M(look.hairColor, 0.8), at = (m, x, y, z) => { m.position.set(x, y, z); hips.add(m); return m; };
    if (look.hair !== 3) { const cap = at(new THREE.Mesh(new THREE.SphereGeometry(0.128, 14, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), hm), 0, 0.745, -0.008); cap.rotation.x = -0.25; }
    if (look.hair === 1) at(new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.24, 0.06), hm), 0, 0.64, -0.1);
    if (look.hair === 2) at(new THREE.Mesh(new THREE.SphereGeometry(0.06, 10, 8), hm), 0, 0.86, -0.07);
    if (look.hair === 4) { const t = at(new THREE.Mesh(new THREE.CapsuleGeometry(0.035, 0.16, 3, 6), hm), 0, 0.66, -0.14); t.rotation.x = 0.35; }
    if (look.acc === 1) for (const x of [-0.045, 0.045]) { const g = at(new THREE.Mesh(new THREE.TorusGeometry(0.028, 0.007, 6, 14), M(0x1d2328, 0.4)), x, 0.745, 0.112); }
    if (look.acc === 2) { const h = at(new THREE.Mesh(new THREE.TorusGeometry(0.135, 0.012, 6, 18, Math.PI), M(0x23272b, 0.4)), 0, 0.74, 0); h.rotation.y = Math.PI / 2; }
    if (look.acc === 3) at(new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.32, 0.12), M(0x3b4651, 0.75)), 0, 0.32, -0.2);
    if (look.acc === 4) at(new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.26, 0.02), M(look.hairColor === 0x2a1d14 ? 0xb03a3a : 0x2f5f9e, 0.5)), 0, 0.36, 0.17);
    if (look.skirt) at(new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.25, 0.36, 14, 1, true), cloth), 0, -0.13, 0);
  }
  root.traverse((o) => { if (o.isMesh && o !== ring) o.castShadow = true; });
  root.userData.rig = { hips, legL, legR, armL, armR, ring, phase: 0 };
  return root;
}
function poseHuman(a, dt) {
  const R = a.mesh.userData.rig, p = a.pose;
  R.phase += (a.speed || 0) * dt * (p === "climb" ? 7.5 : 5.2);
  const sw = p === "walk" || p === "climb" ? Math.sin(R.phase) * (p === "climb" ? 0.65 : 0.5) : 0;
  R.hips.rotation.set(0, 0, 0); R.hips.position.y = 0.92; R.ring.visible = true;
  R.legL.rotation.x = sw; R.legR.rotation.x = -sw; R.armL.rotation.x = -sw * 0.8; R.armR.rotation.x = sw * 0.8;
  if (p === "sit") { R.hips.position.y = 0.47; R.legL.rotation.x = R.legR.rotation.x = -Math.PI / 2; R.armL.rotation.x = R.armR.rotation.x = -0.55; }
  if (p === "lie") { R.hips.position.y = 0.62; R.hips.rotation.x = -Math.PI / 2; R.legL.rotation.x = R.legR.rotation.x = 0; R.armL.rotation.x = R.armR.rotation.x = 0; R.ring.visible = false; }
}
function makeAgents(keepSim, S = RT.scenarios[state.scenario]) {   // (re)build the TEST population for the current scenario
  const fl = S.floors.map((f) => ({ z: f.z, h: f.height, type: RT.modules[f.module].floor_type, label: f.label, id: f.stable_id, units: f.units }));
  if (!sim || !keepSim || sim.kind === "live") { sim = new Sim(NAV, S, { seed: 20261203 }); agents = []; agentGroup.clear(); }
  else sim.setFloors(fl);                             // floors added / removed at runtime: agents on removed floors → safe spawn (SPAWN event)
  const homes = sim.floors.map((f, i) => [f, i]).filter(([f]) => f.type === "RES").flatMap(([, i]) => [{ floor: i, unit: "A" }, { floor: i, unit: "B" }]);
  const want = state.population ?? S.input?.employees ?? 0;
  while (sim.agents.length > want) { const a = sim.agents.pop(); sim.respawn(a, 0, "removed"); agentGroup.remove(a.mesh); }
  // one unit per person: keep a still-valid home, otherwise take the first free unit; more people than units → no home
  const key = (h) => h.floor + ":" + h.unit, taken = new Set(), free = () => { const h = homes.find((x) => !taken.has(key(x))); if (h) taken.add(key(h)); return h || null; };
  for (const a of sim.agents) { if (a.home && sim.floors[a.home.floor]?.type === "RES" && !taken.has(key(a.home))) taken.add(key(a.home)); else a.home = null; }
  for (const a of sim.agents) if (!a.home) a.home = free();
  for (let k = sim.agents.length; k < want; k++) {   // new people start at home (free time is mostly spent there); no home → lobby / lower floors
    const n = k + 1, a = sim.addAgent({ id: `TEST-${String(n).padStart(2, "0")}`, name: `測試角色 ${String(n).padStart(2, "0")}`, floor: [0, 0, 1, 2][k % 4] % sim.floors.length,
      home: free(), atHome: true, color: AG_COLORS[k % AG_COLORS.length] });
    a.mesh = makeHuman(a.color); a.mesh.traverse((o) => (o.userData.agent = a.id)); agentGroup.add(a.mesh);
  }
  agents = sim.agents;
  if (state.follow && !agents.includes(state.follow)) state.follow = null;
}
// ---------------------------------------------------------------- Phase 7: live Agents (relay → ecosystem view → behavior.js)
// Real work state comes ONLY from Collector events via the sync backend (tools/tower_relay.mjs). Positions / poses are a visual
// simulation derived from that state (behavior.js) and are labelled as such. No relay → no live Agents (nothing is invented).
const live = { url: null, token: null, view: null, conn: "off", chars: new Map(), sig: "", ac: null, lastId: null, retry: 0, t: 0, cardAgent: null };
const ST_COLOR = { working: 0x2fbf71, waiting: 0xf2b134, error: 0xe0484a, idle: 0x7d9bb8, offline: 0x5a5f66, unknown: 0xa06cd5, ended: 0x3b3f44 };
const APP_SKIN = [0xf1d6be, 0xe3bd98, 0xc99a72, 0x9c6b48, 0x6e4a32];
function appearance(id) {                          // 25 looks: clothing × skin × height × build × hair × accessory × skirt (procedural; see known limitations)
  const n = (+String(id).slice(4) || 1) - 1;
  const HAIR = [0x2a1d14, 0x5b3a22, 0x9a7442, 0x16161a, 0x8d8d8d];
  return { color: AG_COLORS[n % AG_COLORS.length], skin: APP_SKIN[Math.floor(n / 5) % 5], h: [0.93, 1.0, 1.07, 0.96, 1.03][n % 5], w: [1.0, 0.9, 1.12, 1.05, 0.94][(n * 3) % 5],
    look: { hair: (n * 2) % 5, hairColor: HAIR[(n * 3 + 1) % 5], acc: (n * 4 + 2) % 5, skirt: n % 4 === 1 } };
}
function liveCfg() {
  const q = new URLSearchParams(location.search); let u = q.get("relay");
  try { u = u || localStorage.getItem("agt.relay"); live.token = localStorage.getItem("agt.viewer") || null; } catch { live.token = null; }
  return (u || "http://127.0.0.1:8780").replace(/\/$/, "");
}
function setSource(src) {
  state.source = src; $("#source").value = src; $("#scenario").style.display = src === "live" ? "none" : "";   // live: floors come from the registry
  $(".sub").textContent = src === "live" ? "即時 Agent（同步後端）· 工作狀態來自真實事件" : "測試模擬 · 人物皆為測試角色，非真實員工／Agent";
  live.ac?.abort(); live.ac = null; live.view = null; live.sig = ""; live.lastId = null; live.cardAgent = null; card("");
  for (const a of agents) agentGroup.remove(a.mesh); agents = []; sim = null; state.follow = null; live.chars = new Map();
  if (src === "live") { setConn("connecting"); liveConnect(); } else { setConn("off"); buildTower(state.scenario); }
  setMode("exterior");
}
function setConn(s) { live.conn = s; renderEco(); }
async function liveConnect() {
  live.url = liveCfg(); const ac = live.ac = new AbortController();
  try {
    const h = live.token ? { authorization: "Bearer " + live.token } : {};
    if (live.lastId != null) h["last-event-id"] = String(live.lastId);          // reconnect: the relay re-sends only if we are behind
    const res = await fetch(live.url + "/v1/stream", { headers: h, signal: ac.signal });
    if (res.status === 401) { setConn("auth"); return; }
    if (!res.ok) throw new Error("HTTP " + res.status);
    setConn("on"); live.retry = 0;
    const rd = res.body.getReader(), dec = new TextDecoder(); let buf = "";
    for (;;) {
      const { value, done } = await rd.read(); if (done) break; buf += dec.decode(value, { stream: true });
      let i; while ((i = buf.indexOf("\n\n")) >= 0) {
        const blk = buf.slice(0, i); buf = buf.slice(i + 2);
        const id = blk.split("\n").find((l) => l.startsWith("id: ")); if (id) live.lastId = +id.slice(4);
        const data = blk.split("\n").filter((l) => l.startsWith("data: ")).map((l) => l.slice(6)).join("\n");
        if (data) applyLive(JSON.parse(data));
      }
    }
    throw new Error("stream closed");
  } catch (e) {
    if (ac.signal.aborted || state.source !== "live" || live.ac !== ac) return;
    live.retry++; setConn("retry");
    setTimeout(() => { if (state.source === "live" && live.ac === ac) liveConnect(); }, Math.min(30000, 1000 * 2 ** Math.min(live.retry, 5)));
  }
}
function applyLive(v) {
  live.view = v;
  const sig = v.stack.floors.map((f) => f.stable_id).join();
  if (sig !== live.sig) { live.sig = sig; buildTowerFrom(v.stack, true); }       // dynamic floors: rebuilt by stable id, people kept
  else liveFloors();
  renderEco(); if (live.cardAgent) refreshRealCard();
}
function liveFloors() {
  const v = live.view; if (!v) return;
  if (!sim || sim.kind !== "live") { for (const a of agents) agentGroup.remove(a.mesh); sim = new Sim(NAV, v.stack, { seed: 20261204 }); sim.kind = "live"; live.chars = new Map(); }
  else sim.setFloors(v.stack.floors.map((f) => ({ z: f.z, h: f.height, type: RT.modules[f.module].floor_type, label: f.label, id: f.stable_id, units: f.units })));
  syncAgents(sim, v, live.chars, {
    onAdd: (a, r) => { const ap = appearance(r.appearanceId); a.mesh = makeHuman(ap.color, ap.skin, ap.look); a.mesh.scale.set(ap.w, ap.h, ap.w);
      a.mesh.traverse((o) => (o.userData.agent = a.id)); agentGroup.add(a.mesh); },
    onRemove: (a) => { agentGroup.remove(a.mesh); if (state.follow === a) state.follow = null; if (live.cardAgent === a) card(""); },
  });
  agents = sim.agents;
  for (const a of agents) a.mesh.userData.rig.ring.material.color.setHex(ST_COLOR[a.rec?.realStatus] ?? 0x888888);
}
const ago = (t) => { const s = Math.max(0, (live.view?.now || t) - t); return s < 60 ? `${s.toFixed(0)} 秒前` : s < 3600 ? `${(s / 60).toFixed(0)} 分鐘前` : s < 86400 ? `${(s / 3600).toFixed(1)} 小時前` : `${(s / 86400).toFixed(1)} 天前`; };
function renderEco() {
  const el = $("#eco"); if (!el) return;
  if (state.source !== "live") { el.style.display = "none"; return; }
  el.style.display = "block";
  const C = { connecting: "連線中…", on: "已連線（即時）", retry: `連線中斷，重新連線中（第 ${live.retry} 次）`, auth: "需要檢視者 Token", off: "—" };
  const v = live.view;
  let h = `<b>即時 Agent · 同步後端</b><div class="er"><span class="dot ${live.conn}"></span>${C[live.conn]}</div><div class="er mono">${live.url || ""}</div>`;
  if (live.conn === "auth") h += `<div class="er"><input id="eco_tok" type="password" placeholder="貼上檢視者 Token（只存在這個瀏覽器）" autocomplete="off"><button id="eco_save">連線</button></div>`;
  if (v) {
    const n = (k) => v.agents.filter((a) => a.realStatus === k).length;
    h += `<div class="er">Agent ${v.agents.length}：<i style="color:#2fbf71">●</i>工作 ${n("working")} · <i style="color:#f2b134">●</i>等待 ${n("waiting")} · <i style="color:#7d9bb8">●</i>閒置 ${n("idle")} · <i style="color:#5a5f66">●</i>離線 ${n("offline")} · <i style="color:#a06cd5">●</i>未知 ${n("unknown")}${n("error") ? ` · 錯誤 ${n("error")}` : ""}</div>`;
    h += `<div class="er">專案 ${v.projects.length} · 裝置 ${v.devices.map((d) => `${d.id}（${{ online: "在線", unknown: "未知", offline: "離線" }[d.state]}）`).join("、") || "—"}</div>`;
    h += `<div class="er muted">${Object.values(PROVIDERS).map((p) => `${p.name}：${p.verified ? "已驗證" : "未支援"}`).join(" · ")}</div>`;
    if (!v.agents.length) h += `<div class="er muted">目前沒有 Agent 事件（不顯示任何虛構人物）</div>`;
  }
  el.innerHTML = h;
  if ($("#eco_save")) $("#eco_save").onclick = () => { try { localStorage.setItem("agt.viewer", $("#eco_tok").value.trim()); } catch {} live.lastId = null; setConn("connecting"); liveConnect(); };
}
function realCardBody(a) {
  const r = a.rec, v = live.view, P = (id) => id ? `${v.projects.find((p) => p.id === id)?.name || id}` : "未知";
  const fl = (sid) => floors.find((x) => x.rec.stable_id === sid)?.label || "—", f = floors[a.floor];
  const desk = r.temporaryDeskId ? `${fl(r.temporaryDeskId.split("/")[0])} ${r.temporaryDeskId.split("/")[1]}（臨時／訪客）` : r.assignedDeskId ? `${fl(r.assignedDeskId.split("/")[0])} ${r.assignedDeskId.split("/")[1]}（固定）` : "無（座位不足時站立）";
  const st = STATUS_NAME[r.realStatus] || r.realStatus;
  return `<dt>真實狀態</dt><dd><i style="color:#${(ST_COLOR[r.realStatus] ?? 0x888888).toString(16).padStart(6, "0")}">●</i> <b>${st}</b>${r.realStatus === "working" && r.currentTask ? ` · ${r.currentTask}` : ""}</dd>
    <dt>最後事件</dt><dd>${ago(r.lastSeenAt)} · ${LIFE_NAME[r.lifecycle] || r.lifecycle}</dd>
    <dt>來源</dt><dd>${PROVIDERS[r.provider]?.name || r.provider} · 裝置 ${r.deviceId}</dd>
    <dt>角色</dt><dd>${r.kind === "session" ? "組長（Session）" : `組員（Subagent，組長 ${r.parentAgentId}）`}</dd>
    <dt>專案</dt><dd>${P(r.homeProjectId)}${r.currentProjectId && r.currentProjectId !== r.homeProjectId ? ` → 目前在 ${P(r.currentProjectId)}（${REL_NAME[r.relation]}）` : r.relation === "unknown" ? "（未知）" : ""}</dd>
    <dt>座位</dt><dd>${desk}</dd>
    <dt>住處</dt><dd>${r.dormRoomId ? `${fl(r.dormRoomId.slice(0, 10))} ${r.dormRoomId.slice(11)} 戶` : r.kind === "session" ? "尚未分配" : "組員不分配住宅"}</dd>
    <dt>畫面行為</dt><dd>${a.act}<br><small class="muted">${f ? f.label + " " + FT_NAME[f.type] : ""} · ${MODE_NAME[a.mode] || a.mode} · 位置與動作為視覺模擬</small></dd>`;
}
function showRealCard(a) {
  live.cardAgent = a;
  cardRaw(`<h3>${a.rec.displayName}<span class="demo real">真實 Agent</span></h3><div class="k">${a.rec.agentId} · ${a.rec.employeeId} · 外觀 ${a.rec.appearanceId}</div>
    <dl id="rs_body">${realCardBody(a)}</dl>
    <div class="acts"><button class="pri" id="cb_follow">${state.mode === "follow" && state.follow === a ? "停止跟隨" : "跟隨"}</button></div>`);
  $("#cb_follow").onclick = () => { if (state.mode === "follow" && state.follow === a) setMode("floor"); else { state.follow = a; setMode("follow"); } };
}
function refreshRealCard() { const a = live.cardAgent, el = $("#rs_body"); if (!a || !el || !agents.includes(a)) return; el.innerHTML = realCardBody(a); }
function stepAgents(dt) {                             // runs every frame regardless of which floor or camera mode is shown
  if (!sim) return;
  simAcc = simFrozen ? 0 : simAcc + Math.min(dt, 0.25);
  while (simAcc >= 0.05) { simAcc -= 0.05; sim.step(0.05);
    if (sim.kind === "live") { live.t += 0.05; if (live.t >= 0.5) { live.t = 0; for (const a of agents) drive(sim, a); } }
    else for (const a of agents) if (!a.task && a.mode === "idle" && sim.time > 1.5) lifeTask(sim, a); }
  checkRuntime();
  const one = ["floor", "room", "top", "follow"].includes(state.mode);
  for (const a of agents) {
    a.mesh.position.copy(b2t(a.x, a.y, a.z)); a.mesh.rotation.y = Math.PI - a.yaw + (a.pose === "lie" ? Math.PI : 0); poseHuman(a, dt);   // lying: head toward the pillow (anchor facing = foot end)
    a.mesh.visible = !one || a.floor === state.floor || (state.mode === "follow" && a === state.follow);   // exterior: people visible through the glass
  }
  for (const l of sim.lifts) if (cabins[l.id]) cabins[l.id].position.y = l.z;
  if (!doorHold) for (const f of floors) {                           // door leaves follow the runtime door state; landing doors follow their car
    const D = sim.doors[f.idx]; if (!D) continue;
    for (const d of D) for (const r of f.doorRig[d.id] || []) setDoor(r, d.open);
    for (const l of sim.lifts) for (const r of f.doorRig["D.LIFT." + l.id] || []) setDoor(r, l.floor === f.idx && Math.abs(l.z - f.y) < 0.02 ? l.door : 0);
  }
  liftT += dt; if (liftT > 0.25) { liftT = 0; showLifts(); if (navDbg.on) drawNavDebug(); }
}
let liftT = 0;
const LS = { IDLE: "待命", MOVING_UP: "上行", MOVING_DOWN: "下行", ARRIVING: "到站減速", DOOR_OPENING: "開門", ALIGHTING: "出電梯", BOARDING: "進電梯", DOOR_CLOSING: "關門", OUT_OF_SERVICE: "停用" };
function showLifts() {
  const el = $("#lifts"); if (!el || !sim) return;
  el.innerHTML = `<b>電梯 Runtime</b>` + sim.lifts.map((l) => {
    const q = [...sim.queues].filter(([k]) => k.startsWith(l.id + ":")).reduce((s, [, v]) => s + v.length, 0);
    const arrow = l.state === "MOVING_UP" ? "▲" : l.state === "MOVING_DOWN" ? "▼" : "■";
    return `<div class="lr"><span class="lid">${l.id}</span><span class="lf">${sim.floors[l.floor]?.label || "—"} ${arrow}</span><span>${LS[l.state] || l.state}</span><span${l.pass.length >= l.cap ? ' style="color:#d33;font-weight:600"' : ""}>載 ${l.pass.length}/${l.cap}${l.pass.length >= l.cap ? " 滿" : ""}</span><span>候 ${q}</span></div>`;
  }).join("") + `<div class="ls">${sim.kind === "live" ? "真實 Agent" : "測試角色"} ${agents.length} 人 · 穿牆 ${rc.wall} · 重疊 ${rc.overlap}</div>`;
  if (live.cardAgent) refreshRealCard();
}
// runtime invariant counters (same rules as scripts/test_runtime.mjs, sampled in the browser)
const rc = { frames: 0, wall: 0, overlap: 0, samples: [] };
function checkRuntime() {
  rc.frames++;
  const body = (x) => x.onGrid || ["board", "alight", "ride", "stair"].includes(x.mode);
  for (let i = 0; i < agents.length; i++) {
    const a = agents[i];
    if (a.onGrid && sim.grid(a.floor).clr(a.x, a.y) < a.r * 100 - 1) { rc.wall++; if (rc.samples.length < 10) rc.samples.push(`WALL ${a.id} ${a.mode}`); }
    for (let j = i + 1; j < agents.length; j++) {
      const b = agents[j];
      if (!body(a) || !body(b) || Math.abs(a.z - b.z) > 0.9) continue;
      if (Math.hypot(a.x - b.x, a.y - b.y) < a.r + b.r - 0.02) { rc.overlap++; if (rc.samples.length < 10) rc.samples.push(`OVERLAP ${a.id}/${b.id} ${a.mode}/${b.mode}`); }
    }
  }
}
// ---- door rigs: GLB doors are modelled OPEN (swing, 90°) or CLOSED (sliding glass); leaves are re-parented under a pivot
function rigDoors(root) {
  root.updateMatrixWorld(true);
  const rigs = [];
  root.traverse((o) => { const u = o.userData || {};
    if (u.golden_part === "door_leaf" && u.element_id && u.slide_axis) {   // leaf modelled closed; slides by slide_dist (Blender axis) when open
      const d = +u.slide_dist, w = new THREE.Vector3(u.slide_axis === "x" ? d : 0, 0, u.slide_axis === "y" ? -d : 0);   // Blender (x, y) → three (x, −z)
      const pInv = new THREE.Matrix4().copy(o.parent.matrixWorld).invert(), p0 = o.getWorldPosition(new THREE.Vector3());
      const v = p0.clone().add(w).applyMatrix4(pInv).sub(o.position);
      o.userData.rig = { id: u.element_id, kind: "slide", vec: { x: v.x, y: v.y, z: v.z }, base: { x: o.position.x, y: o.position.y, z: o.position.z } };
      return;
    }
    if ((u.golden_part === "door" || u.category === "ARCH_DOORS") && u.element_id && o.parent?.userData?.element_id !== u.element_id) rigs.push(o); });
  for (const o of rigs) {
    const u = o.userData, meshes = []; o.traverse((m) => m.isMesh && meshes.push(m));
    const inv = new THREE.Matrix4().copy(o.matrixWorld).invert();
    const boxOf = (list) => { const b = new THREE.Box3(); for (const m of list) { m.geometry.computeBoundingBox(); b.union(m.geometry.boundingBox.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld))); } return b; };
    const frame = meshes.filter((m) => /charcoal/i.test(m.material?.name || "")), leaf = meshes.filter((m) => !frame.includes(m));
    if (!leaf.length) continue;
    const L = boxOf(leaf), pivot = new THREE.Group(); pivot.name = "rig:" + u.element_id;
    let rig;
    if (u.door_type === "lift_landing_door") {        // landing door: telescopes toward one jamb
      const ax = L.max.x - L.min.x > L.max.z - L.min.z ? "x" : "z";
      pivot.position[ax] = L.min[ax]; rig = { kind: "lift", ax };
    } else if (frame.length) {
      const F = boxOf(frame), fax = F.max.x - F.min.x > F.max.z - F.min.z ? "x" : "z", lax = L.max.x - L.min.x > L.max.z - L.min.z ? "x" : "z";
      if (fax !== lax) {                               // swing leaf modelled open: hinge = leaf end on the frame line
        const fLine = fax === "x" ? (F.min.z + F.max.z) / 2 : (F.min.x + F.max.x) / 2;
        const hinge = new THREE.Vector3((L.min.x + L.max.x) / 2, L.min.y, (L.min.z + L.max.z) / 2);
        if (lax === "z") hinge.z = Math.abs(L.min.z - fLine) < Math.abs(L.max.z - fLine) ? L.min.z : L.max.z;
        else hinge.x = Math.abs(L.min.x - fLine) < Math.abs(L.max.x - fLine) ? L.min.x : L.max.x;
        pivot.position.copy(hinge);
        const far = new THREE.Vector3((L.min.x + L.max.x) / 2 - hinge.x, 0, (L.min.z + L.max.z) / 2 - hinge.z);
        const fc = new THREE.Vector3((F.min.x + F.max.x) / 2 - hinge.x, 0, (F.min.z + F.max.z) / 2 - hinge.z);
        const rot = (v, t) => new THREE.Vector3(v.x * Math.cos(t) + v.z * Math.sin(t), 0, -v.x * Math.sin(t) + v.z * Math.cos(t));
        rig = { kind: "swing", closed: rot(far, Math.PI / 2).dot(fc) > rot(far, -Math.PI / 2).dot(fc) ? Math.PI / 2 : -Math.PI / 2 };
      } else {                                         // sliding glass modelled closed: slides along the wall
        const fc = (F.min[fax] + F.max[fax]) / 2, lc = (L.min[lax] + L.max[lax]) / 2;
        rig = { kind: "slide", ax: lax, dist: (lc <= fc ? 1 : -1) * Math.min(1.1, (F.max[fax] - F.min[fax]) * 0.8) };
      }
    } else continue;
    if (o.isMesh) {                                   // single-mesh node (landing door): pivot becomes its sibling
      pivot.position.applyMatrix4(o.matrix); o.parent.add(pivot);
    } else o.add(pivot);
    pivot.updateMatrixWorld(true);
    const pInv = new THREE.Matrix4().copy(pivot.matrixWorld).invert();
    for (const m of leaf) { const mw = m.matrixWorld.clone(); pivot.add(m); m.matrix.multiplyMatrices(pInv, mw); m.matrix.decompose(m.position, m.quaternion, m.scale); }
    pivot.userData.rig = { id: u.element_id, ...rig, base: pivot.position.clone() };
  }
}
function setDoor(p, open) {
  const r = p.userData.rig; if (r.last === open) return; r.last = open;
  if (r.kind === "swing") p.rotation.y = r.closed * (1 - open);
  else if (r.kind === "slide" && r.vec) p.position.set(r.base.x + r.vec.x * open, r.base.y + r.vec.y * open, r.base.z + r.vec.z * open);
  else if (r.kind === "slide") p.position[r.ax] = r.base[r.ax] + r.dist * open;
  else if (r.kind === "lift") p.scale[r.ax] = 1 - 0.88 * open;
}
// ---- navigation debug overlay: walkable cells (r 0.28 m), doors, current paths and queue slots of the shown floor
const navDbg = { on: false, group: new THREE.Group(), tex: {} };
scene.add(navDbg.group);
function navTexture(t) {
  if (navDbg.tex[t]) return navDbg.tex[t];
  const g = sim.grids[t], cv = document.createElement("canvas"); cv.width = g.nx; cv.height = g.ny;
  const cx = cv.getContext("2d"), im = cx.createImageData(g.nx, g.ny);
  for (let j = 0; j < g.ny; j++) for (let i = 0; i < g.nx; i++) {
    const c = g.c[j * g.nx + i], k = ((g.ny - 1 - j) * g.nx + i) * 4, door = g.doorAt[j * g.nx + i];
    if (door) { im.data.set([240, 170, 40, 170], k); continue; }
    if (c >= 28) im.data.set(c >= 40 ? [40, 170, 90, 120] : [150, 200, 60, 120], k);
  }
  cx.putImageData(im, 0, 0);
  const tx = new THREE.CanvasTexture(cv); tx.magFilter = THREE.NearestFilter; tx.colorSpace = THREE.SRGBColorSpace;
  return (navDbg.tex[t] = tx);
}
function drawNavDebug() {
  const G = navDbg.group; G.clear(); G.visible = navDbg.on && state.floor >= 0 && state.mode !== "exterior";
  if (!G.visible) return;
  const f = floors[state.floor], g = sim.grid(f.idx), w = g.nx * g.cell, h = g.ny * g.cell;
  const pl = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: navTexture(f.type), transparent: true, depthWrite: false }));
  pl.rotation.x = -Math.PI / 2; pl.position.copy(b2t(g.x0 + w / 2, g.y0 + h / 2, f.y + 0.04)); pl.renderOrder = 5; G.add(pl);
  for (const a of agents) {
    if (a.floor !== f.idx || !a.path || !a.onGrid) continue;
    const pts = [[a.x, a.y], ...a.path.slice(a.pi)].map(([x, y]) => b2t(x, y, f.y + 0.08));
    G.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: a.color, depthTest: false })));
  }
  for (const l of sim.lifts) for (const [x, y] of sim.slotsFor(l, f.idx).slice(0, 8)) {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.1, 0.14, 12), new THREE.MeshBasicMaterial({ color: 0x3060ff, side: THREE.DoubleSide, depthTest: false }));
    m.rotation.x = -Math.PI / 2; m.position.copy(b2t(x, y, f.y + 0.09)); G.add(m);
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
  renderer.setPixelRatio({ low: 1, medium: Math.min(dpr, MOBILE ? 1.25 : 1.5), high: Math.min(dpr, 2), ultra: dpr }[q]);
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
  const key = (one ? state.mode + state.floor + (state.room?.id || "") : "none") + ":" + agents.length + (agents[0]?.id || "");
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
    for (const l of sim?.lifts || []) {              // lift load tag above each car: "A 3/6", red + 滿載 at capacity
      const el = document.createElement("div"); el.className = "lab lift"; labels.appendChild(el); labelEls.push({ el, l });
    }
  }
  const W = innerWidth, H = innerHeight, v = new THREE.Vector3();
  for (const L of labelEls) {                       // exterior: no name tags (they would float through solid walls)
    if (L.a) { if (!L.a.mesh.visible || state.mode === "exterior") { L.el.style.display = "none"; continue; } v.copy(L.a.mesh.position); v.y += 2.05; }
    else if (L.l) {
      const l = L.l, full = l.pass.length >= l.cap; if (!sim.lifts.includes(l)) { L.el.style.display = "none"; continue; }
      if (state.mode === "exterior") { L.el.style.display = "none"; continue; }
      const here = !one || l.floor === state.floor, arrow = l.state === "MOVING_UP" ? "▲" : l.state === "MOVING_DOWN" ? "▼" : "";
      const t = `${l.id}${here ? "" : " " + (sim.floors[l.floor]?.label || "") + arrow} ${l.pass.length}/${l.cap}${full ? " 滿載" : ""}`; if (L.el.textContent !== t) L.el.textContent = t;
      L.el.classList.toggle("full", full); L.el.classList.toggle("away", !here);
      v.copy(b2t(l.doorPt[0], l.doorPt[1] - 0.3, (here ? l.z : sim.floors[state.floor].z) + 2.75));   // single floor: always above this floor's landing door
    }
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
  // fixed dollhouse cut (user decision 2026-12-05): the front and right exterior walls of the shown floor are removed
  // completely whatever the camera angle; the left and back exterior walls always stay at full height
  for (const s of Object.keys(SIDES)) {
    const cs = cutState[s]; cs.on = CUT_SIDES.includes(s);
    cs.c = cs.on ? f.y + 0.005 : f.y + f.h + 0.6;
    planes[s].constant = cs.c; capU[s].value = 0;
  }
  const ci = $("#cutinfo"); if (ci) ci.textContent = "前側、右側外牆隱藏（左、後保持全高）";
}

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock(); let fpsEMA = 60, frameEMA = 16, perfT = 0;
function resize() {
  renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
function loop() {
  const dt = Math.min(clock.getDelta(), 0.1); const fs = performance.now();
  if (!perf.t_first_frame_ms) requestAnimationFrame(() => (perf.t_first_frame_ms = Math.round(performance.now() - t0)));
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
      const w = $("#ag_where"), ac = $("#ag_act"), md = $("#ag_mode"), ds = $("#ag_dest"); if (w) w.textContent = `${floors[a.floor].label} ${FT_NAME[floors[a.floor].type]}`; if (ac) ac.textContent = a.act;
      if (md) md.textContent = `${MODE_NAME[a.mode] || a.mode} · ${POSE_NAME[a.pose] || a.pose}`; if (ds) ds.textContent = a.task ? `${floors[a.task.floor]?.label || "—"} ${a.task.anchor || ""}` : "—";
    }
    controls.update();
  }
  updateCutaway(dt); updateDetail(dt); assignLights(); updateLabels();
  const r0 = performance.now(); renderer.render(scene, camera);
  if (!perf.first_render_ms) { perf.first_render_ms = Math.round(performance.now() - r0); perf.first_loop_ms = Math.round(performance.now() - fs); }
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
    gpu_memory: "不可測量（WebGL 未提供）", load_ms: perf.total_load_ms, timeline_ms: { assets: perf.t_assets_ms, build: perf.t_build_ms, compiled: perf.t_compiled_ms, textures: perf.t_textures_ms, first_frame: perf.t_first_frame_ms }, textures: perf.textures, warm_render_ms: perf.warm_render_ms, first_render_ms: perf.first_render_ms, first_loop_ms: perf.first_loop_ms, batches: perf.batches, plant_lods: perf.plant_lods, quality: state.quality, floors: floors.length, mobile: MOBILE, tex_shared: perf.tex_shared, tex_scaled: perf.tex_scaled, context_lost: perf.context_lost || 0 };
}
function showPerf() {
  const p = perfNow();
  $("#perf").textContent = `${p.fps} fps · ${p.cpu_frame_ms} ms\n${p.draw_calls} draw · ${(p.triangles / 1e6).toFixed(2)} M tri\n` +
    `heap ${typeof p.js_heap_mb === "number" ? p.js_heap_mb + " MB" : "n/a"} · 載入 ${(p.load_ms / 1000).toFixed(1)} s`;
}

// ---------------------------------------------------------------- GPU context lost (phones under memory pressure) / fatal errors: say so instead of a blank page
function fatal(msg) {
  let el = $("#fatal"); if (!el) { el = document.createElement("div"); el.id = "fatal"; document.body.appendChild(el); }
  el.innerHTML = `<div class="box"><b>畫面無法繼續顯示</b><br><small></small><br><button id="fatalre">重新載入</button></div>`;
  el.querySelector("small").textContent = msg; el.querySelector("#fatalre").onclick = () => location.reload();
}
renderer.domElement.addEventListener("webglcontextlost", (e) => { e.preventDefault(); perf.context_lost = (perf.context_lost || 0) + 1;
  fatal(MOBILE ? "這台裝置的顯示記憶體不足，3D 畫面被瀏覽器關閉。請關閉其他分頁後重新載入。" : "顯示卡重設，3D 畫面被瀏覽器關閉。"); });
renderer.domElement.addEventListener("webglcontextrestored", () => location.reload());
addEventListener("unhandledrejection", (e) => { if ($("#load")) $("#loadmsg").textContent = "載入失敗：" + (e.reason?.message || e.reason); });

// ---------------------------------------------------------------- boot
(async () => {
  try { await loadAll(); }
  catch (e) { $("#loadmsg").textContent = "載入失敗：" + e.message + (MOBILE ? "（手機網路或記憶體不足，請重新整理再試）" : "（請先執行 scripts/export_runtime.py）"); throw e; }
  initUI(); setQuality(MOBILE ? "medium" : "high"); $("#quality").value = state.quality;
  perf.t_assets_ms = Math.round(performance.now() - t0);
  buildTower(state.scenario); setNight(false);
  perf.t_build_ms = Math.round(performance.now() - t0);
  const H = state.top; const tg = new THREE.Vector3(0, H * 0.45, 0);
  resize(); camera.position.copy(sph(tg, fitDist(H * 0.6, 15, 35), D2R(76), D2R(32))); controls.target.copy(tg); camera.lookAt(tg);
  setMode("exterior");
  detailT = 1e9; updateDetail(0);                     // batches in their real state, so their instanced shader variants are compiled too
  if (renderer.compileAsync) { $("#loadmsg").textContent = "準備著色器…"; await renderer.compileAsync(scene, camera); }   // Phase 8: no first-frame shader stall
  { const tex = new Set(); scene.traverse((o) => { for (const m of [].concat(o.material || [])) for (const k in m) if (m[k]?.isTexture) tex.add(m[k]); });
    $("#loadmsg").textContent = `上傳貼圖（${tex.size}）…`; await new Promise((r) => setTimeout(r));
    for (const t of tex) renderer.initTexture(t); perf.textures = tex.size; perf.t_textures_ms = Math.round(performance.now() - t0); }   // Phase 8: upload before the first frame
  $("#loadmsg").textContent = "準備第一個畫面…"; await new Promise((r) => setTimeout(r));
  { const w0 = performance.now(); renderer.render(scene, camera); perf.warm_render_ms = Math.round(performance.now() - w0); }   // shadow-depth programs etc. compile here, behind the loading screen
  perf.t_compiled_ms = Math.round(performance.now() - t0);
  $("#load").style.opacity = 0; setTimeout(() => $("#load").remove(), 450);
  shotFromURL();
  loop();
})();

// scripted evidence views for headless screenshots: ?shot=1&t=<sim s>&pick=sit|lie|walk|climb|ride|<id>&d=<m>&az=<deg>&el=<deg>&nav=1
function shotFromURL() {
  const q = new URLSearchParams(location.search); if (!q.get("shot")) return;
  document.querySelector("#load")?.remove();
  if (q.get("src") === "live") return shotLive(q);
  if (q.get("looks")) {                              // appearance lineup (APP-01…APP-25) on the lobby floor, for the §32 evidence shot
    simFrozen = true; agentGroup.visible = false; agents = [];
    const g = new THREE.Group(); scene.add(g);
    for (let n = 0; n < 25; n++) { const ap = appearance("APP-" + String(n + 1).padStart(2, "0")), m = makeHuman(ap.color, ap.skin, ap.look);
      m.scale.set(ap.w, ap.h, ap.w); m.position.copy(b2t(-4.8 + (n % 9) * 1.2, -1.6 - Math.floor(n / 9) * 1.5, 0)); m.rotation.y = 0.35; g.add(m); }
    state.floor = 0; state.mode = "floor"; visibility(); syncUI();
    const tg = b2t(0, -3.2, 0.9); controls.target.copy(tg); camera.position.set(tg.x + 1.2, tg.y + 3.0, tg.z + 8.5); camera.fov = 45; camera.updateProjectionMatrix(); camera.lookAt(tg); tween = null;
    for (let k = 0; k < 40; k++) updateCutaway(0.1);
    document.title = "SHOT looks"; return;
  }
  for (let t = 0, T = +q.get("t") || 60; t < T; t += 0.05) stepAgents(0.05);
  const pk = q.get("pick") || "sit", want = (a) => a.id === pk || a.pose === pk || a.mode === pk;
  let a = agents.find(want); for (let k = 0; k < 6000 && !a; k++) { stepAgents(0.05); a = agents.find(want); }   // simulate only, no render
  a = a || agents[0];
  state.floor = a.floor; state.follow = a; state.mode = q.get("mode") || "floor"; visibility(); syncUI(); showAgentCard(a);
  if (q.get("nav")) { navDbg.on = true; $("#navdbg").classList.add("on"); }
  const tg = b2t(a.x, a.y, a.z + 0.9), d = +q.get("d") || 5, az = D2R(+q.get("az") || 40), el = D2R(+q.get("el") || 38);
  controls.target.copy(tg); camera.position.set(tg.x + d * Math.cos(el) * Math.sin(az), tg.y + d * Math.sin(el), tg.z + d * Math.cos(el) * Math.cos(az));
  camera.fov = 40; camera.updateProjectionMatrix(); camera.lookAt(tg); tween = null;
  for (let k = 0; k < 40; k++) updateCutaway(0.1);
  window.app.advance(0.05); simFrozen = true; window.__shot = { id: a.id, mode: a.mode, pose: a.pose, floor: a.floor, x: a.x, y: a.y };
  document.title = "SHOT " + a.id + " " + a.mode + " " + a.pose;
}
async function shotLive(q) {                       // live evidence: wait for the relay, simulate, then freeze on a real Agent
  setSource("live");
  for (let k = 0; k < 200 && !live.view; k++) await new Promise((r) => setTimeout(r, 50));
  if (!live.view) { document.title = "SHOT no-relay"; return; }
  for (let t = 0, T = +q.get("t") || 60; t < T; t += 0.05) stepAgents(0.05);
  const pk = q.get("pick") || "working", want = (a) => a.id === pk || a.rec?.realStatus === pk && (pk !== "working" || a.mode === "interact") || a.mode === pk;
  let a = agents.find(want); for (let k = 0; k < 4000 && !a; k++) { stepAgents(0.05); a = agents.find(want); }
  a = a || agents[0]; if (!a) { document.title = "SHOT empty"; return; }
  state.floor = a.floor; state.follow = a; state.mode = q.get("mode") || "floor"; visibility(); syncUI(); showAgentCard(a);
  const tg = b2t(a.x, a.y, a.z + 0.9), d = +q.get("d") || 6, az = D2R(+q.get("az") || 40), el = D2R(+q.get("el") || 40);
  controls.target.copy(tg); camera.position.set(tg.x + d * Math.cos(el) * Math.sin(az), tg.y + d * Math.sin(el), tg.z + d * Math.cos(el) * Math.cos(az));
  camera.fov = 40; camera.updateProjectionMatrix(); camera.lookAt(tg); tween = null;
  for (let k = 0; k < 40; k++) updateCutaway(0.1);
  window.app.advance(0.05); simFrozen = true; window.__shot = { id: a.id, mode: a.mode, status: a.rec?.realStatus };
  document.title = "SHOT " + a.id + " " + a.mode + " " + a.rec?.realStatus;
}
// test / validation hooks (Gate C / Phase 6 / Phase 7 evidence). They change only the view; the TEST characters are driven by sim.js alone.
window.app = { state, camera, controls, busy: () => !!tween || !!fp.anim, setMode, gotoFloor, gotoRoom: (id) => gotoRoom(roomsOf(floors[state.floor]).find((r) => r.id === id)), setNight, setQuality,
  templatesEach: (fn) => { for (const r of Object.values(templates)) r.traverse((o) => { for (const m of [].concat(o.material || [])) for (const k in m) if (m[k]?.isTexture) fn(m[k], m, k); }); },
  texStats: () => { const seen = new Set(); let mb = 0, n = 0, big = 0; for (const r of Object.values(templates)) r.traverse((o) => { for (const m of [].concat(o.material || [])) for (const k in m) { const t = m[k]; if (t?.isTexture && !seen.has(t.source) && t.image) { seen.add(t.source); n++; const w = t.image.width || 0, h = t.image.height || 0; if (Math.max(w, h) > 1024) big++; mb += w * h * 4 * 1.33 / 1048576; } } }); return { textures: n, over1k: big, gpu_mb: Math.round(mb) }; },
  perf: perfNow, batching: (on) => { if (on != null) { batchOK = on; detailT = 1e9; for (const f of floors) f._det = undefined; } return batchOK; }, cut: () => Object.fromEntries(Object.entries(cutState).map(([s, c]) => [s, { on: c.on, plane: +c.c.toFixed(2) }])),
  floors: () => floors.map((f) => ({ idx: f.idx, label: f.label, type: f.type, visible: f.obj.visible, ceilVisible: f.ceil.every((c) => c.visible), ceil: f.ceil.length, coll: f.coll.length, batched: !!f._bat })),
  agentsVisible: () => agents.filter((a) => a.mesh.visible).length,
  batchVisible: () => tower.children.filter((o) => o.userData.batch && o.visible && o.count > 0).length,
  agents: () => agents.map((a) => ({ id: a.id, name: a.name, kind: a.kind, floor: a.floor, mode: a.mode, pose: a.pose, act: a.act, x: +a.x.toFixed(2), y: +a.y.toFixed(2), z: +a.z.toFixed(2), arrivals: a.arrivals, real: a.rec ? { status: a.rec.realStatus, desk: a.rec.temporaryDeskId || a.rec.assignedDeskId, dorm: a.rec.dormRoomId } : undefined })),
  population: (n) => { state.population = n; if (state.source === "test") makeAgents(true); return agents.length; },
  source: (s) => s ? setSource(s) : state.source, live: () => ({ conn: live.conn, version: live.view?.version ?? null, floors: live.view?.stack.floors.length ?? null, agents: live.view?.agents.length ?? null }),
  lifts: () => sim.lifts.map((l) => ({ id: l.id, state: l.state, floor: l.floor, z: +l.z.toFixed(2), load: l.pass.length, door: +l.door.toFixed(2), cabinY: cabins[l.id] ? +cabins[l.id].position.y.toFixed(2) : null })),
  runtime: () => ({ time: +sim.time.toFixed(1), frames: rc.frames, wall: rc.wall, overlap: rc.overlap, samples: rc.samples, events: sim.events.length, arrivals: agents.reduce((s, a) => s + a.arrivals, 0) }),
  doors: (fi = state.floor) => Object.entries(floors[fi]?.doorRig || {}).map(([id, ps]) => ({ id, kind: ps[0].userData.rig.kind, leaves: ps.length, open: sim.doors[fi].find((d) => d.id === id)?.open ?? null,
    rotY: +ps[0].rotation.y.toFixed(2), scale: +ps[0].scale.x.toFixed(2), shift: ps.map((p) => { const r = p.userData.rig; return r.vec ? [+(p.position.x - r.base.x).toFixed(2), +(p.position.z - r.base.z).toFixed(2)] : [0, 0]; }) })),
  advance: (sec) => { for (let t = 0; t < sec; t += 0.05) stepAgents(0.05); updateCutaway(0.1); updateDetail(0.1); assignLights(); updateLabels(); controls.update(); renderer.render(scene, camera); return +sim.time.toFixed(1); },   // test harness: hidden panes get no rAF
  doorPose: (fi, id, open) => { doorHold = open !== null; if (open === null) return 0; for (const r of floors[fi]?.doorRig[id] || []) setDoor(r, open); renderer.render(scene, camera); return (floors[fi]?.doorRig[id] || []).length; },   // view only; doorPose(…, null) hands the leaves back to the runtime
  follow: (id) => { state.follow = agents.find((a) => a.id === id) || agents[0]; setMode("follow"); }, navDebug: (on) => { navDbg.on = on; drawNavDebug(); },
  orbit: (azDeg, polDeg, dist) => { if (tween) { camera.position.copy(tween.p1); controls.target.copy(tween.q1); camera.fov = tween.f1; camera.updateProjectionMatrix(); tween = null; } const t = controls.target; camera.position.copy(sph(t, dist || camera.position.distanceTo(t), D2R(polDeg), D2R(azDeg))); camera.lookAt(t); },
  fpPose: (bx, by, yawDeg) => { camera.position.set(bx, floors[state.floor].y + EYE, -by); fp.yaw = D2R(yawDeg); fp.pitch = 0; },
  fpClimb, scenario: (k) => { $("#scenario").value = k; $("#scenario").onchange(); }, sides: () => {
    const c = { L: 0, R: 0, F: 0, B: 0 }; floors[0]?.obj.traverse((o) => { if (o.isMesh && o.userData._s) c[o.userData._s]++; }); return c; } };
