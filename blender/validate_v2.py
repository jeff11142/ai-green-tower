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

def veg_points(e, cap=60000):
    pts = []
    for o, M in veg_parts(e):
        me = o.data; n = len(me.vertices)
        co = np.empty(n*3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        if n > cap: co = co[:: n//cap + 1]
        W = np.array(M, dtype=np.float64)
        pts.append(co.astype(np.float64) @ W[:3, :3].T + W[:3, 3])
    return np.concatenate(pts) if pts else np.zeros((0, 3))

# ------------------------------------------------------------------ main check
def validate_floor(k):
    zt = zf(k) + 0.03                       # finished floor level
    ztop = zf(k + 1) - SLAB_T               # soffit
    r = G(k); grid = Grid(r)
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
    occ |= ~inside                                         # outside the glass line is not floor
    # ---- vegetation
    plants = []; plant_mask = grid.empty(); veg_ids = grid.empty(np.int32)
    vegs = [o for o in bpy.data.objects if o.name.startswith(f"VEG_F{k}_")]
    for idx, e in enumerate(vegs, 1):
        P = veg_points(e)
        if len(P) == 0: continue
        x, y = e.location.x, e.location.y
        indoor = r[0] < x < r[2] and r[1] < y < r[3]
        band = P[(P[:, 2] >= zt + BODY[0]) & (P[:, 2] <= zt + HEAD)] if indoor else P[(P[:, 2] >= zf(k)) & (P[:, 2] <= ztop)]
        m = grid.empty()
        ii = ((band[:, 0] - grid.x0)/CELL).astype(int); jj = ((band[:, 1] - grid.y0)/CELL).astype(int)
        ok = (ii >= 0) & (ii < grid.nx) & (jj >= 0) & (jj < grid.ny)
        m[ii[ok], jj[ok]] = True
        info = dict(name=e.name, product=e.get("veg_product"), x=round(x, 2), y=round(y, 2), indoor=bool(indoor),
                    z_base=round(float(P[:, 2].min()), 3), z_top=round(float(P[:, 2].max()), 3),
                    floor_level=round(zt if indoor else float(e.location.z), 3),
                    footprint=[round(float(P[:, 0].min()), 2), round(float(P[:, 1].min()), 2),
                               round(float(P[:, 0].max()), 2), round(float(P[:, 1].max()), 2)])
        if indoor:
            plant_mask |= m; veg_ids[m] = idx
        info["mask"] = m
        plants.append(info)
    struct_occ = occ.copy()                                # walls/furniture/core without plants
    occ_all = occ | plant_mask
    # ---- required clear zones (plan lines recorded by the build)
    PL = REC["pl"]; CX0, CY0, CX1, CY1 = REC["core"]; LOB = REC["lobby"]
    gx0, gy0, gx1, gy1 = r
    checks = []
    def add(name, need, res, where, kind):
        checks.append(dict(name=name, kind=kind, required_m=need, measured_m=round(res[0], 2), at=res[1],
                           where=where, ok=res[0] + 1e-6 >= need))
    add("電梯廳淨深（核心南面 → 第一個障礙）", 4.0,
        min_run(occ_all, grid, "y", CY0 - 0.3, (CX0 + 0.1, CX1 - 0.1)), "x −3.9…3.9（沿 y 量測）", "lift_lobby")
    # lift lobby depth measured from the core face: free run along y must reach from the core face
    W_band = (gx0 + 4.6 if (CX0 - gx0) >= 9.5 else gx0)
    ym = (PL["my1"] + PL["ny0"])/2
    add("公共走廊（西）淨寬", 3.0, min_run(occ_all, grid, "y", ym, (W_band + 0.1, CX0 - 0.65)), f"x {W_band:.1f}…{CX0 - 0.6:.1f}", "public_corridor")
    door_x_max = max([d["x"] + d["opening_m"]/2 for d in REC["doors"] if d["floor"] == f"F{k}" and d["axis"] == "x"
                      and abs(d["y"] - PL["ny0"]) < 0.05 and d["x"] > CX1] or [CX1 + 3])
    add("公共走廊（東）淨寬", 3.0, min_run(occ_all, grid, "y", ym, (CX1 + 0.1, door_x_max)), f"x {CX1:.1f}…{door_x_max:.1f}", "public_corridor")
    add("電梯廳 → 西側走廊連通道淨寬", 3.0, min_run(occ_all, grid, "x", CX0 - 1.5, (PL["my0"] + 0.1, PL["my1"] - 0.1)), "x ≈ −5.5", "public_corridor")
    add("電梯廳 → 東側走廊連通道淨寬", 3.0, min_run(occ_all, grid, "x", CX1 + 1.5, (PL["my0"] + 0.1, PL["my1"] - 0.1)), "x ≈ 5.5", "public_corridor")
    if gy0 <= -9.5:
        add("次要走道（窗邊座位 ↔ 辦公桌島）", 1.8, min_run(occ_all, grid, "y", sum(PL["aisleS"])/2, (-13.4, gx1 - 1.2)), "y −8.2…−6.4", "secondary")
    add("次要走道（辦公桌島北側）", 1.8, min_run(occ_all, grid, "y", sum(PL["aisleN"])/2, (-13.4, gx1 - 0.6)), "y −3.2…−1.4", "secondary")
    pods = [p for p in PL["pods"] if p - 2.4 >= gx0 + 0.3 and p + 2.4 <= gx1 - 0.3]
    for a, b in zip(pods, pods[1:]):
        xm = (a + 2.4 + b - 2.4)/2
        add(f"辦公桌島間走道 x≈{xm:.1f}", 1.8, min_run(occ_all, grid, "x", xm, (PL["py"] - 1.5, PL["py"] + 1.5)), f"x {a + 2.4:.1f}…{b - 2.4:.1f}", "secondary")
    if pods:
        xm = (-13.5 + pods[0] - 2.4)/2
        add("小會議室門前走道", 1.8, min_run(occ_all, grid, "x", xm, (PL["py"] - 1.5, -2.3)), "x −13.5…−11.7", "secondary")
    # doors
    for d in REC["doors"]:
        if d["floor"] != f"F{k}": continue
        clear = d["opening_m"] - d["leaf_t"] - (0.0 if d["kind"] == "glass" else 0.0)
        need = 1.2
        add(f"門 ({d['x']:.1f}, {d['y']:.1f}) {('玻璃' if d['kind'] == 'glass' else '實牆')}", need, (clear, (d["x"], d["y"])), "開口淨寬（扣門扇厚）",
            "door_service" if d["opening_m"] < 1.2 else "door")
    for s in REC["struct"]:
        if s["kind"] == "stair" and s["floor"] == f"F{k}":
            add("樓梯梯段淨寬", 1.8, (s["flight_width_m"], None), "核心筒西半部", "stair")
            add("樓梯平台深度", 2.0, (s["landing_depth_m"], None), "樓層平台／中間平台", "stair")
    # ---- reachability
    walk_occ = dilate(occ_all, int(round(AGENT_R/CELL)))
    free = ~walk_occ
    si, sj = grid.ij(0.0, -0.8)
    dist = bfs(free, (si, sj))
    def nearest_free(x, y, rect=None, rad=1.6):
        i, j = grid.ij(x, y); R = int(rad/CELL); best = None
        for a in range(max(0, i - R), min(grid.nx, i + R + 1)):
            for b in range(max(0, j - R), min(grid.ny, j + R + 1)):
                if free[a, b] and dist[a, b] >= 0:
                    if rect:
                        px, py_ = grid.xy(a, b)
                        if not (rect[0] < px < rect[2] and rect[1] < py_ < rect[3]): continue
                    dd = (a - i)**2 + (b - j)**2
                    if best is None or dd < best[0]: best = (dd, a, b)
        return best
    ny0 = PL["ny0"]
    targets = [("樓梯門前", (-3.0, CY0 - 0.6), None), ("電梯 L1 門前", (1.05, CY0 - 0.6), None), ("電梯 L2 門前", (2.85, CY0 - 0.6), None),
               ("廁所／設備間門前", (CX1 + 0.6, 4.4), None)]
    if (CX0 - gx0) >= 9.5:
        targets += [("主管辦公室", (gx0 + 2.3, (PL["my1"] + gy1)/2), (gx0, PL["my1"], gx0 + 4.6, gy1)),
                    ("西北會議室", ((gx0 + 4.6 + CX0)/2, (ny0 + gy1)/2), (gx0 + 4.6, ny0, CX0, gy1))]
    targets += [("東北茶水間／影印室", ((CX1 + gx1)/2, (ny0 + gy1)/2), (CX1, ny0, gx1, gy1)),
                ("休憩區", (-10.5, (PL["my0"] + PL["my1"])/2), None),
                ("東側玻璃會議室", ((CX1 + 3.0 + min(gx1 - 0.3, CX1 + 10.0))/2, (PL["my0"] + PL["my1"])/2), (CX1 + 3.0, PL["my0"], gx1, PL["my1"])),
                ("西南小會議室", ((gx0 - 13.5)/2, (gy0 - 2.2)/2), (gx0, gy0, -13.5, -2.2))]
    for p in pods:
        targets += [(f"桌島 x={p:.1f} 北側座位", (p, PL["py"] + 1.75), None), (f"桌島 x={p:.1f} 南側座位", (p, PL["py"] - 1.75), None)]
    if gy0 <= -9.5: targets += [("窗邊座位列", (0.0, PL["aisleS"][0] + 0.3), None)]
    reach = []
    targets = [(n, (x, y), rect) for n, (x, y), rect in targets]
    for name, (x, y), rect in targets:
        nf = nearest_free(x, y, rect, rad=(math.hypot(rect[2] - rect[0], rect[3] - rect[1])/2 if rect else 1.6))
        if nf:
            _, a, b = nf; reach.append(dict(target=name, ok=True, path_m=round(dist[a, b]*CELL, 1), at=[round(v, 2) for v in grid.xy(a, b)]))
        else:
            reach.append(dict(target=name, ok=False, path_m=None, at=[x, y]))
    # ---- interior columns (geometry-based detector, independent of how they were modelled)
    core_g = grid.empty(); grid.rect(core_g, (CX0 - 0.15, CY0 - 0.15, CX1 + 0.15, CY1 + 0.15))
    inner = grid.empty(); grid.rect(inner, (r[0] + 0.2, r[1] + 0.2, r[2] - 0.2, r[3] - 0.2))
    lab, n = components(tall & inner & ~core_g)
    cols = []
    for c in range(1, n + 1):
        cells = np.argwhere(lab == c)
        w = (cells[:, 0].max() - cells[:, 0].min() + 1)*CELL; h = (cells[:, 1].max() - cells[:, 1].min() + 1)*CELL
        if w <= 1.2 and h <= 1.2 and len(cells)*CELL*CELL <= 1.0 and max(w, h)/min(w, h) <= 2.0:   # wall stubs are elongated
            cols.append(dict(at=[round(v, 2) for v in grid.xy(*cells.mean(0).astype(int))], size=[round(w, 2), round(h, 2)]))
    struct_inside = [s for s in REC["struct"] if s["floor"] == f"F{k}" and s["kind"] == "facade_column"
                     and s["bbox"][0] < r[2] - 0.01 and s["bbox"][2] > r[0] + 0.01 and s["bbox"][1] < r[3] - 0.01 and s["bbox"][3] > r[1] + 0.01]
    core_rec = [s for s in REC["struct"] if s["floor"] == f"F{k}" and s["kind"] == "core_shear_walls"]
    protrude = [s for s in core_rec if s["bbox"][:4] != [round(v, 3) for v in REC["core"]]]
    beams = [s for s in REC["struct"] if s["kind"] == "transfer_band_beam" and s["floor"] == f"F{k + 1}"]
    beam_below_soffit = [b for b in beams if b["bbox"][4] < ztop - 1e-6]
    # ---- vegetation checks
    zone = grid.empty()
    grid.rect(zone, (LOB[0], LOB[1], LOB[2], CY0))
    if (CX0 - gx0) >= 9.5: grid.rect(zone, (gx0 + 4.6, PL["my1"], CX0 - 0.6, ny0))
    grid.rect(zone, (CX1, PL["my1"], door_x_max, ny0))
    grid.rect(zone, (CX0 - 3.0, PL["my0"], CX0, PL["my1"])); grid.rect(zone, (CX1, PL["my0"], CX1 + 3.0, PL["my1"]))
    if gy0 <= -9.5: grid.rect(zone, (-13.5, PL["aisleS"][0], gx1 - 1.2, PL["aisleS"][1]))
    grid.rect(zone, (-13.5, PL["aisleN"][0], gx1 - 0.6, PL["aisleN"][1]))
    for d in REC["doors"]:
        if d["floor"] != f"F{k}": continue
        h = d["opening_m"]/2 + 0.1
        grid.rect(zone, (d["x"] - (h if d["axis"] == "x" else 1.3), d["y"] - (1.3 if d["axis"] == "x" else h),
                         d["x"] + (h if d["axis"] == "x" else 1.3), d["y"] + (1.3 if d["axis"] == "x" else h)))
    vres = []
    for p in plants:
        m = p.pop("mask")
        issues = []
        if p["indoor"]:
            if (m & zone).sum() > 4: issues.append(f"侵入動線／門前淨空區 {(m & zone).sum()*CELL*CELL:.2f} m²")
            hit = (m & dilate(struct_occ & inside, 0)).sum()
            if hit > 6: issues.append(f"與牆面／家具重疊 {hit*CELL*CELL:.2f} m²")
            # foliage above circulation must leave 2.1 m head clearance (checked by the 0.05–2.10 band above)
        if p["z_base"] < p["floor_level"] - 0.02: issues.append(f"穿透地坪 {p['floor_level'] - p['z_base']:.3f} m")
        if p["z_base"] > p["floor_level"] + 0.05: issues.append(f"浮空 {p['z_base'] - p['floor_level']:.3f} m")
        if p["indoor"] and p["z_top"] > ztop - 0.15: issues.append(f"頂端距樓板不足（{ztop - p['z_top']:.2f} m）")
        if not p["indoor"]:
            fx0, fy0, fx1, fy1 = p["footprint"]
            if overlaps_rect((fx0, fy0, fx1, fy1), (r[0] + 0.05, r[1] + 0.05, r[2] - 0.05, r[3] - 0.05)):
                issues.append("戶外植栽樹冠穿入帷幕線")
        p["issues"] = issues; p["ok"] = not issues
        vres.append(p)
    spacing = regular_spacing(plants)
    res = dict(floor=f"F{k}", finished_floor=round(zt, 3), soffit=round(ztop, 3), clear_height_m=round(ztop - zt, 3),
               checks=checks, reach=reach, interior_columns_geometry=cols, interior_columns_struct=len(struct_inside),
               core_protrusion=len(protrude), transfer_beams=len(beams), beams_below_soffit=len(beam_below_soffit),
               plants=vres, equal_spacing_runs=spacing)
    write_image(k, grid, occ, plant_mask, zone, dist, free, checks)
    return res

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
    out = os.path.join(ROOT, "renders", "phase1", f"F{k}_circulation_analysis.png")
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

if __name__ == "__main__":
    out = dict(floors={}, modules=module_consistency())
    for k in (4,):
        out["floors"][f"F{k}"] = validate_floor(k)
    os.makedirs(os.path.join(ROOT, "validation"), exist_ok=True)
    with open(os.path.join(ROOT, "validation", "phase1_validation.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, default=str)
    f = out["floors"]["F4"]
    print("checks", sum(c["ok"] for c in f["checks"]), "/", len(f["checks"]),
          "reach", sum(r["ok"] for r in f["reach"]), "/", len(f["reach"]),
          "cols_geo", len(f["interior_columns_geometry"]), "cols_struct", f["interior_columns_struct"],
          "plants_ok", sum(p["ok"] for p in f["plants"]), "/", len(f["plants"]))
    for c in f["checks"]:
        if not c["ok"]: print("FAIL", c)
    for r in f["reach"]:
        if not r["ok"]: print("UNREACH", r)
    for p in f["plants"]:
        if not p["ok"]: print("PLANT", p["name"], p["issues"])
    for m in out["modules"]:
        print("MOD", m["item"], m["ok"])
