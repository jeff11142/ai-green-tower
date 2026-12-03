"""AI Green Tower V3.1 — Blender graybox: geometry helpers + per-floor modules.

Executed inside Blender by build_architecture.py (shared namespace). Reads only blueprints/*.json.
Every object gets custom properties: floor_id, element_id, module, category, collide.
"""
import bpy, bmesh, math

# ------------------------------------------------------------------ collections
CATS = ["CORE_MASTER", "CORE_STAIRCASE_LEFT", "CORE_ELEVATOR_CENTER_A", "CORE_ELEVATOR_CENTER_B", "CORE_ELEVATOR_LOBBY",
        "CORE_MAIN_CORRIDOR", "CORE_STRUCTURAL_WALLS", "CORE_FLOOR_OPENINGS", "ARCH_STRUCTURE", "ARCH_EXTERIOR", "ARCH_INTERIOR",
        "WALL_EXTERIOR_FRONT", "WALL_EXTERIOR_BACK", "WALL_EXTERIOR_LEFT", "WALL_EXTERIOR_RIGHT", "WALL_INTERIOR_PARTITIONS",
        "WALL_CORE", "WALL_CUTAWAY", "ARCH_FLOORS", "ARCH_CEILINGS", "ARCH_DOORS", "ARCH_WINDOWS", "ARCH_BALCONIES",
        "ARCH_LIGHTING", "ARCH_VEGETATION", "PROXY_FURNITURE", "PROXY_HUMAN", "NAV_WALKABLE", "NAV_OBSTACLES", "NAV_CLEARANCE",
        "DOOR_SWEEP", "COLLISION", "ASSET_ANCHORS"]
ROOT_NAME = "V3_GRAYBOX"
_cols = {}

def col(cat, floor=None):
    key = (cat, floor)
    if key in _cols: return _cols[key]
    root = bpy.data.collections.get(ROOT_NAME)
    parent = col(cat) if floor else root
    name = f"{cat}|{floor}" if floor else cat
    c = bpy.data.collections.new(name); parent.children.link(c); _cols[key] = c
    return c

def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    rgba = MATS.get(name, [0.8, 0.8, 0.8])
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgba[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = 0.8
    if len(rgba) == 4:
        bsdf.inputs["Alpha"].default_value = rgba[3]
        try: bsdf.inputs["Transmission Weight"].default_value = 0.85
        except KeyError: pass
        bsdf.inputs["Roughness"].default_value = 0.05
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    m.diffuse_color = (*rgba[:3], rgba[3] if len(rgba) == 4 else 1.0)
    return m

def _box_geom(b):
    x0, y0, z0, x1, y1, z1 = b
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, f

def make_obj(name, boxes, material, cat, floor, eid=None, module="", collide=False, hexes=(), extra=None):
    """Mesh object from axis-aligned boxes (x0,y0,z0,x1,y1,z1) and optional free hexahedra (8 verts each)."""
    verts, faces = [], []
    for b in boxes:
        if b[3] - b[0] < 1e-4 or b[4] - b[1] < 1e-4 or b[5] - b[2] < 1e-4: continue
        v, f = _box_geom(b); o = len(verts); verts += v; faces += [tuple(i + o for i in q) for q in f]
    for hx in hexes:
        o = len(verts); verts += list(hx); faces += [tuple(i + o for i in q) for q in _box_geom((0,) * 6)[1]]
    if not verts: return None
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me); col(cat, floor).objects.link(ob)
    ob["floor_id"] = floor or ""; ob["element_id"] = eid or name; ob["module"] = module; ob["category"] = cat; ob["collide"] = collide
    for k, v in (extra or {}).items(): ob[k] = v
    if collide and floor:
        COLL.setdefault(floor, []).extend(b for b in boxes)
        for hx in hexes:                                   # sloped rails / guards → their bounding box
            xs, ys, zs = zip(*hx); COLL[floor].append((min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)))
    return ob

def make_cyl(name, x, y, z0, r, h, material, cat, floor, module="", collide=True, seg=20, extra=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, z0 + h/2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me); col(cat, floor).objects.link(ob)
    ob["floor_id"] = floor or ""; ob["element_id"] = name; ob["module"] = module; ob["category"] = cat; ob["collide"] = collide
    for k, v in (extra or {}).items(): ob[k] = v
    if collide and floor: COLL.setdefault(floor, []).append((x - r, y - r, z0, x + r, y + r, z0 + h))
    return ob

def make_flat(name, rects, z, material, cat, floor, module="", extra=None):
    """Flat quads (analysis overlays: clearance zones, obstacles, walkable)."""
    verts, faces = [], []
    for (x0, y0, x1, y1) in rects:
        o = len(verts); verts += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; faces.append((o, o + 1, o + 2, o + 3))
    if not verts: return None
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me); col(cat, floor).objects.link(ob)
    ob["floor_id"] = floor or ""; ob["element_id"] = name; ob["module"] = module; ob["category"] = cat; ob["collide"] = False
    for k, v in (extra or {}).items(): ob[k] = v
    return ob

def rect_minus(base, holes):
    """Axis-aligned rectangle minus holes → list of rectangles (coordinate compression + row merge)."""
    X0, Y0, X1, Y1 = base
    hs = [[max(h[0], X0), max(h[1], Y0), min(h[2], X1), min(h[3], Y1)] for h in holes]
    hs = [h for h in hs if h[2] > h[0] + 1e-6 and h[3] > h[1] + 1e-6]
    xs = sorted({X0, X1, *[h[0] for h in hs], *[h[2] for h in hs]}); ys = sorted({Y0, Y1, *[h[1] for h in hs], *[h[3] for h in hs]})
    out = []
    for j in range(len(ys) - 1):
        ya, yb = ys[j], ys[j + 1]; run = None
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]; cx, cy = (xa + xb)/2, (ya + yb)/2
            filled = not any(h[0] < cx < h[2] and h[1] < cy < h[3] for h in hs)
            if filled: run = [run[0] if run else xa, xb]
            elif run: out.append([run[0], ya, run[1], yb]); run = None
        if run: out.append([run[0], ya, run[1], yb])
    # merge vertically identical spans
    merged = []
    for r in out:
        for m in merged:
            if abs(m[0] - r[0]) < 1e-6 and abs(m[2] - r[2]) < 1e-6 and abs(m[3] - r[1]) < 1e-6: m[3] = r[3]; break
        else: merged.append(list(r))
    return merged

# ------------------------------------------------------------------ walls, doors, windows
EXT_INSIDE = {"EXT.FRONT": +1, "EXT.BACK": -1, "EXT.LEFT": +1, "EXT.RIGHT": -1}

def build_wall(w, Z, top, floor, module, ftype):
    x0, y0, x1, y1 = w["rect"]; ax = w["axis"]
    a0, a1 = (x0, x1) if ax == "x" else (y0, y1)
    t0, t1 = (y0, y1) if ax == "x" else (x0, x1)
    wtop = Z + w["h"] if w.get("h") else top
    def B(a, b, za, zb): return (a, t0, za, b, t1, zb) if ax == "x" else (t0, a, za, t1, b, zb)
    solid, extra_boxes = [], []
    ops = sorted(w["openings"], key=lambda o: o["rough"][0]); cur = a0
    for o in ops:
        r0, r1 = max(o["rough"][0], a0), min(o["rough"][1], a1)
        if r0 > cur: solid.append(B(cur, r0, Z, wtop))
        sill = o.get("sill", 0.0) if o["type"] == "window" else 0.0
        head = o.get("head", 2.25)
        if sill > 0: solid.append(B(r0, r1, Z, Z + sill))
        if Z + head < wtop: solid.append(B(r0, r1, Z + head, wtop))
        cur = max(cur, r1)
        if o["type"] != "window":                          # 50 mm frame jambs → clear width = rough − 0.10
            jt = Z + head
            solid += [B(r0, r0 + 0.05, Z, jt), B(r1 - 0.05, r1, Z, jt)]
        if o["type"] == "window":
            g0, g1 = (t0 + t1)/2 - 0.012, (t0 + t1)/2 + 0.012
            gb = (r0, g0, Z + sill, r1, g1, Z + head) if ax == "x" else (g0, r0, Z + sill, g1, r1, Z + head)
            make_obj(f"{floor}.{w['id']}.{o['id']}", [gb], "GB_glass", "ARCH_WINDOWS", floor, module=module, collide=True,
                     extra=dict(wall_id=w["id"], opening=o["id"]))
        else:
            build_door(w, o, Z, floor, module, ax, t0, t1)
    if cur < a1: solid.append(B(cur, a1, Z, wtop))
    kind = w["kind"]; m = {"ext": "GB_ext_wall", "core": "GB_core", "demise": "GB_core", "partition": "GB_partition",
                           "glass": "GB_glass", "feature": "GB_partition", "rail": "GB_glass"}[kind]
    ob = make_obj(f"{floor}.{w['id']}", solid, m, w["group"], floor, eid=w["id"], module=module, collide=True,
                  extra=dict(wall_id=w["id"], wall_kind=kind, cutaway=w.get("cutaway", "auto")))
    if kind == "rail" and ob is not None:      # rail = 0.3 m solid upstand + glass
        pass
    return ob

def build_door(w, o, Z, floor, module, ax, t0, t1):
    c, clear, kind = o["center"], o["clear"], o["type"]
    r0, r1 = c - clear/2, c + clear/2
    head = Z + o.get("head", 2.25)
    nm = f"{floor}.{o['id']}"
    ext_side = EXT_INSIDE.get(w["id"])
    if o["swing"] in ("slide", "none") or kind in ("opening",):
        if kind == "lift_door":                              # two closed leaves, set on the shaft side of the wall
            tm = t1 - 0.06
            leaves = [(r0, tm, Z, c - 0.003, tm + 0.04, head), (c + 0.003, tm, Z, r1, tm + 0.04, head)]
            make_obj(nm, leaves, "GB_lift_car", "ARCH_DOORS", floor, eid=o["id"], module="ElevatorDoorModule", collide=True,
                     extra=dict(door_type="lift_landing_door", state="closed"))
        elif o["swing"] == "slide":                          # pocket/stacked leaves beside the opening (open state)
            n = o.get("leaves", 1); lw = clear/n
            tm = (t0 + t1)/2
            bx = []
            for i in range(n):
                a = r1 + 0.02 if i == 0 else r0 - 0.02 - lw
                bx.append((a, tm - 0.02, Z, a + lw, tm + 0.02, head) if ax == "x" else (tm - 0.02, a, Z, tm + 0.02, a + lw, head))
            make_obj(nm, bx, "GB_door", "ARCH_DOORS", floor, eid=o["id"], module="DoorModule", collide=False,
                     extra=dict(door_type=kind, swing="slide", state="open", clear_m=clear))
        return
    # hinged door: leaf drawn open at 90°, sweep = quarter disc on the swing side
    side = +1 if o["swing"] == "+" else -1
    face = t1 if side > 0 else t0
    hinge = r0 if o.get("hinge", "a") == "a" else r1
    lw = clear + 0.02
    if ax == "x":
        leaf = (hinge - 0.02 if hinge == r0 else hinge - 0.02, min(face, face + side*lw), Z, hinge + 0.02, max(face, face + side*lw), head)
        if hinge == r0: leaf = (hinge, min(face, face + side*lw), Z, hinge + 0.04, max(face, face + side*lw), head)
        else: leaf = (hinge - 0.04, min(face, face + side*lw), Z, hinge, max(face, face + side*lw), head)
    else:
        if hinge == r0: leaf = (min(face, face + side*lw), hinge, Z, max(face, face + side*lw), hinge + 0.04, head)
        else: leaf = (min(face, face + side*lw), hinge - 0.04, Z, max(face, face + side*lw), hinge, head)
    make_obj(nm, [leaf], "GB_door", "ARCH_DOORS", floor, eid=o["id"], module="DoorModule", collide=False,
             extra=dict(door_type=kind, swing=o["swing"], hinge=o.get("hinge", "a"), state="open_90", clear_m=clear,
                        room_from=o.get("frm") or "", room_to=o.get("to") or ""))
    # sweep
    verts = []; n = 12
    other = r1 if hinge == r0 else r0
    for i in range(n + 1):
        th = (math.pi/2)*i/n
        along = hinge + (other - hinge)*math.cos(th); across = face + side*clear*math.sin(th)
        verts.append((along, across, Z + 0.015) if ax == "x" else (across, along, Z + 0.015))
    hv = (hinge, face, Z + 0.015) if ax == "x" else (face, hinge, Z + 0.015)
    me = bpy.data.meshes.new(nm + ".SWEEP"); me.from_pydata([hv] + verts, [], [tuple(range(len(verts) + 1))]); me.update()
    me.materials.append(mat("GB_sweep"))
    ob = bpy.data.objects.new(nm + ".SWEEP", me); col("DOOR_SWEEP", floor).objects.link(ob)
    ob["floor_id"] = floor; ob["element_id"] = o["id"] + ".SWEEP"; ob["category"] = "DOOR_SWEEP"; ob["collide"] = False
    SWEEPS.setdefault(floor, []).append(dict(id=o["id"], wall=w["id"], hinge=hv[:2], face=face, axis=ax, side=side, clear=clear,
                                             a0=min(hinge, other), a1=max(hinge, other)))

# ------------------------------------------------------------------ floor module
MODULE_OF = {"LOBBY": "LobbyModule", "REC": "RecreationModule", "OFFICE": "OfficeModule", "RES": "ResidentialModule", "ROOF": "RooftopModule"}
FURN_MAT = {"PLANT_PROXY": "GB_plant_proxy", "PLANTER": "GB_plant_proxy", "WATER_FEATURE": "GB_glass"}

def unit_module(eid, base):
    if eid.startswith("A."): return "ResidentialUnitA"
    if eid.startswith("B."): return "ResidentialUnitB"
    return base

def build_floor(fl, L, nxt_z):
    floor, t, Z = fl["stable_id"], fl["type"], fl["z"]
    FT = BB["floor_types"][t]; module = MODULE_OF[t]
    top = (nxt_z - SLAB) if nxt_z is not None else Z + FT["h"] - SLAB
    # ---- slab (floor k slab sits under its finished floor)
    holes = []
    if fl["level_no"] != 1: holes.append(CORE["slab_openings"]["stair"])
    holes += [CORE["slab_openings"]["lift_A"], CORE["slab_openings"]["lift_B"]]
    if fl["level_no"] != 1: holes.append(CORE["slab_openings"]["mep_riser"])
    slab = rect_minus(BB["body"]["outer"], holes)
    make_obj(f"{floor}.SLAB", [(r[0], r[1], Z - SLAB, r[2], r[3], Z) for r in slab], "GB_floor", "ARCH_FLOORS", floor,
             module="StructuralCoreModule" if False else module, collide=False, extra=dict(walkable=True))
    for k, h in CORE["slab_openings"].items():
        if fl["level_no"] == 1 and k in ("stair", "mep_riser"): continue
        make_flat(f"{floor}.OPENING.{k}", [h], Z + 0.003, "GB_opening", "CORE_FLOOR_OPENINGS", floor, extra=dict(opening=k))
    # ---- walls (+ doors / windows)
    for w in L["walls"]:
        build_wall(w, Z, top, floor, unit_module(w["id"], "StructuralCoreModule" if w["kind"] == "core" else
                                                  "FacadeModule" if w["kind"] == "ext" else "WallModule"), t)
    # ---- ceiling (not in the stair box / shafts; roof has none)
    if FT.get("ceiling_z"):
        cz = Z + FT["ceiling_z"]
        st = CORE["stair"]["box_interior"]; holes = [[st[0], st[1] - 0.2, st[2] + 0.2, st[3]], CORE["lift_core"], CORE["mep"]]
        rs = rect_minus(BB["body"]["inner"], holes)
        make_obj(f"{floor}.CEILING", [(r[0], r[1], cz, r[2], r[3], cz + 0.04) for r in rs], "GB_ceiling", "ARCH_CEILINGS", floor,
                 module=module, extra=dict(ceiling_z=FT["ceiling_z"]))
    # ---- terraces
    for T in L.get("terraces", []):
        x0, y0, x1, y1 = T["rect"]
        make_obj(f"{floor}.{T['id']}.SLAB", [(r[0], r[1], Z - SLAB, r[2], r[3], Z) for r in T.get("rects", [T["rect"]])], "GB_floor", "ARCH_BALCONIES", floor, eid=T["id"],
                 module="BalconyModule", extra=dict(walkable=True))
        rails = []
        o = BB["body"]["outer"]
        if T.get("rails"):         # recessed balcony: rails given explicitly in the blueprint
            rails = [tuple(r) for r in T["rails"]]
        elif y1 <= o[1] + 1e-6:      # front terrace: rails on S, W, E edges
            rails = [(x0, y0, x1, y0 + 0.08), (x0, y0, x0 + 0.08, y1), (x1 - 0.08, y0, x1, y1)]
        elif x0 >= o[2] - 1e-6:    # east terrace
            rails = [(x1 - 0.08, y0, x1, y1), (x0, y0, x1, y0 + 0.08), (x0, y1 - 0.08, x1, y1)]
        make_obj(f"{floor}.{T['id']}.RAIL", [(r[0], r[1], Z, r[2], r[3], Z + T["rail_h"]) for r in rails], "GB_glass", "ARCH_BALCONIES",
                 floor, eid=T["id"] + ".RAIL", module="BalconyModule", collide=True)
    if L.get("canopy"):
        c = L["canopy"]; make_obj(f"{floor}.CANOPY", [(c[0], c[1], 4.2, c[2], c[3], 4.4)], "GB_ext_wall", "ARCH_EXTERIOR", floor, module="FacadeModule")
    # ---- furniture proxies + clearance zones + anchors
    clear_rects, obst = [], []
    for f in L["furniture"]:
        x0, y0, x1, y1 = f["rect"]; m = FURN_MAT.get(f["type"], "GB_proxy_furniture")
        mod = unit_module(f["id"], module)
        if f["type"] == "PLANT_PROXY":
            r = (x1 - x0)/2
            make_cyl(f"{floor}.{f['id']}", (x0 + x1)/2, (y0 + y1)/2, Z, r*0.45, 0.45, "GB_planter", "PROXY_FURNITURE", floor, mod,
                     extra=dict(proxy_type="PLANT_POT", species=f.get("species", "")))
            make_cyl(f"{floor}.{f['id']}.CANOPY", (x0 + x1)/2, (y0 + y1)/2, Z + 0.45, r, max(0.2, f["h"] - 0.45), "GB_plant_proxy",
                     "PROXY_FURNITURE", floor, mod, collide=True, seg=12, extra=dict(proxy_type="PLANT_PROXY", species=f.get("species", ""),
                     plant_zone=f.get("plant_zone", "")))
        elif f["type"] == "PAVILION_POSTS":
            make_obj(f"{floor}.{f['id']}.ROOF", [(x0 - 0.3, y0 - 0.3, Z + 2.8, x1 + 0.3, y1 + 0.3, Z + 3.0)], "GB_ext_wall",
                     "ARCH_EXTERIOR", floor, eid=f["id"], module=mod)
        else:
            make_obj(f"{floor}.{f['id']}", [(x0, y0, Z, x1, y1, Z + f["h"])], m, "PROXY_FURNITURE", floor, eid=f["id"], module=mod,
                     collide=f["collide"], extra=dict(proxy_type=f["type"], label=f["label"], room=f["room"]))
        if f["collide"]: obst.append(f["rect"])
        for c in f["clearance"]: clear_rects.append(c["rect"])
        for a in f["anchors"]:
            e = bpy.data.objects.new(f"{floor}.{a['id']}", None); e.empty_display_type = "SINGLE_ARROW"; e.empty_display_size = 0.5
            e.location = (a["pos"][0], a["pos"][1], Z + 0.05); e.rotation_euler = (math.pi/2, 0, math.radians(a["rot"]) - math.pi/2)
            col("ASSET_ANCHORS", floor).objects.link(e)
            for k in ("type", "interaction", "room"): e[k] = a[k]
            e["floor_id"] = floor; e["required_clearance"] = a["required_clearance"]; e["capacity"] = a["capacity"]
    make_flat(f"{floor}.NAV_OBSTACLES", obst, Z + 0.01, "GB_obstacle", "NAV_OBSTACLES", floor)
    make_flat(f"{floor}.NAV_CLEARANCE", clear_rects, Z + 0.008, "GB_clearance", "NAV_CLEARANCE", floor)
    for k, p in CORE["anchors"].items():
        e = bpy.data.objects.new(f"{floor}.{k}", None); e.empty_display_type = "PLAIN_AXES"; e.empty_display_size = 0.4
        e.location = (p[0], p[1], Z + 0.05); col("ASSET_ANCHORS", floor).objects.link(e); e["floor_id"] = floor; e["type"] = k
    # ---- queue / exit zones / main corridor overlays
    q = [CORE["elevators"][k]["queue"] for k in "AB"]; ex = [CORE["elevators"][k]["exit_zone"] for k in "AB"]
    make_flat(f"{floor}.LIFT_QUEUE", q, Z + 0.012, "GB_queue", "CORE_ELEVATOR_LOBBY", floor)
    make_flat(f"{floor}.LIFT_EXIT_ZONE", ex, Z + 0.012, "GB_exit", "CORE_ELEVATOR_LOBBY", floor)
    hall = next((r for r in L["rooms"] if r["id"] in ("HALL", "LIFT_LOBBY")), None)
    if hall: make_flat(f"{floor}.MAIN_CORRIDOR", hall["rects"], Z + 0.006, "GB_corridor", "CORE_MAIN_CORRIDOR", floor)
    # ---- human proxies (standing capsules) at a few non-blocking spots of each floor
    for i, (x, y) in enumerate(h["pos"] for h in L.get("humans", [])):
        make_cyl(f"{floor}.HUMAN.{i}", x, y, Z, 0.28, 1.45, "GB_proxy_human", "PROXY_HUMAN", floor, collide=True, seg=16,
                 extra=dict(radius=0.28, height=1.75))
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.13)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, Z + 1.62)); me = bpy.data.meshes.new("h"); bm.to_mesh(me); bm.free()
        me.materials.append(mat("GB_proxy_human")); ob = bpy.data.objects.new(f"{floor}.HUMAN.{i}.HEAD", me)
        col("PROXY_HUMAN", floor).objects.link(ob); ob["floor_id"] = floor; ob["collide"] = False
