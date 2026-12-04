# Phase 4 — modular Blender + GLB assets (spec §25). Run in a background Blender on the Golden master:
#   blender.exe -b blender/master/ai_green_tower_v3_golden.blend --python scripts/build_modules.py [-- noglb]
# Output
#   blender/master/ai_green_tower_v3_modules.blend   one collection per module, every floor module at Z = 0 (slab top),
#                                                     objects are copies that SHARE mesh data + materials with each other
#   exports/modules/<Module>.glb                      floor modules + core parts (WebP textures, punctual lights)
#   blueprints/ModuleManifest.json                    stable id, origin, bbox, floor height, connection anchors,
#                                                     collision / navigation data, asset manifest for every module
# Nothing is merged into a single mesh: each module keeps its per-element objects (walls, doors, furniture, …).
import bpy, json, os, sys, math
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
DST = os.path.join(ROOT, "blender", "master", "ai_green_tower_v3_modules.blend")
OUT = os.path.join(ROOT, "exports", "modules")
BB = json.load(open(os.path.join(ROOT, "blueprints", "BuildingBlueprint.json"), encoding="utf-8"))
LAY = json.load(open(os.path.join(ROOT, "blueprints", "FloorLayouts.json"), encoding="utf-8"))["layouts"]
VC = json.load(open(os.path.join(ROOT, "blueprints", "VerticalCoreBlueprint.json"), encoding="utf-8"))
REP = json.load(open(os.path.join(ROOT, "validation", "golden_build_report.json"), encoding="utf-8"))
GAM = json.load(open(os.path.join(ROOT, "blueprints", "GoldenAssetManifest.json"), encoding="utf-8"))
VEG = json.load(open(os.path.join(ROOT, "blueprints", "VegetationManifest.json"), encoding="utf-8"))
STACK = {f["stable_id"]: f for f in BB["graybox_stack"]}
FT = BB["floor_types"]
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

FLOOR_MODULES = {"LOBBY": ("LobbyModule", "FL-LOBBY"), "REC": ("RecreationModule", "FL-REC"),
                 "OFFICE": ("OfficeModule", "FL-OFF-P001"), "RES": ("ResidentialModule", "FL-RES-001"),
                 "ROOF": ("RooftopModule", "FL-ROOF")}
DATA_CATS = {"COLLISION": "collision", "NAV_WALKABLE": "nav_walkable", "NAV_OBSTACLES": "nav_obstacles"}
SKIP_CATS = {"PROXY_FURNITURE", "PROXY_HUMAN", "DOOR_SWEEP", "NAV_CLEARANCE", "CORE_MAIN_CORRIDOR",
             "CORE_ELEVATOR_LOBBY", "CORE_FLOOR_OPENINGS", "ASSET_ANCHORS"}

def colvis(c):
    if c.hide_render: return False
    par = [p for p in bpy.data.collections if c.name in p.children]
    return all(colvis(p) for p in par) if par else True

def visible(o):
    return not o.hide_render and not o.get("golden_hidden") and any(colvis(c) for c in o.users_collection)

def collection(name, parent=None, hide=False):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par = parent or bpy.context.scene.collection
    if c.name not in [x.name for x in par.children]: par.children.link(c)
    c.hide_render = hide; c.hide_viewport = hide
    return c

def classify(o):
    """Sub-module of a floor-module object (spec §25 list)."""
    gp, cat, wk = o.get("golden_part"), o.get("category", ""), o.get("wall_kind")
    if o.type == "LIGHT" or gp in ("light_fixture", "pendant"): return "LightingModule"
    if gp in ("plant", "bed_plant"): return "VegetationModule"
    if gp in ("door", "door_leaf") and o.get("door_type") in ("lift_door", "lift_landing_door"): return "ElevatorDoorModule"
    if cat == "ARCH_DOORS" and ".D.LIFT" in o.name: return "ElevatorDoorModule"
    if gp in ("door", "door_leaf", "door_frame") or cat == "ARCH_DOORS": return "DoorModule"
    if cat == "ARCH_WINDOWS" or gp == "window_frame": return "WindowModule"
    if cat == "ARCH_BALCONIES" or gp == "terrace_rail": return "BalconyModule"
    if wk == "ext" or cat.startswith(("WALL_EXTERIOR", "ARCH_EXTERIOR")): return "FacadeModule"
    if cat == "CORE_STAIRCASE_LEFT" or ".STAIR." in o.name: return "StaircaseModule"
    if cat.startswith("CORE_ELEVATOR"): return "ElevatorShaftModule"
    if wk == "core" or cat.startswith("CORE_STRUCTURAL"): return "StructuralCoreModule"
    if wk in ("partition", "glass") or cat.startswith("WALL_") or gp == "glass_frame": return "WallModule"
    return None                                    # floor finish, furniture, ceiling … stay only in the floor module

def unit_of(o, L):
    """'A' / 'B' for objects inside a residential unit (by bbox centre), else None."""
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box] if o.type in ("MESH", "EMPTY") else [o.matrix_world.translation]
    cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
    for r in L["rooms"]:
        if r["id"][:2] in ("A.", "B.") or r.get("unit") in ("A", "B"):
            u = r.get("unit") or r["id"][0]
            if any(rc[0] - 0.05 <= cx <= rc[2] + 0.05 and rc[1] - 0.05 <= cy <= rc[3] + 0.05 for rc in r["rects"]): return u
    eid = o.get("element_id", "") or ""
    if eid[:2] in ("A.", "B."): return eid[0]
    return None

def bbox(objs):
    pts = []
    for o in objs:
        if o.type == "LIGHT": pts.append(o.matrix_world.translation.copy()); continue
        if o.type == "EMPTY" and o.instance_collection:
            for c in o.instance_collection.all_objects:
                if c.type == "MESH": pts += [o.matrix_world @ c.matrix_world @ Vector(v) for v in c.bound_box]
            continue
        if o.type == "MESH": pts += [o.matrix_world @ Vector(v) for v in o.bound_box]
    if not pts: return None
    return [round(min(p.x for p in pts), 3), round(min(p.y for p in pts), 3), round(min(p.z for p in pts), 3),
            round(max(p.x for p in pts), 3), round(max(p.y for p in pts), 3), round(max(p.z for p in pts), 3)]

def asset_manifest(objs):
    mats, imgs, models, veg, tris = set(), set(), set(), set(), 0
    for o in objs:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
            mats |= {s.material.name for s in o.material_slots if s.material}
            if o.get("golden_source"): models.add(o["golden_source"].rstrip("/").split("/")[-1])
        if o.get("product"): veg.add(o["product"])
    for m in [bpy.data.materials[n] for n in mats]:
        if m.node_tree:
            imgs |= {os.path.basename(n.image.filepath) for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.filepath}
    return dict(materials=sorted(mats), textures=sorted(imgs), poly_haven_models=sorted(models),
                vegetation_products=sorted(veg), triangles_own_meshes=tris,
                licenses=["CC0 1.0 (Poly Haven)"] if (models or veg or imgs) else [], procedural="GF_* materials built in golden_lib.py")

def anchors(t, h):
    """Connection anchors in module space (origin = building grid origin at the slab top of this floor)."""
    st = VC["stair"]; out = []
    out.append(dict(id="ANCHOR.FLOOR_BELOW", kind="stack", pos=[0, 0, 0], note="this module's slab top sits on the floor below's top"))
    out.append(dict(id="ANCHOR.FLOOR_ABOVE", kind="stack", pos=[0, 0, h], note="next module's origin"))
    bx = st["box_interior"]
    out.append(dict(id="ANCHOR.STAIR", kind="vertical_core", rect=bx, pos=[(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, 0]))
    for k in ("A", "B"):
        sh = VC["elevators"][k]["shaft"]
        out.append(dict(id=f"ANCHOR.LIFT_{k}", kind="vertical_core", rect=sh, pos=[(sh[0] + sh[2]) / 2, (sh[1] + sh[3]) / 2, 0]))
    for name, rc in VC["slab_openings"].items():
        out.append(dict(id=f"ANCHOR.OPENING.{name}", kind="slab_opening", rect=rc))
    for name, (x, y) in VC["anchors"].items():
        out.append(dict(id=f"ANCHOR.{name}", kind="core_point", pos=[x, y, 0]))
    L = LAY[t]
    for w in L["walls"]:
        for op in w["openings"]:
            if op["type"] in ("lift_door",): out.append(dict(id=f"ANCHOR.{op['id']}", kind="lift_landing", wall=w["id"], span=op["rough"]))
    return out

def module_data(t, fid, objs, data_objs):
    L = LAY[t]
    coll = [f["id"] for f in L["furniture"] if f.get("collide")]
    return dict(
        collision=dict(mesh_objects=sorted(o.name for o in data_objs if o.get("category") == "COLLISION"),
                       furniture_colliders=len(coll), walls=len(L["walls"]), source="FloorLayouts.json walls + furniture(collide)"),
        navigation=dict(walkable_mesh=sorted(o.name for o in data_objs if o.get("category") in ("NAV_WALKABLE", "NAV_OBSTACLES")),
                        rooms=[r["id"] for r in L["rooms"]], paths=len(L.get("paths", [])), points=len(L.get("points", [])),
                        anchors=sum(len(f.get("anchors", [])) for f in L["furniture"]),
                        source="blueprints/NavigationSpec.json + FloorLayouts.json paths / points"))

def copy_into(o, col, dz):
    n = o.copy()                                      # shares o.data (mesh / light) — no duplicated geometry
    n.location = o.location.copy(); n.location.z -= dz
    col.objects.link(n)
    for k in ("floor_id",):
        if k in n: n["template_floor_id"] = n[k]; del n[k]
    return n

def main():
    sc = bpy.context.scene
    root = collection("MODULES")
    manifest = dict(version="v3.1-phase4", spec="§25", origin_rule="floor modules: (0,0,0) = building grid origin at the "
                    "slab top of that floor; stacking adds the floor z from FloorRegistry", modules={})
    per_type = {}
    for t, (mname, fid) in FLOOR_MODULES.items():
        Z = STACK[fid]["z"]; h = FT[t]["h"]
        mod = collection(mname, root)
        data = collection(f"{mname}.DATA", mod, hide=True)
        src = [o for o in bpy.data.objects if (o.get("floor_id") == fid or o.name.startswith(fid + "."))
               and o.type in ("MESH", "LIGHT", "EMPTY") and o.get("category", "") not in SKIP_CATS]
        objs, dobjs = [], []
        for o in src:
            cat = o.get("category", "")
            if cat in DATA_CATS: dobjs.append(copy_into(o, data, Z)); continue
            if not visible(o): continue
            objs.append(copy_into(o, mod, Z))
        for n in objs + dobjs: n["module"] = mname
        bpy.context.view_layer.update()                # matrix_world of the moved copies
        subs = {}
        for n in objs:
            s = classify(n)
            if s: subs.setdefault(s, []).append(n)
        if t == "RES":
            for n in objs:
                u = unit_of(n, LAY[t])
                if u: subs.setdefault(f"ResidentialUnit{u}", []).append(n)
        sub_info = {}
        for s, lst in subs.items():
            sc_ = collection(f"{s}.{t}", mod)
            for n in lst:
                if sc_.name not in [c.name for c in n.users_collection]: sc_.objects.link(n)
            sub_info[s] = dict(collection=sc_.name, objects=len(lst), bbox=bbox(lst))
        per_type[t] = objs
        manifest["modules"][mname] = dict(
            stable_id=f"MOD.{t}", floor_type=t, template_floor=fid, collection=mname, origin=[0, 0, 0], floor_height=h,
            ceiling_height=FT[t]["ceiling_z"], bbox=bbox(objs), objects=len(objs),
            connection_anchors=anchors(t, h), **module_data(t, fid, objs, dobjs),
            asset_manifest=asset_manifest(objs), submodules=sub_info, glb=f"exports/modules/{mname}.glb")
    # core parts that are not per floor: lift cabins (one each, parked at the lobby), overrun + pit (added by the assembler)
    core = collection("CoreParts", root)
    lob_z = STACK["FL-LOBBY"]["z"]; roof_z = STACK["FL-ROOF"]["z"]
    parts = {}
    for name, mname, ref in (("CORE.LIFT.A.CAR", "ElevatorCabinModule.A", lob_z), ("CORE.LIFT.B.CAR", "ElevatorCabinModule.B", lob_z),
                             ("CORE.LIFT.OVERRUN", "LiftOverrun", roof_z), ("CORE.LIFT.PIT", "LiftPit", lob_z)):
        o = bpy.data.objects.get(name)
        if not o: continue
        if "CAR" in name: ref = min((o.matrix_world @ Vector(v)).z for v in o.bound_box)   # cabin origin = its own floor
        c = collection(mname, core); n = copy_into(o, c, ref); n["module"] = mname; n["reference_z"] = ref
        bpy.context.view_layer.update()
        parts[mname] = dict(stable_id=f"MOD.{mname.upper()}", collection=mname,
                            reference=("roof slab top" if ref == roof_z else "cabin floor" if "CAR" in name else "lobby slab top"),
                            origin=[0, 0, 0], bbox=bbox([n]), asset_manifest=asset_manifest([n]),
                            glb=f"exports/modules/{mname}.glb")
    manifest["modules"].update(parts)
    # remove everything that is not a module copy (the Golden master stays untouched on disk)
    keep = {o for c in [root] + list(root.children_recursive) for o in c.objects}
    sun = bpy.data.objects.get("GB_Sun")
    for o in list(bpy.data.objects):
        if o.library is None and o not in keep and o is not sun: bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        if c.library is None and c is not root and c not in root.children_recursive: bpy.data.collections.remove(c)
    # module collections become instanceable at the origin
    for c in root.children_recursive: c.instance_offset = (0, 0, 0)
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    # GLBs
    if "noglb" not in ARGS:
        os.makedirs(OUT, exist_ok=True)
        for mname, rec in manifest["modules"].items():
            col = bpy.data.collections[rec["collection"]]
            obs = [o for o in col.all_objects if not any(c.name.endswith(".DATA") for c in o.users_collection)]
            bpy.ops.object.select_all(action="DESELECT")
            for o in obs:
                try: o.hide_set(False); o.select_set(True)
                except RuntimeError: pass
            path = os.path.join(ROOT, rec["glb"])
            kw = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_lights=True,
                      export_image_format="WEBP", export_image_quality=85, export_yup=True)
            bpy.ops.export_scene.gltf(**kw)
            rec["glb_mb"] = round(os.path.getsize(path) / 1e6, 1)
            print("glb", mname, rec["glb_mb"], "MB")
    json.dump(manifest, open(os.path.join(ROOT, "blueprints", "ModuleManifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("modules saved", DST, list(manifest["modules"]))

main()
