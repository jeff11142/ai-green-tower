# Phase 6 — runtime navigation data from the real Blender geometry (spec §20, §35, §41).
# Run in a background Blender on the graybox master (walls, door openings, furniture proxies, slabs):
#   blender.exe -b blender/master/ai_green_tower_v3_graybox.blend --python scripts/export_navgrid.py
# For one representative floor of each type: occupancy in the body band 0.05–2.10 m (all colliding objects, no human
# proxies, cells without a slab / terrace surface count as blocked) → exact distance field at 0.05 m → clearance grid at
# 0.05 m (same resolution as validate_navigation.py) stored as uint8 centimetres.
# A body of radius r may stand on a cell iff clearance ≥ r. Doors are open in the raster; their runtime state
# (open / closed / locked) is applied by the web runtime on the door cells listed here.
# Output: web/v3/data/nav.json (navigation grid, doors, anchors, rooms, core points, stair flights, elevator geometry)
import bpy, os, json, base64, math
import numpy as np

exec(open(os.path.join(r"C:\video\素材\ai-office-building\scripts", "validation_lib.py"), encoding="utf-8").read(), globals())
src =open(os.path.join(ROOT, "scripts", "validate_navigation.py"), encoding="utf-8").read()
exec(src[src.index("def anchors_of"):src.index("def walk_masks")], globals())   # anchors_of / target_cells
ESP = load("ElevatorSpec.json")
OUT = os.path.join(ROOT, "web", "v3", "data", "nav.json")
REP = {"LOBBY": "FL-LOBBY", "REC": "FL-REC", "OFFICE": "FL-OFF-P001", "RES": "FL-RES-001", "ROOF": "FL-ROOF"}
CELL2 = 0.05   # runtime grid = validation resolution (0.10 m min-pooling lost up to 7 cm of door clearance)

def door_rects(t):
    out = []
    for w in LAY[t]["walls"]:
        x0, y0, x1, y1 = w["rect"]; ax = w.get("axis") or ("x" if (x1 - x0) >= (y1 - y0) else "y")
        for op in w["openings"]:
            if op["type"] not in ("door", "opening", "service_door"): continue
            a, b = op["rough"]
            if ax == "x": r = [a, y0 - 0.12, b, y1 + 0.12]; hinge = [a if op["hinge"] == "a" else b, (y0 + y1) / 2]
            else: r = [x0 - 0.12, a, x1 + 0.12, b]; hinge = [(x0 + x1) / 2, a if op["hinge"] == "a" else b]
            unit = None
            for rid in (op.get("frm") or "", op.get("to") or ""):
                if rid[:2] in ("A.", "B."): unit = rid[0]
            entry = bool(unit) and (op.get("frm") == "HALL" or op.get("to") == "HALL")
            out.append(dict(id=op["id"], wall=w["id"], kind=op["type"], axis=ax, rect=[round(v, 3) for v in r],
                            hinge=[round(v, 3) for v in hinge], swing=op["swing"], leaves=op["leaves"], clear=op["clear"],
                            frm=op.get("frm"), to=op.get("to"), unit=unit, unit_entry=entry,
                            access="unit_residents" if entry else ("staff" if op["type"] == "service_door" else "all")))
    return out

def stair_flights(t):
    S = STAIRS.get(t)
    if not S: return None
    segs = []
    for s in S["segments"]:
        if "flight" in s:
            segs.append(dict(kind="flight", lane=s["lane"], y_from=s["y_from"], y_to=s["y_to"], z_from=s["z_from"], z_to=s["z_to"]))
        else:
            segs.append(dict(kind="landing", rect=s["rect"], z=s["z"]))
    return dict(h=S["h"], riser=S["riser_m"], tread=S["tread_m"], clear_width=S["clear_width_m"], segments=segs)

def main():
    out = dict(version="v3.1-phase6", cell=CELL2, body_band=list(BODY), radii=RADII, domain=list(DOMAIN),
               source="graybox.blend collide objects + slab support (validation_lib.floor_raster, humans excluded)",
               core=CORE["anchors"], stair_box=CORE["stair"]["box_interior"], stair_front_landing=CORE["stair"]["front_landing"],
               elevators={k: dict(shaft=v["shaft"], car=v["car_interior"], door=v["door"], queue=v["queue"], exit_zone=v["exit_zone"])
                          for k, v in CORE["elevators"].items()},
               elevator_spec=ESP, floors={})
    for t, fid in REP.items():
        fl = next(f for f in STACK if f["stable_id"] == fid)
        ras = floor_raster(fl, include_humans=False)
        D = dist_field(ras["occ"], R_cells=52) * CELL - CELL / 2
        D2 = D
        cm = np.clip(np.round(D2 * 100), 0, 255).astype(np.uint8)        # [i (x), j (y)]
        A = anchors_of(t)
        anchors = [dict(id=k, pos=v["pos"], base=v["base"], type=v.get("type", "CORE"), interaction=v.get("interaction"))
                   for k, v in A.items()]
        rot = {a["id"]: a.get("rot", 0) for f in LAY[t]["furniture"] for a in f["anchors"]}
        room_of = {a["id"]: a.get("room") for f in LAY[t]["furniture"] for a in f["anchors"]}
        cap = {a["id"]: a.get("capacity", 1) for f in LAY[t]["furniture"] for a in f["anchors"]}
        for a in anchors:
            a["rot"] = rot.get(a["id"], 0); a["room"] = room_of.get(a["id"]); a["capacity"] = cap.get(a["id"], 1)
        free28 = (D2 >= 0.28)
        out["floors"][t] = dict(template=fid, h=fl["h"], cell=CELL2, nx=int(cm.shape[0]), ny=int(cm.shape[1]), x0=DOMAIN[0], y0=DOMAIN[1],
                                clearance_cm_b64=base64.b64encode(cm.T.copy().tobytes()).decode(),   # row-major [j][i]
                                walkable_m2_r028=round(float(free28.sum()) * CELL2 * CELL2, 1),
                                doors=door_rects(t), anchors=anchors,
                                rooms=[dict(id=r["id"], name=r["name"], use=r["use"], unit=r["unit"], rects=r["rects"]) for r in LAY[t]["rooms"]],
                                required_paths=NAV["required_paths"].get(t, []), negative_paths=NAV["negative_paths"].get(t, []),
                                desks=LAY[t].get("desks"), terraces=[dict(id=x["id"], unit=x.get("unit"), rects=x.get("rects", [x["rect"]])) for x in LAY[t].get("terraces", [])],
                                stairs=stair_flights(t))
        print("nav", t, cm.shape, "walkable r0.28", out["floors"][t]["walkable_m2_r028"], "m2", len(out["floors"][t]["doors"]), "doors", len(anchors), "anchors")
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("nav saved", OUT, round(os.path.getsize(OUT) / 1e3), "kB")

main()
