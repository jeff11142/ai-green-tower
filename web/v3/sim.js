// AI Green Tower V3.1 — Phase 6 navigation & traffic runtime (spec §20, §33–§35, §41–§43).
// Pure module (no three.js): runs in the browser viewer and headless in Node for the multi-person tests.
// Coordinates: Blender metres (x, y) per floor, z = absolute height. The view layer maps (x, y, z) → three (x, z, -y).
//
// Navigation
//   • NavGrid: clearance field (cm, 0.10 m cells) baked from the real Blender geometry (scripts/export_navgrid.py).
//     A body of radius r may stand on a cell iff clearance ≥ r. A* (8-neighbour, octile) + line-of-sight smoothing.
//   • Doors: real state per floor (open fraction, locked rule). A locked door is a hard block for agents without access
//     (unit entrance → residents only); agents with access open it on approach and wait until it is open.
//   • Off-mesh links: lifts (dynamic — usable only while that car is at the floor with doors open, in ALIGHTING /
//     BOARDING), stairs (static 3-D polylines over the actual flights and landings, continuous height).
//   • Local avoidance: predictive steering + a hard non-penetration / wall-clearance constraint on every step; agents
//     that stay blocked re-plan around the blocking agents, then yield (side-step) if still stuck.
// Traffic
//   • Elevator: IDLE, MOVING_UP, MOVING_DOWN, ARRIVING, DOOR_OPENING, ALIGHTING, BOARDING, DOOR_CLOSING, OUT_OF_SERVICE;
//     hall calls + car calls, collective (SCAN) control, capacity, FIFO queue, alight-before-board, two cars dispatched
//     independently, cancellation, re-assignment when a car goes out of service, floors added / removed at runtime.
// Smart objects: furniture anchors (desk, sofa, bed …) with capacity reservation; the agent walks to the approach cell,
//   steps onto the anchor and takes the pose (sit / lie / stand) facing the anchor's rotation.
// Agents here are TEST / DEMO characters — never real employees (§43). Real Agent states arrive in Phase 7.

export const CELL = 0.1;
const SQ2 = Math.SQRT2;

// ------------------------------------------------------------------ small helpers
export function rng(seed = 1) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const hyp = Math.hypot;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
function b64(s) {
  if (typeof atob === "function") { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  return new Uint8Array(Buffer.from(s, "base64"));
}

// ------------------------------------------------------------------ binary heap for A*
class Heap {
  constructor() { this.k = []; this.v = []; }
  push(key, val) { const k = this.k, v = this.v; let i = k.length; k.push(key); v.push(val);
    while (i > 0) { const p = (i - 1) >> 1; if (k[p] <= k[i]) break; [k[p], k[i]] = [k[i], k[p]]; [v[p], v[i]] = [v[i], v[p]]; i = p; } }
  pop() { const k = this.k, v = this.v, top = v[0], last = k.length - 1;
    k[0] = k[last]; v[0] = v[last]; k.pop(); v.pop(); let i = 0;
    for (;;) { const l = 2 * i + 1, r = l + 1; let m = i;
      if (l < k.length && k[l] < k[m]) m = l; if (r < k.length && k[r] < k[m]) m = r; if (m === i) break;
      [k[m], k[i]] = [k[i], k[m]]; [v[m], v[i]] = [v[i], v[m]]; i = m; }
    return top; }
  get size() { return this.k.length; }
}

// ------------------------------------------------------------------ navigation grid (one per floor type)
export class NavGrid {
  constructor(f) {
    this.nx = f.nx; this.ny = f.ny; this.x0 = f.x0; this.y0 = f.y0; this.cell = f.cell || CELL;
    this.c = b64(f.clearance_cm_b64);                        // [j * nx + i]
    this.doorAt = new Int16Array(this.nx * this.ny);         // door index + 1
    f.doors.forEach((d, k) => {
      const [i0, j0] = this.ij(d.rect[0], d.rect[1]), [i1, j1] = this.ij(d.rect[2], d.rect[3]);
      for (let j = Math.max(0, j0); j <= Math.min(this.ny - 1, j1); j++)
        for (let i = Math.max(0, i0); i <= Math.min(this.nx - 1, i1); i++) this.doorAt[j * this.nx + i] = k + 1;
    });
  }
  ij(x, y) { return [Math.floor((x - this.x0) / this.cell), Math.floor((y - this.y0) / this.cell)]; }
  xy(i, j) { return [this.x0 + (i + 0.5) * this.cell, this.y0 + (j + 0.5) * this.cell]; }
  clr(x, y) { const [i, j] = this.ij(x, y); return (i < 0 || j < 0 || i >= this.nx || j >= this.ny) ? 0 : this.c[j * this.nx + i]; }
  door(x, y) { const [i, j] = this.ij(x, y); return (i < 0 || j < 0 || i >= this.nx || j >= this.ny) ? 0 : this.doorAt[j * this.nx + i]; }
  ok(x, y, rcm, blockedDoor) {
    if (this.clr(x, y) < rcm) return false;
    const d = this.door(x, y); return !(d && blockedDoor && blockedDoor(d - 1));
  }
  // straight segment stays on cells with clearance ≥ r (sampled every 5 cm)
  los(ax, ay, bx, by, rcm, blockedDoor) {
    const n = Math.max(1, Math.ceil(hyp(bx - ax, by - ay) / 0.05));
    for (let k = 0; k <= n; k++) { const t = k / n; if (!this.ok(ax + (bx - ax) * t, ay + (by - ay) * t, rcm, blockedDoor)) return false; }
    return true;
  }
  nearestFree(x, y, rcm, maxR = 1.5, blockedDoor, avoid) {
    if (this.ok(x, y, rcm, blockedDoor) && !(avoid && avoid(x, y))) return [x, y];
    let best = null, bd = 1e9;
    const R = Math.ceil(maxR / this.cell), [ci, cj] = this.ij(x, y);
    for (let dj = -R; dj <= R; dj++) for (let di = -R; di <= R; di++) {
      const [px, py] = this.xy(ci + di, cj + dj), d = hyp(px - x, py - y);
      if (d < bd && d <= maxR && this.ok(px, py, rcm, blockedDoor) && !(avoid && avoid(px, py))) { bd = d; best = [px, py]; }
    }
    return best;
  }
  // A*; extra(i, j) → additional cost (dynamic obstacles: other agents when re-planning)
  astar(sx, sy, gx, gy, rcm, blockedDoor, extra) {
    const nx = this.nx, ny = this.ny, N = nx * ny;
    const s = this.nearestFree(sx, sy, rcm, 0.8, blockedDoor), g = this.nearestFree(gx, gy, rcm, 1.2, blockedDoor);
    if (!s || !g) return null;
    const [si, sj] = this.ij(...s), [gi, gj] = this.ij(...g);
    const G = new Float32Array(N).fill(Infinity), P = new Int32Array(N).fill(-1), closed = new Uint8Array(N);
    const h = (i, j) => { const dx = Math.abs(i - gi), dy = Math.abs(j - gj); return (dx + dy + (SQ2 - 2) * Math.min(dx, dy)); };
    const H = new Heap(); const s0 = sj * nx + si; G[s0] = 0; H.push(h(si, sj), s0);
    const goal = gj * nx + gi;
    const free = (i, j) => {
      if (i < 0 || j < 0 || i >= nx || j >= ny) return false;
      const k = j * nx + i; if (this.c[k] < rcm) return false;
      const d = this.doorAt[k]; return !(d && blockedDoor && blockedDoor(d - 1));
    };
    while (H.size) {
      const cur = H.pop(); if (closed[cur]) continue; closed[cur] = 1;
      if (cur === goal) break;
      const ci = cur % nx, cj = (cur / nx) | 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        if (!di && !dj) continue; const i = ci + di, j = cj + dj;
        if (!free(i, j)) continue;
        if (di && dj && (!free(ci + di, cj) || !free(ci, cj + dj))) continue;   // no corner cutting
        const k = j * nx + i, cl = this.c[k];
        const pen = cl < 70 ? (70 - cl) / 70 * 1.2 : 0;                          // prefer the middle of corridors
        const ng = G[cur] + (di && dj ? SQ2 : 1) * (1 + pen) + (extra ? extra(i, j) : 0);
        if (ng < G[k]) { G[k] = ng; P[k] = cur; H.push(ng + h(i, j), k); }
      }
    }
    if (P[goal] < 0 && goal !== s0) return null;
    const cells = []; for (let k = goal; k >= 0; k = P[k]) { cells.push(k); if (k === s0) break; }
    cells.reverse();
    const pts = cells.map((k) => this.xy(k % nx, (k / nx) | 0));
    pts[0] = s; pts[pts.length - 1] = g;
    // line-of-sight smoothing (string pulling)
    const out = [pts[0]]; let a = 0;
    while (a < pts.length - 1) {
      let b = pts.length - 1;
      while (b > a + 1 && !this.los(pts[a][0], pts[a][1], pts[b][0], pts[b][1], rcm, blockedDoor)) b--;
      out.push(pts[b]); a = b;
    }
    return out;
  }
}

// ------------------------------------------------------------------ stairs (static off-mesh links, continuous height)
// Polyline from the front landing of floor k (z = 0) to the front landing of floor k + 1 (z = h_k), over the actual
// flights and landings of StaircaseSpec. Lane offset keeps ascending / descending traffic on their right-hand side.
export function stairPolyline(st, up, laneOff = 0.36) {
  const segs = st.segments, pts = [];
  const lc = (lane) => (lane[0] + lane[1]) / 2;
  segs.forEach((s, n) => {
    if (s.kind !== "flight") return;
    const dirY = Math.sign(s.y_to - s.y_from);              // walking direction along y when ascending
    const off = (up ? 1 : -1) * dirY * laneOff;              // right-hand side of the walker
    const x = lc(s.lane) + off;
    if (!pts.length) pts.push([x, s.y_from - dirY * 0.35, s.z_from]);   // step onto the first riser from the landing
    pts.push([x, s.y_from, s.z_from], [x, s.y_to, s.z_to]);
    const nxt = segs[n + 1];
    if (nxt && nxt.kind === "landing") {
      const nf = segs[n + 2]; const ym = (nxt.rect[1] + nxt.rect[3]) / 2;
      if (nf) { const dir2 = Math.sign(nf.y_to - nf.y_from), x2 = lc(nf.lane) + (up ? 1 : -1) * dir2 * laneOff;
        const yl = ym + (up ? -1 : 1) * dirY * 0.3;            // up on the inner side, down on the outer side: no crossing
        pts.push([x, yl, nxt.z], [x2, yl, nxt.z]); }
    }
  });
  const last = segs.filter((s) => s.kind === "flight").pop(); const d = Math.sign(last.y_to - last.y_from);
  const lx = pts[pts.length - 1][0]; pts.push([lx, last.y_to + d * 0.35, last.z_to]);
  return up ? pts : pts.reverse();
}

// ------------------------------------------------------------------ elevator
export const EL_STATES = ["IDLE", "MOVING_UP", "MOVING_DOWN", "ARRIVING", "DOOR_OPENING", "ALIGHTING", "BOARDING", "DOOR_CLOSING", "OUT_OF_SERVICE"];
const V_MAX = 1.6, ACC = 0.9, DOOR_T = 1.3, DWELL = 1.6;
export class Elevator {
  constructor(id, geo, spec, sim) {
    this.id = id; this.geo = geo; this.cap = spec.capacity; this.sim = sim;
    this.floor = 0; this.z = 0; this.v = 0; this.state = "IDLE"; this.dir = 0; this.t = 0; this.door = 0;
    this.carCalls = new Set(); this.hall = new Map();        // floor → {up, down} assigned hall calls
    this.pass = []; this.target = null; this.log = []; this.boarding = null; this.lastActivity = 0;
    const [x0, y0, x1, y1] = geo.car; const cx = (x0 + x1) / 2;
    this.cx = cx;                                            // two columns of 3 with a free central aisle (walk in / out)
    this.slots = [[cx - 0.65, y1 - 0.4], [cx + 0.65, y1 - 0.4], [cx - 0.65, y1 - 1.0], [cx + 0.65, y1 - 1.0], [cx - 0.65, y1 - 1.6], [cx + 0.65, y1 - 1.6]];
    this.doorPt = [geo.door.center, geo.shaft[1] + 0.12];    // threshold, just inside the car door
  }
  setState(s) { if (s !== this.state) { this.state = s; this.t = 0; this.log.push([this.sim.time, s, this.floor]); if (this.log.length > 400) this.log.shift(); } }
  zOf(f) { return this.sim.floors[f].z; }
  stops() {                                                   // car calls + hall calls + any floor where people still queue for this car
    const s = new Set(this.carCalls); for (const [f, c] of this.hall) if (c.up || c.down) s.add(f);
    for (const [k, q] of this.sim.queues) if (k.startsWith(this.id + ":") && q2(q)) s.add(+k.slice(this.id.length + 1));
    return s;
  }
  callHall(f, dir) { const c = this.hall.get(f) || { up: 0, down: 0 }; if (dir > 0) c.up++; else c.down++; this.hall.set(f, c); }
  cancelHall(f, dir) { const c = this.hall.get(f); if (!c) return; if (dir > 0) c.up = Math.max(0, c.up - 1); else c.down = Math.max(0, c.down - 1); }
  eta(f, dir) {                                               // dispatcher estimate (s)
    if (this.state === "OUT_OF_SERVICE") return Infinity;
    const d = Math.abs(this.z - this.zOf(f)) / V_MAX; let pen = this.stops().size * 7 + this.pass.length * 1.5;
    if (this.dir && Math.sign(this.zOf(f) - this.z) !== this.dir && Math.abs(this.zOf(f) - this.z) > 0.05) pen += 18;
    return d + pen + (this.state === "IDLE" ? 0 : 3);
  }
  nextTarget() {
    const st = [...this.stops()].filter((f) => f !== this.floor || this.state === "IDLE");
    if (!st.length) return null;
    if (this.dir) { const ahead = st.filter((f) => Math.sign(this.zOf(f) - this.z) === this.dir);
      if (ahead.length) return ahead.sort((a, b) => Math.abs(this.zOf(a) - this.z) - Math.abs(this.zOf(b) - this.z))[0]; }
    return st.sort((a, b) => Math.abs(this.zOf(a) - this.z) - Math.abs(this.zOf(b) - this.z))[0];
  }
  wantsHere() { const c = this.hall.get(this.floor); return this.carCalls.has(this.floor) || (c && (c.up || c.down)) || q2(this.sim.queueAt(this, this.floor)); }
  step(dt) {
    this.t += dt;
    switch (this.state) {
      case "OUT_OF_SERVICE": this.v = 0; return;
      case "IDLE": {
        if (this.oos && !this.pass.length) { this.setState("OUT_OF_SERVICE"); return; }
        if (this.wantsHere()) { this.setState("DOOR_OPENING"); return; }
        const tg = this.nextTarget(); if (tg == null) { this.dir = 0; return; }
        this.target = tg; this.dir = Math.sign(this.zOf(tg) - this.z); this.setState(this.dir > 0 ? "MOVING_UP" : "MOVING_DOWN"); return;
      }
      case "MOVING_UP": case "MOVING_DOWN": case "ARRIVING": {
        if (this.state !== "ARRIVING") {                     // pick up calls on the way (only ahead, never reverse mid-run)
          const tg = this.nextTarget();
          if (tg != null && Math.sign(this.zOf(tg) - this.z) === this.dir && Math.abs(this.zOf(tg) - this.z) < Math.abs(this.zOf(this.target) - this.z)) this.target = tg;
        }
        const goal = this.zOf(this.target), rem = goal - this.z, dist = Math.abs(rem), brake = this.v * this.v / (2 * ACC);
        if (dist <= brake + 0.02 || this.state === "ARRIVING") { if (this.state !== "ARRIVING") this.setState("ARRIVING"); this.v = Math.max(0.12, Math.min(this.v, Math.sqrt(2 * ACC * dist))); }
        else this.v = Math.min(V_MAX, this.v + ACC * dt);
        const stp = Math.min(dist, this.v * dt); this.z += Math.sign(rem) * stp;
        this.floor = this.sim.floorAt(this.z);
        if (dist - stp < 1e-4) { this.z = goal; this.v = 0; this.floor = this.target; this.setState("DOOR_OPENING"); }
        return;
      }
      case "DOOR_OPENING": this.door = Math.min(1, this.t / DOOR_T); if (this.door >= 1) this.setState("ALIGHTING"); return;
      case "ALIGHTING": {
        this.carCalls.delete(this.floor);
        const out = this.pass.filter((a) => a.liftDest === this.floor);
        if (!out.length) { this.setState("BOARDING"); this.lastActivity = this.sim.time; return; }
        if (!this.sim.agents.some((a) => a.mode === "alight" && a.car === this)) out.sort((a, b) => b.slotI - a.slotI)[0].beginAlight();   // front rows first
        return;
      }
      case "BOARDING": {
        const c = this.hall.get(this.floor);
        const b = this.boarding;
        if (b && (b.mode === "toCar" || (b.mode === "yield" && b.yieldBack?.mode === "toCar")) && this.sim.time - b.boardT > 15) { b.abortBoard(); this.boarding = null; }
        if (b && b.mode !== "board" && b.mode !== "toCar" && !(b.mode === "yield" && b.yieldBack?.mode === "toCar")) this.boarding = null;
        if (!this.boarding) {
          const q = this.sim.queueAt(this, this.floor);
          const pdir = this.pass.length ? Math.sign(this.zOf(this.pass[0].liftDest) - this.z) : 0;   // riders' direction
          const cand = q.find((a) => a.mode === "queue" && (!pdir || Math.sign(this.zOf(a.liftDest) - this.z) === pdir));
          if (cand && this.pass.length < this.cap && !this.oos) { this.boarding = cand; cand.beginBoard(this); this.lastActivity = this.sim.time; }
        }
        if (c && !q2(this.sim.queueAt(this, this.floor))) { c.up = 0; c.down = 0; }
        if (!this.boarding && this.sim.time - this.lastActivity > DWELL && this.t > DWELL) this.setState("DOOR_CLOSING");
        return;
      }
      case "DOOR_CLOSING": {
        this.door = Math.max(0, 1 - this.t / DOOR_T);
        if (this.door <= 0) {
          const tg = this.nextTarget();
          if (this.oos && !this.pass.length) { this.dir = 0; this.setState("OUT_OF_SERVICE"); }
          else if (tg == null) { this.dir = 0; this.setState("IDLE"); }
          else if (tg === this.floor) this.setState("DOOR_OPENING");
          else { this.target = tg; this.dir = Math.sign(this.zOf(tg) - this.z); this.setState(this.dir > 0 ? "MOVING_UP" : "MOVING_DOWN"); }
        }
        return;
      }
    }
  }
}
function q2(q) { return q.some((a) => a.mode === "queue" || a.mode === "toQueue"); }

// ------------------------------------------------------------------ agent (test / demo character)
let AGENT_SEQ = 0;
export class Agent {
  constructor(sim, o) {
    this.sim = sim; this.id = o.id || `T${++AGENT_SEQ}`; this.name = o.name || this.id; this.kind = o.kind || "test";
    this.r = o.r || 0.28; this.vmax = o.speed || 1.25; this.color = o.color;
    this.floor = o.floor; this.x = o.x; this.y = o.y; this.z = sim.floors[o.floor].z;
    this.home = o.home || null; this.mode = "idle"; this.legs = []; this.path = null; this.pi = 0; this.yaw = 0;
    this.pose = "stand"; this.vx = 0; this.vy = 0; this.speed = 0; this.blockedT = 0; this.replans = 0; this.yields = 0;
    this.task = null; this.anchor = null; this.wait = 0; this.trail = []; this.spawned = true; this.act = "待命";
    this.prev = [this.x, this.y, this.z, this.floor]; this.arrivals = 0; this.tripStart = sim.time; this.trips = [];
  }
  grid() { return this.sim.grid(this.floor); }
  blockedDoor() { const doors = this.sim.doors[this.floor]; return (k) => !this.sim.doorAccess(doors[k], this); }
  get onGrid() { return ["walk", "idle", "toQueue", "toCar", "queue", "interact_go", "yield", "wait"].includes(this.mode); }

  // ---- planning: target = {floor, x, y} or {floor, anchor}
  goTo(target, why) {
    if (COMMITTED.includes(this.mode)) { this.pendingTask = [target, why]; this.interrupt(); return; }
    this.cancel(); this.task = target; this.act = why || this.act; this.actPrefix = ""; this.tripStart = this.sim.time; this.legs = [];
    const S = this.sim;
    if (target.floor !== this.floor) {
      const d = target.floor - this.floor, useStair = target.via === "stair" || (target.via !== "lift" && Math.abs(d) === 1 && S.rand() < 0.5);
      if (useStair && S.canStair(this.floor, target.floor)) {
        const p0 = S.stairPts(this.floor, this.floor + Math.sign(d))[0];
        this.legs.push({ k: "walk", to: [p0[0], p0[1]], tol: 0.1 });
        for (let f = this.floor; f !== target.floor; f += Math.sign(d)) this.legs.push({ k: "stair", from: f, to: f + Math.sign(d) });
      } else this.legs.push({ k: "lift", to: target.floor, via: target.lift });
    }
    if (target.anchor) this.legs.push({ k: "anchor", id: target.anchor, dur: target.dur ?? 8 });
    else this.legs.push({ k: "walk", to: [target.x, target.y], tol: 0.3, final: true });
    this.nextLeg();
  }
  cancel() {                                                   // task cancelled / re-planned mid-way
    if (this.mode === "queue" || this.mode === "toQueue") { this.car?.cancelHall(this.floor, Math.sign(this.sim.floors[this.liftDest].z - this.z)); this.sim.leaveQueue(this); }
    if (this.anchor) { this.sim.release(this.anchor); this.anchor = null; }
    this.mode = "idle"; this.pose = "stand"; this.path = null; this.legs = [];
  }
  interrupt() {                                                // a new task arrives while committed to a link
    const S = this.sim;
    if (this.mode === "interact" || this.mode === "seat_in") { S.release(this.anchor); this.anchor = null; this.pose = "stand";
      this.mode = "seat_out"; this.link = [this.approach || [this.x, this.y]]; this.li = 0; return; }
    if (this.mode === "ride") {                                 // get off at the next stop ahead
      const car = this.car, old = this.liftDest;
      let nx = car.state.startsWith("MOVING") || car.state === "ARRIVING" ? car.target : car.floor + (car.dir || 1);
      if (nx == null || nx < 0 || nx >= S.floors.length) nx = car.floor;
      if (!car.pass.some((p) => p !== this && p.liftDest === old)) car.carCalls.delete(old);
      this.liftDest = nx; car.carCalls.add(nx);
    }                                                          // board / alight / stair / seat_out: completed first
  }
  runPending() { const [t, w] = this.pendingTask; this.pendingTask = null; this.mode = "idle"; this.goTo(t, w); }
  nextLeg() {
    const L = this.legs.shift();
    if (!L) { this.mode = "idle"; this.path = null; if (this.task) { this.arrivals++; this.trips.push(this.sim.time - this.tripStart); } this.task = null; return; }
    this.leg = L;
    if (L.k === "walk") { this.mode = "walk"; this.plan(L.to); }
    else if (L.k === "stair") { this.mode = "stair"; this.stair = { pts: this.sim.stairPts(L.from, L.to), i: 1, from: L.from, to: L.to }; }
    else if (L.k === "lift") this.requestLift(L.to, L.via);
    else if (L.k === "anchor") this.goAnchor(L);
  }
  plan(to, extra) {
    const g = this.grid(); this.goal = to;
    const p = g.astar(this.x, this.y, to[0], to[1], Math.ceil(this.r * 100), this.blockedDoor(), extra);
    this.path = p; this.pi = 1; this.blockedT = 0;
    if (!p) { this.mode = "wait"; this.wait = 1.5; this.unreachable = (this.unreachable || 0) + 1; }
    return !!p;
  }
  // ---- lift trip
  requestLift(dest, via) {
    const S = this.sim, dir = Math.sign(S.floors[dest].z - this.z);
    let car = via ? S.lifts.find((l) => l.id === via) : null;
    if (!car || car.oos || car.state === "OUT_OF_SERVICE") car = S.dispatch(this.floor, dir);
    if (!car) { this.mode = "wait"; this.wait = 2; return; }
    this.car = car; this.liftDest = dest; car.callHall(this.floor, dir); S.joinQueue(this, car); if (this.liftWait0 == null) this.liftWait0 = S.time;
    this.mode = "toQueue"; this.plan(S.queueSlot(this));
  }
  beginBoard(car) {                                            // called by the elevator in BOARDING (FIFO): walk to the door, then the link
    const S = this.sim; S.leaveQueue(this); this.mode = "toCar"; this.boardT = S.time;
    const entry = S.core(`ELEVATOR_${car.id}_ENTRY`), g = this.grid();
    const others = S.agents.filter((o) => o !== this && o.floor === this.floor && o.onGrid).map((o) => g.ij(o.x, o.y));
    const R = Math.ceil(0.5 / g.cell);
    this.plan(entry, (i, j) => { for (const [oi, oj] of others) if (Math.abs(oi - i) <= R && Math.abs(oj - j) <= R) return 8; return 0; });
  }
  enterCar() {                                                 // at the door: off-mesh link into the car slot
    const car = this.car;
    if (car.state !== "BOARDING" || car.floor !== this.floor || car.boarding !== this || car.pass.length >= car.cap) return this.abortBoard(); this.mode = "board"; const slot = this.sim.freeSlot(car, this);
    if (this.liftWait0 != null) { this.sim.liftWaits.push(this.sim.time - this.liftWait0); this.liftWait0 = null; }
    this.slotI = slot; const [sx, sy] = car.slots[slot];
    this.link = [car.doorPt, [car.cx, sy], [sx, sy]]; this.li = 0;
  }
  abortBoard() {                                               // could not reach the door in time → back into the queue
    const S = this.sim; this.mode = "toQueue"; S.joinQueue(this, this.car);
    this.car.callHall(this.floor, Math.sign(S.floors[this.liftDest].z - this.z)); this.plan(S.queueSlot(this));
  }
  beginAlight() {
    const car = this.car; this.mode = "alight"; const [sx, sy] = car.slots[this.slotI];
    const ex = this.sim.core(`ELEVATOR_${car.id}_EXIT`);
    this.link = [[car.cx, sy], car.doorPt, [car.doorPt[0], car.doorPt[1] - 0.6], ex]; this.li = 0;
  }
  // ---- smart object (furniture anchor)
  goAnchor(L) {
    const S = this.sim, a = S.anchor(this.floor, L.id);
    const slot = a ? S.reserve(this.floor, a, this) : -1;
    if (slot < 0) {                // seat taken / missing → pick an alternative of the same type
      const alt = a && S.freeAnchor(this.floor, a.type, this);
      if (alt) { L.id = alt.id; return this.goAnchor(L); }
      // no free seat → stand and wait nearby, but away from every seat approach so the seated people can get in / out
      const g = this.grid(), rc = Math.ceil(this.r * 100), an = S.anchors(this.floor), c = a ? a.pos : [this.x, this.y];
      const p = g.nearestFree(c[0], c[1], rc, 3.5, this.blockedDoor(), (x, y) => an.some((q) => hyp(x - q.pos[0], y - q.pos[1]) < q.base + 0.95) || S.bodyHit(this, x, y, this.floor, 0.1));
      this.legs.unshift({ k: "walk", to: p || c, tol: 0.3, final: true }); this.act = (this.actPrefix || "") + "座位不足，改為站立等候"; return this.nextLeg();
    }
    this.anchor = { floor: this.floor, id: a.id, slot }; this.anchorDef = a;
    const g = this.grid(), rc = Math.ceil(this.r * 100);
    this.seatPos = S.seatPos(this.floor, a, slot);              // shared furniture (capacity > 1): one spot per person
    this.onSeat = g.clr(this.seatPos[0], this.seatPos[1]) < 10;   // the spot is on the furniture itself (sofa / bench cushion)
    const ap = g.nearestFree(this.seatPos[0], this.seatPos[1], rc, a.base + this.r + 0.25, this.blockedDoor()) || this.seatPos;
    this.mode = "interact_go"; this.anchorDur = L.dur; this.plan(ap);
  }
  // ---- per step
  step(dt) {
    const S = this.sim; this.prev = [this.x, this.y, this.z, this.floor];
    switch (this.mode) {
      case "idle": this.speed = 0; return;
      case "wait": this.speed = 0; this.wait -= dt; if (this.wait <= 0) { if (this.legs.length || this.leg) { const L = this.leg; this.legs.unshift(L); this.nextLeg(); } else this.mode = "idle"; } return;
      case "yield": this.yieldT += dt; if (this.yieldT > 3) { this.endYield(); return; } this.walk(dt); return;   // a side-step never lasts more than 3 s
      case "walk": case "toQueue": case "toCar": case "interact_go": this.walk(dt); return;
      case "queue": this.speed = 0; if (hyp(this.x - this.qx, this.y - this.qy) > 0.25) { this.mode = "toQueue"; this.plan([this.qx, this.qy]); } return;
      case "board": case "alight": this.followLink(dt); return;
      case "ride": { const [sx, sy] = this.car.slots[this.slotI]; this.x = sx; this.y = sy; this.z = this.car.z; this.floor = this.car.floor; this.speed = 0; this.yaw = Math.PI; this.pose = "stand"; return; }
      case "stair": this.climb(dt); return;
      case "seat_in": case "seat_out": {                        // step onto / off the smart object (short animated link)
        const tgt = this.link[this.li];
        if (!tgt) {
          if (this.mode === "seat_in") { const a = this.anchorDef; this.mode = "interact"; this.wait = this.anchorDur;
            this.yaw = Math.PI / 2 - (a.rot || 0) * Math.PI / 180;  /* anchor rot = facing angle from +x (CCW) */ this.pose = a.interaction === "collaborate" ? "stand" : (S_POSE[a.type] || "stand"); this.act = (this.actPrefix || "") + (A_NAME[a.interaction] || a.interaction || "互動"); }   // live mode: life-simulation acts keep their label
          else { this.mode = "idle"; if (this.pendingTask) return this.runPending(); this.nextLeg(); }
          return;
        }
        if (this.mode === "seat_out" && this.li === 0 && !this.outOk) {   // the spot in front of the seat may be taken now
          const g = this.grid(), p = g.nearestFree(tgt[0], tgt[1], Math.ceil(this.r * 100), 1.2, this.blockedDoor(), (x, y) => S.bodyHit(this, x, y, this.floor, 0.04));
          if (!p) { this.speed = 0; this.pose = "stand"; return; }
          this.link[0] = p; this.outOk = true; return;
        }
        const dx = tgt[0] - this.x, dy = tgt[1] - this.y, d = hyp(dx, dy), v = 0.6 * dt;
        if (this.mode === "seat_out" && S.closer(this, this.x + dx / (d || 1) * v, this.y + dy / (d || 1) * v)) { this.speed = 0; this.outOk = false; return; }
        if (d <= v) { this.x = tgt[0]; this.y = tgt[1]; this.li++; } else { this.x += dx / d * v; this.y += dy / d * v; this.yaw = Math.atan2(dx, dy); }
        this.pose = "walk"; this.speed = 0.6; return;
      }
      case "interact": this.speed = 0; this.wait -= dt;
        if (this.wait <= 0) { this.pose = "stand"; S.release(this.anchor); this.anchor = null;
          this.mode = "seat_out"; this.link = [this.approach]; this.li = 0; this.outOk = false; }
        return;
    }
  }
  walk(dt) {
    const S = this.sim, g = this.grid(), rc = Math.ceil(this.r * 100);
    if (!this.path) { this.mode = "wait"; this.wait = 1; return; }
    // door handling: open doors ahead on the path; wait until they are open
    let tx, ty;
    for (;;) {
      [tx, ty] = this.path[Math.min(this.pi, this.path.length - 1)];
      const last = this.pi >= this.path.length - 1, tol = last ? (this.mode === "walk" ? (this.leg?.tol ?? 0.3) : 0.12) : 0.18;
      if (hyp(tx - this.x, ty - this.y) <= tol) { if (last) return this.arrived(); this.pi++; continue; }
      break;
    }
    const doorWait = S.doorsAhead(this, tx, ty);
    let dx = tx - this.x, dy = ty - this.y; const dl = hyp(dx, dy) || 1; dx /= dl; dy /= dl;
    let vs = doorWait ? 0 : this.vmax;
    if (this.pi >= this.path.length - 1) vs = Math.min(vs, Math.max(0.35, dl * 1.6));
    // predictive avoidance (same floor, on-grid neighbours)
    let ax = 0, ay = 0;
    for (const o of S.agents) {
      if (o === this || o.floor !== this.floor || !o.onGrid) continue;
      const rx = o.x - this.x, ry = o.y - this.y, d = hyp(rx, ry); if (d > 2.6 || d < 1e-6) continue;
      const rr = this.r + o.r + 0.12;
      const rvx = this.vx - o.vx, rvy = this.vy - o.vy, a = rvx * rvx + rvy * rvy;
      let ttc = 99;
      if (a > 1e-6) { const b = -(rx * rvx + ry * rvy) / a; const cx = rx - rvx * b, cy = ry - rvy * b; if (b > 0 && hyp(cx, cy) < rr) ttc = b; }
      if (ttc < 2.5) { const s = (2.5 - ttc) / 2.5; ax += (-dy) * s * 0.9 - rx / d * s * 0.5; ay += (dx) * s * 0.9 - ry / d * s * 0.5; }   // keep right
      if (d < rr + 0.25) { const s = (rr + 0.25 - d) / (rr + 0.25); ax -= rx / d * s * 1.5; ay -= ry / d * s * 1.5; }
    }
    let vx = dx * vs + ax * vs, vy = dy * vs + ay * vs; const v = hyp(vx, vy);
    if (v > this.vmax) { vx *= this.vmax / v; vy *= this.vmax / v; }
    // hard constraint: walls (clearance ≥ r), locked doors, other bodies — try the desired step, then rotations / slower
    const cand = [];
    for (const k of [1, 0.6, 0.3]) for (const ang of [0, 0.35, -0.35, 0.8, -0.8, 1.3, -1.3]) {
      const c = Math.cos(ang), s = Math.sin(ang); cand.push([(vx * c - vy * s) * k, (vx * s + vy * c) * k]);
    }
    let moved = false;
    for (const [cvx, cvy] of cand) {
      const nx = this.x + cvx * dt, ny = this.y + cvy * dt;
      if (!g.ok(nx, ny, rc, this.blockedDoor())) continue;
      if (S.bodyHit(this, nx, ny)) continue;
      if (cvx * dx + cvy * dy < -0.05 && this.mode !== "yield") continue;     // never walk backwards except when yielding
      this.x = nx; this.y = ny; this.vx = cvx; this.vy = cvy; moved = true; break;
    }
    if (!moved) { this.vx = this.vy = 0; }
    this.speed = hyp(this.vx, this.vy);
    if (this.speed > 0.05) this.yaw = Math.atan2(this.vx, this.vy);
    this.pose = this.speed > 0.05 ? "walk" : "stand";
    // progress watchdog → re-plan around agents → yield
    const prog = moved && (this.vx * dx + this.vy * dy) > 0.25;
    this.blockedT = (prog || doorWait) ? 0 : this.blockedT + dt;
    const gl = this.path[this.path.length - 1];
    if (this.blockedT > 0.8 && ((this.mode === "walk" && this.leg?.final) || this.mode === "toQueue") && hyp(gl[0] - this.x, gl[1] - this.y) < 2.2 && S.bodyHit(this, gl[0], gl[1], this.floor, 0.02)) {
      // the destination itself is occupied (someone stands there) → take the nearest free spot instead
      const p = g.nearestFree(gl[0], gl[1], rc, 2.5, this.blockedDoor(), (x, y) => S.bodyHit(this, x, y, this.floor, 0.08));
      if (p) { if (this.mode === "toQueue") { this.qx = p[0]; this.qy = p[1]; } this.plan(p); return; }
    }
    if (this.blockedT > 1.2 && this.mode !== "yield") {           // idle people standing in the way step aside
      for (const o of S.agents) if (o !== this && o.mode === "idle" && !o.task && o.floor === this.floor && hyp(o.x - this.x, o.y - this.y) < this.r + o.r + 0.35
        && (o.x - this.x) * dx + (o.y - this.y) * dy > 0) o.makeWay(this);
    }
    if (this.blockedT > 1.6 && this.mode !== "yield") {
      this.replans++;
      const others = S.agents.filter((o) => o !== this && o.floor === this.floor && o.onGrid).map((o) => g.ij(o.x, o.y));
      const extra = (i, j) => { for (const [oi, oj] of others) if (Math.abs(oi - i) <= 4 && Math.abs(oj - j) <= 4) return 6; return 0; };
      this.plan(this.goal, extra);
      if (this.blockedT === 0 && this.replans % 3 === 0) this.startYield();
    } else if (this.blockedT > 1.0 && this.mode === "yield") { this.endYield(); }
  }
  makeWay(other) {                                             // step ~1 m aside, off the other walker's remaining path
    const S = this.sim, g = this.grid(), rc = Math.ceil(this.r * 100), P = (other.path || []).slice(other.pi - 1).concat([[other.x, other.y]]);
    const offPath = (x, y) => P.some((q, k) => k && segD(x, y, P[k - 1], q) < other.r + this.r + 0.1);
    const p = g.nearestFree(this.x, this.y, rc, 2.5, this.blockedDoor(), (x, y) => hyp(x - this.x, y - this.y) < 0.5 || offPath(x, y) || S.bodyHit(this, x, y, this.floor, 0.06));
    if (!p) return;
    this.legs = [{ k: "walk", to: p, tol: 0.15 }]; this.act = this.act || "讓路"; this.nextLeg();
  }
  startYield() {
    const g = this.grid(), S = this.sim; const rc = Math.ceil(this.r * 100);
    const p = g.nearestFree(this.x + (S.rand() - 0.5) * 2.4, this.y + (S.rand() - 0.5) * 2.4, rc, 1.6, this.blockedDoor(), (x, y) => S.bodyHit(this, x, y));
    if (!p) return;
    this.yields++; this.yieldBack = { mode: this.mode, goal: this.goal }; this.mode = "yield"; this.path = [[this.x, this.y], p]; this.pi = 1; this.yieldT = 0;
  }
  endYield() { const b = this.yieldBack; this.mode = b.mode; this.blockedT = 0; this.plan(b.goal); }
  arrived() {
    this.vx = this.vy = 0; this.speed = 0; this.pose = "stand";
    if (this.mode === "yield") { this.wait = 0.8; const b = this.yieldBack; this.mode = b.mode; this.plan(b.goal); return; }
    if (this.mode === "toQueue") { this.mode = "queue"; return; }
    if (this.mode === "toCar") { this.enterCar(); return; }
    if (this.mode === "interact_go") {
      const a = this.anchorDef; this.approach = [this.x, this.y];
      this.mode = "seat_in"; this.link = a.type === "ANCHOR_CHAIR" || ((a.capacity || 1) > 1 && !this.onSeat) ? [] : [this.seatPos]; this.li = 0; return;   // shared seat: step onto the own cushion, never sit at the approach spot
    }
    this.nextLeg();
  }
  followLink(dt) {                                             // lift off-mesh link (doors open, car at the floor)
    const car = this.car, S = this.sim;
    if (!["ALIGHTING", "BOARDING"].includes(car.state) || car.floor !== this.floor) { S.violations.push(["LINK_WHILE_CLOSED", this.id, S.time, car.state]); }
    const [tx, ty] = this.link[this.li]; const dx = tx - this.x, dy = ty - this.y, d = hyp(dx, dy);
    let v = 0.9 * dt;
    if (d > 1e-6 && S.closer(this, this.x + dx / d * v, this.y + dy / d * v)) v = 0;   // someone in the way: wait
    if (v === 0) { this.speed = 0; this.pose = "stand"; this.linkWait = (this.linkWait || 0) + dt;
      if (this.mode === "alight" && this.li >= 2 && this.linkWait > 3) {   // already out of the car but the way to the exit is blocked → leave the link here and walk normally
        car.pass = car.pass.filter((a) => a !== this); this.car = null; car.lastActivity = S.time; this.mode = "idle"; this.linkWait = 0;
        if (this.pendingTask) return this.runPending(); this.nextLeg();
      }
      return; }
    this.linkWait = 0;
    if (d <= v) { this.x = tx; this.y = ty; this.li++;
      if (this.li >= this.link.length) {
        if (this.mode === "board") { this.mode = "ride"; car.pass.push(this); car.carCalls.add(this.liftDest); car.boarding = null; car.lastActivity = S.time;
          if (this.pendingTask) this.interrupt(); }
        else { car.pass = car.pass.filter((a) => a !== this); this.car = null; car.lastActivity = S.time; this.mode = "idle";
          if (this.pendingTask) return this.runPending(); this.nextLeg(); }
      }
    } else { this.x += dx / d * v; this.y += dy / d * v; this.yaw = Math.atan2(dx, dy); }
    if (this.mode === "board" && this.li >= this.link.length - 4) this.z = car.z;
    this.speed = 0.9; this.pose = "walk";
    if (this.mode === "ride" || this.mode === "board") this.floor = car.floor;
  }
  climb(dt) {                                                  // stairs: continuous height along the real flights
    const S = this.sim, st = this.stair, P = st.pts, base = S.floors[Math.min(st.from, st.to)].z;
    const [tx, ty, tz] = P[st.i]; const dx = tx - this.x, dy = ty - this.y, dz = base + tz - this.z, d = hyp(dx, dy, dz);
    // keep distance to the walker ahead on the same flight (same direction)
    const ahead = S.agents.find((o) => o !== this && o.mode === "stair" && o.stair.from === st.from && o.stair.to === st.to &&
      (o.stair.i > st.i || (o.stair.i === st.i && hyp(tx - o.x, ty - o.y) < d)) && hyp(o.x - this.x, o.y - this.y) < 0.85 && Math.abs(o.z - this.z) < 0.6);
    let v = ahead ? 0 : 0.55 * dt;
    if (v && d > 1e-6 && S.closer(this, this.x + dx / d * v, this.y + dy / d * v)) v = 0;
    if (d <= v) { this.x = tx; this.y = ty; this.z = base + tz; st.i++;
      if (st.i >= P.length) { this.floor = st.to; this.z = S.floors[st.to].z; this.mode = "idle"; this.pose = "stand";
        if (this.pendingTask) return this.runPending(); this.nextLeg(); return; }
    } else if (v > 0) { this.x += dx / d * v; this.y += dy / d * v; this.z += dz / d * v; this.yaw = Math.atan2(dx, dy); }
    this.floor = this.z >= S.floors[Math.max(st.from, st.to)].z - 1e-6 ? Math.max(st.from, st.to) : Math.min(st.from, st.to);
    this.speed = v ? 0.55 : 0; this.pose = v ? "climb" : "stand";
  }
}
function segD(x, y, a, b) { const vx = b[0] - a[0], vy = b[1] - a[1], L = vx * vx + vy * vy || 1e-9; const t = Math.max(0, Math.min(1, ((x - a[0]) * vx + (y - a[1]) * vy) / L)); return hyp(x - a[0] - vx * t, y - a[1] - vy * t); }
const COMMITTED = ["ride", "board", "alight", "stair", "seat_in", "seat_out", "interact"];
const S_POSE = { ANCHOR_DESK: "sit", ANCHOR_SOFA: "sit", ANCHOR_BED: "lie", ANCHOR_DINING: "sit", ANCHOR_BENCH: "sit", ANCHOR_LOUNGE: "sit", ANCHOR_ARMCHAIR: "sit" };
const A_NAME = { lead_work: "專案工作（組長座位）", work: "專案工作", agent_work: "Agent 工作位", visitor_work: "訪客座位工作", focus_work: "專注工作", collaborate: "協作討論",
  meeting: "開會", check_in: "櫃台報到", sit: "坐著休息", permission_wait: "等待權限確認", play_billiards: "打撞球", make_coffee: "煮咖啡", drink_water: "喝水",
  watch_tv: "看電視", play_games: "玩遊戲機", play_arcade: "玩街機", eat: "用餐", run: "跑步機", cycle: "飛輪", lift_weights: "重量訓練", read: "閱讀",
  stand_up: "站立休息", rest: "休息", sleep: "睡覺" };

// ------------------------------------------------------------------ simulation (one building scenario)
export class Sim {
  constructor(nav, scenario, opts = {}) {
    this.nav = nav; this.time = 0; this.rand = rng(opts.seed || 7); this.agents = []; this.violations = []; this.events = []; this.liftWaits = [];
    this.grids = {}; for (const [t, f] of Object.entries(nav.floors)) this.grids[t] = new NavGrid(f);
    this.lifts = ["A", "B"].map((k) => new Elevator(k, nav.elevators[k], nav.elevator_spec, this));
    this.queues = new Map(); this.reserved = new Map();
    this.setFloors(scenario.floors.map((f) => ({ z: f.z, h: f.height, type: this.typeOf(f.module), label: f.label, id: f.stable_id, units: f.units })));
  }
  typeOf(m) { return { LobbyModule: "LOBBY", RecreationModule: "REC", OfficeModule: "OFFICE", ResidentialModule: "RES", RooftopModule: "ROOF" }[m] || m; }
  setFloors(fl) {                                              // floors added / removed at runtime (matched by stable id)
    const old = this.floors; this.floors = fl;
    this.doors = fl.map((f, i) => (this.nav.floors[f.type].doors.map((d) => ({ ...d, open: d.kind === "opening" ? 1 : 0, users: 0, idle: 0,
      lockedFor: d.unit_entry ? (a) => !(a.home && a.home.floor === i && a.home.unit === d.unit) : null }))));
    this._slots = {};
    if (!old) return;
    const map = old.map((f) => fl.findIndex((g) => g.id === f.id && g.type === f.type));   // old index → new index (−1 = removed)
    const mf = (i) => (i == null ? i : map[i] ?? -1);
    for (const l of this.lifts) {                               // car keeps its height; calls follow their floors
      const top = fl.length - 1;
      if (l.z > fl[top].z + 1e-6) {                             // the shaft got shorter than the car's height: car (and riders) come down to the new top floor
        l.z = fl[top].z; l.v = 0; l.dir = -1; l.floor = map.indexOf(top) >= 0 ? map.indexOf(top) : l.floor; l.target = null;
        for (const a of l.pass) a.z = l.z;
        this.events.push([this.time, "LIFT_RESTACK", l.id, top, "shaft shortened above the car"]);
      }
      const hall = new Map(); for (const [f, c] of l.hall) if (mf(f) >= 0) hall.set(mf(f), c); l.hall = hall;
      l.carCalls = new Set([...l.carCalls].map(mf).filter((f) => f >= 0));
      if (l.target != null) l.target = mf(l.target) >= 0 ? mf(l.target) : null;
      if (l.target == null && ["MOVING_UP", "MOVING_DOWN", "ARRIVING"].includes(l.state)) {   // its stop was removed → stop at the next floor ahead
        const below = this.floorAt(l.z), t = l.dir > 0 ? Math.min(below + (fl[below].z < l.z - 1e-6 ? 1 : 0), fl.length - 1) : below;
        l.target = t; l.dir = Math.sign(fl[t].z - l.z) || l.dir; if (l.state === "ARRIVING") l.setState(l.dir > 0 ? "MOVING_UP" : "MOVING_DOWN");
      }
      const nf = mf(l.floor);
      if (nf >= 0) { l.floor = nf; if (["IDLE", "DOOR_OPENING", "ALIGHTING", "BOARDING", "DOOR_CLOSING", "OUT_OF_SERVICE"].includes(l.state)) l.z = fl[nf].z; }
      else { l.floor = Math.min(this.floorAt(l.z), fl.length - 1); l.target = l.floor; if (l.state !== "OUT_OF_SERVICE") l.setState(l.z === fl[l.floor].z ? "DOOR_OPENING" : (fl[l.floor].z > l.z ? "MOVING_UP" : "MOVING_DOWN")); l.dir = Math.sign(fl[l.floor].z - l.z); }
    }
    const reserved = new Map();
    for (const a of this.agents) {
      const z0 = a.z, nf = mf(a.floor);
      if (a.home) { const h = mf(a.home.floor); a.home = h >= 0 ? { ...a.home, floor: h } : null; }
      const lost = nf < 0 || (a.liftDest != null && ["toQueue", "queue", "board", "alight", "ride"].includes(a.mode) && mf(a.liftDest) < 0)
        || (a.mode === "stair" && (mf(a.stair.from) < 0 || mf(a.stair.to) < 0 || Math.abs(mf(a.stair.to) - mf(a.stair.from)) !== 1))
        || (a.task && mf(a.task.floor) < 0) || a.legs.some((L) => (L.k === "lift" && mf(L.to) < 0) || (L.k === "stair" && (mf(L.from) < 0 || mf(L.to) < 0)));
      if (lost) { this.respawn(a, 0, "floor removed"); continue; }
      a.floor = nf; if (a.liftDest != null) a.liftDest = mf(a.liftDest);
      if (a.task) a.task = { ...a.task, floor: mf(a.task.floor) };
      for (const L of a.legs) { if (L.k === "lift") L.to = mf(L.to); if (L.k === "stair") { L.from = mf(L.from); L.to = mf(L.to); } }
      if (a.mode === "stair") { a.stair.from = mf(a.stair.from); a.stair.to = mf(a.stair.to); a.z += fl[Math.min(a.stair.from, a.stair.to)].z - old[Math.min(map.indexOf(a.stair.from), map.indexOf(a.stair.to))].z; }
      else if (a.mode === "ride" || a.mode === "board") a.z = a.car.z;
      else a.z = fl[a.floor].z;
      if (a.anchor) { a.anchor.floor = mf(a.anchor.floor); const k = a.anchor.floor + ":" + a.anchor.id; (reserved.get(k) || reserved.set(k, new Set()).get(k)).add(a.anchor.slot); }
      if (Math.abs(a.z - z0) > 1e-6) this.events.push([this.time, "RESTACK", a.id, a.floor, `floor height ${z0.toFixed(2)} → ${a.z.toFixed(2)}`]);
    }
    this.reserved = reserved;
    const queues = new Map(); for (const [k, q] of this.queues) for (const a of q) if (a.car && (a.mode === "queue" || a.mode === "toQueue")) {
      const key = this.qkey(a.car, a.floor); (queues.get(key) || queues.set(key, []).get(key)).push(a); }
    this.queues = queues;
  }
  respawn(a, floor, why) {
    if (a.car) { a.car.pass = a.car.pass.filter((x) => x !== a); a.car = null; }
    this.leaveQueue(a); if (a.anchor) this.release(a.anchor);
    const p = this.spawnPoint(floor, a); a.floor = floor; a.x = p[0]; a.y = p[1]; a.z = this.floors[floor].z;
    a.mode = "idle"; a.legs = []; a.task = null; a.path = null; a.spawned = true; a.anchor = null;
    this.events.push([this.time, "SPAWN", a.id, floor, why]);
  }
  spawnPoint(floor, a) {
    const g = this.grid(floor), base = this.core("HALL_CENTER");
    for (let k = 0; k < 200; k++) { const sp = k < 60 ? 1 : k < 120 ? 2 : 3;
      const p = g.nearestFree(base[0] + (this.rand() - 0.5) * 5 * sp, base[1] + (this.rand() - 0.5) * 2.4 * sp, 40, 1.5);
      if (p && !this.bodyHit(a, p[0], p[1], floor, 0.15)) return p; }
    return g.nearestFree(base[0], base[1], 30, 6, null, (x, y) => this.bodyHit(a, x, y, floor, 0.05));
  }
  addAgent(o) {                                               // atHome: a resident starts the day inside their own unit (living room)
    const home = o.atHome && o.home && this.floors[o.home.floor]?.type === "RES"; if (home) o = { ...o, floor: o.home.floor };
    const a = new Agent(this, o); if (o.x == null) { const p = (home && this.homePoint(a)) || this.spawnPoint(o.floor, a); a.x = p[0]; a.y = p[1]; }
    if (home) a.wasHome = true;
    this.agents.push(a); this.events.push([this.time, "SPAWN", a.id, o.floor, home ? "home" : "init"]); return a; }
  homePoint(a) {
    const g = this.grid(a.floor), R = this.nav.floors.RES.rooms.find((r) => r.id === a.home.unit + ".LIVING"); if (!R) return null;
    const inR = (x, y) => R.rects.some((q) => x > q[0] + 0.3 && x < q[2] - 0.3 && y > q[1] + 0.3 && y < q[3] - 0.3);
    for (let k = 0; k < 200; k++) { const q = R.rects[k % R.rects.length];
      const p = g.nearestFree(q[0] + this.rand() * (q[2] - q[0]), q[1] + this.rand() * (q[3] - q[1]), 40, 0.6);
      if (p && inR(p[0], p[1]) && !this.bodyHit(a, p[0], p[1], a.floor, 0.15)) return p; }
    return null;
  }
  grid(f) { return this.grids[this.floors[f].type]; }
  core(name) { return this.nav.core[name]; }
  floorAt(z) { let b = 0; this.floors.forEach((f, i) => { if (f.z <= z + 0.01) b = i; }); return b; }
  anchors(f) { return this.nav.floors[this.floors[f].type].anchors; }
  anchor(f, id) { return this.anchors(f).find((a) => a.id === id); }
  reserve(f, a, ag) {                                          // → slot index, or −1 when the furniture is full
    const k = f + ":" + a.id, used = this.reserved.get(k) || this.reserved.set(k, new Set()).get(k);
    for (let i = 0; i < (a.capacity || 1); i++) if (!used.has(i)) { used.add(i); return i; }
    return -1;
  }
  release(an) { if (!an) return; this.reserved.get(an.floor + ":" + an.id)?.delete(an.slot); }
  freeAnchor(f, type, ag) { return this.anchors(f).find((a) => a.type === type && (this.reserved.get(f + ":" + a.id)?.size || 0) < (a.capacity || 1)); }
  seatPos(f, a, slot) {                                        // capacity > 1: spots 0.62 m apart along the furniture edge
    const n = a.capacity || 1; if (n <= 1) return a.pos;
    const g = this.grid(f), [x, y] = a.pos, o = (slot - (n - 1) / 2) * 0.62;
    if (g.clr(x, y) < 10) { const t = (a.rot || 0) * Math.PI / 180; return [x - Math.sin(t) * o, y + Math.cos(t) * o]; }   // anchor ON the seat: spots side by side, across the facing direction
    const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([dx, dy]) => [dx, dy, g.clr(x + dx * 0.45, y + dy * 0.45)]).sort((p, q) => p[2] - q[2]);
    const [fx, fy] = dirs[0], lx = -fy, ly = fx;   // the furniture is where clearance drops fastest
    return [x + lx * o, y + ly * o];
  }
  // ---- doors
  doorAccess(d, a) { if (d.kind === "service_door") return false; return !(d.lockedFor && d.lockedFor(a)); }
  doorsAhead(a, tx, ty) {                                      // open doors on the next 1.5 m; true while waiting for a door
    const g = a.grid(), doors = this.doors[a.floor]; let wait = false;
    const n = 8; for (let k = 1; k <= n; k++) {
      const t = k / n * Math.min(1.5, hyp(tx - a.x, ty - a.y)) / (hyp(tx - a.x, ty - a.y) || 1);
      const di = g.door(a.x + (tx - a.x) * t, a.y + (ty - a.y) * t); if (!di) continue;
      const d = doors[di - 1]; d.users = 2;
      if (d.open < 0.85 && d.swing !== "none") wait = wait || k <= 4;
    }
    return wait;
  }
  stepDoors(dt) {
    this.doors.forEach((list, f) => list.forEach((d) => {
      if (d.kind === "opening") { d.open = 1; return; }
      const near = this.agents.some((a) => a.floor === f && a.onGrid && d.rect[0] - 0.9 < a.x && a.x < d.rect[2] + 0.9 && d.rect[1] - 0.9 < a.y && a.y < d.rect[3] + 0.9);
      if (d.users > 0 || near) { d.open = Math.min(1, d.open + dt / 0.8); d.idle = 0; } else { d.idle += dt; if (d.idle > 1.5) d.open = Math.max(0, d.open - dt / 1.0); }
      d.users = Math.max(0, d.users - 1);
    }));
  }
  // ---- lifts
  dispatch(f, dir) { let best = null, be = Infinity; for (const l of this.lifts) { if (l.oos || l.state === "OUT_OF_SERVICE") continue; const e = l.eta(f, dir); if (e < be) { be = e; best = l; } } return best; }
  qkey(car, f) { return car.id + ":" + f; }
  joinQueue(a, car) { const k = this.qkey(car, a.floor); const q = this.queues.get(k) || []; q.push(a); this.queues.set(k, q); }
  leaveQueue(a) { for (const [k, q] of this.queues) { const i = q.indexOf(a); if (i >= 0) { q.splice(i, 1); q.forEach((b) => { if (b.mode === "queue" || b.mode === "toQueue") { const p = this.queueSlot(b); b.qx = p[0]; b.qy = p[1]; } }); } } }
  queueAt(car, f) { return this.queues.get(this.qkey(car, f)) || []; }
  queueSlot(a) {
    const q = this.queueAt(a.car, a.floor), i = q.indexOf(a), slots = this.slotsFor(a.car, a.floor);
    const p = slots[Math.min(i, slots.length - 1)]; a.qx = p[0]; a.qy = p[1]; return p;
  }
  slotsFor(car, f) {
    const key = car.id + this.floors[f].type; this._slots ||= {};
    if (this._slots[key]) return this._slots[key];
    const g = this.grid(f), q = car.geo.queue, cx = (q[0] + q[2]) / 2, out = [];
    for (let y = q[3] - 0.3; y > q[1] + 0.25; y -= 0.62) if (g.clr(cx, y) >= 32) out.push([cx, y]);
    const ex = this.core(`ELEVATOR_${car.id}_EXIT`), en = this.core(`ELEVATOR_${car.id}_ENTRY`), sign = Math.sign(cx);
    const cand = [];
    for (let x = -4.8; x <= 4.8; x += 0.1) for (let y = -0.4; y <= 3.4; y += 0.1) {
      if (Math.sign(x - (sign < 0 ? -0.3 : 0.3)) !== sign) continue;
      if (Math.abs(x - en[0]) < 0.75 && y > ex[1] - 1.4) continue;           // keep the door / exit lane clear
      if (g.clr(x, y) >= 34) cand.push([x, y, hyp(x - out[out.length - 1][0], y - out[out.length - 1][1])]);
    }
    cand.sort((a, b) => a[2] - b[2]);
    for (const [x, y] of cand) { if (out.length >= 40) break; if (out.every((p) => hyp(p[0] - x, p[1] - y) >= 0.66)) out.push([x, y]); }
    return (this._slots[key] = out);
  }
  freeSlot(car, a) {                                           // farther destinations take the back rows
    const used = new Set(car.pass.map((p) => p.slotI)); if (car.boarding && car.boarding !== a && car.boarding.slotI != null) used.add(car.boarding.slotI);
    const far = Math.abs(this.floors[a.liftDest].z - car.z);
    const later = car.pass.every((p) => Math.abs(this.floors[p.liftDest].z - car.z) <= far);
    const free = [0, 1, 2, 3, 4, 5].filter((i) => !used.has(i));
    return later ? free[0] : free[free.length - 1];
  }
  setOutOfService(id, on) {                                    // car taken out of service: no new boarding; riders are delivered first,
    const l = this.lifts.find((x) => x.id === id); if (!l) return;   // then it parks (OUT_OF_SERVICE); waiting passengers are re-assigned
    l.oos = on;
    if (on) { l.hall.clear(); if (l.boarding?.mode === "toCar") l.boarding = null;
      for (const a of this.agents) if (a.car === l && ["queue", "toQueue", "toCar"].includes(a.mode)) { this.leaveQueue(a); a.car = null; a.mode = "idle"; a.legs.unshift({ k: "lift", to: a.liftDest }); a.replans++; a.nextLeg(); }
      if (l.state === "IDLE") l.setState("OUT_OF_SERVICE");
    } else if (l.state === "OUT_OF_SERVICE") l.setState("IDLE");
  }
  // ---- stairs
  canStair(a, b) { const lo = Math.min(a, b); return !!this.nav.floors[this.floors[lo].type].stairs; }
  stairEntry() { return [-7.95, 0.75]; }
  stairPts(from, to) { const lo = Math.min(from, to); return stairPolyline(this.nav.floors[this.floors[lo].type].stairs, to > from); }
  // ---- bodies
  bodyHit(a, x, y, floor = a.floor, pad = 0, anyFloor = false) {
    for (const o of this.agents) {
      if (o === a || !(o.onGrid || o.mode === "board" || o.mode === "alight" || o.mode === "stair" || o.mode === "seat_out" || o.mode === "seat_in")) continue;
      if (!anyFloor && o.floor !== floor && o.mode !== "stair" && a.mode !== "stair") continue;   // stairs: compare by height
      if (Math.abs(o.z - (a.z ?? o.z)) > 0.9) continue;
      if (hyp(o.x - x, o.y - y) < a.r + o.r + pad) return true;
    }
    return false;
  }
  closer(a, nx, ny) {                                          // link walkers: blocked only by bodies the step moves closer to
    for (const o of this.agents) {
      if (o === a || !(o.onGrid || ["board", "alight", "stair", "seat_out", "seat_in"].includes(o.mode)) || Math.abs(o.z - a.z) > 0.9) continue;
      const rr = a.r + o.r, d1 = hyp(o.x - nx, o.y - ny);
      if (d1 < rr && d1 < hyp(o.x - a.x, o.y - a.y)) return true;
    }
    return false;
  }
  step(dt) {
    this.time += dt;
    for (const l of this.lifts) l.step(dt);
    this.stepDoors(dt);
    // deterministic but fair order: rotate the update order every step
    const n = this.agents.length, off = Math.floor(this.time / dt) % Math.max(1, n);
    for (let k = 0; k < n; k++) this.agents[(k + off) % n].step(dt);
  }
}

// ------------------------------------------------------------------ test-character life routine (visual test behaviour only, §43)
// Picks the next destination for an idle character. Someone with a home spends most free time in their OWN unit
// (sofa, TV, bed, desk, terrace; long stays) and only sometimes goes to work, the recreation floor, the roof or the lobby.
// Nobody is ever sent into another person's unit (the unit entry door is locked for non-residents as well).
export const HOME_SHARE = 0.8;
export function lifeTask(sim, a) {
  const r = sim.rand(), F = sim.floors, pick = (arr) => arr[Math.floor(sim.rand() * arr.length)];
  const of = (t) => F.map((f, i) => [f, i]).filter(([f]) => f.type === t).map(([, i]) => i);
  const anc = (fi, types, unit) => sim.anchors(fi).filter((x) => types.includes(x.type) && (!x.room || !/^[AB]\./.test(x.room) || (unit && x.room.startsWith(unit + "."))));
  let fi, an, why, dur = 4 + sim.rand() * 10;
  const home = a.home && F[a.home.floor]?.type === "RES" ? a.home : null;
  // someone who is out goes back home most of the time (trips between 26 floors take minutes); at home they may stay on
  const hs = a.wasHome ? HOME_SHARE : 0.85;
  const q = home ? (r < hs ? 0 : HOME_SHARE + (r - hs) / (1 - hs) * (1 - HOME_SHARE)) : HOME_SHARE + r * (1 - HOME_SHARE);   // no home: skip the home share
  a.wasHome = !!home && q < HOME_SHARE; if (!a.wasHome) dur = 20 + sim.rand() * 40;
  if (q < HOME_SHARE) { fi = home.floor; an = anc(fi, ["ANCHOR_SOFA", "ANCHOR_TV", "ANCHOR_BED", "ANCHOR_DESK", "ANCHOR_CHAIR", "ANCHOR_DINING_TABLE"], home.unit);
    why = `在自己家（${F[fi].label} ${home.unit} 戶）`; dur = 120 + sim.rand() * 180; }
  else if (q < HOME_SHARE + 0.17 && of("OFFICE").length) { fi = pick(of("OFFICE")); an = anc(fi, ["ANCHOR_DESK"]); why = "前往工作座位"; }
  else if (q < HOME_SHARE + 0.25 && of("REC").length) { fi = of("REC")[0]; an = anc(fi, ["ANCHOR_COFFEE_MACHINE", "ANCHOR_SOFA", "ANCHOR_GYM_EQUIPMENT", "ANCHOR_BILLIARD_TABLE", "ANCHOR_GAME_CONSOLE", "ANCHOR_TV"]); why = "前往娛樂中心"; }
  else if (q < HOME_SHARE + 0.31 && of("ROOF").length) { fi = of("ROOF")[0]; an = anc(fi, ["ANCHOR_SOFA", "ANCHOR_CHAIR", "ANCHOR_DINING_TABLE"]); why = "上屋頂花園"; }
  else { fi = 0; an = anc(0, ["ANCHOR_SOFA", "ANCHOR_CHAIR"]); why = "到一樓大廳"; }
  if (!an || !an.length) { a.goTo({ floor: fi, x: 0, y: 1.2 }, why); return; }
  a.goTo({ floor: fi, anchor: pick(an).id, dur }, why);
}
