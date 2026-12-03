"""AI Green Tower V3.1 — static navigation validation (run inside Blender; furniture + human proxies present).

Per floor: occupancy in the body band (0.05–2.10 m) → exact distance field → walkable cells for agent radii
0.28 / 0.35 / 0.40 m (+ 0.45 … 0.75 to report the route's clear width). Every required path of NavigationSpec is
tested at every radius; negative paths (units must not connect except through the public hall) are tested with the
hall blocked; cross-floor routes are composed from per-floor results + core geometry results.
Creates NAV_WALKABLE meshes (r = 0.35 m) and nav-debug PNGs; writes validation/navigation_results.json.
Runtime (dynamic multi-agent) tests are a separate phase → reported as NOT TESTED.
"""
import bpy, math, os, json
import numpy as np

exec(open(os.path.join(r"C:\video\素材\ai-office-building\scripts", "validation_lib.py"), encoding="utf-8").read(), globals())
EXTRA = [0.45, 0.50, 0.60, 0.75]
TOL = 0.75                     # an anchor is reached when a walkable cell lies within 0.75 m (seat / sofa front)

def anchors_of(t):
    """Approach rule: an anchor is reached when the body centre (radius r) comes within  base + r  of it.
    base = 0.45 m for an anchor outside its furniture (chair / standing spot); for an anchor inside the furniture
    footprint (bed, treadmill …) base = distance to the nearest footprint edge + 0.15 m; a sofa seat is entered by side-stepping
    along the 0.4–0.6 m knee zone, so base = half the sofa length + 0.15 m."""
    A = {k: dict(pos=v, base=0.45) for k, v in CORE["anchors"].items()}
    for f in LAY[t]["furniture"]:
        x0, y0, x1, y1 = f["rect"]
        for a in f["anchors"]:
            x, y = a["pos"]; inside = x0 < x < x1 and y0 < y < y1
            base = (min(x - x0, x1 - x, y - y0, y1 - y) + 0.15) if inside else 0.45
            if inside and a["type"] == "ANCHOR_SOFA":          # seat reached from the end of the sofa (side-step past the knee zone)
                base = max(x1 - x0, y1 - y0)/2 + 0.15
            A[a["id"]] = dict(pos=a["pos"], base=round(base, 3), type=a["type"], interaction=a["interaction"])
    for k, v in LAY[t].get("points", {}).items(): A[k] = dict(pos=v, base=0.45)
    return A

def target_cells(t, name, r=0.35):
    """Boolean mask of cells that count as 'at' the target for body radius r."""
    m = G.empty()
    A = anchors_of(t)
    if name in A:
        x, y = A[name]["pos"]; tol = A[name]["base"] + r
        i0, j0 = G.ij(x - tol, y - tol); i1, j1 = G.ij(x + tol, y + tol)
        ii, jj = np.mgrid[max(0, i0):min(G.nx, i1 + 1), max(0, j0):min(G.ny, j1 + 1)]
        cx = G.x0 + (ii + 0.5)*CELL; cy = G.y0 + (jj + 0.5)*CELL
        m[ii, jj] = np.hypot(cx - x, cy - y) <= tol
        return m, (x, y)
    room = next((r for r in LAY[t]["rooms"] if r["id"] == name), None)
    if room:
        for rc in room["rects"]: G.inner(m, rc)
        rc = max(room["rects"], key=lambda r: (r[2] - r[0])*(r[3] - r[1]))
        return m, ((rc[0] + rc[2])/2, (rc[1] + rc[3])/2)
    raise KeyError(name)

def walk_masks(occ):
    D = dist_field(occ, R_cells=20)*CELL - CELL/2
    masks = {}
    for r in RADII + EXTRA:
        free = D >= r - 1e-6
        lab, n = components(free)
        masks[r] = (free, lab)
    return D, masks

def test_floor(fl, img=True):
    t = fl["type"]; L = LAY[t]
    ras = floor_raster(fl)
    D, masks = walk_masks(ras["occ"])
    out = dict(floor=fl["label"], stable_id=fl["stable_id"], type=t, paths=[], negative=[], polylines={})
    free35, lab35 = masks[0.35]
    starts_done = {}
    for (name, a, b) in L["paths"]:
        rec = dict(name=name, frm=a, to=b, by_radius={})
        best = 0.0
        for r in RADII + EXTRA:
            free, lab = masks[r]
            ma, pa = target_cells(t, a, r); mb, pb = target_cells(t, b, r)
            la = set(np.unique(lab[ma & free])) - {0}; lb = set(np.unique(lab[mb & free])) - {0}
            ok = bool(la & lb)
            if r in RADII: rec["by_radius"][str(r)] = "PASS" if ok else "FAIL"
            if ok: best = max(best, r)
        rec["route_clear_width_m"] = round(2*best, 2) if best else 0.0
        rec["status"] = "PASS" if all(v == "PASS" for v in rec["by_radius"].values()) else "FAIL"
        out["paths"].append(rec)
        # polyline at r = 0.35 (BFS from the start cell nearest the start point)
        if rec["by_radius"].get("0.35") == "PASS":
            ma, pa = target_cells(t, a, 0.35); mb, pb = target_cells(t, b, 0.35)
            shared = (set(np.unique(lab35[ma & free35])) & set(np.unique(lab35[mb & free35]))) - {0}
            cand = np.argwhere(ma & free35 & np.isin(lab35, list(shared)))   # start inside the component that reaches the goal
            si = tuple(cand[np.argmin(np.hypot(G.x0 + (cand[:, 0] + 0.5)*CELL - pa[0], G.y0 + (cand[:, 1] + 0.5)*CELL - pa[1]))])
            if si not in starts_done: starts_done[si] = bfs(free35, si, parents=True)
            dist, par = starts_done[si]
            tc = np.argwhere(mb & (dist >= 0))
            gi = tuple(tc[np.argmin(np.hypot(G.x0 + (tc[:, 0] + 0.5)*CELL - pb[0], G.y0 + (tc[:, 1] + 0.5)*CELL - pb[1]))])
            pts = trace(par, gi)
            out["polylines"][name] = [[round(x, 2), round(y, 2)] for (x, y) in pts[::4] + [pts[-1]]]
            rec["length_m"] = round(len(pts)*CELL, 1)
    for (name, a, b, mode) in L.get("negative_paths", []):
        occ = ras["occ"].copy()
        hall = next(r for r in L["rooms"] if r["id"] == "HALL")
        for rc in hall["rects"]: G.cover(occ, rc)
        free = (dist_field(occ, 20)*CELL - CELL/2) >= 0.28
        lab, _ = components(free)
        ma, _ = target_cells(t, a); mb, _ = target_cells(t, b)
        conn = bool((set(np.unique(lab[ma & free])) - {0}) & (set(np.unique(lab[mb & free])) - {0}))
        out["negative"].append(dict(name=name, mode=mode, connected_without_hall=conn, status="PASS" if not conn else "FAIL",
                                    note="公共走廊封閉後，兩戶（含露台）不可互通"))
    # every interaction anchor of the floor reachable from lift A exit (r = 0.28 / 0.35)
    out["anchors"] = []
    ma0, _ = target_cells(t, "ELEVATOR_A_EXIT")
    for aid, a in anchors_of(t).items():
        if "type" not in a: continue
        rr = {}
        for r in (0.28, 0.35, 0.40):
            free, lab = masks[r]; mb, _ = target_cells(t, aid, r); ma0, _ = target_cells(t, "ELEVATOR_A_EXIT", r)
            rr[str(r)] = "PASS" if (set(np.unique(lab[ma0 & free])) - {0}) & (set(np.unique(lab[mb & free])) - {0}) else "FAIL"
        out["anchors"].append(dict(id=aid, type=a["type"], interaction=a["interaction"], by_radius=rr,
                                   status="PASS" if all(v == "PASS" for v in rr.values()) else "FAIL"))
    # core connectivity on this floor (r = 0.35): lift A / lift B exits, stair exit, stair landing
    core = {}
    for k in ("ELEVATOR_A_EXIT", "ELEVATOR_B_EXIT", "STAIR_EXIT", "STAIR_LANDING"):
        m, _ = target_cells(t, k); core[k] = set(np.unique(lab35[m & free35])) - {0}
    base = core["ELEVATOR_A_EXIT"]
    out["core_connected"] = {k: bool(v & base) for k, v in core.items()}
    # walkable area statistics
    inside = G.empty(); G.inner(inside, BB["body"]["inner"])
    out["walkable_m2_r035"] = round(float((free35 & inside).sum())*CELL*CELL, 1)
    if img: debug_image(fl, ras, masks, out)
    nav_mesh(fl, free35)
    return out

def nav_mesh(fl, free):
    name = f"{fl['stable_id']}.NAV_WALKABLE"
    old = bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old)
    verts, faces = [], []; z = fl["z"] + 0.02
    for i in range(G.nx):
        col = free[i]; j = 0
        while j < G.ny:
            if col[j]:
                k = j
                while k + 1 < G.ny and col[k + 1]: k += 1
                x0 = G.x0 + i*CELL; y0 = G.y0 + j*CELL; y1 = G.y0 + (k + 1)*CELL
                o = len(verts); verts += [(x0, y0, z), (x0 + CELL, y0, z), (x0 + CELL, y1, z), (x0, y1, z)]; faces.append((o, o + 1, o + 2, o + 3))
                j = k + 1
            else: j += 1
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    m = bpy.data.materials.get("GB_walkable")
    if m: me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    c = bpy.data.collections.get(f"NAV_WALKABLE|{fl['stable_id']}")
    if c is None:
        c = bpy.data.collections.new(f"NAV_WALKABLE|{fl['stable_id']}"); bpy.data.collections["NAV_WALKABLE"].children.link(c)
    c.objects.link(ob); ob["floor_id"] = fl["stable_id"]; ob["category"] = "NAV_WALKABLE"; ob["agent_radius"] = 0.35; ob["collide"] = False

def debug_image(fl, ras, masks, out):
    img = np.ones((G.nx, G.ny, 3), dtype=np.float32)*0.97
    f28, _ = masks[0.28]; f35, _ = masks[0.35]; f40, _ = masks[0.40]
    img[f28] = (0.80, 0.93, 0.80); img[f35] = (0.62, 0.88, 0.64); img[f40] = (0.45, 0.80, 0.50)
    img[~ras["support"]] = (1.0, 1.0, 1.0)
    img[ras["walls"] & ras["support"]] = (0.20, 0.22, 0.25)
    img[ras["furn"]] = (0.33, 0.52, 0.80)
    img[ras["hum"]] = (0.95, 0.55, 0.15)
    for pts in out["polylines"].values():
        for (x, y) in pts:
            i, j = G.ij(x, y)
            img[max(0, i - 1):i + 2, max(0, j - 1):j + 2] = (0.85, 0.15, 0.55)
    save_png(img, os.path.join(ROOT, "renders", "phase2", "nav", f"{fl['label']}_nav_debug.png"), scale=3)

def cross_floor(per, geo, clr):
    st = {r["id"]: r["status"] for k, v in geo.items() if isinstance(v, list) for r in v}
    cl = {r["id"]: r["status"] for r in clr["checks"]}
    P = {(p["floor"]): {x["name"]: x for x in p["paths"]} for p in per}
    def path_ok(label, name):
        x = P[label].get(name); return bool(x and x["status"] == "PASS")
    labels = [f["label"] for f in STACK]; types = {f["label"]: f["type"] for f in STACK}
    lift_ok = {k: all(cl.get(f"{L}.C.LIFT_{k}_DOOR") == "PASS" and next(p for p in per if p["floor"] == L)["core_connected"][f"ELEVATOR_{k}_EXIT"]
                      for L in labels) and st.get(f"CORE.SHAFT_{k}") == "PASS" for k in "AB"}
    stair_ok = all(st.get(f"STAIR.CONT.{L}") == "PASS" and st.get(f"STAIR.HEAD.{L}") == "PASS" for L in labels[:-1]) and \
               all(next(p for p in per if p["floor"] == L)["core_connected"]["STAIR_EXIT"] and
                   next(p for p in per if p["floor"] == L)["core_connected"]["STAIR_LANDING"] for L in labels)
    offs = [L for L in labels if types[L] == "OFFICE"]; res_ = [L for L in labels if types[L] == "RES"]
    seat = "電梯→DSK.N1"
    R = []
    def add(name, ok, how): R.append(dict(name=name, status="PASS" if ok else "FAIL", composed_from=how))
    add("1F 至任一辦公樓層", path_ok("1F", "入口→電梯A") and lift_ok["A"] and all(path_ok(o, seat) for o in offs),
        "1F 入口→電梯A ＋ 電梯A 各層服務 ＋ 各辦公層 電梯→座位")
    add("辦公室A 至辦公室B", len(offs) >= 2 and path_ok(offs[0], seat) and path_ok(offs[1], seat) and lift_ok["A"], f"{offs[0]} 座位↔電梯 ＋ {offs[1]} 電梯↔座位")
    add("辦公室 至娛樂中心", path_ok(offs[0], seat) and path_ok("2F", "電梯→咖啡吧") and lift_ok["A"], "辦公層 座位↔電梯 ＋ 2F 電梯→咖啡吧")
    add("辦公室 至私人住宅", path_ok(offs[0], seat) and all(path_ok(r, "電梯→A戶") and path_ok(r, "電梯→B戶") for r in res_), "辦公層 座位↔電梯 ＋ 住宅層 電梯→A/B戶")
    add("私人住宅 至屋頂", all(path_ok(r, "電梯→A戶") for r in res_) and path_ok("RF", "電梯A→花園") and lift_ok["A"], "住宅層 A戶↔電梯 ＋ RF 電梯→花園")
    add("屋頂 至一樓出口", path_ok("RF", "電梯A→花園") and path_ok("1F", "入口→電梯A") and path_ok("RF", "樓梯→花園") and stair_ok,
        "RF 花園↔電梯／樓梯 ＋ 1F 電梯↔入口；樓梯逐層連續")
    add("透過電梯A 抵達所有樓層", lift_ok["A"], "每層電梯A門淨寬 1.2 m ＋ 出口區連通公共走廊 ＋ 井道自底坑至屋頂淨空")
    add("透過電梯B 抵達所有樓層", lift_ok["B"], "每層電梯B門淨寬 1.2 m ＋ 出口區連通公共走廊 ＋ 井道淨空")
    add("透過樓梯逐層抵達所有樓層", stair_ok, "每段樓梯抵達上一層標高、頭部淨高 ≥ 2.2 m、每層樓梯門→樓梯平台連通")
    return R

def run(floors=None, img=True):
    per = []
    for fl in STACK:
        if floors and fl["label"] not in floors: continue
        per.append(test_floor(fl, img))
    geo = json.load(open(os.path.join(ROOT, "validation", "geometry_results.json"), encoding="utf-8"))
    clr = json.load(open(os.path.join(ROOT, "validation", "clearance_results.json"), encoding="utf-8"))
    res = dict(agent_radii=RADII, floors=per, cross_floor=cross_floor(per, geo, clr) if not floors else [],
               runtime=dict(status="NOT TESTED", note="多人動態行為、電梯排隊與避讓屬 Phase 6（Runtime），本階段只做靜態路徑"))
    write_json("navigation_results.json", res)
    allp = [p for f in per for p in f["paths"]] + [n for f in per for n in f["negative"]] + res["cross_floor"] + [a for f in per for a in f["anchors"]]
    return dict(total=len(allp), passed=sum(p["status"] == "PASS" for p in allp),
                fails=[(f["floor"], p["name"], p.get("by_radius"), p.get("route_clear_width_m")) for f in per for p in f["paths"] if p["status"] != "PASS"]
                + [(n["name"], n["status"]) for f in per for n in f["negative"] if n["status"] != "PASS"]
                + [(c["name"]) for c in res["cross_floor"] if c["status"] != "PASS"]
                + [(f["floor"], a["id"], a["by_radius"]) for f in per for a in f["anchors"] if a["status"] != "PASS"],
                core=[(f["floor"], f["core_connected"]) for f in per if not all(f["core_connected"].values())])

if __name__ == "__main__":
    print(run())
