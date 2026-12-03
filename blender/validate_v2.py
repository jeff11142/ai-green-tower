# 無柱化＋植栽自動驗證（在 Blender 內、建模完成後執行）
#   以「實際幾何」為準：讀取樓層群組內所有網格三角形＋植栽 Collection Instance 的實際頂點，
#   在 5 cm 網格上做佔據柵格（身高範圍 0.05–2.10 m），量測淨寬、做 BFS 可達性，並檢查：
#     室內柱數量 / 結構突出完成面 / 植栽碰撞 / 葉下淨高 / 浮空或穿透 / 模組一致性
# 產出：validation/*.json、renders/phase1/F{k}_circulation_analysis.png（報告文字由 write_reports 產生）
import bpy, json, math, os
from collections import deque
import numpy as np
from mathutils import Matrix, Vector

ROOT = r"C:\video\素材\ai-office-building"
REC = json.load(open(os.path.join(ROOT, "blueprints", "_build_records.json"), encoding="utf-8"))
CELL = 0.05
BODY = (0.05, 2.05)              # occupied band above finished floor (door heads at 2.10 m)
HEAD = 2.10                      # minimum head clearance under foliage over circulation
AGENT_R = 0.30                   # walking agent radius for reachability (0.6 m wide body)
NF = 8
def zf(k): return 0.0 if k == 1 else 7.0 + (k - 2)*4.0
SLAB_T = 0.5
def S(k):
    x1 = 18.0 if k <= 3 else 18.0 - (k - 3)*2.0
    y0 = -12.0 if k <= 5 else -12.0 + (k - 5)*1.5
    return (-18.0, y0, x1, 12.0)
def G(k):
    if k == 1: return (-16.0, -9.5, 16.0, 11.0)
    x0, y0, x1, y1 = S(k); return (x0 + 0.8, y0 + 2.0, x1 - 2.0, y1 - 0.8)

PASSABLE_MATS = {"door_red", "door_blue", "door_handle"}   # open door leaves (and their handles) swing out of the way

def mesh_world(o, M=None):
    me = o.data
    n = len(me.vertices)
    if n == 0: return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    co = np.empty(n*3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
    W = np.array(M if M is not None else o.matrix_world, dtype=np.float64)
    P = co @ W[:3, :3].T + W[:3, 3]
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles)*3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", t)
    return P, t.reshape(-1, 3)

class Grid:
    def __init__(s, r, pad=0.6):
        s.x0, s.y0 = r[0] - pad, r[1] - pad
        s.nx = int(math.ceil((r[2] - r[0] + 2*pad)/CELL)); s.ny = int(math.ceil((r[3] - r[1] + 2*pad)/CELL))
    def ij(s, x, y): return int((x - s.x0)/CELL), int((y - s.y0)/CELL)
    def xy(s, i, j): return s.x0 + (i + 0.5)*CELL, s.y0 + (j + 0.5)*CELL
    def empty(s, dt=bool): return np.zeros((s.nx, s.ny), dtype=dt)
    def rect(s, m, r, val=True):
        i0, j0 = s.ij(r[0], r[1]); i1, j1 = s.ij(r[2] - 1e-6, r[3] - 1e-6)
        m[max(0, i0):min(s.nx, i1 + 1), max(0, j0):min(s.ny, j1 + 1)] = val

def raster_tris(grid, mask, P, T, zlo, zhi):
    """Conservative raster of the XY footprint of every triangle that intersects [zlo, zhi]."""
    if len(T) == 0: return
    tz = P[T][:, :, 2]
    keep = (tz.max(1) >= zlo) & (tz.min(1) <= zhi)
    if not keep.any(): return
    tri = P[T[keep]]
    bx0 = np.floor((tri[:, :, 0].min(1) - grid.x0)/CELL).astype(int); bx1 = np.floor((tri[:, :, 0].max(1) - grid.x0)/CELL).astype(int)
    by0 = np.floor((tri[:, :, 1].min(1) - grid.y0)/CELL).astype(int); by1 = np.floor((tri[:, :, 1].max(1) - grid.y0)/CELL).astype(int)
    bx0 = bx0.clip(0, grid.nx - 1); bx1 = bx1.clip(0, grid.nx - 1); by0 = by0.clip(0, grid.ny - 1); by1 = by1.clip(0, grid.ny - 1)
    small = ((bx1 - bx0) <= 1) & ((by1 - by0) <= 1)
    for di in (0, 1):
        for dj in (0, 1):
            ii = np.minimum(bx0[small] + di, bx1[small]); jj = np.minimum(by0[small] + dj, by1[small])
            mask[ii, jj] = True
    for a, b, c, d in zip(bx0[~small], bx1[~small], by0[~small], by1[~small]):
        mask[a:b + 1, c:d + 1] = True

def dilate(m, r_cells):
    out = m.copy()
    for di in range(-r_cells, r_cells + 1):
        for dj in range(-r_cells, r_cells + 1):
            if di*di + dj*dj > r_cells*r_cells: continue
            sh = np.zeros_like(m)
            sx = slice(max(0, di), m.shape[0] + min(0, di)); dx = slice(max(0, -di), m.shape[0] + min(0, -di))
            sy = slice(max(0, dj), m.shape[1] + min(0, dj)); dy = slice(max(0, -dj), m.shape[1] + min(0, -dj))
            sh[sx, sy] = m[dx, dy]
            out |= sh
    return out

def bfs(free, start):
    dist = np.full(free.shape, -1, dtype=np.int32)
    q = deque([start]); dist[start] = 0
    nx, ny = free.shape
    while q:
        i, j = q.popleft(); d = dist[i, j] + 1
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= b < ny and free[a, b] and dist[a, b] < 0:
                dist[a, b] = d; q.append((a, b))
    return dist

def components(mask):
    lab = np.zeros(mask.shape, dtype=np.int32); n = 0
    for (i, j) in zip(*np.nonzero(mask)):
        if lab[i, j]: continue
        n += 1; q = deque([(i, j)]); lab[i, j] = n
        while q:
            a, b = q.popleft()
            for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1), (a + 1, b + 1), (a - 1, b - 1), (a + 1, b - 1), (a - 1, b + 1)):
                if 0 <= c < mask.shape[0] and 0 <= d < mask.shape[1] and mask[c, d] and not lab[c, d]:
                    lab[c, d] = n; q.append((c, d))
    return lab, n

def clear_run(occ, grid, x, y, axis):
    """Length (m) of the free run through (x, y) along axis 'x' or 'y'."""
    i, j = grid.ij(x, y)
    if occ[i, j]: return 0.0
    if axis == "x":
        a = i
        while a - 1 >= 0 and not occ[a - 1, j]: a -= 1
        b = i
        while b + 1 < grid.nx and not occ[b + 1, j]: b += 1
    else:
        a = j
        while a - 1 >= 0 and not occ[i, a - 1]: a -= 1
        b = j
        while b + 1 < grid.ny and not occ[i, b + 1]: b += 1
    return (b - a + 1)*CELL

def min_run(occ, grid, axis, fixed, span, step=0.05):
    """Minimum clear run along `axis`; samples sweep the OTHER coordinate over span at fixed value of the run axis."""
    worst = (1e9, None)
    v = span[0]
    while v <= span[1] + 1e-9:
        x, y = (fixed, v) if axis == "x" else (v, fixed)
        r = clear_run(occ, grid, x, y, axis)
        if r < worst[0]: worst = (r, (round(x, 2), round(y, 2)))
        v += step
    return worst

# ------------------------------------------------------------------ geometry collection
def floor_objects(k):
    out = []
    for gname in (f"F{k}",):
        e = bpy.data.objects.get(gname)
        if not e: continue
        for o in e.children:
            if o.type == "MESH": out.append(o)
    return out

def veg_parts(e):
    """World-space vertex arrays for every mesh inside a vegetation instance empty (nested instances expanded)."""
    parts = []
    def walk(col, M):
        for o in col.objects:
            Mo = M @ o.matrix_basis
            if o.instance_type == "COLLECTION" and o.instance_collection: walk(o.instance_collection, Mo)
            elif o.type == "MESH": parts.append((o, Mo))
    walk(e.instance_collection, e.matrix_world)
    return parts

_VCACHE = {}
def veg_points(e, cap=60000):
    pts = []
    for o, M in veg_parts(e):
        me = o.data
        co = _VCACHE.get(me.name)
        if co is None:
            n = len(me.vertices)
            co = np.empty(n*3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            if n > cap: co = co[:: n//cap + 1]
            co = co.astype(np.float64); _VCACHE[me.name] = co
        W = np.array(M, dtype=np.float64)
        pts.append(co @ W[:3, :3].T + W[:3, 3])
    return np.concatenate(pts) if pts else np.zeros((0, 3))

# ------------------------------------------------------------------ distance field / route width
def dist_field(occ, R_cells=80):
    """Euclidean distance (cells) from every cell to the nearest occupied cell, exact up to R_cells."""
    nx, ny = occ.shape; INF = 1e6
    g = np.where(occ, 0.0, INF)
    for i in range(1, nx): g[i] = np.minimum(g[i], g[i - 1] + 1)
    for i in range(nx - 2, -1, -1): g[i] = np.minimum(g[i], g[i + 1] + 1)
    g2 = g*g; D = g2.copy()
    for dk in range(1, R_cells + 1):
        D[:, dk:] = np.minimum(D[:, dk:], g2[:, :-dk] + dk*dk)
        D[:, :-dk] = np.minimum(D[:, :-dk], g2[:, dk:] + dk*dk)
    return np.sqrt(D)

def route_width(D, grid, start, goal):
    """Widest body (m) that can travel from start to goal: binary search on the clearance radius."""
    si, sj = grid.ij(*start); gi, gj = grid.ij(*goal)
    def ok(r):
        free = (D*CELL - CELL/2) >= r
        if not free[si, sj]: return False
        d = bfs(free, (si, sj))
        R = 4
        return bool((d[max(0, gi - R):gi + R + 1, max(0, gj - R):gj + R + 1] >= 0).any())
    lo, hi = 0.0, 3.0
    if not ok(0.05): return 0.0
    for _ in range(9):
        mid = (lo + hi)/2
        if ok(mid): lo = mid
        else: hi = mid
    return round(2*lo, 2)

# ------------------------------------------------------------------ shared rasterisation
def raster_floor(k, r):
    zt = zf(k) + 0.03
    ztop = 6.5 if k == 1 else (zf(k + 1) if k < NF else 35.0) - SLAB_T
    grid = Grid(r)
    occ = grid.empty(); tall = grid.empty()
    for o in floor_objects(k):
        mat = o.name.split("_", 1)[1] if "_" in o.name else ""
        if mat in PASSABLE_MATS: continue
        P, T = mesh_world(o)
        if len(T) == 0: continue
        raster_tris(grid, occ, P, T, zt + BODY[0], zt + BODY[1])
        tz = P[T][:, :, 2]
        tl = (tz.min(1) <= zt + 0.15) & (tz.max(1) >= zt + 2.6)
        if tl.any(): raster_tris(grid, tall, P, T[tl], zt, ztop)
    inside = grid.empty(); grid.rect(inside, r)
    occ |= ~inside
    plants = []; plant_mask = grid.empty()
    for e in [o for o in bpy.data.objects if o.name.startswith(f"VEG_F{k}_")]:
        P = veg_points(e)
        if len(P) == 0: continue
        x, y = e.location.x, e.location.y
        indoor = r[0] < x < r[2] and r[1] < y < r[3]
        band = P[(P[:, 2] >= zt + BODY[0]) & (P[:, 2] <= zt + HEAD)] if indoor else P[(P[:, 2] >= zf(k)) & (P[:, 2] <= ztop)]
        m = grid.empty()
        ii = ((band[:, 0] - grid.x0)/CELL).astype(int); jj = ((band[:, 1] - grid.y0)/CELL).astype(int)
        okk = (ii >= 0) & (ii < grid.nx) & (jj >= 0) & (jj < grid.ny)
        m[ii[okk], jj[okk]] = True
        wall = abs(e.rotation_euler.y) > 0.1
        plants.append(dict(name=e.name, product=e.get("veg_product"), x=round(x, 2), y=round(y, 2), indoor=bool(indoor),
                           wall_mounted=bool(wall), z_base=round(float(P[:, 2].min()), 3), z_top=round(float(P[:, 2].max()), 3),
                           loc_z=round(e.location.z, 3), floor_level=round(zt, 3),
                           footprint=[round(float(P[:, 0].min()), 2), round(float(P[:, 1].min()), 2),
                                      round(float(P[:, 0].max()), 2), round(float(P[:, 1].max()), 2)], mask=m))
        if indoor: plant_mask |= m
    return dict(k=k, zt=zt, ztop=ztop, r=r, grid=grid, occ=occ, tall=tall, inside=inside, plants=plants,
                plant_mask=plant_mask, struct_occ=occ.copy(), occ_all=occ | plant_mask)

def support_z(objs, x, y, z_from):
    """Highest surface of the given mesh objects directly below (x, y, z_from)."""
    best = None
    for o in objs:
        Mi = o.matrix_world.inverted()
        org = Mi @ Vector((x, y, z_from)); d = (Mi.to_3x3() @ Vector((0, 0, -1))).normalized()
        hit, loc, nrm, idx = o.ray_cast(org, d)
        if hit:
            wz = (o.matrix_world @ loc).z
            if wz <= z_from and (best is None or wz > best): best = wz
    return best

def plant_checks(F, zone, support_objs):
    grid, inside, struct_occ, r, ztop = F["grid"], F["inside"], F["struct_occ"], F["r"], F["ztop"]
    wallmask = struct_occ & inside
    out = []
    for p in F["plants"]:
        m = p.pop("mask")
        issues = []
        if p["indoor"]:
            if (m & zone).sum() > 4: issues.append(f"侵入動線／門前淨空區 {(m & zone).sum()*CELL*CELL:.2f} m²")
            if not p["wall_mounted"]:
                hit = (m & wallmask).sum()
                if hit > 6: issues.append(f"與牆面／家具重疊 {hit*CELL*CELL:.2f} m²")
            if p["z_top"] > ztop - 0.15: issues.append(f"頂端距樓板不足（{ztop - p['z_top']:.2f} m）")
        if p["wall_mounted"]:
            # attached: a wall surface must exist within 0.15 m behind (+x of) the stem base
            i, j = grid.ij(p["x"], p["y"])
            if not struct_occ[i:i + 4, j].any(): issues.append("壁掛植栽未貼附牆面")
            p["support_z"] = None
        else:
            sz = support_z(support_objs, p["x"], p["y"], p["loc_z"] + 0.6) if not p["indoor"] else F["zt"]
            p["support_z"] = None if sz is None else round(sz, 3)
            if sz is None: issues.append("下方無支撐面")
            else:
                if p["z_base"] < sz - 0.12: issues.append(f"穿透支撐面 {sz - p['z_base']:.3f} m")
                if p["z_base"] > sz + 0.05: issues.append(f"浮空 {p['z_base'] - sz:.3f} m")
        if not p["indoor"]:
            fx0, fy0, fx1, fy1 = p["footprint"]
            if overlaps_rect((fx0, fy0, fx1, fy1), (r[0] + 0.05, r[1] + 0.05, r[2] - 0.05, r[3] - 0.05)):
                issues.append("戶外植栽樹冠穿入帷幕線")
        p["issues"] = issues; p["ok"] = not issues
        out.append(p)
    return out

def column_checks(F):
    k, grid, tall, r = F["k"], F["grid"], F["tall"], F["r"]
    CX0, CY0, CX1, CY1 = REC["core"]
    core_g = grid.empty(); grid.rect(core_g, (CX0 - 0.15, CY0 - 0.15, CX1 + 0.15, CY1 + 0.15))
    inner = grid.empty(); grid.rect(inner, (r[0] + 0.2, r[1] + 0.2, r[2] - 0.2, r[3] - 0.2))
    lab, n = components(tall & inner & ~core_g)
    cols = []
    for c in range(1, n + 1):
        cells = np.argwhere(lab == c)
        w = (cells[:, 0].max() - cells[:, 0].min() + 1)*CELL; h = (cells[:, 1].max() - cells[:, 1].min() + 1)*CELL
        if w <= 1.2 and h <= 1.2 and len(cells)*CELL*CELL <= 1.0 and max(w, h)/min(w, h) <= 2.0:
            cols.append(dict(at=[round(v, 2) for v in grid.xy(*cells.mean(0).astype(int))], size=[round(w, 2), round(h, 2)]))
    struct_inside = [s for s in REC["struct"] if s["floor"] == f"F{k}" and s["kind"] == "facade_column"
                     and s["bbox"][0] < r[2] - 0.01 and s["bbox"][2] > r[0] + 0.01 and s["bbox"][1] < r[3] - 0.01 and s["bbox"][3] > r[1] + 0.01]
    core_rec = [s for s in REC["struct"] if s["floor"] == f"F{k}" and s["kind"] == "core_shear_walls"]
    protrude = [s for s in core_rec if s["bbox"][:4] != [round(v, 3) for v in REC["core"]]]
    beams = [s for s in REC["struct"] if s["kind"] == "transfer_band_beam" and s["floor"] == f"F{k + 1}"]
    below = [b for b in beams if b["bbox"][4] < F["ztop"] - 1e-6]
    return dict(interior_columns_geometry=cols, interior_columns_struct=len(struct_inside), core_protrusion=len(protrude),
                transfer_beams=len(beams), beams_below_soffit=len(below))

def common_checks(k, add, zone, grid):
    for d in REC["doors"]:
        if d["floor"] != f"F{k}": continue
        add(f"門 ({d['x']:.1f}, {d['y']:.1f}) {('玻璃' if d['kind'] == 'glass' else '實牆')}", 1.2, (d["opening_m"] - d["leaf_t"], (d["x"], d["y"])),
            "開口淨寬（扣門扇厚）", "door")
        h = d["opening_m"]/2 + 0.1
        grid.rect(zone, (d["x"] - (h if d["axis"] == "x" else 1.3), d["y"] - (1.3 if d["axis"] == "x" else h),
                         d["x"] + (h if d["axis"] == "x" else 1.3), d["y"] + (1.3 if d["axis"] == "x" else h)))
    for s in REC["struct"]:
        if s["kind"] == "stair" and s["floor"] == f"F{k}":
            add("樓梯梯段淨寬", 1.8, (s["flight_width_m"], None), "核心筒西半部", "stair")
            add("樓梯平台深度", 2.0, (s["landing_depth_m"], None), "樓層平台／中間平台", "stair")

def reach_targets(F, targets, start=(0.0, -0.8)):
    grid = F["grid"]
    free = ~dilate(F["occ_all"], int(round(AGENT_R/CELL)))
    dist = bfs(free, grid.ij(*start))
    out = []
    for name, (x, y), rect in targets:
        i, j = grid.ij(x, y); rad = (math.hypot(rect[2] - rect[0], rect[3] - rect[1])/2) if rect else 1.6
        R = int(rad/CELL); best = None
        for a in range(max(0, i - R), min(grid.nx, i + R + 1)):
            for b in range(max(0, j - R), min(grid.ny, j + R + 1)):
                if free[a, b] and dist[a, b] >= 0:
                    if rect:
                        px, py_ = grid.xy(a, b)
                        if not (rect[0] < px < rect[2] and rect[1] < py_ < rect[3]): continue
                    dd = (a - i)**2 + (b - j)**2
                    if best is None or dd < best[0]: best = (dd, a, b)
        if best: out.append(dict(target=name, ok=True, path_m=round(dist[best[1], best[2]]*CELL, 1), at=[round(v, 2) for v in grid.xy(best[1], best[2])]))
        else: out.append(dict(target=name, ok=False, path_m=None, at=[x, y]))
    return out, dist, free

def finish(F, checks, reach, dist, free, zone, support_objs):
    res = dict(floor=f"F{F['k']}", finished_floor=round(F["zt"], 3), soffit=round(F["ztop"], 3), clear_height_m=round(F["ztop"] - F["zt"], 3),
               checks=checks, reach=reach, **column_checks(F))
    plants = plant_checks(F, zone, support_objs)
    res["plants"] = plants; res["equal_spacing_runs"] = regular_spacing(plants)
    write_image(F["k"], F["grid"], F["occ"], F["plant_mask"], zone, dist, free, checks)
    return res

def _checker():
    checks = []
    def add(name, need, res, where, kind):
        checks.append(dict(name=name, kind=kind, required_m=need, measured_m=round(res[0], 2), at=res[1], where=where, ok=res[0] + 1e-6 >= need))
    return checks, add

# ------------------------------------------------------------------ office floors (F2–F7)
def validate_office(k):
    r = G(k); F = raster_floor(k, r); grid = F["grid"]; occ_all = F["occ_all"]
    L = REC["layout"][f"F{k}"]; PL = REC["pl"]; CX0, CY0, CX1, CY1 = REC["core"]; LOB = REC["lobby"]
    gx0, gy0, gx1, gy1 = r
    my0 = PL["my0"]; ny0w, ny0e, my1w, my1e = L["ny0w"], L["ny0e"], L["my1w"], L["my1e"]
    has_mgr = "主管辦公室" in L["rooms"]
    checks, add = _checker(); zone = grid.empty()
    add("電梯廳淨深（核心南面 → 第一個障礙）", 4.0, min_run(occ_all, grid, "y", CY0 - 0.3, (CX0 + 0.1, CX1 - 0.1)), "x −3.9…3.9（沿 y 量測）", "lift_lobby")
    grid.rect(zone, (LOB[0], LOB[1], LOB[2], CY0))
    wb = (L["wx0"] + 4.6) if has_mgr else L["wx0"]
    add("公共走廊（西）淨寬", 3.0, min_run(occ_all, grid, "y", (my1w + ny0w)/2, (wb + 0.1, CX0 - 0.65)), f"x {wb:.1f}…{CX0 - 0.6:.1f}", "public_corridor")
    grid.rect(zone, (wb, my1w, CX0 - 0.6, ny0w))
    dmax = max([d["x"] + d["opening_m"]/2 for d in REC["doors"] if d["floor"] == f"F{k}" and d["axis"] == "x"
                and abs(d["y"] - ny0e) < 0.05 and d["x"] > CX1] or [CX1 + 3])
    add("公共走廊（東）淨寬", 3.0, min_run(occ_all, grid, "y", (my1e + ny0e)/2, (CX1 + 0.1, dmax)), f"x {CX1:.1f}…{dmax:.1f}", "public_corridor")
    grid.rect(zone, (CX1, my1e, dmax, ny0e))
    add("電梯廳 → 西側走廊連通道淨寬", 3.0, min_run(occ_all, grid, "x", CX0 - 1.5, (my0 + 0.1, my1w - 0.1)), "x ≈ −5.5", "public_corridor")
    add("電梯廳 → 東側走廊連通道淨寬", 3.0, min_run(occ_all, grid, "x", CX1 + 1.5, (my0 + 0.1, my1e - 0.1)), "x ≈ 5.5", "public_corridor")
    grid.rect(zone, (CX0 - 3.0, my0, CX0, my1w)); grid.rect(zone, (CX1, my0, CX1 + 3.0, my1e))
    xs0 = (gx0 + 8.7) if L["lab"] else (-13.4 if L["huddle"] else gx0 + 0.5)
    if L["window_desks"]:
        add("次要走道（窗邊座位 ↔ 辦公桌島）", 1.8, min_run(occ_all, grid, "y", sum(PL["aisleS"])/2, (xs0, gx1 - 1.2)), "y −8.2…−6.4", "secondary")
        grid.rect(zone, (xs0, PL["aisleS"][0], gx1 - 1.2, PL["aisleS"][1]))
    add("次要走道（辦公桌島北側）", 1.8, min_run(occ_all, grid, "y", sum(PL["aisleN"])/2, (xs0, gx1 - 0.6)), "y −3.2…−1.4", "secondary")
    grid.rect(zone, (xs0, PL["aisleN"][0], gx1 - 0.6, PL["aisleN"][1]))
    pods = L["pods"]
    for a, b in zip(pods, pods[1:]):
        xm = (a + b)/2
        add(f"辦公桌島間走道 x≈{xm:.1f}", 1.8, min_run(occ_all, grid, "x", xm, (PL["py"] - 1.5, PL["py"] + 1.5)), f"x {a + 2.4:.1f}…{b - 2.4:.1f}", "secondary")
    if pods and L["huddle"]:
        xm = (-13.5 + pods[0] - 2.4)/2
        add("小會議室門前走道", 1.8, min_run(occ_all, grid, "x", xm, (PL["py"] - 1.5, -2.3)), "x −13.5…−11.7", "secondary")
    common_checks(k, add, zone, grid)
    targets = [("樓梯門前", (-3.0, CY0 - 0.6), None), ("電梯 L1 門前", (1.05, CY0 - 0.6), None), ("電梯 L2 門前", (2.85, CY0 - 0.6), None),
               ("廁所／設備間門前", (CX1 + 0.6, 4.4), None)]
    for name, rc in L["rooms"].items():
        targets.append((name, ((rc[0] + rc[2])/2, (rc[1] + rc[3])/2), tuple(rc)))
    if L["lounge"]: targets.append(("休憩區", tuple(L["lounge"]), None))
    if L["lab"]:
        targets += [("AI 實驗室機房", (gx0 + 5.0, -3.9), (gx0 + 1.4, -7.0, gx0 + 8.6, -0.8)), ("全息會議桌", (0.0, -3.0), None)]
    for p in pods:
        targets += [(f"桌島 x={p:.1f} 北側座位", (p, PL["py"] + 1.75), None), (f"桌島 x={p:.1f} 南側座位", (p, PL["py"] - 1.75), None)]
    if L["window_desks"]: targets.append(("窗邊座位列", (0.0, PL["aisleS"][0] + 0.3), None))
    reach, dist, free = reach_targets(F, targets)
    return finish(F, checks, reach, dist, free, zone, floor_objects(k))

# ------------------------------------------------------------------ F1 lobby
def validate_lobby():
    r = G(1); F = raster_floor(1, r); grid = F["grid"]; occ_all = F["occ_all"]
    CX0, CY0, CX1, CY1 = REC["core"]; LOB = REC["lobby"]
    checks, add = _checker(); zone = grid.empty()
    D = dist_field(occ_all)
    add("大廳主要動線（入口 → 電梯廳，可通過的最大寬度）", 4.0, (route_width(D, grid, (0.0, -6.2), (0.0, -0.9)), None), "中軸 x −2…2，y −9.5…−2.9", "lobby_main")
    grid.rect(zone, (-2.0, -9.4, 2.0, CY0))
    for sx in (-1, 1):
        add(f"公共入口（自動門，{'西' if sx < 0 else '東'}）", 1.8, min_run(occ_all, grid, "y", -9.45, (sx*2.8, sx*2.8)), "大門 y = −9.5", "entrance")
        grid.rect(zone, (min(sx*1.8, sx*3.8), -9.5, max(sx*1.8, sx*3.8), -7.5))
    add("電梯廳淨深（核心南面 → 第一個障礙）", 4.0, min_run(occ_all, grid, "y", CY0 - 0.3, (CX0 + 0.1, CX1 - 0.1)), "x −3.9…3.9（沿 y 量測）", "lift_lobby")
    grid.rect(zone, (LOB[0], LOB[1], LOB[2], CY0))
    add("公共動線（電梯廳 → 咖啡區）", 3.0, (route_width(D, grid, (0.0, -0.9), (10.5, 2.2)), None), "核心東側", "public_corridor")
    add("公共動線（電梯廳 → 西側景觀梯）", 3.0, (route_width(D, grid, (0.0, -0.9), (-14.6, -1.2)), None), "核心西南", "public_corridor")
    common_checks(1, add, zone, grid)
    targets = [("樓梯門前", (-3.0, CY0 - 0.6), None), ("電梯 L1 門前", (1.05, CY0 - 0.6), None), ("電梯 L2 門前", (2.85, CY0 - 0.6), None),
               ("廁所／設備間門前", (CX1 + 0.6, 4.4), None), ("接待櫃台（訪客側）", (3.0, -4.8), None),
               ("AI 全息導覽", (-6.4, -2.4), None), ("西側等候區", (-9.5, -5.0), (-11.5, -6.6, -7.5, -3.4)),
               ("東側洽談區", (11.4, -4.6), (9.4, -6.2, 13.4, -3.0)), ("咖啡區", (10.5, 6.0), (6.2, 2.5, 15.5, 9.0)),
               ("景觀梯起步", (-14.6, -0.6), None), ("綠牆前", (-5.2, 5.0), None)]
    reach, dist, free = reach_targets(F, targets, start=(0.0, -6.2))
    return finish(F, checks, reach, dist, free, zone, floor_objects(1))

# ------------------------------------------------------------------ F8 sky lounge
def validate_lounge():
    k = NF; r = G(k); F = raster_floor(k, r); grid = F["grid"]; occ_all = F["occ_all"]
    CX0, CY0, CX1, CY1 = REC["core"]; LOB = REC["lobby"]; gx0, gy0, gx1, gy1 = r
    checks, add = _checker(); zone = grid.empty()
    D = dist_field(occ_all)
    add("電梯廳淨深（核心南面 → 第一個障礙）", 4.0, min_run(occ_all, grid, "y", CY0 - 0.3, (CX0 + 0.1, CX1 - 0.1)), "x −3.9…3.9（沿 y 量測）", "lift_lobby")
    grid.rect(zone, (LOB[0], LOB[1], LOB[2], CY0))
    add("公共動線（電梯廳 → 吧台）", 3.0, (route_width(D, grid, (0.0, -0.9), (-11.7, 7.6)), None), "核心西側", "public_corridor")
    add("次要走道（電梯廳 → 核心東側廁所）", 1.8, (route_width(D, grid, (0.0, -0.9), (CX1 + 0.9, 4.4)), None), f"x {CX1:.1f}…{gx1:.1f}", "secondary")
    grid.rect(zone, (CX1, CY0 - 3.0, gx1, 5.4))
    for name, goal in (("交誼區（西南）", (gx0 + 3.6, gy0 + 4.4)), ("交誼區（南）", (gx0 + 9.6, gy0 + 4.4)), ("交誼區（西北）", (-9.6, 2.6))):
        add(f"次要走道（電梯廳 → {name}）", 1.8, (route_width(D, grid, (0.0, -0.9), goal), None), "", "secondary")
    common_checks(k, add, zone, grid)
    targets = [("樓梯門前", (-3.0, CY0 - 0.6), None), ("電梯 L1 門前", (1.05, CY0 - 0.6), None), ("電梯 L2 門前", (2.85, CY0 - 0.6), None),
               ("廁所／設備間門前", (CX1 + 0.6, 4.4), None), ("吧台", (-11.7, 8.0), None),
               ("交誼區（西南）", (gx0 + 3.6, gy0 + 2.4), None), ("交誼區（南）", (gx0 + 9.6, gy0 + 2.4), None), ("交誼區（西北）", (-9.6, 4.6), None)]
    reach, dist, free = reach_targets(F, targets)
    return finish(F, checks, reach, dist, free, zone, floor_objects(k))

# ------------------------------------------------------------------ roof / site (outdoor planting only)
def validate_outdoor(group):
    e0 = bpy.data.objects.get(group)
    support = [o for o in e0.children if o.type == "MESH"] if e0 else []
    out = []
    for e in [o for o in bpy.data.objects if o.name.startswith(f"VEG_{group}_")]:
        P = veg_points(e)
        x, y = e.location.x, e.location.y
        sz = support_z(support, x, y, e.location.z + 0.6)
        zb = float(P[:, 2].min()); issues = []
        if sz is None: issues.append("下方無支撐面")
        else:
            if zb < sz - 0.12: issues.append(f"穿透支撐面 {sz - zb:.3f} m")
            if zb > sz + 0.05: issues.append(f"浮空 {zb - sz:.3f} m")
        out.append(dict(name=e.name, product=e.get("veg_product"), x=round(x, 2), y=round(y, 2), indoor=False, wall_mounted=False,
                        z_base=round(zb, 3), support_z=None if sz is None else round(sz, 3), z_top=round(float(P[:, 2].max()), 3),
                        issues=issues, ok=not issues))
    return dict(floor=group, plants=out, equal_spacing_runs=regular_spacing(out))

# ------------------------------------------------------------------ main check
def overlaps_rect(a, b): return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])

def regular_spacing(plants):
    """Flag runs of >= 4 identical products at identical spacing and identical rotation (copy-paste look)."""
    runs = 0
    byp = {}
    for p in plants: byp.setdefault(p["product"], []).append(p)
    for prod, ps in byp.items():
        if len(ps) < 4: continue
        xs = sorted(ps, key=lambda q: (q["y"], q["x"]))
        d = [round(math.hypot(b["x"] - a["x"], b["y"] - a["y"]), 2) for a, b in zip(xs, xs[1:])]
        same = 1
        for a, b in zip(d, d[1:]):
            same = same + 1 if abs(a - b) < 0.01 else 1
            if same >= 3: runs += 1; break
    return runs

def write_image(k, grid, occ, plant_mask, zone, dist, free, checks):
    img = np.ones((grid.nx, grid.ny, 4), dtype=np.float32)
    img[..., :3] = (0.97, 0.97, 0.95)
    d = dist.astype(np.float32); reach = d >= 0
    if reach.any():
        t = (d/d[reach].max()).clip(0, 1)
        col = np.stack([0.55 + 0.4*t, 0.85 - 0.35*t, 0.95 - 0.55*t], -1)
        img[reach, :3] = col[reach]
    img[zone & ~occ, :3] = img[zone & ~occ, :3]*0.55 + np.array((0.2, 0.75, 0.45))*0.45
    img[occ & ~plant_mask, :3] = (0.22, 0.24, 0.27)
    img[plant_mask, :3] = (0.12, 0.55, 0.18)
    unreachable = ~occ & ~reach & ~free
    big = np.repeat(np.repeat(img, 2, 0), 2, 1)
    im = bpy.data.images.get("circulation") or bpy.data.images.new("circulation", big.shape[0], big.shape[1], alpha=True)
    if im.size[0] != big.shape[0] or im.size[1] != big.shape[1]: im.scale(big.shape[0], big.shape[1])
    im.pixels.foreach_set(np.ascontiguousarray(big.transpose(1, 0, 2)).ravel())
    out = os.path.join(ROOT, "renders", "phase2", f"F{k}_circulation_analysis.png")
    im.filepath_raw = out; im.file_format = "PNG"; im.save()

def module_consistency():
    rows = []
    cores = {s["floor"]: tuple(s["bbox"][:4]) for s in REC["struct"] if s["kind"] == "core_shear_walls"}
    lifts = {}
    for s in REC["struct"]:
        if s["kind"] == "lift_shaft": lifts.setdefault(s["floor"], []).append(tuple(s["bbox"][:4]))
    stairs = {s["floor"]: tuple(s["bbox"][:4]) for s in REC["struct"] if s["kind"] == "stair"}
    rows.append(dict(item="核心筒外框", values=sorted(set(cores.values())), floors=len(cores), ok=len(set(cores.values())) == 1))
    rows.append(dict(item="電梯井位置", values=sorted(set(tuple(v) for v in lifts.values())), floors=len(lifts), ok=len(set(tuple(v) for v in lifts.values())) == 1))
    st = {v[0:1] + v[2:3] for v in stairs.values()}
    rows.append(dict(item="樓梯間（x 範圍）", values=sorted(st), floors=len(stairs), ok=len(st) == 1))
    cols = {}
    for s in REC["struct"]:
        if s["kind"] == "facade_column": cols.setdefault(s["floor"], set()).add((round((s["bbox"][0] + s["bbox"][2])/2, 2), round((s["bbox"][1] + s["bbox"][3])/2, 2)))
    beams = {}
    for s in REC["struct"]:
        if s["kind"] == "transfer_band_beam": beams.setdefault(s["floor"], set()).add(s["side"])
    for kk in range(2, NF + 1):
        a, b = cols.get(f"F{kk - 1}", set()), cols.get(f"F{kk}", set())
        unsupported = [c for c in b if c not in a]
        rows.append(dict(item=f"F{kk} 立面柱承接", values=f"{len(b) - len(unsupported)} 支直接落柱 / {len(unsupported)} 支經轉換扁梁（{','.join(sorted(beams.get(f'F{kk}', set()))) or '—'}）",
                         floors=1, ok=(not unsupported) or bool(beams.get(f"F{kk}")) or kk == 2))
    return rows

def run_all():
    out = dict(floors={}, modules=module_consistency(), outdoor={})
    out["floors"]["F1"] = validate_lobby()
    for k in range(2, NF):
        out["floors"][f"F{k}"] = validate_office(k)
    out["floors"][f"F{NF}"] = validate_lounge()
    for g in ("Roof", "Site"): out["outdoor"][g] = validate_outdoor(g)
    os.makedirs(os.path.join(ROOT, "validation"), exist_ok=True)
    with open(os.path.join(ROOT, "validation", "validation_results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
    lines = []
    for name, f in list(out["floors"].items()) + list(out["outdoor"].items()):
        line = [name]
        if "checks" in f:
            line += ["checks %d/%d" % (sum(c["ok"] for c in f["checks"]), len(f["checks"])),
                     "reach %d/%d" % (sum(r["ok"] for r in f["reach"]), len(f["reach"])),
                     "cols %d/%d" % (len(f["interior_columns_geometry"]), f["interior_columns_struct"])]
        line += ["plants %d/%d" % (sum(p["ok"] for p in f["plants"]), len(f["plants"])), "eqsp %d" % f["equal_spacing_runs"]]
        lines.append(" ".join(line))
        for c in f.get("checks", []):
            if not c["ok"]: lines.append("  FAIL %s %s %s" % (c["name"], c["measured_m"], c["at"]))
        for r in f.get("reach", []):
            if not r["ok"]: lines.append("  UNREACH " + r["target"])
        bad = [p for p in f["plants"] if not p["ok"]]
        for p in bad[:8]: lines.append("  PLANT %s %s %s %s" % (p["name"], p["x"], p["y"], p["issues"]))
        if len(bad) > 8: lines.append("  ... plants failing %d" % len(bad))
    for m in out["modules"]:
        if not m["ok"]: lines.append("MOD FAIL " + m["item"])
    return out, "\n".join(lines)

if __name__ == "__main__":
    print(run_all()[1])
