# AI 綠建築辦公大樓 — 程序化建模腳本（在 Blender 內執行）
import bpy, bmesh, math, random
from mathutils import Vector

random.seed(42)
def U(a, b): return a + (b - a) * random.random()

# ------------------------------------------------------------------ reset
def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for d in list(coll):
            try: coll.remove(d)
            except Exception: pass

# ------------------------------------------------------------------ materials
MATS = {}
def mat(name, color, rough=0.5, metal=0.0, alpha=1.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = es
    m.diffuse_color = (*color, alpha)
    if alpha < 1:
        try: m.surface_render_method = 'BLENDED'
        except Exception: m.blend_method = 'BLEND'
        m.use_backface_culling = False
    MATS[name] = m
    return m

def make_materials():
    mat("concrete", (0.80, 0.79, 0.76), 0.65)
    mat("concrete_dark", (0.42, 0.42, 0.41), 0.7)
    mat("wood", (0.50, 0.31, 0.16), 0.55)
    mat("wood_light", (0.72, 0.55, 0.36), 0.5)
    mat("glass", (0.55, 0.72, 0.78), 0.05, 0.0, alpha=0.28)
    mat("frame", (0.13, 0.14, 0.15), 0.35, 0.8)
    mat("metal", (0.70, 0.71, 0.72), 0.25, 1.0)
    mat("grass", (0.22, 0.42, 0.12), 0.9)
    mat("leaf1", (0.12, 0.33, 0.08), 0.75)
    mat("leaf2", (0.24, 0.47, 0.12), 0.75)
    mat("leaf3", (0.36, 0.55, 0.16), 0.75)
    mat("flower", (0.85, 0.45, 0.55), 0.7)
    mat("bark", (0.26, 0.18, 0.11), 0.9)
    mat("soil", (0.20, 0.13, 0.08), 0.95)
    mat("paving", (0.62, 0.61, 0.58), 0.8)
    mat("asphalt", (0.10, 0.10, 0.11), 0.9)
    mat("marking", (0.9, 0.9, 0.85), 0.6)
    mat("water", (0.10, 0.28, 0.33), 0.05, 0.0, alpha=0.82)
    mat("stone_floor", (0.86, 0.84, 0.80), 0.25)
    mat("carpet", (0.33, 0.35, 0.36), 0.95)
    mat("wood_floor", (0.62, 0.46, 0.30), 0.45)
    mat("white", (0.92, 0.92, 0.90), 0.35)
    mat("fabric", (0.16, 0.18, 0.20), 0.9)
    mat("fabric_green", (0.30, 0.45, 0.32), 0.9)
    mat("fabric_sand", (0.78, 0.70, 0.58), 0.9)
    mat("screen", (0.02, 0.05, 0.08), 0.2, emit=(0.25, 0.65, 1.0), es=2.5)
    mat("ai_glow", (0.1, 0.8, 0.9), 0.2, emit=(0.15, 0.95, 1.0), es=6.0)
    mat("ai_green", (0.3, 0.9, 0.5), 0.2, emit=(0.35, 1.0, 0.55), es=4.0)
    mat("solar", (0.05, 0.08, 0.18), 0.15, 0.6)
    mat("rack", (0.06, 0.07, 0.08), 0.4, 0.5)

# ------------------------------------------------------------------ geometry accumulator
_ico = {}
def ico(sub):
    if sub not in _ico:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        _ico[sub] = ([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces])
        bm.free()
    return _ico[sub]

SMOOTH_MATS = {"leaf1", "leaf2", "leaf3", "flower", "ai_glow"}

class Acc:
    def __init__(s): s.d = {}
    def get(s, g, m): return s.d.setdefault((g, m), {"v": [], "f": [], "s": []})
    def add(s, g, m, verts, faces, smooth=False):
        b = s.get(g, m); o = len(b["v"])
        b["v"] += verts
        b["f"] += [tuple(i + o for i in f) for f in faces]
        b["s"] += [smooth] * len(faces)
    def box(s, g, m, x0, y0, z0, x1, y1, z1):
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        s.add(g, m, v, f)
    def rbox(s, g, m, cx, cy, z0, sx, sy, h, rot):
        c, sn = math.cos(rot), math.sin(rot)
        pts = []
        for (px, py) in ((-sx/2,-sy/2),(sx/2,-sy/2),(sx/2,sy/2),(-sx/2,sy/2)):
            pts.append((cx + px*c - py*sn, cy + px*sn + py*c))
        v = [(x, y, z0) for x, y in pts] + [(x, y, z0 + h) for x, y in pts]
        f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        s.add(g, m, v, f)
    def prism(s, g, m, cx, cy, z0, z1, r, n=16, r1=None, smooth=True):
        r1 = r if r1 is None else r1
        ring0 = [(cx + r*math.cos(2*math.pi*i/n), cy + r*math.sin(2*math.pi*i/n), z0) for i in range(n)]
        ring1 = [(cx + r1*math.cos(2*math.pi*i/n), cy + r1*math.sin(2*math.pi*i/n), z1) for i in range(n)]
        side = [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)]
        s.add(g, m, ring0 + ring1, side, smooth)
        s.add(g, m, list(ring0), [tuple(reversed(range(n)))])
        s.add(g, m, list(ring1), [tuple(range(n))])
    def ring(s, g, m, cx, cy, z, R, r, n=32, k=6):
        v = []; f = []
        for i in range(n):
            a = 2*math.pi*i/n
            for j in range(k):
                b = 2*math.pi*j/k
                rr = R + r*math.cos(b)
                v.append((cx + rr*math.cos(a), cy + rr*math.sin(a), z + r*math.sin(b)))
        for i in range(n):
            for j in range(k):
                a = i*k + j; b = i*k + (j+1) % k
                c = ((i+1) % n)*k + (j+1) % k; d = ((i+1) % n)*k + j
                f.append((a, d, c, b))
        s.add(g, m, v, f, True)
    def blob(s, g, m, cx, cy, cz, sx, sy, sz, sub=1, jit=0.12):
        vs, fs = ico(sub)
        v = []
        for (x, y, z) in vs:
            k = 1 + U(-jit, jit)
            v.append((cx + x*sx*k, cy + y*sy*k, cz + z*sz*k))
        s.add(g, m, v, fs, True)
    def build(s, parents):
        out = []
        for (g, m), b in s.d.items():
            me = bpy.data.meshes.new(f"{g}_{m}")
            me.from_pydata(b["v"], [], b["f"])
            me.validate()
            for p, sm in zip(me.polygons, b["s"]):
                p.use_smooth = sm
            uv = me.uv_layers.new(name="UVMap")
            for p in me.polygons:
                nx, ny, nz = (abs(c) for c in p.normal)
                for li in p.loop_indices:
                    co = me.vertices[me.loops[li].vertex_index].co
                    if nz >= nx and nz >= ny: uv.data[li].uv = (co.x, co.y)
                    elif nx >= ny: uv.data[li].uv = (co.y, co.z)
                    else: uv.data[li].uv = (co.x, co.z)
            me.materials.append(MATS[m])
            ob = bpy.data.objects.new(f"{g}_{m}", me)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = parents[g]
            out.append(ob)
        return out

A = Acc()

# ------------------------------------------------------------------ people (exported to JSON for the web viewer)
PEOPLE = []
ACT_DESK = ["專注寫程式", "整理資料報表", "視訊會議中", "撰寫企劃書", "檢查設計稿", "回覆郵件", "調整 AI 提示詞", "審查程式碼"]
def person(g, x, y, z, fx, fy, pose, act, seat=0.52):
    """Blender coords; (fx, fy) = facing direction. Stored in three.js coords (x, z, -y)."""
    yaw = math.atan2(fx, -fy)
    PEOPLE.append({"f": g, "p": [round(x, 3), round(z, 3), round(-y, 3)], "yaw": round(yaw, 3),
                   "pose": pose, "act": act, "seat": seat})
def person_at(g, x, y, z, tx, ty, pose, act, seat=0.52):
    person(g, x, y, z, tx - x, ty - y, pose, act, seat)
def walker(g, pts, z, act):
    PEOPLE.append({"f": g, "path": [[round(x, 3), round(-y, 3)] for x, y in pts], "y": round(z, 3),
                   "pose": "walk", "act": act, "speed": round(U(0.9, 1.3), 2)})
def free_run(y, xa, xb, excl, margin=0.45):
    """Longest x-run along horizontal line y that stays clear of exclusion rects."""
    best = (0, None, None); start = None; x = xa
    while x <= xb + 1e-6:
        free = not any(e[0] - margin < x < e[2] + margin and e[1] - margin < y < e[3] + margin for e in excl)
        if free and start is None: start = x
        if (not free or x + 0.25 > xb) and start is not None:
            end = x if free else x - 0.25
            if end - start > best[0]: best = (end - start, start, end)
            start = None
        x += 0.25
    return best

# ------------------------------------------------------------------ building parameters
NF = 8
def zf(k):           # floor level (top of slab) of floor k; k = NF+1 is roof
    return 0.0 if k == 1 else 7.0 + (k - 2) * 4.0
def S(k):            # slab footprint of floor k (usable floor plate)
    x1 = 18.0 if k <= 3 else 18.0 - (k - 3) * 2.0
    y0 = -12.0 if k <= 5 else -12.0 + (k - 5) * 1.5
    return (-18.0, y0, x1, 12.0)
def G(k):            # glass envelope of floor k
    if k == 1: return (-16.0, -9.5, 16.0, 11.0)
    x0, y0, x1, y1 = S(k)
    return (x0 + 0.8, y0 + 2.0, x1 - 2.0, y1 - 0.8)
CORE = (-4.0, 2.0, 4.0, 8.0)
SLAB_T = 0.5
STAIR_HOLE = (-15.6, 3.6, -13.2, 9.4)

def overlaps(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])
def grow(r, d): return (r[0]-d, r[1]-d, r[2]+d, r[3]+d)

def slab_with_hole(g, m, r, z0, z1, hole=None):
    if hole is None or not overlaps(r, hole):
        A.box(g, m, r[0], r[1], z0, r[2], r[3], z1); return
    hx0, hy0, hx1, hy1 = hole
    A.box(g, m, r[0], r[1], z0, r[2], hy0, z1)
    A.box(g, m, r[0], hy1, z0, r[2], r[3], z1)
    A.box(g, m, r[0], hy0, z0, hx0, hy1, z1)
    A.box(g, m, hx1, hy0, z0, r[2], hy1, z1)

# ------------------------------------------------------------------ props
def tree(g, x, y, z, h=6.0, crown=2.0, sub=2):
    A.prism(g, "bark", x, y, z, z + h*0.6, 0.06 + h*0.018, 7, r1=0.04 + h*0.01)
    top = z + h*0.62
    leafs = ["leaf1", "leaf2", "leaf3"]
    for i in range(4):
        a = random.random()*math.tau; d = crown*U(0.1, 0.45)
        cr = crown*U(0.55, 0.8)
        A.blob(g, random.choice(leafs), x + math.cos(a)*d, y + math.sin(a)*d,
               top + U(0, h*0.3), cr, cr, cr*U(0.7, 0.95), sub, 0.15)

def lobby_tree(g, x, y, z):
    A.prism(g, "concrete_dark", x, y, z, z + 0.6, 1.0, 24)
    A.prism(g, "soil", x, y, z + 0.58, z + 0.62, 0.95, 24)
    tree(g, x, y, z + 0.6, 4.8, 1.4, 2)

def green_wall(g, x_face, y0, y1, z0, z1):
    A.box(g, "leaf1", x_face - 0.08, y0, z0, x_face, y1, z1 + 0.2)
    for i in range(90):
        A.blob(g, random.choice(["leaf1", "leaf2", "leaf3", "leaf2"]), x_face - 0.12, U(y0 + 0.2, y1 - 0.2),
               U(z0 + 0.2, z1), 0.14, U(0.22, 0.4), U(0.22, 0.4), 1, 0.2)
    A.box(g, "wood", x_face - 0.25, y0 - 0.1, 0.0, x_face, y1 + 0.1, z0)

def pot_plant(g, x, y, z, s=1.0):
    A.prism(g, "concrete_dark", x, y, z, z + 0.55*s, 0.32*s, 14, r1=0.36*s)
    A.prism(g, "soil", x, y, z + 0.5*s, z + 0.53*s, 0.33*s, 14)
    for i in range(3):
        A.blob(g, random.choice(["leaf1", "leaf2"]), x + U(-0.15, 0.15)*s, y + U(-0.15, 0.15)*s,
               z + (0.9 + i*0.35)*s, 0.38*s, 0.38*s, 0.45*s, 1, 0.2)

def bush_row(g, xa, ya, xb, yb, z, step=0.6, r=0.42, flowers=True):
    L = math.hypot(xb - xa, yb - ya); n = max(1, int(L/step))
    for i in range(n + 1):
        t = i/n; x = xa + (xb - xa)*t; y = ya + (yb - ya)*t
        m = random.choice(["leaf1", "leaf2", "leaf3"])
        if flowers and random.random() < 0.12: m = "flower"
        rr = r*U(0.75, 1.15)
        A.blob(g, m, x + U(-0.1, 0.1), y + U(-0.1, 0.1), z + rr*0.5, rr, rr, rr*0.8, 1, 0.18)

def vines(g, xa, ya, xb, yb, ztop, step=0.75):
    """Hanging greenery: each strand is a tapering chain of small leaf clumps."""
    L = math.hypot(xb - xa, yb - ya); n = max(1, int(L/step))
    for i in range(n + 1):
        if random.random() < 0.35: continue
        t = i/n; x = xa + (xb - xa)*t; y = ya + (yb - ya)*t
        Lh = U(0.6, 2.2); k = max(2, int(Lh/0.3))
        m = random.choice(["leaf1", "leaf2", "leaf3"])
        for j in range(k):
            f = j/(k - 1)
            r = 0.3*(1 - f) + 0.12*f
            A.blob(g, m, x + U(-0.12, 0.12), y + U(-0.06, 0.06), ztop - 0.15 - f*Lh, r, r*0.8, r*1.1, 1, 0.25)

def planter_edge(g, xa, ya, xb, yb, z, inward, h=0.9, w=0.7):
    """Wood planter along slab edge from (xa,ya) to (xb,yb); inward=(dx,dy) unit pointing into floor."""
    dx, dy = inward
    x0 = min(xa, xb, xa + dx*w); x1 = max(xa, xb, xa + dx*w)
    y0 = min(ya, yb, ya + dy*w); y1 = max(ya, yb, ya + dy*w)
    A.box(g, "wood", x0, y0, z, x1, y1, z + h)
    A.box(g, "soil", x0 + 0.05, y0 + 0.05, z + h, x1 - 0.05, y1 - 0.05, z + h + 0.03)
    cx, cy = dx*w*0.5, dy*w*0.5
    bush_row(g, xa + cx, ya + cy, xb + cx, yb + cy, z + h - 0.05)
    # glass rail just inside planter
    rx, ry = dx*(w + 0.05), dy*(w + 0.05)
    gx0 = min(xa + rx, xb + rx); gx1 = max(xa + rx, xb + rx)
    gy0 = min(ya + ry, yb + ry); gy1 = max(ya + ry, yb + ry)
    if gx1 - gx0 < 0.01: gx1 = gx0 + 0.02
    if gy1 - gy0 < 0.01: gy1 = gy0 + 0.02
    A.box(g, "glass", gx0, gy0, z, gx1, gy1, z + 1.1)
    A.box(g, "frame", gx0, gy0, z + 1.08, gx1, gy1, z + 1.12)

def desk(g, x, y, z, face):  # face = -1 user sits on -y side, +1 on +y side
    A.box(g, "white", x - 0.78, y - 0.39, z + 0.71, x + 0.78, y + 0.39, z + 0.75)
    for sx in (-0.74, 0.72):
        A.box(g, "frame", x + sx, y - 0.35, z, x + sx + 0.03, y + 0.35, z + 0.71)
    my = y - face*0.22
    A.box(g, "frame", x - 0.04, my - 0.03, z + 0.75, x + 0.04, my + 0.03, z + 0.95)
    A.box(g, "frame", x - 0.30, my - 0.015, z + 0.95, x + 0.30, my + 0.015, z + 1.30)
    sy = my + face*0.017
    A.box(g, "screen", x - 0.28, sy - 0.003, z + 0.97, x + 0.28, sy + 0.003, z + 1.28)
    chair(g, x, y + face*0.75, z, face)
    if random.random() < 0.72:
        person(g, x, y + face*0.72, z, 0, -face, "type", random.choice(ACT_DESK))

def chair(g, x, y, z, face, m="fabric"):
    A.prism(g, "frame", x, y, z, z + 0.05, 0.28, 10)
    A.prism(g, "frame", x, y, z + 0.05, z + 0.44, 0.03, 6)
    A.box(g, m, x - 0.25, y - 0.25, z + 0.44, x + 0.25, y + 0.25, z + 0.52)
    by = y + face*0.24
    A.box(g, m, x - 0.24, by - 0.03, z + 0.55, x + 0.24, by + 0.03, z + 1.05)

def desk_cluster(g, cx, cy, z):
    for dx in (-0.8, 0.8):
        desk(g, cx + dx, cy - 0.4, z, -1)
        desk(g, cx + dx, cy + 0.4, z, +1)
    A.box(g, "fabric_green", cx - 1.58, cy - 0.02, z + 0.75, cx + 1.58, cy + 0.02, z + 1.15)

def sofa(g, x, y, z, w, d, rot_face, m="fabric_sand"):
    # rot_face: which side the back is on: 'n','s','e','w'
    A.box(g, m, x - w/2, y - d/2, z, x + w/2, y + d/2, z + 0.42)
    bt = 0.22
    if rot_face == 'n': A.box(g, m, x - w/2, y + d/2 - bt, z, x + w/2, y + d/2, z + 0.85)
    if rot_face == 's': A.box(g, m, x - w/2, y - d/2, z, x + w/2, y - d/2 + bt, z + 0.85)
    if rot_face == 'e': A.box(g, m, x + w/2 - bt, y - d/2, z, x + w/2, y + d/2, z + 0.85)
    if rot_face == 'w': A.box(g, m, x - w/2, y - d/2, z, x - w/2 + bt, y + d/2, z + 0.85)

def coffee_table(g, x, y, z, r=0.5):
    A.prism(g, "wood_light", x, y, z + 0.38, z + 0.42, r, 20, smooth=False)
    A.prism(g, "frame", x, y, z, z + 0.38, 0.04, 6)

def lounge_set(g, x, y, z, people=0, act="休息聊天"):
    A.box(g, "fabric_green", x - 2.0, y - 1.6, z, x + 2.0, y + 1.6, z + 0.01)
    sofa(g, x, y + 1.1, z, 2.6, 0.9, 'n')
    sofa(g, x - 1.6, y - 0.1, z, 0.9, 1.6, 'w')
    sofa(g, x + 1.6, y - 0.1, z, 0.9, 1.6, 'e')
    coffee_table(g, x, y - 0.1, z)
    seats = [(x - 0.6, y + 0.95, 0, -1), (x + 0.6, y + 0.95, 0, -1), (x - 1.45, y - 0.1, 1, 0), (x + 1.45, y - 0.1, -1, 0)]
    random.shuffle(seats)
    for (px, py, fx, fy) in seats[:people]:
        person(g, px, py, z, fx, fy, "talk", act, 0.42)

# ------------------------------------------------------------------ facade
def facade_glass(g, r, z0, z1, step=1.5, skip=None):
    x0, y0, x1, y1 = r; t = 0.03
    sides = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    for (ax, ay), (bx, by) in sides:
        L = math.hypot(bx - ax, by - ay); n = max(1, round(L/step))
        horiz = abs(by - ay) < 1e-6
        segs = [(0.0, 1.0)]
        if skip and horiz and abs(ay - skip[1]) < 1e-6:
            sx0, sx1 = skip[0]
            ta = (sx0 - ax)/(bx - ax); tb = (sx1 - ax)/(bx - ax)
            ta, tb = min(ta, tb), max(ta, tb)
            segs = [(0.0, ta), (tb, 1.0)]
        for (t0, t1) in segs:
            px0 = ax + (bx - ax)*t0; py0 = ay + (by - ay)*t0
            px1 = ax + (bx - ax)*t1; py1 = ay + (by - ay)*t1
            if horiz: A.box(g, "glass", px0, py0 - t, z0, px1, py0 + t, z1)
            else: A.box(g, "glass", px0 - t, py0, z0, px0 + t, py1, z1)
        for i in range(n + 1):
            tt = i/n
            if any(t0 <= tt <= t1 for t0, t1 in segs) or i in (0, n):
                px = ax + (bx - ax)*tt; py = ay + (by - ay)*tt
                A.box(g, "frame", px - 0.04, py - 0.06, z0, px + 0.04, py + 0.06, z1)
        for zz in (z0, z1 - 0.08):
            if horiz: A.box(g, "frame", min(ax, bx), ay - 0.05, zz, max(ax, bx), ay + 0.05, zz + 0.08)
            else: A.box(g, "frame", ax - 0.05, min(ay, by), zz, ax + 0.05, max(ay, by), zz + 0.08)

def wood_fins(g, xa, ya, xb, yb, z0, z1, depth_dir, spacing=0.9, depth=0.55):
    L = math.hypot(xb - xa, yb - ya); n = int(L/spacing)
    dx, dy = depth_dir
    for i in range(n + 1):
        t = i/n; x = xa + (xb - xa)*t; y = ya + (yb - ya)*t
        if abs(dx) > 0:
            A.box(g, "wood", x, y - 0.04, z0, x + dx*depth, y + 0.04, z1)
        else:
            A.box(g, "wood", x - 0.04, y, z0, x + 0.04, y + dy*depth, z1)

def core(g, z0, z1, lobby=False):
    x0, y0, x1, y1 = CORE
    A.box(g, "concrete", x0, y0, z0, x1, y1, z1)
    for side in (-1, 1):
        xx = x0 if side < 0 else x1
        for yy in (3.6, 6.4):
            A.box(g, "metal", xx - 0.04*side - 0.02, yy - 0.6, z0 + 0.02, xx + 0.04*side + 0.02, yy + 0.6, z0 + 2.3)
            A.box(g, "frame", xx - 0.03, yy - 0.7, z0 + 2.3, xx + 0.03, yy + 0.7, z0 + 2.45)

def columns(g, z0, z1, r, excl):
    for x in (-14.4, -7.2, 7.2, 14.4):
        for y in (-5.0, 5.0):
            if r[0] + 0.6 < x < r[2] - 0.6 and r[1] + 0.6 < y < r[3] - 0.6:
                if not overlaps((x - 0.3, y - 0.3, x + 0.3, y + 0.3), excl):
                    A.prism(g, "white", x, y, z0, z1, 0.28, 16)

# ------------------------------------------------------------------ interiors
def office_layout(g, z, r, excl, meeting=True):
    gx0, gy0, gx1, gy1 = r
    zt = z + 0.03
    excl = list(excl)
    if meeting and gx1 - gx0 > 20:
        M = (gx1 - 7.0, gy1 - 5.6, gx1 - 0.15, gy1 - 0.15)
        excl.append(grow(M, 0.8))
        mx0, my0, mx1, my1 = M
        hz = zt + 3.2
        A.box(g, "glass", mx0, my0, zt, mx0 + 0.04, my1, hz)
        A.box(g, "glass", mx0, my0, zt, mx1, my0 + 0.04, hz)
        A.box(g, "frame", mx0 - 0.03, my0 - 0.03, hz - 0.08, mx1, my0 + 0.07, hz)
        A.box(g, "frame", mx0 - 0.03, my0, hz - 0.08, mx0 + 0.07, my1, hz)
        cx, cy = (mx0 + mx1)/2, (my0 + my1)/2
        A.box(g, "wood_light", cx - 2.0, cy - 0.7, zt + 0.72, cx + 2.0, cy + 0.7, zt + 0.77)
        A.box(g, "frame", cx - 1.6, cy - 0.1, zt, cx + 1.6, cy + 0.1, zt + 0.72)
        for i in range(4):
            xx = cx - 1.5 + i
            chair(g, xx, cy - 1.15, zt, -1); chair(g, xx, cy + 1.15, zt, +1)
        A.box(g, "screen", mx0 + 0.06, cy - 1.1, zt + 1.0, mx0 + 0.1, cy + 1.1, zt + 2.2)
        if random.random() < 0.7:
            topic = random.choice(["專案進度會議", "產品規劃討論", "客戶需求會議", "AI 模型評估會議"])
            for i in range(4):
                xx = cx - 1.5 + i
                if random.random() < 0.75: person(g, xx, cy - 1.12, zt, 0, 1, "talk", topic)
                if random.random() < 0.75: person(g, xx, cy + 1.12, zt, 0, -1, "talk", topic)
            person(g, mx0 + 0.75, cy + 1.45, zt, 1, -0.3, "present", "簡報中")
    # desk cluster grid
    cw, cd, sx, sy = 3.4, 3.4, 4.8, 4.6
    nx = int((gx1 - gx0 - 2.0 - cw)/sx) + 1
    ny = int((gy1 - gy0 - 2.0 - cd)/sy) + 1
    ox = gx0 + (gx1 - gx0 - ((nx - 1)*sx + cw))/2 + cw/2
    oy = gy0 + (gy1 - gy0 - ((ny - 1)*sy + cd))/2 + cd/2
    for i in range(nx):
        for j in range(ny):
            cx, cy = ox + i*sx, oy + j*sy
            fp = (cx - cw/2, cy - cd/2, cx + cw/2, cy + cd/2)
            if any(overlaps(fp, e) for e in excl): continue
            desk_cluster(g, cx, cy, zt)
    # people walking along the aisles between desk rows
    aisles = [oy + j*sy + sy/2 for j in range(ny - 1)] + [oy - cd/2 - 0.6]
    random.shuffle(aisles)
    acts = ["拿咖啡回座位", "去找同事討論", "前往會議室", "去影印文件"]
    n = 0
    for ay in aisles:
        L, xa, xb = free_run(ay, gx0 + 1.2, gx1 - 1.2, excl)
        if L > 6:
            walker(g, [(xa, ay), (xb, ay)], zt, random.choice(acts)); n += 1
        if n >= 3: break
    # plants along glass
    for (px, py) in ((gx0 + 0.8, gy0 + 0.8), (gx1 - 0.8, gy0 + 0.8), (gx0 + 0.8, gy1 - 0.8)):
        pot_plant(g, px, py, zt, 1.2)

def lobby():
    g = "F1"; z = 0.03
    gx0, gy0, gx1, gy1 = G(1)
    slab_with_hole(g, "stone_floor", (gx0, gy0, gx1, gy1), 0.0, z, CORE)
    # living green wall on the core's west face (the south face now holds the lift and stair doors)
    x0, y0, x1, y1 = CORE
    green_wall(g, x0, y0 + 0.4, 8.6, 0.4, 6.1)
    # curved reception desk beside the 4 m entrance axis (x −2…2 kept clear from the doors to the lifts);
    # visitors approach from the axis (west), staff work inside the curve (east)
    rcx, rcy, R = 7.0, -4.8, 3.0
    for i in range(9):
        a = math.radians(140 + i*(80/8))
        A.rbox(g, "wood_light", rcx + R*math.cos(a), rcy + R*math.sin(a), z, 0.86, 0.6, 1.05, a + math.pi/2)
        A.rbox(g, "white", rcx + R*math.cos(a), rcy + R*math.sin(a), z + 1.05, 0.9, 0.72, 0.05, a + math.pi/2)
        A.rbox(g, "ai_glow", rcx + (R - 0.32)*math.cos(a), rcy + (R - 0.32)*math.sin(a), z + 0.1, 0.84, 0.03, 0.03, a + math.pi/2)
    # AI hologram pedestal
    hx, hy = -6.4, -0.6
    A.prism(g, "white", hx, hy, z, z + 0.9, 1.1, 32, r1=0.9)
    A.prism(g, "ai_glow", hx, hy, z + 0.9, z + 0.95, 0.85, 32, smooth=False)
    A.blob(g, "ai_glow", hx, hy, z + 2.6, 0.55, 0.55, 0.55, 3, 0.0)
    for k, (rr, hh) in enumerate(((1.0, 2.1), (1.25, 2.6), (0.85, 3.2))):
        A.ring(g, "ai_glow" if k != 1 else "ai_green", hx, hy, z + hh, rr, 0.025, 48, 4)
    # lounges
    lounge_set(g, -9.5, -5.0, z, 3, "等候訪客")
    lounge_set(g, 11.4, -4.6, z, 2, "洽談合作案")
    # lobby people
    for a in (165, 195):
        ra = math.radians(a)
        person(g, rcx + 2.2*math.cos(ra), rcy + 2.2*math.sin(ra), z, -1, 0, "stand", "接待訪客")
    person(g, 2.9, -4.9, z, 1, 0, "stand", "辦理訪客登記")
    person_at(g, hx + 1.6, hy - 1.4, z, hx, hy, "stand", "觀看 AI 全息導覽")
    person_at(g, hx - 1.7, hy - 1.2, z, hx, hy, "stand", "觀看 AI 全息導覽")
    person_at(g, hx + 0.2, hy + 1.9, z, hx, hy, "present", "介紹 AI 導覽系統")
    person(g, 1.0, -1.0, z, 0, 1, "stand", "等電梯")
    person(g, 2.7, -1.4, z, -0.2, 1, "stand", "等電梯")
    walker(g, [(-2.2, -8.0), (-4.6, -4.0), (-1.0, -1.2)], z, "進公司上班")
    walker(g, [(1.6, -7.0), (2.4, -2.0), (5.2, -1.4), (5.6, 6.0), (11.0, 2.5)], z, "去咖啡區")
    # cafe on east side
    for (cx, cy) in ((9.0, 4.0), (12.0, 4.5), (10.5, 7.5), (13.5, 8.0)):
        A.prism(g, "white", cx, cy, z + 0.72, z + 0.76, 0.45, 20, smooth=False)
        A.prism(g, "frame", cx, cy, z, z + 0.72, 0.04, 6)
        for a in (0, 2.1, 4.2):
            sx_, sy_ = cx + 0.8*math.cos(a), cy + 0.8*math.sin(a)
            A.prism(g, "wood_light", sx_, sy_, z + 0.44, z + 0.48, 0.2, 14, smooth=False)
            A.prism(g, "frame", sx_, sy_, z, z + 0.44, 0.025, 6)
            if random.random() < 0.55:
                person_at(g, sx_, sy_, z, cx, cy, "talk", random.choice(["喝咖啡聊天", "邊吃早餐邊看新聞", "非正式討論"]), 0.48)
    A.box(g, "wood", 6.2, 9.2, z, 14.5, 10.2, z + 1.05)
    A.box(g, "white", 6.1, 9.1, z + 1.05, 14.6, 10.3, z + 1.1)
    # indoor trees in round planters
    for (tx, ty) in ((-13.0, -6.5), (13.9, -7.9), (-9.0, 6.5), (8.6, -0.4)):
        lobby_tree(g, tx, ty, z)
    # feature stair to F2 (west), runs +y
    sx0, sx1 = -15.6, -13.6
    n = 28; run = 0.34; rise = 7.0/n; ys = 0.0
    for i in range(n):
        yy = ys + i*run
        A.box(g, "wood_light", sx0, yy, rise*i, sx1, yy + run, rise*(i + 1))
    A.box(g, "white", sx0 - 0.1, ys, 0.0, sx0, ys + n*run, 7.0)
    A.box(g, "glass", sx1, ys, 0.0, sx1 + 0.03, ys + n*run, 7.6)
    # automatic sliding doors either side of the revolving door (accessible public entrance, 2.0 m clear)
    for sx in (-1, 1):
        a, b = sorted((sx*1.8, sx*3.8))
        A.box(g, "frame", a - 0.06, -9.56, 0.0, a, -9.44, 2.6); A.box(g, "frame", b, -9.56, 0.0, b + 0.06, -9.44, 2.6)
        A.box(g, "frame", a - 0.06, -9.56, 2.5, b + 0.06, -9.44, 2.62)
        A.box(g, "glass", a - 0.06, -9.56, 2.62, b + 0.06, -9.53, 3.4)
        for c in ((a - 1.0, a - 0.06), (b + 0.06, b + 1.0)):                 # leaves parked open, behind the fixed glass
            A.box(g, "glass", c[0], -9.42, 0.02, c[1], -9.39, 2.48)
    A.box(g, "glass", 1.6, -9.53, 0.0, 1.74, -9.47, 3.4); A.box(g, "glass", -1.74, -9.53, 0.0, -1.6, -9.47, 3.4)
    A.box(g, "glass", 3.86, -9.53, 0.0, 4.0, -9.47, 3.4); A.box(g, "glass", -4.0, -9.53, 0.0, -3.86, -9.47, 3.4)
    # revolving door
    A.prism(g, "glass", 0.0, -9.5, 0.0, 2.6, 1.4, 24)
    A.prism(g, "frame", 0.0, -9.5, 2.6, 2.75, 1.5, 24, smooth=False)
    for a in (0, math.pi/2):
        A.rbox(g, "glass", 0.0, -9.5, 0.0, 2.7, 0.04, 2.55, a)
    core(g, 0.0, 6.5, True)

def ai_lab(k):
    g = f"F{k}"; z = zf(k) + 0.03; r = G(k)
    gx0, gy0, gx1, gy1 = r
    # server racks
    for row, yy in enumerate((-6.0, -2.6)):
        for i in range(8):
            x = gx0 + 2.0 + i*0.72
            A.box(g, "rack", x, yy, z, x + 0.62, yy + 1.0, z + 2.1)
            A.box(g, "ai_glow" if (i + row) % 3 else "ai_green", x + 0.05, yy - 0.01, z + 0.2, x + 0.08, yy, z + 1.9)
            A.box(g, "screen", x + 0.15, yy - 0.01, z + 1.5, x + 0.5, yy, z + 1.9)
    # holo table
    hx, hy = 0.0, -5.4
    A.prism(g, "white", hx, hy, z, z + 0.9, 1.6, 32, r1=1.7)
    A.prism(g, "ai_glow", hx, hy, z + 0.9, z + 0.93, 1.55, 32, smooth=False)
    A.blob(g, "ai_green", hx, hy, z + 1.8, 0.5, 0.5, 0.5, 3, 0.0)
    A.ring(g, "ai_glow", hx, hy, z + 1.8, 0.9, 0.02, 40, 4)
    for a in range(5):
        aa = a*math.tau/5 + 0.3
        px, py = hx + 2.2*math.cos(aa), hy + 2.2*math.sin(aa)
        person_at(g, px, py, z, hx, hy, "present" if a == 0 else "stand",
                  "說明模型架構" if a == 0 else "討論模型架構")
    for row, yy in enumerate((-6.0, -2.6)):
        for i in random.sample(range(8), 2):
            x = gx0 + 2.0 + i*0.72 + 0.31
            person(g, x, yy - 0.7, z, 0, 1, "stand", random.choice(["監看 GPU 叢集", "更換伺服器硬碟", "檢查訓練進度"]))
    walker(g, [(gx0 + 1.5, -4.3), (gx0 + 8.0, -4.3)], z, "巡檢機房")
    # LED wall on core
    x0, y0, x1, y1 = CORE
    A.box(g, "screen", x0 - 0.06, y0 + 0.6, z + 0.6, x0, y0 + 4.2, z + 3.0)
    # glass enclosure around the server racks
    glass_wall(g, z, gx0 + 1.4, -7.0, gx0 + 8.6, -7.0)
    glass_wall(g, z, gx0 + 8.6, -7.0, gx0 + 8.6, -0.8, doors=[(2.6, 1.0)])
    glass_wall(g, z, gx0 + 1.4, -0.8, gx0 + 8.6, -0.8)
    office_floor(k, lab=True)

def sky_lounge(k):
    g = f"F{k}"; z = zf(k) + 0.03; r = G(k)
    gx0, gy0, gx1, gy1 = r
    slab_with_hole(g, "wood_floor", (gx0, gy0, gx1, gy1), zf(k), z, CORE)
    # bar
    A.box(g, "wood", gx0 + 1.5, gy1 - 2.0, z, gx0 + 9.5, gy1 - 1.2, z + 1.05)
    A.box(g, "white", gx0 + 1.4, gy1 - 2.1, z + 1.05, gx0 + 9.6, gy1 - 1.1, z + 1.1)
    for i in range(6):
        x = gx0 + 2.2 + i*1.25
        A.prism(g, "fabric", x, gy1 - 2.7, z + 0.72, z + 0.78, 0.2, 14, smooth=False)
        A.prism(g, "frame", x, gy1 - 2.7, z, z + 0.72, 0.03, 6)
        if random.random() < 0.5:
            person(g, x, gy1 - 2.75, z, 0, 1, "talk", random.choice(["點一杯手沖咖啡", "下班前小酌", "跟咖啡師聊天"]), 0.78)
    person(g, gx0 + 4.0, gy1 - 0.7, z, 0, -1, "stand", "咖啡師沖煮咖啡")
    # three lounges kept out of the 4 m lift lobby (y −2.8…1.2 in front of the core)
    lounge_set(g, gx0 + 3.6, gy0 + 2.4, z, 3, "團隊下午茶")
    lounge_set(g, gx0 + 9.6, gy0 + 2.4, z, 2, "腦力激盪")
    lounge_set(g, -9.6, 4.6, z, 2, "欣賞市景")
    walker(g, [(gx0 + 2.0, gy0 + 5.2), (-4.6, gy0 + 5.2)], z, "端飲料回座位")
    for (px, py) in ((gx0 + 0.75, gy0 + 0.75), (gx1 - 0.75, gy0 + 0.75), (gx1 - 0.7, gy1 - 0.75),
                     (gx0 + 6.6, gy0 + 0.75), (-4.75, 8.4), (gx0 + 0.75, 6.4)):
        pot_plant(g, px, py, z, 1.4)

# ------------------------------------------------------------------ floors
def floor_exterior(k):
    g = f"F{k}"
    z = zf(k); ztop = zf(k + 1) - SLAB_T
    slab = S(k - 1) if k >= 2 else S(1)
    hole = STAIR_HOLE if k == 2 else None
    slab_with_hole(g, "concrete", slab, z - SLAB_T, z, hole)
    s = S(k); r = G(k)
    facade_glass(g, r, z, ztop)
    # wood fins north & west
    # fins go in their own group ("F5x") so the web viewer can hide them when a floor is isolated
    wood_fins(g + "x", s[0] + 0.3, s[3] - 0.05, s[2] - 0.3, s[3] - 0.05, z, ztop, (0, -1), 0.9, 0.6)
    wood_fins(g + "x", s[0] + 0.05, s[1] + 0.3, s[0] + 0.05, s[3] - 0.3, z, ztop, (1, 0), 0.9, 0.6)
    # planters on south & east edges of slab
    sx0, sy0, sx1, sy1 = slab
    planter_edge(g, sx0 + 0.2, sy0, sx1 - 0.7, sy0, z, (0, 1))
    planter_edge(g, sx1, sy0 + 0.7, sx1, sy1 - 0.2, z, (-1, 0))
    vines(g, sx0 + 0.3, sy0 - 0.05, sx1 - 0.3, sy0 - 0.05, z - SLAB_T)
    vines(g, sx1 + 0.05, sy0 + 0.3, sx1 + 0.05, sy1 - 0.3, z - SLAB_T)
    # terrace trees and benches where terrace is deep
    tw = sx1 - r[2]
    if tw > 3.5:
        tx = (r[2] + sx1 - 0.7)/2
        y = sy0 + 2.5
        while y < sy1 - 2.0:
            A.prism(g, "wood", tx, y, z, z + 0.5, 0.75, 16, smooth=False)
            tree(g, tx, y, z + 0.5, 3.4, 1.0, 1)
            if y + 2.2 < sy1 - 2.0:
                A.box(g, "wood_light", tx - 0.3, y + 1.4, z + 0.42, tx + 0.3, y + 2.8, z + 0.48)
                A.box(g, "frame", tx - 0.25, y + 1.6, z, tx + 0.25, y + 2.6, z + 0.42)
            y += 4.2
    th = r[1] - sy0
    if th > 3.2:
        ty = (sy0 + 0.7 + r[1])/2
        x = sx0 + 3.0
        while x < r[2] - 1.5:
            A.prism(g, "wood", x, ty, z, z + 0.5, 0.65, 16, smooth=False)
            tree(g, x, ty, z + 0.5, 3.0, 0.9, 1)
            x += 5.0
    core(g, z, ztop)
    columns(g, z, ztop, r, grow(CORE, 0.5))

def lobby_exterior():
    g = "F1"
    A.box(g, "concrete", -18.0, -12.0, -0.6, 18.0, 12.0, 0.0)
    r = G(1)
    facade_glass(g, r, 0.0, 6.5, 1.8, skip=((-4.0, 4.0), r[1]))
    A.box(g, "glass", -4.0, r[1] - 0.03, 3.5, 4.0, r[1] + 0.03, 6.5)     # glazing above the entrance transom
    # transom
    A.box(g, "frame", r[0], r[1] - 0.06, 3.4, r[2], r[1] + 0.06, 3.5)
    # exterior columns under the canopy
    for x in (-14.4, -7.2, 7.2, 14.4):
        A.prism(g, "white", x, -11.2, 0.0, 6.5, 0.32, 20)
    # wood soffit strip under canopy
    A.box("F2", "wood_light", -18.0, -12.0, 6.42, 18.0, r[1], 6.5)
    columns(g, 0.0, 6.5, r, grow(CORE, 0.5))

def roof():
    g = "Roof"
    z = zf(NF + 1)
    s = S(NF)
    A.box(g, "concrete", s[0], s[1], z - SLAB_T, s[2], s[3], z)
    x0, y0, x1, y1 = s
    # green roof
    A.box(g, "grass", x0 + 0.8, y0 + 0.8, z, x1 - 0.8, y1 - 0.8, z + 0.12)
    # deck path
    A.box(g, "wood_light", x0 + 0.8, y0 + 2.5, z + 0.12, x1 - 0.8, y0 + 4.5, z + 0.16)
    A.box(g, "wood_light", -6.5, y0 + 4.5, z + 0.12, -4.5, 2.0, z + 0.16)
    # perimeter glass rail + planters
    planter_edge(g, x0 + 0.2, y0, x1 - 0.7, y0, z, (0, 1))
    planter_edge(g, x1, y0 + 0.7, x1, y1 - 0.2, z, (-1, 0))
    for (ax, ay, bx, by) in ((x0, y1 - 0.05, x1, y1 - 0.02), (x0 + 0.02, y0, x0 + 0.05, y1)):
        A.box(g, "glass", ax, ay, z, bx, by, z + 1.1)
        A.box(g, "frame", ax, ay, z + 1.08, bx, by, z + 1.12)
    # rooftop core box clad in wood
    cx0, cy0, cx1, cy1 = CORE
    A.box(g, "concrete", cx0, cy0, z - 0.6, cx1, cy1, z + 3.6)
    for i in range(int((cx1 - cx0)/0.4) + 1):
        xx = cx0 + i*0.4
        A.box(g, "wood", xx - 0.05, cy0 - 0.12, z + 0.1, xx + 0.05, cy0, z + 3.5)
    A.box(g, "frame", cx0 - 0.3, cy0 - 0.3, z + 3.6, cx1 + 0.3, cy1 + 0.3, z + 3.8)
    # solar panels on the north part
    for row in range(2):
        yy = 8.0 + row*1.9
        for i in range(12):
            xx = x0 + 1.6 + i*1.45
            if overlaps((xx, yy, xx + 1.3, yy + 1.6), grow(CORE, 0.6)): continue
            A.box(g, "frame", xx + 0.55, yy + 0.5, z + 0.12, xx + 0.75, yy + 0.7, z + 0.6)
            A.rbox(g, "solar", xx + 0.65, yy + 0.8, z + 0.55, 1.3, 1.6, 0.05, 0)
    # pergola + lounge
    px0, px1, py0, py1 = x0 + 2.0, x0 + 11.0, y0 + 5.0, y0 + 10.5
    for (cx, cy) in ((px0, py0), (px1, py0), (px0, py1), (px1, py1)):
        A.box(g, "wood", cx - 0.12, cy - 0.12, z, cx + 0.12, cy + 0.12, z + 2.9)
    for i in range(16):
        xx = px0 + i*(px1 - px0)/15
        A.box(g, "wood", xx - 0.05, py0 - 0.3, z + 2.9, xx + 0.05, py1 + 0.3, z + 3.1)
    A.box(g, "wood", px0 - 0.3, py0 - 0.1, z + 2.75, px1 + 0.3, py0 + 0.1, z + 2.9)
    A.box(g, "wood", px0 - 0.3, py1 - 0.1, z + 2.75, px1 + 0.3, py1 + 0.1, z + 2.9)
    lounge_set(g, (px0 + px1)/2, (py0 + py1)/2, z + 0.12, 3, "在涼亭開讀書會")
    walker(g, [(x0 + 1.5, y0 + 3.5), (x1 - 1.8, y0 + 3.5)], z + 0.16, "在屋頂散步")
    walker(g, [(-5.5, y0 + 5.0), (-5.5, 1.2)], z + 0.16, "去看太陽能板")
    # rooftop trees
    for (tx, ty) in ((x1 - 4.0, y0 + 7.0), (x1 - 8.0, y0 + 10.0), (x0 + 14.0, y0 + 8.5), (x1 - 3.5, y1 - 6.0)):
        A.prism(g, "wood", tx, ty, z, z + 0.6, 1.0, 18, smooth=False)
        A.prism(g, "soil", tx, ty, z + 0.58, z + 0.62, 0.95, 18)
        tree(g, tx, ty, z + 0.6, 4.2, 1.3, 2)

# ------------------------------------------------------------------ site
def site():
    g = "Site"
    A.box(g, "grass", -90, -70, -0.4, 90, 70, -0.08)
    A.box(g, "paving", -30, -38, -0.25, 30, 17, -0.02)
    # road
    A.box(g, "paving", -90, -42, -0.25, 90, -38, -0.02)
    A.box(g, "asphalt", -90, -54, -0.3, 90, -42, -0.12)
    for i in range(-30, 31):
        x = i*3.0
        A.box(g, "marking", x, -48.08, -0.12, x + 1.6, -47.92, -0.11)
    # reflecting pool
    A.box(g, "concrete", -22.4, -30.4, -0.25, -7.6, -17.6, 0.25)
    A.box(g, "water", -22.0, -30.0, -0.2, -8.0, -18.0, 0.18)
    # lawn islands with trees on the east of the plaza
    A.box(g, "grass", 8.0, -32.0, -0.05, 24.0, -18.0, 0.08)
    for (tx, ty) in ((11, -28), (16, -21), (21, -29), (12, -21.5), (20.5, -22.5)):
        tree(g, tx, ty, 0.08, U(6.0, 7.5), U(2.0, 2.6), 2)
    # avenue trees along plaza edges
    for x in range(-27, 28, 6):
        A.box(g, "concrete_dark", x - 0.9, -36.6, -0.02, x + 0.9, -34.8, 0.12)
        tree(g, x, -35.7, 0.12, U(6.5, 8.0), U(2.0, 2.5), 2)
    for y in range(-30, 16, 6):
        for x in (-28.0, 28.0):
            tree(g, x, y, 0.0, U(6.0, 8.0), U(1.9, 2.5), 2)
    # benches
    for x in (-20.0, -10.0, 10.0, 20.0):
        A.box(g, "wood_light", x - 1.0, -16.0, 0.42, x + 1.0, -15.5, 0.48)
        A.box(g, "concrete", x - 0.9, -15.95, -0.02, x - 0.7, -15.55, 0.42)
        A.box(g, "concrete", x + 0.7, -15.95, -0.02, x + 0.9, -15.55, 0.42)
    # surrounding forest
    n = 0
    while n < 55:
        x, y = U(-85, 85), U(-36, 65)
        if -33 < x < 33 and -40 < y < 20: continue
        tree(g, x, y, -0.08, U(6.0, 10.0), U(2.0, 3.2), 2)
        n += 1
    # hedges around the building
    bush_row(g, -18.5, 13.0, 18.5, 13.0, -0.02, 0.8, 0.5, False)
    bush_row(g, 19.0, -10.0, 19.0, 12.5, -0.02, 0.8, 0.5, False)
    bush_row(g, -19.0, -10.0, -19.0, 12.5, -0.02, 0.8, 0.5, False)

# ------------------------------------------------------------------ scene setup
def scene_setup():
    sc = bpy.context.scene
    sun_d = bpy.data.lights.new("Sun", "SUN"); sun_d.energy = 4.0; sun_d.angle = math.radians(2)
    sun = bpy.data.objects.new("Sun", sun_d); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.62, 0.75, 0.9, 1); bg.inputs[1].default_value = 1.0
    cam_d = bpy.data.cameras.new("Camera"); cam_d.lens = 32
    cam = bpy.data.objects.new("Camera", cam_d); sc.collection.objects.link(cam)
    cam.location = (62, -78, 34)
    d = Vector((0, 0, 15)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.unit_settings.system = 'METRIC'

def build_all():
    reset(); make_materials(); interior_materials()
    ns = {"__name__": "apply_textures"}
    exec(open(r"C:\video\素材\ai-office-building\blender\apply_textures.py", encoding="utf-8").read(), ns)
    ns["apply_all"]()
    groups = ["Site", "Roof"] + [f"F{k}" for k in range(1, NF + 1)]
    root = bpy.data.objects.new("AI_Green_Tower", None)
    bpy.context.scene.collection.objects.link(root)
    parents = {}
    for gname in groups:
        e = bpy.data.objects.new(gname, None)
        bpy.context.scene.collection.objects.link(e)
        e.parent = root
        if gname.startswith("F"):
            k = int(gname[1:])
            e["floor"] = k; e["level"] = zf(k)
        parents[gname] = e
        if gname.startswith("F"): parents[gname + "x"] = e
    site()
    lobby_exterior(); lobby()
    for k in range(2, NF + 1):
        floor_exterior(k)
    for k in range(2, NF):
        if k == 3: ai_lab(k)
        else: office_floor(k)
    sky_lounge(NF)
    roof()
    objs = A.build(parents)
    if "place_vegetation" in globals():
        veg = place_vegetation(parents); write_v2_records(); print("vegetation instances", len(veg))
    scene_setup()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    print("objects", len(objs), "tris", tris, "people", len(PEOPLE))

def export_all(folder):
    import json, os
    with open(os.path.join(folder, "people.json"), "w", encoding="utf-8") as fh:
        json.dump(PEOPLE, fh, ensure_ascii=False, separators=(",", ":"))
    for o in bpy.data.objects: o.select_set(False)
    common = dict(export_format='GLB', export_extras=True, export_cameras=False, export_lights=False,
                  export_apply=True, export_image_format='JPEG', export_jpeg_quality=82)
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "tower.glb"),
                              export_meshopt_compression_enable=True, **common)
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, "tower_raw.glb"), **common)
    ns = {"__name__": "glb_to_gltf_json"}
    exec(open(r"C:\video\素材\ai-office-building\tools\glb_to_gltf_json.py", encoding="utf-8").read(), ns)
    for n in ("tower", "tower_raw"):
        ns["convert"](os.path.join(folder, n + ".glb"), os.path.join(folder, n + ".gltf.json"))
        print(n, round(os.path.getsize(os.path.join(folder, n + ".gltf.json"))/1e6, 2), "MB")

exec(open(r"C:\video\素材\ai-office-building\blender\interior.py", encoding="utf-8").read(), globals())
exec(open(r"C:\video\素材\ai-office-building\blender\campus_v2.py", encoding="utf-8").read(), globals())
build_all()
if EXPORT_WEB: export_all(r"C:\video\素材\ai-office-building\web")
bpy.ops.wm.save_as_mainfile(filepath=r"C:\video\素材\ai-office-building\blender\ai_green_tower.blend")
