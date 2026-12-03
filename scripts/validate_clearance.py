"""AI Green Tower V3.1 — clearance validation (run inside Blender on the built graybox, furniture + human proxies present).

· every required clear width in FloorLayouts.checks (corridors, doors, chair backs, bed sides, billiards, kitchens, terraces)
· every furniture clearance zone (chair pull-out, bed side/end, cue zone, kitchen aisle, treadmill run-off) free of obstacles
· every hinged door sweep free of furniture and walls; lift exit zones free; lift doors not facing a unit entrance
Output: validation/clearance_results.json
"""
import bpy, math, os
import numpy as np

exec(open(os.path.join(r"C:\video\素材\ai-office-building\scripts", "validation_lib.py"), encoding="utf-8").read(), globals())

def floor_checks(fl, ras):
    L = LAY[fl["type"]]; out = []
    for c in L["checks"]:
        m, at, ext = min_run(ras["occ"], c["axis"], c["fixed"], c["span"])
        out.append(dict(id=f"{fl['label']}.{c['id']}", floor=fl["label"], name=c["name"], kind=c["kind"], required=c["need"], measured=m,
                        at=at, extent=ext, status="PASS" if m + 1e-6 >= c["need"] else "FAIL"))
    return out

def zone_cells(rect):
    m = G.empty(); G.inner(m, rect); return m

def furniture_zones(fl, ras):
    L = LAY[fl["type"]]; out = []
    occ = ras["walls"] | ras["furn"]          # people move; furniture and walls must stay out of the zone
    for f in L["furniture"]:
        own = G.empty(); G.cover(own, f["rect"])
        for z in f["clearance"]:
            if z["need"] <= 0: continue
            zm = zone_cells(z["rect"]); bad = zm & occ & ~own
            n = int(bad.sum())
            where = None
            if n:
                ij = np.argwhere(bad).mean(0).astype(int); where = [round(v, 2) for v in G.xy(*ij)]
            out.append(dict(id=f"{fl['label']}.{f['id']}.{z['name']}", floor=fl["label"], item=f["label"], zone=z["name"], rect=z["rect"],
                            required=z["need"], blocked_m2=round(n*CELL*CELL, 3), at=where, status="PASS" if n == 0 else "FAIL"))
    return out

def door_sweeps(fl, ras):
    out = []
    occ = ras["walls"] | ras["furn"]
    for o in bpy.data.objects:
        if o.get("floor_id") != fl["stable_id"] or o.get("category") != "DOOR_SWEEP": continue
        P, _ = mesh_cached(o)
        hx, hy = P[0, 0], P[0, 1]; arc = P[1:]
        r = float(np.hypot(arc[:, 0] - hx, arc[:, 1] - hy).max())
        # sector = cells whose centre is within r of the hinge and inside the bbox of the arc + hinge (quarter disc)
        x0, y0 = min(hx, arc[:, 0].min()), min(hy, arc[:, 1].min()); x1, y1 = max(hx, arc[:, 0].max()), max(hy, arc[:, 1].max())
        box = G.empty(); G.inner(box, [x0 + 0.03, y0 + 0.03, x1 - 0.03, y1 - 0.03])
        ii, jj = np.nonzero(box)
        cx = G.x0 + (ii + 0.5)*CELL; cy = G.y0 + (jj + 0.5)*CELL
        inside = np.hypot(cx - hx, cy - hy) <= r - 0.03
        hits = int(occ[ii[inside], jj[inside]].sum())
        out.append(dict(id=f"{fl['label']}.{o['element_id']}", floor=fl["label"], radius=round(r, 2), blocked_m2=round(hits*CELL*CELL, 3),
                        status="PASS" if hits == 0 else "FAIL"))
    return out

def lift_zones(fl, ras):
    out = []
    for k in "AB":
        e = CORE["elevators"][k]
        zm = zone_cells(e["exit_zone"]); n = int((zm & ras["occ"]).sum())
        out.append(dict(id=f"{fl['label']}.LIFT_{k}.EXIT_ZONE", floor=fl["label"], name=f"電梯{k}出口淨空區（不得有家具／排隊人員）",
                        blocked_m2=round(n*CELL*CELL, 3), status="PASS" if n == 0 else "FAIL"))
        qm = zone_cells(e["queue"]); hall = G.empty()
        corr = next((r for r in LAY[fl["type"]]["checks"] if r["kind"] in ("public_corridor", "res_corridor", "lobby_main")), None)
        out.append(dict(id=f"{fl['label']}.LIFT_{k}.QUEUE", floor=fl["label"], name=f"電梯{k}排隊區位於出口區側邊（不擋出口）",
                        overlap_exit=bool((qm & zm).any()), status="PASS" if not (qm & zm).any() else "FAIL"))
    return out

def unit_doors_vs_lifts():
    """Residence entrance must not face straight into a lift car: project each entrance opening along its normal."""
    out = []; L = LAY["RES"]
    lifts = {k: CORE["elevators"][k]["door"] for k in "AB"}
    for w in L["walls"]:
        for o in w["openings"]:
            if o["id"] not in ("D.A.ENTRY", "D.B.ENTRY"): continue
            r0, r1 = o["center"] - o["clear"]/2, o["center"] + o["clear"]/2
            faces = []
            if w["axis"] == "x":     # opening faces ±y; lift doors are on y = 3.55 facing −y
                for k, d in lifts.items():
                    a0, a1 = d["center"] - d["clear"]/2, d["center"] + d["clear"]/2
                    if min(r1, a1) - max(r0, a0) > 0: faces.append(k)
            out.append(dict(id=f"RES.{o['id']}.FACING_LIFT", name=f"{o['id']} 不正對電梯車廂", faces=faces, status="PASS" if not faces else "FAIL",
                            note="A戶門 x −5.05…−4.05 與電梯A門 x −2.2…−1.0 不重疊；B戶門開向西側（y 向牆面），與面向南側的電梯門垂直"))
    return out

def run():
    res = dict(checks=[], furniture=[], doors=[], lifts=[], units=unit_doors_vs_lifts())
    for fl in STACK:
        ras = floor_raster(fl)
        res["checks"] += floor_checks(fl, ras); res["furniture"] += furniture_zones(fl, ras)
        res["doors"] += door_sweeps(fl, ras); res["lifts"] += lift_zones(fl, ras)
    write_json("clearance_results.json", res)
    allr = [r for v in res.values() for r in v]
    return dict(total=len(allr), passed=sum(r["status"] == "PASS" for r in allr),
                fails=[(r["id"], r.get("measured", r.get("blocked_m2")), r.get("required"), r.get("at")) for r in allr if r["status"] != "PASS"])

if __name__ == "__main__":
    print(run())
