# Phase 3 — Golden Floor build (run inside Blender 5.x via MCP):
#   exec(open(r"...\scripts\build_golden_floor.py", encoding="utf-8").read(), {"__name__": "__main__"})
# Input : blender/master/ai_green_tower_v3_graybox.blend (Phase 2, Gate A approved) + blueprints/*.json
#         + Poly Haven CC0 assets (scripts/fetch_golden_assets.py) + vegetation_library.blend (CC0).
# Output: blender/master/ai_green_tower_v3_golden.blend
#   * Golden floors: 3F FL-OFF-P001 (standard office) and 5F FL-RES-001 (two 20-ping units; unit A is the reviewed one).
#   * Same blueprint coordinates as the graybox: walls / doors / furniture rectangles are not moved, so the Phase 2
#     clearance / navigation results still describe this model (validate_golden.py checks the footprints).
#   * Facade materials and window frames are applied to the whole building (the facade is one system);
#     the interiors of the other floors stay graybox until Gate B.
import bpy, json, math, os, sys, importlib
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
SRC = os.path.join(ROOT, "blender", "master", "ai_green_tower_v3_graybox.blend")
DST = os.path.join(ROOT, "blender", "master", "ai_green_tower_v3_golden.blend")
GOLDEN = ["FL-LOBBY", "FL-REC", "FL-OFF-P001", "FL-RES-001", "FL-ROOF"]   # one representative floor per type (Phase 4)
VEG_LIB = os.path.join(ROOT, "blender", "assets", "vegetation_library.blend")

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import golden_lib as GL; importlib.reload(GL)
import golden_furniture as GF; importlib.reload(GF)

BB = json.load(open(os.path.join(ROOT, "blueprints", "BuildingBlueprint.json"), encoding="utf-8"))
LAY = json.load(open(os.path.join(ROOT, "blueprints", "FloorLayouts.json"), encoding="utf-8"))["layouts"]
MAN = json.load(open(os.path.join(ROOT, "blueprints", "GoldenAssetManifest.json"), encoding="utf-8"))
STACK = {f["stable_id"]: f for f in BB["graybox_stack"]}
FT = BB["floor_types"]
OUTER = BB["body"]["outer"]; INNER = BB["body"]["inner"] if "inner" in BB["body"] else [-8.75, -6.75, 8.75, 6.75]

HIDE_ALWAYS = ["PROXY_HUMAN", "DOOR_SWEEP", "NAV_CLEARANCE", "NAV_OBSTACLES", "NAV_WALKABLE", "COLLISION",
               "CORE_MAIN_CORRIDOR", "CORE_ELEVATOR_LOBBY", "CORE_FLOOR_OPENINGS", "ASSET_ANCHORS"]
HIDE_GOLDEN = ["PROXY_FURNITURE"]
# Blueprint species -> vegetation_library product (all CC0). A product counts as the species only when it IS that
# plant (EXACT); every other placement is a stand-in and is written to REPORT["substitutions"] — no silent swaps.
SPECIES = {"虎尾蘭": "IND_Variegated_Terracotta", "橡膠樹": "IND_FloorPlant_Terracotta", "金錢樹": "IND_MoneyTree_S",
           "琴葉榕": "IND_MoneyTree_L", "天堂鳥": "IND_FloorPlant_Terracotta", "橄欖樹": "IND_MoneyTree_M",
           "大型室內觀葉": "IND_MoneyTree_L", "龜背芋": "IND_Anthurium_Pot", "棕櫚": "IND_MoneyTree_S", "蕨類": "IND_Fern_Bowl",
           "景觀樹": "TREE"}
# per-id choices kept from the Gate B review (residential units): small slots, so the smaller product is used
PLANT_ID = {"A.PLT.LIV": "IND_FloorPlant_Terracotta", "B.PLT.LIV": "IND_MoneyTree_S"}
# what each product really is (Pachira aquatica = 馬拉巴栗／發財樹; 金錢樹 in Taiwan is usually Zamioculcas, so not exact)
EXACT = {"IND_MoneyTree_S": {"馬拉巴栗", "發財樹", "大型室內觀葉"}, "IND_MoneyTree_M": {"馬拉巴栗", "發財樹", "大型室內觀葉"},
         "IND_MoneyTree_L": {"馬拉巴栗", "發財樹", "大型室內觀葉"}, "IND_Fern_Bowl": {"蕨類"},
         "OUT_Tree_Burkea": {"景觀樹"}, "OUT_Tree_Coastal": {"景觀樹"}}
TREES = ["OUT_Tree_Burkea", "OUT_Tree_Coastal"]       # candidates for 景觀樹; the build picks product + heading per slot
PLANTER_PRODUCT = "IND_Trough_2m"                                 # every 2.0 x 0.5 m terrace planter
BED_PLANTS = dict(shrub=["OUT_Shrub_Lanceolate_d", "OUT_Shrub_Searsia_e", "OUT_Shrub_Lanceolate_b", "OUT_Shrub_Searsia_d"],
                  grass=["OUT_Grass_large_a", "OUT_Grass_tall_a", "OUT_Grass_mid_a", "OUT_Grass_large_b", "OUT_Grass_tall_b"],
                  flower=["OUT_Flower_Gazania_h", "OUT_Flower_Periwinkle_01", "OUT_Flower_Gazania_f", "OUT_Flower_Periwinkle_03"])
CANOPY_CLEAR = 2.2        # m above the walking surface: tree canopy outside its own bed must stay above this (crown lifting)
def plant_product(f):
    if f["id"] in PLANT_ID: return PLANT_ID[f["id"]]
    return SPECIES.get(f.get("species"), "IND_FloorPlant_Terracotta")
REPORT = dict(floors=GOLDEN, furniture={}, models={}, plants=[], lights=0, substitutions=[], hidden_graybox=[], decor=[])

# ------------------------------------------------------------------ helpers
def boxes_of(ob):
    """Graybox objects are unions of axis-aligned boxes written 8 verts at a time (make_obj)."""
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    out = []
    for i in range(0, len(vs) - 7, 8):
        ch = vs[i:i + 8]; xs, ys, zs = zip(*[(p.x, p.y, p.z) for p in ch])
        out.append((min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)))
    return out

def world_kit(name, col, props=None):
    return GL.Kit(name, [0, 0, 1, 1], "S", 0.0, col, props)       # identity frame: u = x, v = y, z = z

def hide(ob, why):
    ob.hide_render = True; ob.hide_viewport = True; ob["golden_hidden"] = why
    REPORT["hidden_graybox"].append(ob.name)

def inside(p, r, tol=0.0):
    return r[0] - tol <= p[0] <= r[2] + tol and r[1] - tol <= p[1] <= r[3] + tol

# ------------------------------------------------------------------ setup
def open_source():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    bpy.ops.wm.save_as_mainfile(filepath=DST)

def hide_overlays():
    for c in bpy.data.collections:
        base, _, fl = c.name.partition("|")
        if base in HIDE_ALWAYS or (base in HIDE_GOLDEN and fl in GOLDEN):
            c.hide_render = True; c.hide_viewport = True

# ------------------------------------------------------------------ walls
def classify_wall_faces(ob, P, floor_rooms, terr_rects, golden):
    me = ob.data; GL.metre_uv(me)
    kind = ob.get("wall_kind", ""); cat = ob.get("category", "")
    mats = [P["plaster"], P["facade"], P["marble"], P["stone"], P["walnut"]]
    me.materials.clear()
    for m in mats: me.materials.append(m)
    wet = [r for rid, rs in floor_rooms.items() if rid.endswith("BATH") or "WC" in rid or rid == "CHANGE" for r in rs]
    for p in me.polygons:
        c = ob.matrix_world @ p.center; n = p.normal; idx = 0
        if abs(n.z) > 0.9: idx = 0
        elif kind == "ext" or cat.startswith(("WALL_EXTERIOR", "ARCH_EXTERIOR")):
            out = not inside(c, INNER, -0.005) or any(inside(c, r, 0.01) for r in terr_rects)
            idx = 1 if out else 0
        elif golden and any(inside(c, r, 0.02) for r in wet) and c.z - ob.get("z0", 0) < 99:
            idx = 2
        elif golden and kind == "core" and 3.5 < c.y < 3.6 and n.y < -0.5:
            idx = 4                                                    # lift-lobby wall: walnut veneer cladding
        p.material_index = idx

def facade_pass(P):
    terr = []
    for t in BB.get("terraces", []): pass
    for fid, fl in STACK.items():
        L = LAY.get(fl["type"]);
        if not L: continue
        rooms = {r["id"]: r["rects"] for r in L["rooms"]}
        tr = [r for t in L.get("terraces", []) for r in t.get("rects", [t["rect"]])]
        for ob in [o for o in bpy.data.objects if o.name.startswith(fid + ".") and o.type == "MESH"]:
            cat = ob.get("category", "")
            if ob.get("wall_kind") and (fid in GOLDEN or ob.get("wall_kind") == "ext"):
                if ob.get("wall_kind") in ("glass", "rail"): continue
                classify_wall_faces(ob, P, rooms, tr, fid in GOLDEN)
            elif cat == "ARCH_FLOORS" and ob.name.endswith(".SLAB"):
                GL.metre_uv(ob.data)
                ob.data.materials.append(P["concrete"])
                ci = len(ob.data.materials) - 1
                for p in ob.data.polygons:
                    if abs(p.normal.z) < 0.5: p.material_index = ci

def windows_pass(P):
    col = GL.collection("GOLDEN_FACADE")
    for ob in [o for o in bpy.data.objects if o.get("category") == "ARCH_WINDOWS" and o.type == "MESH" and ".W." in o.name]:
        b = boxes_of(ob)[0]; x0, y0, z0, x1, y1, z1 = b
        ax = "x" if (x1 - x0) > (y1 - y0) else "y"
        K = world_kit(ob.name + ".FRAME", col, dict(element_id=ob.get("element_id", ob.name), golden_part="window_frame",
                                                     floor_id=ob.get("floor_id", "")))
        fw, fd = 0.05, 0.07
        a0, a1 = (x0, x1) if ax == "x" else (y0, y1); tc = ((y0 + y1) if ax == "x" else (x0 + x1)) / 2
        def B(p0, p1, q0, q1, za, zb, m):
            if ax == "x": K.box(p0, q0, za, p1, q1, zb, m, bev=0.002)
            else: K.box(q0, p0, za, q1, p1, zb, m, bev=0.002)
        B(a0, a1, tc - fd/2, tc + fd/2, z0, z0 + fw, P["frame"]); B(a0, a1, tc - fd/2, tc + fd/2, z1 - fw, z1, P["frame"])
        B(a0, a0 + fw, tc - fd/2, tc + fd/2, z0, z1, P["frame"]); B(a1 - fw, a1, tc - fd/2, tc + fd/2, z0, z1, P["frame"])
        n = max(1, round((a1 - a0) / 1.5))
        for i in range(1, n):
            m = a0 + i * (a1 - a0) / n; B(m - 0.025, m + 0.025, tc - fd/2, tc + fd/2, z0, z1, P["frame"])
        if z1 - z0 > 2.2:                                                     # transom
            B(a0, a1, tc - fd/2, tc + fd/2, z0 + 2.4 - 0.025, z0 + 2.4 + 0.025, P["frame"])
        K.finish()
        ob.data.materials.clear(); ob.data.materials.append(P["glass_tint"]); GL.metre_uv(ob.data)

def graybox_finish(P):
    """Phase 4: remaining whole-building graybox pieces get real finishes (or give way to their golden replacement)."""
    for name, m in (("FL-LOBBY.CANOPY", "concrete"), ("RF.PENTHOUSE.ROOF", "concrete"),
                    ("CORE.LIFT.OVERRUN", "concrete"), ("CORE.LIFT.PIT", "concrete")):
        ob = bpy.data.objects.get(name)
        if ob: GL.metre_uv(ob.data); ob.data.materials.clear(); ob.data.materials.append(P[m])
    for name, why in (("FL-ROOF.RF.PAV.POSTS.ROOF", "replaced by golden pergola (PAVILION_POSTS)"),
                      ("FL-ROOF.RING_PATH", "replaced by golden deck finish")):
        ob = bpy.data.objects.get(name)
        if ob: hide(ob, why)

# ------------------------------------------------------------------ golden floor architecture
FLOOR_MAT = {"RES": lambda r: ("marble" if r["id"].endswith("BATH") else "deck" if r["use"] == "terrace" else
                               "stone" if r["use"] == "public" else "wood_floor" if r["use"] == "residence" else None),
             "OFFICE": lambda r: ("marble" if r["use"] == "wc" else "deck" if r["use"] == "terrace" else
                                  "stone" if r["use"] in ("public", "service") else "office_floor" if r["use"] in ("office", "meeting", "focus") else None),
             # Phase 4: lobby = marble public floor + oak in the seated / work corners
             "LOBBY": lambda r: ("wood_floor" if r["id"] in ("WAITING", "TEMP_WORK") else "marble" if r["use"] in ("public", "wc") else None),
             # recreation: rubber in the gym, oak in the lounges, stone in circulation, marble in wc / changing, deck outside
             "REC": lambda r: ("gym_floor" if r["id"] == "GYM" else "wood_floor" if r["use"] == "recreation" else
                               "marble" if r["use"] in ("wc", "service") else "deck" if r["use"] == "terrace" else
                               "stone" if r["use"] == "public" else None),
             # roof: timber deck on the walking ring / east garden, stone in the hall and under the landscape island
             "ROOF": lambda r: ("deck" if r["id"] in ("RING", "EAST_GARDEN") else "stone" if r["use"] in ("public", "garden") else None)}

# open floor between rooms that no blueprint room covers (REC: between billiard, cafe and hall) — same finish as its neighbours
FINISH_FILL = {"REC": [([-5.15, -2.3, -2.9, -0.5], "wood_floor")]}

def floor_finishes(fid, L, Z, P, col):
    K = world_kit(f"{fid}.GF.FLOOR_FINISH", col, dict(floor_id=fid, golden_part="floor_finish", walkable=True))
    for i, r in enumerate(L["rooms"]):
        m = FLOOR_MAT[L_type(fid)](r)
        if not m: continue
        for rc in r["rects"]:
            K.box(rc[0], rc[1], Z + 0.0005 + i * 0.0002, rc[2], rc[3], Z + 0.012 + i * 0.0002, P[m], bev=0.0)
    for rc, m in FINISH_FILL.get(L_type(fid), []):
        K.box(rc[0], rc[1], Z + 0.0003, rc[2], rc[3], Z + 0.0118, P[m], bev=0.0)
    K.finish()

def L_type(fid): return STACK[fid]["type"]

def wall_cover(L, axis, e, tol=0.02):
    """Intervals (along the other axis) where a wall face lies on the line axis = e, minus door/full-height openings."""
    cov = []
    for w in L["walls"]:
        x0, y0, x1, y1 = w["rect"]
        if axis == "y":       # horizontal line y = e
            if not (abs(y0 - e) < tol or abs(y1 - e) < tol): continue
            a0, a1 = x0, x1
            ops = [o["rough"] for o in w["openings"] if w["axis"] == "x" and (o["type"] != "window" or o.get("sill", 0) < 0.1)]
        else:
            if not (abs(x0 - e) < tol or abs(x1 - e) < tol): continue
            a0, a1 = y0, y1
            ops = [o["rough"] for o in w["openings"] if w["axis"] == "y" and (o["type"] != "window" or o.get("sill", 0) < 0.1)]
        segs = [(a0, a1)]
        for r0, r1 in ops:
            nxt = []
            for s0, s1 in segs:
                if r1 <= s0 or r0 >= s1: nxt.append((s0, s1)); continue
                if r0 > s0: nxt.append((s0, r0))
                if r1 < s1: nxt.append((r1, s1))
            segs = nxt
        cov += segs
    return cov

def baseboards(fid, L, Z, P, col):
    K = world_kit(f"{fid}.GF.BASEBOARD", col, dict(floor_id=fid, golden_part="baseboard"))
    t, h = 0.012, 0.08
    for r in L["rooms"]:
        if r["use"] in ("core", "terrace", "wc", "garden") or r["id"].endswith("BATH") or r["id"] == "CHANGE": continue
        for rc in r["rects"]:
            x0, y0, x1, y1 = rc
            for (axis, e, a0, a1, inward) in (("y", y0, x0, x1, +1), ("y", y1, x0, x1, -1), ("x", x0, y0, y1, +1), ("x", x1, y0, y1, -1)):
                for s0, s1 in wall_cover(L, axis, e):
                    s0, s1 = max(s0, a0), min(s1, a1)
                    if s1 - s0 < 0.05: continue
                    if axis == "y": K.box(s0, e, Z + 0.012, s1, e + inward * t, Z + 0.012 + h, P["paint_white"], bev=0.002)
                    else: K.box(e, s0, Z + 0.012, e + inward * t, s1, Z + 0.012 + h, P["paint_white"], bev=0.002)
    K.finish()

def slide_leaves(fid, w, o, Z, P, col):
    """Sliding glass door, leaves CLOSED over the rough opening. One object per leaf (golden_part door_leaf) carrying
    slide_axis / slide_dist (Blender metres, signed): the web viewer moves the leaf by slide_dist × open.
    Double doors part in the middle; a single leaf slides towards the longer stretch of its wall."""
    oid, n = o["id"], o.get("leaves", 1)
    x0, y0, x1, y1 = w["rect"]; ax = w["axis"]
    w0, w1, t0, t1 = (x0, x1, y0, y1) if ax == "x" else (y0, y1, x0, x1)
    r0, r1 = o["rough"]; z0, z1 = Z + 0.012, Z + o.get("head", 2.25)
    tc = (t0 + t1) / 2 + max(0.0, min(0.06, (t1 - t0) / 2 - 0.03))      # off the wall centre line: no z-fight with fixed glass
    if n == 2:
        c = (r0 + r1) / 2; spans = [(r0, c - 0.004, -1), (c + 0.004, r1, 1)]
    else:
        spans = [(r0, r1, 1 if (w1 - r1) >= (r0 - w0) else -1)]
    f = 0.045
    for i, (a, b, d) in enumerate(spans):
        K = world_kit(f"{fid}.GF.{oid}.L{i}", col, dict(floor_id=fid, element_id=oid, golden_part="door_leaf", door_type=o["type"],
                                                         slide_axis=ax, slide_dist=round(d * (b - a - 0.04), 3)))
        def bx(u0, u1, v0, v1, za, zb, m, bev=0.002):
            if ax == "x": K.box(u0, v0, za, u1, v1, zb, m, bev=bev)
            else: K.box(v0, u0, za, v1, u1, zb, m, bev=bev)
        bx(a, b, tc - 0.02, tc + 0.02, z0, z0 + f, P["frame"]); bx(a, b, tc - 0.02, tc + 0.02, z1 - f, z1, P["frame"])
        bx(a, a + f, tc - 0.02, tc + 0.02, z0, z1, P["frame"]); bx(b - f, b, tc - 0.02, tc + 0.02, z0, z1, P["frame"])
        bx(a + f, b - f, tc - 0.006, tc + 0.006, z0 + f, z1 - f, P["glass"], bev=0)
        K.finish()

def door_details(fid, L, Z, P, col):
    ops = {o["id"]: (w, o) for w in L["walls"] for o in w["openings"]}
    for ob in [o for o in bpy.data.objects if o.name.startswith(fid + ".D.") and o.get("category") == "ARCH_DOORS"]:
        oid = ob.name[len(fid) + 1:]
        if oid not in ops: continue
        w, o = ops[oid]
        if o["type"] == "lift_door":                    # centre-opening landing door: two steel leaves, each slides into the wall
            bx = sorted(boxes_of(ob), key=lambda b: b[0] + b[1])
            ax = "x" if (bx[0][3] - bx[0][0]) > (bx[0][4] - bx[0][1]) else "y"
            for i, b in enumerate(bx):
                wd = (b[3] - b[0]) if ax == "x" else (b[4] - b[1])
                KL = world_kit(f"{fid}.GF.{oid}.L{i}", col, dict(floor_id=fid, element_id=oid, golden_part="door_leaf", door_type="lift_landing_door",
                                                                  slide_axis=ax, slide_dist=round((-1 if i == 0 else 1) * (wd - 0.02), 3)))
                KL.box(*b, P["steel"], bev=0.002)
                KL.finish()
            hide(ob, "replaced by centre-opening golden leaves"); continue
        if o.get("swing") == "slide":                   # sliding glass: leaves modelled CLOSED over the opening (runtime slides them open)
            slide_leaves(fid, w, o, Z, P, col)
        K = world_kit(f"{fid}.GF.{oid}", col, dict(floor_id=fid, element_id=oid, golden_part="door_frame" if o.get("swing") == "slide" else "door",
                                                    door_type=o["type"]))
        res = L_type(fid) == "RES"
        leaf_m = P["oak"] if res else P["walnut"]
        for b in ([] if o.get("swing") == "slide" else boxes_of(ob)):
            x0, y0, z0, x1, y1, z1 = b
            thin = "x" if (x1 - x0) < (y1 - y0) else "y"
            if True:                                        # hinged leaf, drawn open 90° exactly where the graybox leaf is
                K.box(x0, y0, z0, x1, y1, z1, leaf_m, bev=0.003)
                # lever handles near the free edge (far from the wall), both faces
                if thin == "x":
                    wall_t = (w["rect"][1] + w["rect"][3]) / 2
                    free = y1 if abs(y1 - wall_t) > abs(y0 - wall_t) else y0; vy = free - math.copysign(0.07, free - wall_t)
                    for sx, xf in ((-1, x0), (1, x1)):
                        K.cyl(xf, vy, Z + 1.0, 0.025, sx * 0.008, P["metal_dark"], seg=20, axis="u")
                        K.box(min(xf, xf + sx * 0.05), vy - 0.008, Z + 0.99, max(xf, xf + sx * 0.05), vy + 0.008, Z + 1.01, P["metal_dark"], bev=0.003)
                        K.box(min(xf + sx * 0.04, xf + sx * 0.055), vy - math.copysign(0.13, free - wall_t) * 0 - 0.0, Z + 0.99,
                              max(xf + sx * 0.04, xf + sx * 0.055), vy - math.copysign(0.13, free - wall_t), Z + 1.01, P["metal_dark"], bev=0.003)
                else:
                    wall_t = (w["rect"][0] + w["rect"][2]) / 2
                    free = x1 if abs(x1 - wall_t) > abs(x0 - wall_t) else x0; ux = free - math.copysign(0.07, free - wall_t)
                    for sy, yf in ((-1, y0), (1, y1)):
                        K.cyl(ux, yf, Z + 1.0, 0.025, sy * 0.008, P["metal_dark"], seg=20, axis="v")
                        K.box(ux - 0.008, min(yf, yf + sy * 0.05), Z + 0.99, ux + 0.008, max(yf, yf + sy * 0.05), Z + 1.01, P["metal_dark"], bev=0.003)
                        K.box(ux, min(yf + sy * 0.04, yf + sy * 0.055), Z + 0.99, ux - math.copysign(0.13, free - wall_t),
                              max(yf + sy * 0.04, yf + sy * 0.055), Z + 1.01, P["metal_dark"], bev=0.003)
        # architrave on both wall faces (hinged and sliding doors)
        x0, y0, x1, y1 = w["rect"]; r0, r1 = o["rough"]; hd = Z + o.get("head", 2.25)
        if o["type"] != "opening" and o.get("head", 2.25) < 3.0:
            a, d = 0.065, 0.014
            if w["axis"] == "x":
                for (q0, q1) in ((y0 - d, y0), (y1, y1 + d)):
                    K.box(r0 - 0.012, q0, Z + 0.012, r0 + a - 0.012, q1, hd + a - 0.012, P["charcoal"], bev=0.002)
                    K.box(r1 - a + 0.012, q0, Z + 0.012, r1 + 0.012, q1, hd + a - 0.012, P["charcoal"], bev=0.002)
                    K.box(r0 - 0.012, q0, hd - 0.012, r1 + 0.012, q1, hd + a - 0.012, P["charcoal"], bev=0.002)
            else:
                for (q0, q1) in ((x0 - d, x0), (x1, x1 + d)):
                    K.box(q0, r0 - 0.012, Z + 0.012, q1, r0 + a - 0.012, hd + a - 0.012, P["charcoal"], bev=0.002)
                    K.box(q0, r1 - a + 0.012, Z + 0.012, q1, r1 + 0.012, hd + a - 0.012, P["charcoal"], bev=0.002)
                    K.box(q0, r0 - 0.012, hd - 0.012, q1, r1 + 0.012, hd + a - 0.012, P["charcoal"], bev=0.002)
        K.finish(); hide(ob, "replaced by golden door")

def stair_core(fid, P):
    for ob in [o for o in bpy.data.objects if o.name.startswith(fid + ".STAIR.") and o.type == "MESH"]:
        GL.metre_uv(ob.data)
        m = {"FLIGHTS": "stone", "LANDINGS": "stone", "HANDRAILS": "metal_dark", "WELL_GUARD": "glass"}.get(ob.name.split(".")[-1])
        if m: ob.data.materials.clear(); ob.data.materials.append(P[m])
    for ob in [o for o in bpy.data.objects if o.name.startswith(fid + ".LIFT.") and o.type == "MESH"]:
        ob.data.materials.clear(); ob.data.materials.append(P["steel"] if "CALL" in ob.name else P["screen_on"])
    ce = bpy.data.objects.get(f"{fid}.CEILING")
    if ce: GL.metre_uv(ce.data); ce.data.materials.clear(); ce.data.materials.append(P["ceiling"])
    sl = bpy.data.objects.get(f"{fid}.SLAB")

def glass_partitions(fid, L, Z, P, col):
    """Glass walls (meeting room, shower screens): clear glass + slim black frame."""
    K = world_kit(f"{fid}.GF.GLASS_FRAMES", col, dict(floor_id=fid, golden_part="glass_frame"))
    for ob in [o for o in bpy.data.objects if o.name.startswith(fid + ".") and o.get("wall_kind") == "glass"]:
        ob.data.materials.clear(); ob.data.materials.append(P["glass"]); GL.metre_uv(ob.data)
        for (x0, y0, z0, x1, y1, z1) in boxes_of(ob):
            if (z1 - z0) < 0.3: continue
            f = 0.04
            if (x1 - x0) < (y1 - y0):
                K.box(x0 - 0.005, y0, z0, x1 + 0.005, y1, z0 + f, P["frame"]); K.box(x0 - 0.005, y0, z1 - f, x1 + 0.005, y1, z1, P["frame"])
            else:
                K.box(x0, y0 - 0.005, z0, x1, y1 + 0.005, z0 + f, P["frame"]); K.box(x0, y0 - 0.005, z1 - f, x1, y1 + 0.005, z1, P["frame"])
    K.finish()

def terraces(fid, L, Z, P, col):
    K = world_kit(f"{fid}.GF.TERRACE_RAILS", col, dict(floor_id=fid, golden_part="terrace_rail"))
    for ob in [o for o in bpy.data.objects if o.name.startswith(fid + ".") and o.get("category") == "ARCH_BALCONIES"]:
        GL.metre_uv(ob.data)
        if ".RAIL" in ob.name:
            for (x0, y0, z0, x1, y1, z1) in boxes_of(ob):
                if (x1 - x0) > (y1 - y0):
                    c = (y0 + y1) / 2
                    K.box(x0, c - 0.006, z0 + 0.06, x1, c + 0.006, z1 - 0.06, P["glass"], bev=0)
                    K.box(x0, c - 0.025, z1 - 0.06, x1, c + 0.025, z1, P["metal_dark"], bev=0.004)
                    K.box(x0, c - 0.03, z0, x1, c + 0.03, z0 + 0.08, P["metal_dark"], bev=0.003)
                else:
                    c = (x0 + x1) / 2
                    K.box(c - 0.006, y0, z0 + 0.06, c + 0.006, y1, z1 - 0.06, P["glass"], bev=0)
                    K.box(c - 0.025, y0, z1 - 0.06, c + 0.025, y1, z1, P["metal_dark"], bev=0.004)
                    K.box(c - 0.03, y0, z0, c + 0.03, y1, z0 + 0.08, P["metal_dark"], bev=0.003)
            hide(ob, "replaced by golden rail")
        else:
            ob.data.materials.clear(); ob.data.materials.append(P["concrete"])
    K.finish()

# ------------------------------------------------------------------ furniture
def nearest(f, cands, max_d=1.6):
    cx, cy = (f["rect"][0] + f["rect"][2]) / 2, (f["rect"][1] + f["rect"][3]) / 2
    best = min(cands, key=lambda g: math.hypot((g["rect"][0] + g["rect"][2]) / 2 - cx, (g["rect"][1] + g["rect"][3]) / 2 - cy), default=None)
    if best and math.hypot((best["rect"][0] + best["rect"][2]) / 2 - cx, (best["rect"][1] + best["rect"][3]) / 2 - cy) <= max_d: return best
    return None

def infer_back(f, L, by_id):
    if f.get("back"): return f["back"]
    t, fid = f["type"], f["id"]
    x0, y0, x1, y1 = f["rect"]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if t == "CHAIR":
        d = by_id.get(fid.rsplit(".", 1)[0]) or nearest(f, [g for g in by_id.values() if g["type"] == "DESK" and g.get("room") == f.get("room")])
        if d:
            dx, dy = (d["rect"][0] + d["rect"][2]) / 2 - cx, (d["rect"][1] + d["rect"][3]) / 2 - cy
            return ("W" if dx > 0 else "E") if abs(dx) > abs(dy) else ("S" if dy > 0 else "N")
    if t == "DESK":
        c = by_id.get(fid + ".CHAIR") or nearest(f, [g for g in by_id.values() if g["type"] == "CHAIR" and g.get("room") == f.get("room")])
        if c:
            dx, dy = (c["rect"][0] + c["rect"][2]) / 2 - cx, (c["rect"][1] + c["rect"][3]) / 2 - cy
            return ("W" if dx > 0 else "E") if abs(dx) > abs(dy) else ("S" if dy > 0 else "N")
    best, side = 0.25, "S"
    for w in L["walls"]:
        wx0, wy0, wx1, wy1 = w["rect"]
        for s, gap, ov in (("S", y0 - wy1, min(x1, wx1) - max(x0, wx0)), ("N", wy0 - y1, min(x1, wx1) - max(x0, wx0)),
                           ("W", x0 - wx1, min(y1, wy1) - max(y0, wy0)), ("E", wx0 - x1, min(y1, wy1) - max(y0, wy0))):
            if -0.01 <= gap < best and ov > 0.1: best, side = gap, s
    return side

def against_wall(f, back, L):
    x0, y0, x1, y1 = f["rect"]
    for w in L["walls"]:
        wx0, wy0, wx1, wy1 = w["rect"]
        if back == "S" and -0.01 <= y0 - wy1 < 0.15 and min(x1, wx1) - max(x0, wx0) > 0.3: return True
        if back == "N" and -0.01 <= wy0 - y1 < 0.15 and min(x1, wx1) - max(x0, wx0) > 0.3: return True
        if back == "W" and -0.01 <= x0 - wx1 < 0.15 and min(y1, wy1) - max(y0, wy0) > 0.3: return True
        if back == "E" and -0.01 <= wx0 - x1 < 0.15 and min(y1, wy1) - max(y0, wy0) > 0.3: return True
    return False

def back_windows(f, back, L):
    """Windows in the wall directly behind f, as (u0, u1, sill, head) in the furniture's local frame (see golden_lib.frame)."""
    x0, y0, x1, y1 = f["rect"]; out = []
    for w in L["walls"]:
        wx0, wy0, wx1, wy1 = w["rect"]
        hit = ((back == "S" and -0.01 <= y0 - wy1 < 0.15) or (back == "N" and -0.01 <= wy0 - y1 < 0.15) or
               (back == "W" and -0.01 <= x0 - wx1 < 0.15) or (back == "E" and -0.01 <= wx0 - x1 < 0.15))
        if not hit: continue
        for op in w["openings"]:
            if op["type"] != "window": continue
            a, b = op["rough"]
            u = {"S": (a - x0, b - x0), "N": (x1 - b, x1 - a), "W": (y1 - b, y1 - a), "E": (a - y0, b - y0)}[back]
            out.append((u[0], u[1], op["sill"], op["head"]))
    return out

def load_models():
    lib = GL.collection("GOLDEN_LIBRARY"); lib.hide_render = True; lib.hide_viewport = True
    out = {}
    for mid, rec in MAN["models"].items():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, rec["gltf"]))
        new = [o for o in set(bpy.data.objects) - before]
        meshes = [o for o in new if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes: o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        if len(meshes) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        for o in new:
            if o != ob and o.name in bpy.data.objects: bpy.data.objects.remove(o)
        vs = [v.co for v in ob.data.vertices]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        off = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        for v in ob.data.vertices: v.co -= off
        for c in list(ob.users_collection): c.objects.unlink(ob)
        lib.objects.link(ob); ob.name = f"LIB.{mid}"; ob["golden_source"] = rec["url"]; ob["license"] = "CC0 1.0"
        out[mid] = dict(ob=ob, size=(mx - mn))
    return out

def place_model(M, mid, name, col, loc, rot_z, scale=1.0, props=None):
    src = M[mid]["ob"]; o = src.copy(); o.name = name
    o.rotation_mode = "XYZ"                                  # glTF imports come in as QUATERNION
    o.location = loc; o.rotation_euler = (0, 0, rot_z); o.scale = (scale, scale, scale)
    col.objects.link(o)
    for k, v in (props or {}).items(): o[k] = v
    REPORT["models"][name] = mid
    return o

def load_plants(names):
    with bpy.data.libraries.load(VEG_LIB, link=True) as (src, dst):
        dst.collections = [f"PROD_{n}" for n in names if f"PROD_{n}" in src.collections]
    return {c.name[5:]: c for c in dst.collections if c}

VEG = json.load(open(os.path.join(ROOT, "blueprints", "VegetationManifest.json"), encoding="utf-8"))

def place_plant(PL, prod, f, Z, col, rot=0.0, z_off=0.012):
    """Potted plant / trough in its blueprint slot. The pot must fit the slot (scale <= slot / footprint); a plant may grow
    toward the blueprint height (proxy h) up to 1.6x, never shrink below what the slot allows."""
    x0, y0, x1, y1 = f["rect"]; pr = VEG["products"][prod]; fp = pr["footprint_m"]
    w, d = x1 - x0, y1 - y0
    if (w < d) != (fp[0] < fp[1]) and max(fp) / min(fp) > 1.5:   # long product in a rotated slot (e.g. trough along y)
        rot = math.pi / 2; w, d = d, w
    elif max(fp) / min(fp) > 1.5: rot = 0.0
    grow = max(1.0, f.get("h", 0) / pr["height_m"]) if pr["category"] != "trough" else 1.0
    s = min(w / fp[0], d / fp[1], grow, 1.6) * 0.98
    e = bpy.data.objects.new(f"{f['_floor']}.GF.{f['id']}", None)
    e.instance_type = "COLLECTION"; e.instance_collection = PL[prod]
    e.location = ((x0 + x1) / 2, (y0 + y1) / 2, Z + z_off); e.rotation_euler.z = rot; e.scale = (s, s, s)
    e["element_id"] = f["id"]; e["product"] = prod; e["floor_id"] = f["_floor"]; e["golden_part"] = "plant"
    col.objects.link(e)
    REPORT["plants"].append(dict(id=f["id"], floor=f["_floor"], product=prod, scale=round(s, 3), kind="pot",
                                 height=round(pr["height_m"] * s, 2), species=f.get("species"),
                                 footprint=[round(fp[0] * s, 3), round(fp[1] * s, 3)], rect=f["rect"]))
    return e

def log_species(fid, f, prod):
    sp = f.get("species")
    if sp and sp not in EXACT.get(prod, set()):
        REPORT["substitutions"].append(f"{fid} {f['id']} {sp}: CC0 替代品 {prod}（{VEG['products'][prod]['zh']}）")

# ------------------------------------------------------------------ trees (roof): realised + crown-lifted copies
def _product_points(coll):
    """World-space (product-local) vertex arrays of every mesh inside a vegetation product collection (nested instances)."""
    import numpy as np
    from mathutils import Matrix
    out = []
    def walk(c, PM):
        for o in c.all_objects:
            M = PM @ o.matrix_world
            if o.type == "EMPTY" and o.instance_collection:
                walk(o.instance_collection, M @ Matrix.Translation(-o.instance_collection.instance_offset))
            elif o.type == "MESH": out.append((o, M.copy()))
    walk(coll, Matrix())
    return out

def tree_keep_mask(cx, cy, z, Z, zone, blockers, slot=None):
    """True where tree geometry may stay: inside the building, and outside its own bed only above CANOPY_CLEAR,
    never inside another object's volume (pavilion, walls, furniture)."""
    import numpy as np
    keep = (cx > OUTER[0] + 0.15) & (cx < OUTER[2] - 0.15) & (cy > OUTER[1] + 0.15) & (cy < OUTER[3] - 0.15)
    inzone = (cx >= zone[0]) & (cx <= zone[2]) & (cy >= zone[1]) & (cy <= zone[3])
    keep &= inzone | (z >= Z + CANOPY_CLEAR)
    own = ((cx >= slot[0]) & (cx <= slot[2]) & (cy >= slot[1]) & (cy <= slot[3])) if slot else False   # the trunk column
    for (bx0, by0, bx1, by1, zlo, zhi) in blockers:
        keep &= own | ~((cx > bx0 - 0.1) & (cx < bx1 + 0.1) & (cy > by0 - 0.1) & (cy < by1 + 0.1) &
                        (z > Z + zlo - 0.15) & (z < Z + zhi + 0.15))
    return keep

def _np_verts(o, M, step=1):
    import numpy as np
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)[::step]
    Mn = np.array(M); return co @ Mn[:3, :3].T + Mn[:3, 3]

def place_tree(PL, f, Z, col, zone, blockers, zb=0.012):
    """Pick the tree product and heading that keep the most canopy, scale to the blueprint height, then realise a copy and
    delete the faces that would hang into the walkway / leave the building (crown lifting, as done for real roof gardens)."""
    import numpy as np, bmesh
    from mathutils import Matrix
    x0, y0, x1, y1 = f["rect"]; tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
    best = None
    for prod in TREES:
        pr = VEG["products"][prod]; s = min(1.15, f["h"] / pr["height_m"])
        parts = _product_points(PL[prod])
        P = np.concatenate([_np_verts(o, M, 25) for o, M in parts]) * s
        for k in range(8):
            a = k * math.pi / 4; ca, sa = math.cos(a), math.sin(a)
            cx = tx + P[:, 0] * ca - P[:, 1] * sa; cy = ty + P[:, 0] * sa + P[:, 1] * ca
            kept = tree_keep_mask(cx, cy, Z + zb + P[:, 2], Z, zone, blockers, f["rect"]).mean()
            score = kept * (1.0 if prod == "OUT_Tree_Burkea" else 0.97)     # Burkea: higher crown base, preferred on ties
            if best is None or score > best[0]: best = (score, prod, a, s)
    _, prod, a, s = best
    # realise: one mesh with the product's materials, in world space
    me = bpy.data.meshes.new(f"{f['_floor']}.GF.{f['id']}"); bm = bmesh.new()
    W = Matrix.Translation((tx, ty, Z + zb)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Scale(s, 4)
    mats = []
    for o, M in _product_points(PL[prod]):
        tmp = o.data.copy(); tmp.transform(W @ M)
        off = len(mats)
        for m in tmp.materials:
            mats.append(m)
        for p in tmp.polygons: p.material_index += off
        bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); bm.faces.ensure_lookup_table()
    vco = np.array([v.co[:] for v in bm.verts])
    vkeep = tree_keep_mask(vco[:, 0], vco[:, 1], vco[:, 2], Z, zone, blockers, f["rect"])
    dead = [fc for fc in bm.faces if not all(vkeep[v.index] for v in fc.verts)]
    removed = len(dead) / max(1, len(bm.faces))
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me); col.objects.link(ob)
    for pz in me.polygons: pz.use_smooth = True
    ob["element_id"] = f["id"]; ob["product"] = prod; ob["floor_id"] = f["_floor"]; ob["golden_part"] = "plant"
    ob["crown_lift_m"] = CANOPY_CLEAR; ob["zone"] = list(zone)
    vs = np.array([v.co[:] for v in me.vertices])
    base = vs[vs[:, 2] < Z + 0.9]
    tfp = [round(float(np.ptp(base[:, 0])), 3), round(float(np.ptp(base[:, 1])), 3)] if len(base) else [0, 0]
    REPORT["plants"].append(dict(id=f["id"], floor=f["_floor"], product=prod, scale=round(s, 3), kind="tree",
                                 heading_deg=round(math.degrees(a)), removed_faces=round(removed, 3),
                                 height=round(float(vs[:, 2].max() - Z), 2), species=f.get("species"),
                                 footprint=tfp, rect=f["rect"], zone=list(zone)))
    return ob

def scatter_bed(PL, f, Z, col, keepout):
    """Fill a landscape bed (planter_box) with shrubs on the centre line and grasses / flowers around them.
    Deterministic (seeded by the bed id); every instance stays inside the bed's soil area."""
    import random
    rnd = random.Random(f["id"])
    x0, y0, x1, y1 = f["rect"]; t = 0.08
    sx0, sy0, sx1, sy1 = x0 + t, y0 + t, x1 - t, y1 - t
    zs = Z + f["h"] - 0.06
    along_x = (sx1 - sx0) >= (sy1 - sy0)
    L = (sx1 - sx0) if along_x else (sy1 - sy0); Wd = (sy1 - sy0) if along_x else (sx1 - sx0)
    used = []                                             # (x, y, r)
    def free(x, y, r):
        if any(k[0] - r < x < k[2] + r and k[1] - r < y < k[3] + r for k in keepout): return False
        return all(math.hypot(x - a, y - b) > r + c for a, b, c in used)
    def put(prod, x, y, s, kind):
        e = bpy.data.objects.new(f"{f['_floor']}.GF.{f['id']}.{kind}{len(used):03d}", None)
        e.instance_type = "COLLECTION"; e.instance_collection = PL[prod]
        e.location = (x, y, zs); e.rotation_euler.z = rnd.uniform(0, 2 * math.pi); e.scale = (s, s, s)
        e["element_id"] = f"{f['id']}.{kind}"; e["product"] = prod; e["floor_id"] = f["_floor"]; e["golden_part"] = "bed_plant"
        col.objects.link(e)
    n_sh = 0
    if Wd >= 0.7:                                       # shrubs on the centre line
        pos = 0.0
        while pos < L:
            prod = BED_PLANTS["shrub"][n_sh % len(BED_PLANTS["shrub"])]; fp = max(VEG["products"][prod]["footprint_m"])
            s = min(1.0, (Wd - 0.1) / fp); r = fp * s / 2
            c = pos + r
            if c + r > L: break
            x, y = ((sx0 + c, (sy0 + sy1) / 2) if along_x else ((sx0 + sx1) / 2, sy0 + c))
            if free(x, y, r * 0.8):
                put(prod, x, y, s, "S"); used.append((x, y, r * 0.8)); n_sh += 1
            pos = c + r * 0.85 + rnd.uniform(0.05, 0.35)
    n_g = 0
    step = 0.26
    gx = sx0 + step / 2
    while gx < sx1:
        gy = sy0 + step / 2
        while gy < sy1:
            x = min(sx1 - 0.1, max(sx0 + 0.1, gx + rnd.uniform(-0.07, 0.07)))
            y = min(sy1 - 0.1, max(sy0 + 0.1, gy + rnd.uniform(-0.07, 0.07)))
            edge = min(x - sx0, sx1 - x, y - sy0, sy1 - y) < 0.22
            group = "flower" if edge or rnd.random() < 0.3 else "grass"
            prod = rnd.choice(BED_PLANTS[group]); fp = max(VEG["products"][prod]["footprint_m"])
            s = (1.5 if group == "grass" else 1.25) * rnd.uniform(0.85, 1.15)
            r = min(fp * s / 2, min(x - sx0, sx1 - x, y - sy0, sy1 - y))
            if free(x, y, 0.09):
                put(prod, x, y, s, "G"); used.append((x, y, 0.09)); n_g += 1
            gy += step
        gx += step
    REPORT.setdefault("beds", []).append(dict(id=f["id"], floor=f["_floor"], shrubs=n_sh, ground=n_g, rect=f["rect"]))

def furniture(fid, L, Z, P, col, M, PL, LIGHTS):
    by_id = {f["id"]: f for f in L["furniture"]}
    t_floor = L_type(fid)
    beds = [f for f in L["furniture"] if f["type"] == "PLANTER"]
    trees = [f for f in L["furniture"] if f["type"] == "PLANT_PROXY" and SPECIES.get(f.get("species")) == "TREE"]
    # obstacle volumes (rect, z from, z to) the canopy must not enter; the pergola is only its roof band (open below)
    blockers = [(*w["rect"], 0.0, 9.0) for w in L["walls"]] + \
               [(*f["rect"], (f["h"] - 0.35) if f["type"] == "PAVILION_POSTS" else 0.0, f["h"] + 0.1)
                for f in L["furniture"] if f["type"] not in ("PLANTER", "PLANT_PROXY")]
    for f in L["furniture"]:
        f = dict(f); f["_floor"] = fid; t = f["type"]
        if t == "PLANT_PROXY":
            prod = plant_product(f)
            if prod == "TREE":
                bed = next((b for b in beds if inside(((f["rect"][0] + f["rect"][2]) / 2, (f["rect"][1] + f["rect"][3]) / 2), b["rect"])), None)
                zone = bed["rect"] if bed else f["rect"]
                ob = place_tree(PL, f, Z, col, zone, blockers, zb=(bed["h"] - 0.06 + 0.012) if bed else 0.012)
                log_species(fid, f, ob["product"]); continue
            log_species(fid, f, prod)
            place_plant(PL, prod, f, Z, col, rot=sum(map(ord, f["id"])) % 628 / 100); continue
        if t == "PLANTER":
            x0, y0, x1, y1 = f["rect"]; dims = sorted((x1 - x0, y1 - y0))
            if dims[0] < 0.6 and dims[1] <= 2.06:          # terrace trough (2.0 x 0.5; shorter slots get a scaled trough)
                place_plant(PL, PLANTER_PRODUCT, f, Z, col); continue
            K = GL.Kit(f"{fid}.GF.{f['id']}", f["rect"], "S", Z + 0.012, col,
                       dict(element_id=f["id"], floor_id=fid, golden_part="furniture", furniture_type="PLANTER_BOX", rect=f["rect"]))
            GF.planter_box(K, P, f); K.finish()
            REPORT["furniture"][f"{fid}.{f['id']}"] = "PLANTER_BOX"
            scatter_bed(PL, f, Z, col, keepout=[tr["rect"] for tr in trees])
            continue
        back = infer_back(f, L, by_id)
        if t == "TV_CONSOLE": f["_against_wall"] = against_wall(f, back, L)
        if t == "BILLIARD_TABLE": f["_ceiling"] = FT[t_floor]["ceiling_z"] - 0.012 - 0.02   # kit z0 = floor + 0.012
        f["_windows"] = back_windows(f, back, L)
        if t == "COFFEE_TABLE" and "modern_coffee_table_01" in M:
            x0, y0, x1, y1 = f["rect"]; sz = M["modern_coffee_table_01"]["size"]
            w, d = x1 - x0, y1 - y0
            rot = 0.0 if (w >= d) == (sz.x >= sz.y) else math.pi / 2       # model long side along the rect's long side
            s = min(max(w, d) / max(sz.x, sz.y), min(w, d) / min(sz.x, sz.y))
            place_model(M, "modern_coffee_table_01", f"{fid}.GF.{f['id']}", col, ((x0 + x1) / 2, (y0 + y1) / 2, Z + 0.012), rot, s,
                        dict(element_id=f["id"], floor_id=fid, golden_part="furniture", rect=f["rect"]))
            continue
        if t == "ARMCHAIR" and "modern_arm_chair_01" in M:
            armchair(f, L, Z, col, M); continue
        b = GF.BUILDERS.get(t)
        if not b:
            REPORT["substitutions"].append(f"{fid} {f['id']} {t}: no builder, graybox proxy kept"); continue
        K = GL.Kit(f"{fid}.GF.{f['id']}", f["rect"], back, Z + 0.012, col,
                   dict(element_id=f["id"], floor_id=fid, golden_part="furniture", furniture_type=t, back=back, rect=f["rect"]))
        b(K, P, f)
        LIGHTS += [dict(l, owner=f["id"], floor=fid) for l in K.lights]
        K.finish()
        REPORT["furniture"][f"{fid}.{f['id']}"] = t

def armchair(f, L, Z, col, M):
    """Poly Haven modern_arm_chair_01 (faces -Y after import). Faces its anchor direction if the blueprint gives one,
    otherwise the nearest table in the same room. Scaled down only if the model is larger than the blueprint rect."""
    x0, y0, x1, y1 = f["rect"]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    anc = next((a for a in f.get("anchors", []) if "rot" in a), None)
    if anc: ang = math.radians(anc["rot"])
    else:
        tbl = [g for g in L["furniture"] if g["room"] == f["room"] and g["type"] in ("COFFEE_TABLE", "SIDE_TABLE", "BISTRO_TABLE")]
        g = min(tbl, key=lambda g: math.hypot((g["rect"][0] + g["rect"][2]) / 2 - cx, (g["rect"][1] + g["rect"][3]) / 2 - cy)) if tbl else None
        ang = math.atan2((g["rect"][1] + g["rect"][3]) / 2 - cy, (g["rect"][0] + g["rect"][2]) / 2 - cx) if g else math.pi / 2
    sz = M["modern_arm_chair_01"]["size"]
    ca, sa = abs(math.cos(ang + math.pi / 2)), abs(math.sin(ang + math.pi / 2))
    ex, ey = sz.x * ca + sz.y * sa, sz.x * sa + sz.y * ca          # rotated footprint
    s = min(1.0, (x1 - x0) / ex, (y1 - y0) / ey) * 0.98
    place_model(M, "modern_arm_chair_01", f"{f['_floor']}.GF.{f['id']}", col, (cx, cy, Z + 0.012), ang + math.pi / 2, s,
                dict(element_id=f["id"], floor_id=f["_floor"], golden_part="furniture", rect=f["rect"]))
    REPORT["furniture"][f"{f['_floor']}.{f['id']}"] = "ARMCHAIR(modern_arm_chair_01)"

def meeting_chairs(fid, L, Z, col, M):
    if "dining_chair_02" not in M: return
    tbl = next((f for f in L["furniture"] if f["type"] == "MEETING_TABLE"), None)
    if not tbl: return
    cx, cy = (tbl["rect"][0] + tbl["rect"][2]) / 2, (tbl["rect"][1] + tbl["rect"][3]) / 2
    for p in L.get("points", []) if isinstance(L.get("points"), list) else []:
        pass
    for a in [o for o in bpy.data.objects if o.name.startswith(f"{fid}.ANC.MEET.")]:
        x, y = a.location.x, a.location.y
        ang = math.atan2(cy - y, cx - x)                  # direction the sitter faces
        # Poly Haven chair faces -Y after import → rotate so -Y points at the table
        rot = ang + math.pi / 2
        place_model(M, "dining_chair_02", f"{fid}.GF.MEET.CHAIR.{a.name.split('.')[-1]}", col, (x, y, Z + 0.012), rot, 1.0,
                    dict(element_id=a.name, floor_id=fid, golden_part="seat_at_anchor"))

def rugs(fid, Z, P, col):
    RUGS = {"FL-LOBBY": [("WAIT.RUG", [-8.4, -5.6, -5.6, -4.0])],
            "FL-REC": [("LNG.RUG", [-1.5, -4.8, 1.5, -3.0])],
            "FL-RES-001": [("A.RUG.LIVING", [-0.35, -3.15, 2.45, -1.6]), ("A.RUG.BED", [-7.4, -5.75, -5.3, -3.25]),
                           ("B.RUG.LIVING", [4.3, -2.85, 5.45, -0.95]), ("B.RUG.BED", [5.75, 3.6, 7.95, 5.2])],
            "FL-OFF-P001": [("LNG.RUG", [-2.85, -5.6, -0.75, -4.45])]}
    K = world_kit(f"{fid}.GF.RUGS", col, dict(floor_id=fid, golden_part="rug", walkable=True))
    for rid, (x0, y0, x1, y1) in RUGS.get(fid, []):
        K.box(x0, y0, Z + 0.012, x1, y1, Z + 0.024, P["rug"], bev=0.004)
    K.finish()

# ------------------------------------------------------------------ wall art (blueprint "decor")
ART_PALETTES = [[(0.78, 0.74, 0.66), (0.55, 0.60, 0.50), (0.70, 0.45, 0.33), (0.93, 0.91, 0.86)],
                [(0.90, 0.88, 0.83), (0.40, 0.44, 0.47), (0.76, 0.66, 0.50), (0.20, 0.22, 0.24)],
                [(0.86, 0.82, 0.74), (0.62, 0.52, 0.42), (0.47, 0.55, 0.52), (0.95, 0.93, 0.89)],
                [(0.92, 0.90, 0.86), (0.72, 0.58, 0.48), (0.53, 0.57, 0.62), (0.30, 0.30, 0.28)]]

def art_mat(name, i):
    """Procedural abstract canvas (soft colour fields) — generated here, no external image."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); cr = nt.nodes.new("ShaderNodeValToRGB")
    nz.noise_dimensions = "4D"; nz.inputs["W"].default_value = 3.7 * i + 1.3
    nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 1.5; nz.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    ramp = cr.color_ramp; ramp.interpolation = "CONSTANT"
    pal = ART_PALETTES[i % len(ART_PALETTES)]
    while len(ramp.elements) < len(pal): ramp.elements.new(0.5)
    for e, (pos, c) in zip(ramp.elements, zip((0.0, 0.42, 0.52, 0.62), pal)): e.position = pos; e.color = (*c, 1)
    nt.links.new(cr.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.85
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m

def decor(fid, L, Z, P, col):
    for i, d in enumerate(L.get("decor", [])):
        if d["type"] != "ART": continue
        z0, z1 = d["z"]
        K = GL.Kit(f"{fid}.GF.{d['id']}", d["rect"], d["back"], Z + z0, col,
                   dict(element_id=d["id"], floor_id=fid, golden_part="decor", rect=d["rect"]))
        W, D, h, t = K.W, K.D, z1 - z0, 0.025
        canvas = art_mat(f"GF_art_{d['id']}", i)
        K.box(0, 0, 0, t, D, h, P["oak"]); K.box(W - t, 0, 0, W, D, h, P["oak"])
        K.box(t, 0, 0, W - t, D, t, P["oak"]); K.box(t, 0, h - t, W - t, D, h, P["oak"])
        K.box(t, 0, t, W - t, D - 0.008, h - t, canvas, bev=0.001)
        K.finish()
        REPORT["decor"].append(dict(id=d["id"], floor=fid, rect=d["rect"], z=d["z"]))

# ------------------------------------------------------------------ ceiling lights
CEIL_SPEC = {   # spacing (m), downlight power (W) — power grows with ceiling height (5.4 m lobby)
    "RES": (1.6, 22), "OFFICE": (2.0, 30), "LOBBY": (2.2, 70), "REC": (2.0, 40)}
PEND = {   # (x, y, why, bottom above floor or None = hang from the ceiling at the lamp's own height)
    "FL-RES-001": [(-3.55, -5.25, "A desk pendant", None), (7.6, 1.85, "B desk pendant", None)],
    "FL-OFF-P001": [(-7.2, -4.7, "meeting", None), (-6.2, -4.7, "meeting", None)],
    "FL-LOBBY": [(-4.9, -2.28, "reception", 2.55), (-4.1, -2.28, "reception", 2.55), (-3.3, -2.28, "reception", 2.55),
                 (-7.35, -4.75, "waiting", 2.3)],
    "FL-REC": [(-7.6, -1.75, "cafe", 2.3), (-6.1, -1.75, "cafe", 2.3), (-2.2, -5.1, "bistro", 1.75)]}

def ceiling_lights(fid, L, Z, P, col, M, LIGHTS):
    t = L_type(fid)
    if FT[t]["ceiling_z"] is None:
        roof_lights(fid, L, Z, P, col, LIGHTS); return
    cz = Z + FT[t]["ceiling_z"]
    K = world_kit(f"{fid}.GF.CEILING_FIXTURES", col, dict(floor_id=fid, golden_part="light_fixture"))
    res = t == "RES"; sp, pw = CEIL_SPEC[t]
    desks = [f for f in L["furniture"] if f["type"] == "DESK"]
    linear = []
    if t == "OFFICE":                                     # suspended linear luminaires, one per facing desk pair
        pairs = {}
        for d in desks:
            key = round((d["rect"][0] + d["rect"][2]) / 2, 2); pairs.setdefault(key, []).append(d)
        for cxk, ds in pairs.items():
            ys = [v for d in ds for v in (d["rect"][1], d["rect"][3])]; cy = (min(ys) + max(ys)) / 2
            linear.append((cxk, cy))
            lz = Z + 2.85
            K.box(cxk - 0.6, cy - 0.035, lz, cxk + 0.6, cy + 0.035, lz + 0.06, P["metal_dark"], bev=0.004)
            K.box(cxk - 0.58, cy - 0.025, lz - 0.002, cxk + 0.58, cy + 0.025, lz, P["led_office"], bev=0)
            for s in (-0.5, 0.5): K.cyl(cxk + s, cy, lz + 0.06, 0.0015, cz - lz - 0.06, P["steel"], seg=6)
            LIGHTS.append(dict(kind="area", pos=(cxk, cy, lz - 0.01), size=(1.15, 0.05), power=110, k=3800, down=True,
                               group="office", floor=fid, owner="LIN"))
    for r in L["rooms"]:
        if r["use"] in ("core", "terrace", "garden"): continue
        bath = r["id"].endswith(("BATH",)) or r["use"] == "wc" or r["id"] == "CHANGE"
        if bath: k = 3500
        elif res: k = 3000
        elif t == "OFFICE": k = 3000 if r["use"] in ("public", "service") else 3800
        elif r["id"] == "GYM": k = 4000
        else: k = 3000
        for rc in r["rects"]:
            x0, y0, x1, y1 = rc; w, d = x1 - x0, y1 - y0
            if w < 0.7 or d < 0.7: continue
            nx, ny = max(1, round(w / sp)), max(1, round(d / sp))
            for i in range(nx):
                for j in range(ny):
                    x, y = x0 + (i + 0.5) * w / nx, y0 + (j + 0.5) * d / ny
                    if any(abs(x - a) < 1.0 and abs(y - b) < 0.9 for a, b in linear): continue
                    if any(abs(x - q[0]) < 0.45 and abs(y - q[1]) < 0.45 for q in PEND.get(fid, [])): continue
                    K.cyl(x, y, cz - 0.004, 0.055, 0.004, P["paint_white"], seg=32)
                    K.cyl(x, y, cz - 0.006, 0.038, 0.002, P["led_bath"] if bath else (P["led_res"] if res else P["led_office"]), seg=24)
                    LIGHTS.append(dict(kind="spot", pos=(x, y, cz - 0.02), power=(pw * 0.7 if bath else pw), k=k, size=1.9,
                                       group=("bath" if bath else "res" if res else "office"), floor=fid, owner=r["id"]))
    # stair core: ceiling light over the front landing + one over the flights (core rooms are skipped above)
    VC = json.load(open(os.path.join(ROOT, "blueprints", "VerticalCoreBlueprint.json"), encoding="utf-8"))["stair"]
    fl = VC["front_landing"]; bx = VC["box_interior"]
    for (x, y) in (((fl[0] + fl[2]) / 2, (fl[1] + fl[3]) / 2), ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2 + 1.0)):
        K.cyl(x, y, cz - 0.004, 0.055, 0.004, P["paint_white"], seg=32)
        K.cyl(x, y, cz - 0.006, 0.038, 0.002, P["led_bath"], seg=24)
        LIGHTS.append(dict(kind="spot", pos=(x, y, cz - 0.02), power=40 * max(1.0, (cz - Z) / 3.6) ** 2, k=3500, size=2.2,
                           group="core", floor=fid, owner="STAIR"))
    # pendants (high ceilings: dropped on a cable to a human scale)
    if "modern_ceiling_lamp_01" in M:
        h = M["modern_ceiling_lamp_01"]["size"].z
        for (x, y, why, bot) in PEND.get(fid, []):
            zb = cz - h if bot is None else Z + bot
            place_model(M, "modern_ceiling_lamp_01", f"{fid}.GF.PENDANT.{x:.1f}_{y:.1f}", col, (x, y, zb), 0.0, 1.0,
                        dict(floor_id=fid, golden_part="pendant"))
            if bot is not None and zb + h < cz - 0.02:
                K.cyl(x, y, zb + h - 0.005, 0.0018, cz - (zb + h) + 0.005, P["metal_dark"], seg=6)
                K.cyl(x, y, cz - 0.012, 0.045, 0.012, P["metal_dark"], seg=24)
            LIGHTS.append(dict(kind="point", pos=(x, y, zb + 0.18), power=25, radius=0.08, k=2700, group="pendant", floor=fid, owner=why))
    K.finish()

def roof_lights(fid, L, Z, P, col, LIGHTS):
    """Open roof: no ceiling. Low bollards inside the beds (off the walking ring) and tree up-lights."""
    K = world_kit(f"{fid}.GF.LANDSCAPE_LIGHTS", col, dict(floor_id=fid, golden_part="light_fixture"))
    for f in L["furniture"]:
        if f["type"] != "PLANTER": continue
        x0, y0, x1, y1 = f["rect"]; zt = Z + f["h"] - 0.06
        long_x = (x1 - x0) >= (y1 - y0)
        ends = ([(x0 + 0.25, (y0 + y1) / 2), (x1 - 0.25, (y0 + y1) / 2)] if long_x else [((x0 + x1) / 2, y0 + 0.25), ((x0 + x1) / 2, y1 - 0.25)])
        for (x, y) in ends:
            K.cyl(x, y, zt, 0.05, 0.55, P["metal_dark"], seg=20)
            K.cyl(x, y, zt + 0.45, 0.046, 0.06, P["led_res"], seg=20)
            K.cyl(x, y, zt + 0.55, 0.06, 0.02, P["metal_dark"], seg=20)
            LIGHTS.append(dict(kind="point", pos=(x, y, zt + 0.48), power=6, radius=0.04, k=2700, group="landscape", floor=fid, owner=f["id"]))
    for f in L["furniture"]:
        if f["type"] == "PLANT_PROXY" and SPECIES.get(f.get("species")) == "TREE":
            x0, y0, x1, y1 = f["rect"]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            for dx in (0.42, -0.42):
                K.cyl(cx + dx, cy, Z + 0.39, 0.05, 0.08, P["metal_dark"], seg=20)
                K.cyl(cx + dx, cy, Z + 0.47, 0.04, 0.003, P["led_res"], seg=20)
                LIGHTS.append(dict(kind="spot", pos=(cx + dx, cy, Z + 0.5), power=35, k=3000, size=0.9, up=True,
                                   group="landscape", floor=fid, owner=f["id"]))
    K.finish()

def make_lights(LIGHTS):
    col = GL.collection("GOLDEN_LIGHTS")
    for i, L in enumerate(LIGHTS):
        kind = {"point": "POINT", "spot": "SPOT", "area": "AREA"}[L["kind"]]
        ld = bpy.data.lights.new(f"GL.{L['floor']}.{i:03d}", kind)
        ld.color = GL.kelvin_rgb(L["k"]); ld.energy = L["power"]
        if kind == "POINT": ld.shadow_soft_size = L.get("radius", 0.05)
        if kind == "SPOT": ld.spot_size = math.radians(110); ld.spot_blend = 0.7; ld.shadow_soft_size = 0.03
        if kind == "AREA":
            ld.shape = "RECTANGLE"; ld.size, ld.size_y = L.get("size", (0.5, 0.5))
        ob = bpy.data.objects.new(ld.name, ld); col.objects.link(ob); ob.location = L["pos"]
        if L.get("face"):
            ob.rotation_euler = (math.radians(90), 0, 0)
        if L.get("up"):
            ob.rotation_euler = (math.pi, 0, 0)
        ob["base_power"] = L["power"]; ob["light_group"] = L.get("group", ""); ob["floor_id"] = L["floor"]; ob["kelvin"] = L["k"]
    REPORT["lights"] = len(LIGHTS)

# ------------------------------------------------------------------ world / render defaults
def world_setup():
    sc = bpy.context.scene
    try: sc.view_settings.view_transform = "AgX"
    except TypeError: pass
    try: sc.view_settings.look = "AgX - Base Contrast"
    except TypeError: pass
    w = bpy.data.worlds.get("GF_World") or bpy.data.worlds.new("GF_World"); sc.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(ROOT, "blender", "assets", "hdri", "kloofendal_48d_partly_cloudy_puresky_2k.hdr"), check_existing=True)
    mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value[2] = math.radians(120)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"]); nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.get("GB_Sun")
    if sun and sun.type == "LIGHT":
        sun.data.energy = 3.2; sun.data.color = GL.kelvin_rgb(5600); sun.data.angle = math.radians(0.6)
        sun.rotation_euler = (math.radians(48), 0, math.radians(-35))

# ------------------------------------------------------------------ main
def main():
    open_source()
    P = GL.materials()
    hide_overlays()
    facade_pass(P)
    windows_pass(P)
    graybox_finish(P)
    M = load_models()
    PL = load_plants({p for p in SPECIES.values() if p != "TREE"} | set(PLANT_ID.values()) | set(TREES) | {PLANTER_PRODUCT}
                     | {p for g in BED_PLANTS.values() for p in g})
    LIGHTS = []
    for fid in GOLDEN:
        L = LAY[L_type(fid)]; Z = STACK[fid]["z"]
        col = GL.collection(f"GOLDEN/{fid}")
        floor_finishes(fid, L, Z, P, col)
        baseboards(fid, L, Z, P, col)
        stair_core(fid, P)
        door_details(fid, L, Z, P, col)
        glass_partitions(fid, L, Z, P, col)
        terraces(fid, L, Z, P, col)
        furniture(fid, L, Z, P, col, M, PL, LIGHTS)
        meeting_chairs(fid, L, Z, col, M)
        rugs(fid, Z, P, col)
        decor(fid, L, Z, P, col)
        ceiling_lights(fid, L, Z, P, col, M, LIGHTS)
    make_lights(LIGHTS)
    world_setup()
    bpy.context.scene["golden_report"] = json.dumps(REPORT, ensure_ascii=False)
    json.dump(REPORT, open(os.path.join(ROOT, "validation", "golden_build_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    print("golden saved", DST, "furniture", len(REPORT["furniture"]), "lights", REPORT["lights"], "subs", REPORT["substitutions"])

if __name__ == "__main__":
    main()
