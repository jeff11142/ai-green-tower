# Phase 3 Golden Floor validation — run inside Blender with ai_green_tower_v3_golden.blend open (after build_golden_floor.py).
# Checks the detailed model against the SSOT blueprint (FloorLayouts.json). No threshold is relaxed for the golden pass:
# the blueprint rects already passed clearance / navigation in Phase 2, so every golden part must stay inside its rect.
# Output: validation/golden_results.json  (statuses: PASS / FAIL / BLOCKED / NOT TESTED / INCONCLUSIVE)
import bpy, json, os
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
BB = json.load(open(os.path.join(ROOT, "blueprints", "BuildingBlueprint.json"), encoding="utf-8"))
LAY = json.load(open(os.path.join(ROOT, "blueprints", "FloorLayouts.json"), encoding="utf-8"))["layouts"]
REP = json.load(open(os.path.join(ROOT, "validation", "golden_build_report.json"), encoding="utf-8"))
STACK = {f["stable_id"]: f for f in BB["graybox_stack"]}
FT = BB["floor_types"]
GOLDEN = REP["floors"]
TOL = 0.02          # 2 cm modelling tolerance (bevel / fabric overhang), same as Phase 2 geometry checks

R = []
def res(id, name, status, detail="", **kw):
    R.append(dict(id=id, name=name, status=status, detail=detail, **kw))

def world_bbox(ob):
    pts = []
    if ob.type == "MESH":
        mw = ob.matrix_world; pts = [mw @ v.co for v in ob.data.vertices]
    elif ob.type == "EMPTY" and ob.instance_collection:
        for o in ob.instance_collection.all_objects:
            if o.type != "MESH": continue
            mw = ob.matrix_world @ o.matrix_world
            pts += [mw @ Vector(c) for c in o.bound_box]
    if not pts: return None
    return [min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts), max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)]

def inside(bb, rect, tol=TOL):
    return bb[0] >= rect[0] - tol and bb[1] >= rect[1] - tol and bb[3] <= rect[2] + tol and bb[4] <= rect[3] + tol

def fmt(v): return [round(x, 3) for x in v]

for fid in GOLDEN:
    t = STACK[fid]["type"]; L = LAY[t]; Z = STACK[fid]["z"]; ceil = Z + FT[t]["ceiling_z"]
    gob = {o.get("element_id"): o for o in bpy.data.objects
           if o.get("floor_id") == fid and o.get("golden_part") in ("furniture", "plant", "decor")}
    # 1. every blueprint furniture item has a golden counterpart, inside its rect, below the ceiling
    for f in L["furniture"]:
        o = gob.get(f["id"])
        if f["type"] == "TERRACE_SPOT":
            o = bpy.data.objects.get(f"{fid}.GF.{f['id']}") or o
        if o is None:
            res(f"GF.{fid}.{f['id']}.EXISTS", f"{f['label']} 有 Golden 模型", "FAIL", "找不到 Golden 物件"); continue
        bb = world_bbox(o)
        if o.get("golden_part") == "plant":
            # foliage may overhang; the pot / trough footprint (product footprint x scale) must fit the planting zone
            pr = next((p for p in REP["plants"] if p["id"] == f["id"] and p["floor"] == fid), None)
            r = f["rect"]; w, d = r[2] - r[0], r[3] - r[1]
            fp = sorted(pr["footprint"]) if pr else None
            ok = pr is not None and fp[0] <= min(w, d) + TOL and fp[1] <= max(w, d) + TOL
            res(f"GF.{fid}.{f['id']}.PLANT_ZONE", f"{f['label']} 盆器在種植區內", "PASS" if ok else "FAIL",
                f"盆器 {fp} m／區域 {round(w, 2)}×{round(d, 2)} m；產品 {pr and pr['product']}")
            continue
        if bb is None:
            res(f"GF.{fid}.{f['id']}.BOUNDS", f"{f['label']} 位於藍圖範圍內", "INCONCLUSIVE", "物件無幾何"); continue
        ok = inside(bb, f["rect"])
        res(f"GF.{fid}.{f['id']}.BOUNDS", f"{f['label']} 位於藍圖範圍內", "PASS" if ok else "FAIL",
            f"bbox {fmt(bb[:2] + bb[3:5])} ／ rect {f['rect']}")
        okz = bb[5] <= ceil - 0.01 and bb[2] >= Z - 0.001
        res(f"GF.{fid}.{f['id']}.HEIGHT", f"{f['label']} 介於樓板與天花之間", "PASS" if okz else "FAIL",
            f"z {round(bb[2] - Z, 3)}…{round(bb[5] - Z, 3)} m／天花 {FT[t]['ceiling_z']} m")
    # 2. meeting chairs at anchors stay inside the meeting room
    rooms = {r["id"]: r for r in L["rooms"]}
    for o in [o for o in bpy.data.objects if o.get("floor_id") == fid and o.get("golden_part") == "seat_at_anchor"]:
        bb = world_bbox(o); rr = rooms.get("MEETING")
        ok = rr is not None and any(inside(bb, rc) for rc in rr["rects"])
        res(f"GF.{fid}.{o.name}.ROOM", "會議椅位於會議室內", "PASS" if ok else "FAIL", f"bbox {fmt(bb[:2] + bb[3:5])}")
    # 3. decor: in its room, flat on the wall
    for d in L.get("decor", []):
        o = gob.get(d["id"])
        if o is None: res(f"GF.{fid}.{d['id']}.EXISTS", "壁面裝飾", "FAIL", "找不到"); continue
        bb = world_bbox(o)
        okz = abs(bb[2] - Z - d["z"][0]) < TOL and abs(bb[5] - Z - d["z"][1]) < TOL
        res(f"GF.{fid}.{d['id']}.BOUNDS", "壁面裝飾位置與高度", "PASS" if inside(bb, d["rect"]) and okz else "FAIL",
            f"bbox {fmt(bb)}")
    # 4. windows are not blocked: no golden furniture geometry inside the window's view zone (0.8 m deep in front of the
    #    glass, above sill + 0.35 m — a faucet or lamp below that is fine; full-height glazing (sill < 0.3): above 1.5 m)
    meshes = [(f, gob[f["id"]]) for f in L["furniture"] if gob.get(f["id"]) is not None and gob[f["id"]].type == "MESH"]
    for w in L["walls"]:
        for op in w["openings"]:
            if op["type"] != "window": continue
            wx0, wy0, wx1, wy1 = w["rect"]; a, b = op["rough"]; a += 0.05; b -= 0.05
            zmin = Z + (1.5 if op["sill"] < 0.3 else op["sill"] + 0.35); zmax = Z + op["head"]
            block = []
            for f, o in meshes:
                mw = o.matrix_world
                for v in o.data.vertices:
                    p = mw @ v.co
                    if not (zmin < p.z < zmax): continue
                    if w["axis"] == "x": hit = a < p.x < b and min(abs(p.y - wy0), abs(p.y - wy1)) < 0.8
                    else: hit = a < p.y < b and min(abs(p.x - wx0), abs(p.x - wx1)) < 0.8
                    if hit: block.append(f["id"]); break
            res(f"GF.{fid}.{op['id']}.VIEW", f"窗 {op['id']} 未被家具遮擋", "FAIL" if block else "PASS",
                f"窗台 {op['sill']} m；檢查高度 {round(zmin - Z, 2)}–{op['head']} m；遮擋：{block or '無'}")
    # 5. graybox proxies hidden, golden visible
    prox = [c for c in bpy.data.collections if c.name == f"PROXY_FURNITURE|{fid}"]
    res(f"GF.{fid}.PROXY_HIDDEN", "Graybox 家具占位已隱藏", "PASS" if prox and prox[0].hide_render else "FAIL")
    # 6. lights: inside the floor volume, colour temperature recorded
    lights = [o for o in bpy.data.objects if o.type == "LIGHT" and o.get("floor_id") == fid]
    bad = [o.name for o in lights if not (Z < o.location.z < ceil + 0.01)]
    res(f"GF.{fid}.LIGHTS", "燈具位於樓層內且有色溫", "PASS" if lights and not bad and all("kelvin" in o for o in lights) else "FAIL",
        f"{len(lights)} 盞；超出：{bad[:5]}")

# 7. materials: no empty slot on golden meshes, every image texture resolves
empty = [o.name for o in bpy.data.objects if o.type == "MESH" and o.get("golden_part") and
         (not o.material_slots or any(s.material is None for s in o.material_slots))]
res("GF.MAT.SLOTS", "Golden 網格皆有材質", "PASS" if not empty else "FAIL", f"缺材質：{empty[:8]}")
used = {n.image for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
miss = [i.name for i in used if i.source == "FILE" and i.filepath and not os.path.exists(bpy.path.abspath(i.filepath, library=i.library))]
res("GF.MAT.TEXTURES", "材質使用的貼圖檔皆存在", "PASS" if not miss else "FAIL", f"缺檔：{miss[:8]}")
res("GF.SUBSTITUTIONS", "替代資產已記錄", "PASS", "；".join(REP["substitutions"]) or "無")

summary = dict(total=len(R), passed=sum(r["status"] == "PASS" for r in R), fails=[r for r in R if r["status"] == "FAIL"],
               other=[r for r in R if r["status"] not in ("PASS", "FAIL")])
json.dump(dict(summary={k: (v if not isinstance(v, list) else len(v)) for k, v in summary.items()}, results=R),
          open(os.path.join(ROOT, "validation", "golden_results.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print({k: (v if k != "fails" else [(f["id"], f["detail"]) for f in v]) for k, v in summary.items() if k != "other"},
      "other", len(summary["other"]))
