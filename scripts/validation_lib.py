"""AI Green Tower V3.1 — shared validation helpers (run inside Blender; numpy from Blender's Python).

All measurements come from the actual Blender graybox geometry (triangles of the built objects), rasterised on a
5 cm grid aligned to the 0.05 m design module. Raster is conservative: a cell touched by geometry is occupied, so a
measured clear width is never larger than the real one.
"""
import bpy, json, math, os
from collections import deque
import numpy as np

ROOT = r"C:\video\素材\ai-office-building"
BPD = os.path.join(ROOT, "blueprints")
def load(n):
    with open(os.path.join(BPD, n), encoding="utf-8") as fh: return json.load(fh)
BB = load("BuildingBlueprint.json"); CORE = load("VerticalCoreBlueprint.json"); LAY = load("FloorLayouts.json")["layouts"]
NAV = load("NavigationSpec.json"); STAIRS = load("StaircaseSpec.json")["per_floor_type"]
STACK = BB["graybox_stack"]; SLAB = BB["walls_m"]["slab"]
CELL = 0.05; BODY = (0.05, 2.10); RADII = [0.28, 0.35, 0.40]
DOMAIN = (-9.6, -9.8, 11.8, 7.4)                  # body + front terraces + east terrace
STATUS = ("PASS", "FAIL", "BLOCKED", "NOT TESTED", "INCONCLUSIVE")

class Grid:
    def __init__(s, r=DOMAIN):
        s.x0, s.y0 = r[0], r[1]
        s.nx = int(round((r[2] - r[0])/CELL)); s.ny = int(round((r[3] - r[1])/CELL))
    def ij(s, x, y): return int(math.floor((x - s.x0)/CELL)), int(math.floor((y - s.y0)/CELL))
    def xy(s, i, j): return s.x0 + (i + 0.5)*CELL, s.y0 + (j + 0.5)*CELL
    def empty(s, dt=bool): return np.zeros((s.nx, s.ny), dtype=dt)
    def cover(s, m, r, val=True):
        """Cells touched by rect (conservative, used for obstacles)."""
        i0 = int(math.floor((r[0] - s.x0)/CELL + 1e-3)); i1 = int(math.ceil((r[2] - s.x0)/CELL - 1e-3))
        j0 = int(math.floor((r[1] - s.y0)/CELL + 1e-3)); j1 = int(math.ceil((r[3] - s.y0)/CELL - 1e-3))
        m[max(0, i0):min(s.nx, i1), max(0, j0):min(s.ny, j1)] = val
    def inner(s, m, r, val=True):
        """Cells whose centre lies inside rect (used for zones / areas)."""
        i0 = int(math.ceil((r[0] - s.x0)/CELL - 0.5)); i1 = int(math.floor((r[2] - s.x0)/CELL - 0.5))
        j0 = int(math.ceil((r[1] - s.y0)/CELL - 0.5)); j1 = int(math.floor((r[3] - s.y0)/CELL - 0.5))
        m[max(0, i0):min(s.nx, i1 + 1), max(0, j0):min(s.ny, j1 + 1)] = val

G = Grid()

def mesh_world(o):
    me = o.data; n = len(me.vertices)
    if n == 0: return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64)
    co = np.empty(n*3, dtype=np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
    W = np.array(o.matrix_world, dtype=np.float64); P = co @ W[:3, :3].T + W[:3, 3]
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles)*3, dtype=np.int64); me.loop_triangles.foreach_get("vertices", t)
    return P, t.reshape(-1, 3)

_MC = {}
def mesh_cached(o):
    if o.name not in _MC: _MC[o.name] = mesh_world(o)
    return _MC[o.name]

def raster_tris(mask, P, T, zlo, zhi, grid=G):
    """Footprint (bbox per triangle, edge-exact on the 5 cm module) of triangles intersecting [zlo, zhi]."""
    if len(T) == 0: return
    tri = P[T]; tz = tri[:, :, 2]
    keep = (tz.max(1) > zlo + 1e-6) & (tz.min(1) < zhi - 1e-6)
    if not keep.any(): return
    tri = tri[keep]
    i0 = np.floor((tri[:, :, 0].min(1) - grid.x0)/CELL + 1e-3).astype(int); i1 = np.ceil((tri[:, :, 0].max(1) - grid.x0)/CELL - 1e-3).astype(int)
    j0 = np.floor((tri[:, :, 1].min(1) - grid.y0)/CELL + 1e-3).astype(int); j1 = np.ceil((tri[:, :, 1].max(1) - grid.y0)/CELL - 1e-3).astype(int)
    # a zero-thickness face lying exactly on a cell boundary marks no cell (its closed box marks the real cells)
    i0 = i0.clip(0, grid.nx); i1 = i1.clip(0, grid.nx); j0 = j0.clip(0, grid.ny); j1 = j1.clip(0, grid.ny)
    for a, b, c, d in zip(i0, i1, j0, j1): mask[a:b, c:d] = True

SLICE_DZ = (0.0613, 0.4013, 0.8013, 1.2013, 1.6013, 2.0813)   # odd offsets: never coincide with a vertex height

def slice_segments(P, T, zl):
    """Cross-section of a mesh with the plane z = zl → (n, 2, 2) XY segments."""
    tri = P[T]; z = tri[:, :, 2]
    m = (z.min(1) < zl) & (z.max(1) > zl)
    if not m.any(): return np.zeros((0, 2, 2))
    tri = tri[m]; segs = []
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        za, zb = tri[:, a, 2], tri[:, b, 2]
        cr = (za - zl)*(zb - zl) < 0
        t = np.where(cr, (zl - za)/np.where(cr, zb - za, 1.0), 0.0)
        p = tri[:, a, :2] + (tri[:, b, :2] - tri[:, a, :2])*t[:, None]
        pts.append((cr, p))
    out = []
    for k in range(len(tri)):
        q = [p[k] for cr, p in pts if cr[k]]
        if len(q) == 2: out.append(q)
    return np.array(out) if out else np.zeros((0, 2, 2))

def fill_section(mask, S, grid=G):
    """Even-odd fill of a closed cross-section (cells whose centre is inside) + conservative marking of cells
    whose interior an edge crosses (edges lying exactly on a 5 cm cell boundary mark nothing extra)."""
    if len(S) == 0: return
    y0s, y1s = S[:, 0, 1], S[:, 1, 1]
    lo, hi = np.minimum(y0s, y1s), np.maximum(y0s, y1s)
    jl = np.ceil((lo - grid.y0)/CELL - 0.5).astype(int); jh = np.ceil((hi - grid.y0)/CELL - 0.5).astype(int) - 1   # rows with lo <= yc < hi
    rows = {}
    for k in np.nonzero(jh >= jl)[0]:
        (xa, ya), (xb, yb) = S[k]
        for j in range(max(0, jl[k]), min(grid.ny - 1, jh[k]) + 1):
            yc = grid.y0 + (j + 0.5)*CELL
            rows.setdefault(j, []).append(xa + (xb - xa)*(yc - ya)/(yb - ya))
    for j, xs in rows.items():
        xs.sort()
        for a, b in zip(xs[0::2], xs[1::2]):
            i0 = int(math.ceil((a - grid.x0)/CELL - 0.5)); i1 = int(math.floor((b - grid.x0)/CELL - 0.5))
            if i1 >= i0: mask[max(0, i0):min(grid.nx, i1 + 1), j] = True
    i0 = np.floor((S[:, :, 0].min(1) - grid.x0)/CELL + 1e-3).astype(int); i1 = np.ceil((S[:, :, 0].max(1) - grid.x0)/CELL - 1e-3).astype(int)
    j0 = np.floor((S[:, :, 1].min(1) - grid.y0)/CELL + 1e-3).astype(int); j1 = np.ceil((S[:, :, 1].max(1) - grid.y0)/CELL - 1e-3).astype(int)
    for a, b, c, d in zip(i0.clip(0, grid.nx), i1.clip(0, grid.nx), j0.clip(0, grid.ny), j1.clip(0, grid.ny)):
        if b > a and d > c: mask[a:b, c:d] = True

_ISL = {}
def islands(key, T, n):
    """Split triangles into vertex-connected islands (each built box / cylinder / rail is one closed solid)."""
    if key in _ISL: return _ISL[key]
    par = list(range(n))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in T:
        ra, rb, rc = find(a), find(b), find(c)
        par[rb] = ra; par[find(rc)] = ra
    roots = np.array([find(v) for v in T[:, 0]])
    out = [T[roots == r] for r in np.unique(roots)]
    _ISL[key] = out; return out

def raster_solid(mask, P, T, Z, levels=SLICE_DZ, grid=G, key=None):
    """Occupancy of closed solids inside the body band of a floor at level Z, from real cross-sections (per island)."""
    if len(P) == 0: return
    for Ti in (islands(key, T, len(P)) if key else [T]):
        zz = P[Ti][:, :, 2]; zmin, zmax = zz.min(), zz.max()
        for dz in levels:
            zl = Z + dz
            if zmin < zl < zmax: fill_section(mask, slice_segments(P, Ti, zl), grid)

def collide_objects():
    return [o for o in bpy.data.objects if o.type == "MESH" and o.get("collide") and o.get("category") != "COLLISION"]

def floor_raster(fl, include_humans=True, kinds=None):
    """Occupancy in the body band of floor fl from every colliding object of the whole building + no-floor cells."""
    Z = fl["z"]; occ = G.empty(); walls = G.empty(); furn = G.empty(); hum = G.empty()
    for o in collide_objects():
        cat = o.get("category", "")
        if cat == "PROXY_HUMAN" and not include_humans: continue
        P, T = mesh_cached(o)
        if len(P) == 0 or P[:, 2].max() <= Z + BODY[0] or P[:, 2].min() >= Z + BODY[1]: continue
        m = G.empty(); raster_solid(m, P, T, Z, key=o.name)
        if not m.any(): continue
        occ |= m
        if cat == "PROXY_HUMAN": hum |= m
        elif cat in ("PROXY_FURNITURE",): furn |= m
        else: walls |= m
    sup = support(fl)
    return dict(occ=occ | ~sup, walls=walls | ~sup, furn=furn, hum=hum, support=sup)

def support(fl):
    """Cells with a walkable surface exactly at the floor level (slab / terrace top faces)."""
    Z = fl["z"]; sup = G.empty()
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.get("walkable"): continue
        P, T = mesh_cached(o)
        if len(T) == 0: continue
        tz = P[T][:, :, 2]; top = (np.abs(tz - Z) < 0.005).all(1)
        if top.any(): raster_tris_flat(sup, P, T[top])
    # shrink 1 cell so slab edges at holes stay conservative
    return sup & np.roll(sup, 1, 0) & np.roll(sup, -1, 0) & np.roll(sup, 1, 1) & np.roll(sup, -1, 1)

def raster_tris_flat(mask, P, T, grid=G):
    tri = P[T]
    i0 = np.floor((tri[:, :, 0].min(1) - grid.x0)/CELL + 1e-3).astype(int); i1 = np.ceil((tri[:, :, 0].max(1) - grid.x0)/CELL - 1e-3).astype(int)
    j0 = np.floor((tri[:, :, 1].min(1) - grid.y0)/CELL + 1e-3).astype(int); j1 = np.ceil((tri[:, :, 1].max(1) - grid.y0)/CELL - 1e-3).astype(int)
    for a, b, c, d in zip(i0.clip(0, grid.nx), i1.clip(0, grid.nx), j0.clip(0, grid.ny), j1.clip(0, grid.ny)): mask[a:b, c:d] = True

def clear_run(occ, x, y, axis):
    i, j = G.ij(x, y)
    if not (0 <= i < G.nx and 0 <= j < G.ny) or occ[i, j]: return 0.0, None
    if axis == "x":
        a = i
        while a - 1 >= 0 and not occ[a - 1, j]: a -= 1
        b = i
        while b + 1 < G.nx and not occ[b + 1, j]: b += 1
        return (b - a + 1)*CELL, [round(G.x0 + a*CELL, 3), round(G.x0 + (b + 1)*CELL, 3)]
    a = j
    while a - 1 >= 0 and not occ[i, a - 1]: a -= 1
    b = j
    while b + 1 < G.ny and not occ[i, b + 1]: b += 1
    return (b - a + 1)*CELL, [round(G.y0 + a*CELL, 3), round(G.y0 + (b + 1)*CELL, 3)]

def min_run(occ, axis, fixed, span):
    """Run along `axis` through coordinate `fixed`, sampled across `span` on the other axis (cell centres)."""
    worst = (1e9, None, None)
    s0, s1 = span
    v = s0
    vals = [s0] if abs(s1 - s0) < 1e-9 else list(np.arange(s0, s1 + 1e-9, CELL))
    for v in vals:
        x, y = (fixed, v) if axis == "x" else (v, fixed)
        r, ext = clear_run(occ, x, y, axis)
        if r < worst[0]: worst = (round(r, 3), [round(x, 3), round(y, 3)], ext)
    return worst

def dist_field(occ, R_cells=40):
    nx, ny = occ.shape; INF = 1e6
    g = np.where(occ, 0.0, INF)
    for i in range(1, nx): g[i] = np.minimum(g[i], g[i - 1] + 1)
    for i in range(nx - 2, -1, -1): g[i] = np.minimum(g[i], g[i + 1] + 1)
    g2 = g*g; D = g2.copy()
    for dk in range(1, R_cells + 1):
        D[:, dk:] = np.minimum(D[:, dk:], g2[:, :-dk] + dk*dk)
        D[:, :-dk] = np.minimum(D[:, :-dk], g2[:, dk:] + dk*dk)
    return np.sqrt(D)

def bfs(free, start, parents=False):
    dist = np.full(free.shape, -1, dtype=np.int32); par = np.full(free.shape + (2,), -1, dtype=np.int32) if parents else None
    q = deque([start]); dist[start] = 0; nx, ny = free.shape
    while q:
        i, j = q.popleft(); d = dist[i, j] + 1
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < nx and 0 <= b < ny and free[a, b] and dist[a, b] < 0:
                dist[a, b] = d; q.append((a, b))
                if parents: par[a, b] = (i, j)
    return dist, par

def trace(par, goal):
    pts = []; c = goal
    while c[0] >= 0:
        pts.append(G.xy(*c)); n = tuple(par[c[0], c[1]])
        if n[0] < 0: break
        c = n
    return pts[::-1]

def components(free):
    lab = np.zeros(free.shape, dtype=np.int32); n = 0; nx, ny = free.shape
    idx = np.argwhere(free)
    for (i, j) in idx:
        if lab[i, j]: continue
        n += 1; q = deque([(i, j)]); lab[i, j] = n
        while q:
            a, b = q.popleft()
            for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= c < nx and 0 <= d < ny and free[c, d] and not lab[c, d]:
                    lab[c, d] = n; q.append((c, d))
    return lab, n

def save_png(img, path, scale=2):
    """img (nx, ny, 3|4) float in Blender image orientation (x right, y up)."""
    if img.shape[2] == 3: img = np.concatenate([img, np.ones(img.shape[:2] + (1,), dtype=np.float32)], 2)
    big = np.repeat(np.repeat(img, scale, 0), scale, 1).astype(np.float32)
    nm = "v3_dbg"
    im = bpy.data.images.get(nm) or bpy.data.images.new(nm, big.shape[0], big.shape[1], alpha=True)
    if tuple(im.size) != (big.shape[0], big.shape[1]): im.scale(big.shape[0], big.shape[1])
    im.pixels.foreach_set(np.ascontiguousarray(big.transpose(1, 0, 2)).ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.filepath_raw = path; im.file_format = "PNG"; im.save()

def status(ok, measured=None): return "PASS" if ok else "FAIL"

def write_json(name, obj):
    os.makedirs(os.path.join(ROOT, "validation"), exist_ok=True)
    with open(os.path.join(ROOT, "validation", name), "w", encoding="utf-8") as fh: json.dump(obj, fh, ensure_ascii=False, indent=1, default=float)
