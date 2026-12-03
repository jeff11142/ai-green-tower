// Shared per-step runtime invariant checker (Phase 6 test_runtime.mjs, Phase 7 test_ecosystem.mjs)
const hyp = Math.hypot;
// ------------------------------------------------------------------ invariant checker (runs every step)
export function checker(sim, DT = 0.05) {
  const C = { WALL: 0, OVERLAP: 0, TELEPORT: 0, FLOAT: 0, LIFT_STATE: 0, LIFT_ORDER: 0, CAPACITY: 0, RIDE_Z: 0, DOOR_CLOSED: 0, DOOR_LOCKED: 0, samples: [] };
  const prevMode = new Map(), last = new Map();
  const note = (k, s) => { C[k]++; if (C.samples.length < 12) C.samples.push(`${k} t=${sim.time.toFixed(1)} ${s}`); };
  return {
    C,
    check() {
      const A = sim.agents;
      for (const a of A) {
        const g = sim.grid(a.floor), f = sim.floors[a.floor];
        if (a.onGrid) {
          if (g.clr(a.x, a.y) < a.r * 100 - 1) note("WALL", `${a.id} (${a.x.toFixed(2)},${a.y.toFixed(2)}) clr ${g.clr(a.x, a.y)}`);
          if (Math.abs(a.z - f.z) > 1e-6) note("FLOAT", `${a.id} z ${a.z} floor ${f.z}`);
          const di = g.door(a.x, a.y);
          if (di) { const d = sim.doors[a.floor][di - 1];
            if (!sim.doorAccess(d, a)) note("DOOR_LOCKED", `${a.id} ${d.id}`);
            else if (d.swing !== "none" && d.open < 0.5 && d.kind !== "opening") note("DOOR_CLOSED", `${a.id} ${d.id} open ${d.open.toFixed(2)}`); }
        }
        if (a.mode === "ride" && Math.abs(a.z - a.car.z) > 1e-6) note("RIDE_Z", a.id);
        const pm = prevMode.get(a);
        if (a.mode === "board" && pm !== "board") {
          const car = a.car;
          if (car.pass.some((p) => p.liftDest === car.floor)) note("LIFT_ORDER", `${a.id} boarded before alighting finished on ${car.id}`);
        }
        if ((a.mode === "board" || a.mode === "alight") && !["BOARDING", "ALIGHTING"].includes(a.car?.state)) note("LIFT_STATE", `${a.id} ${a.mode} while ${a.car?.state}`);
        const L = last.get(a);
        const flagged = () => { for (let k = sim.events.length - 1; k >= 0 && sim.events[k][0] >= sim.time - DT - 1e-9; k--) if (sim.events[k][2] === a.id) return true; return false; };
        if (L && !flagged()) {
          const d = hyp(a.x - L[0], a.y - L[1], a.z - L[2]); if (d > 2.0 * DT + 0.02) note("TELEPORT", `${a.id} ${d.toFixed(2)} m in one step (${a.mode})`);
        }
        last.set(a, [a.x, a.y, a.z]); prevMode.set(a, a.mode);
      }
      for (const l of sim.lifts) { l.maxLoad = Math.max(l.maxLoad || 0, l.pass.length); if (l.pass.length > l.cap) note("CAPACITY", `${l.id} ${l.pass.length}`); }
      for (let i = 0; i < A.length; i++) for (let j = i + 1; j < A.length; j++) {
        const a = A[i], b = A[j];
        const body = (x) => x.onGrid || x.mode === "board" || x.mode === "alight" || x.mode === "ride" || x.mode === "stair";
        if (!body(a) || !body(b) || Math.abs(a.z - b.z) > 0.9) continue;
        const d = hyp(a.x - b.x, a.y - b.y);
        if (d < a.r + b.r - 0.02) note("OVERLAP", `${a.id}/${b.id} ${d.toFixed(2)} m (${a.mode}/${b.mode})`);
      }
    },
  };
}
