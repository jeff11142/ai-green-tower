# 寫實植栽資產庫建置（在 Blender 內執行）
#
# 前置：已用 MCP import_asset 從 Poly Haven（CC0）匯入下列模型與貼圖（2K），見 SOURCES。
# 產出：
#   blender/assets/vegetation_library.blend   — 原始高品質資產（SRC_*）與組合成品（PROD_*）
#   blender/assets/vegetation/textures/*       — 所有貼圖（相對路徑）
#   blueprints/VegetationManifest.json         — 成品尺寸、占位、來源與授權
# 建築檔以 Linked Collection Instance 引用 PROD_* 集合，不複製網格。
import bpy, bmesh, os, math, json, random
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
LIB = os.path.join(ROOT, "blender", "assets", "vegetation_library.blend")
TEX = os.path.join(ROOT, "blender", "assets", "vegetation", "textures")
MANIFEST = os.path.join(ROOT, "blueprints", "VegetationManifest.json")
SEED = 20261203

SOURCES = {
    "pachira_aquatica_01": ("Pachira aquatica（發財樹／馬拉巴栗）", "Rico Cilliers, Rob Tuytel"),
    "potted_plant_01": ("Potted Plant 01（扇形葉觀葉植物＋陶盆）", "Rico Cilliers"),
    "potted_plant_02": ("Potted Plant 02（斑葉心形葉植物＋陶盆）", "Rico Cilliers"),
    "tree_small_02": ("Burkea africana（野丁香小喬木）", "Rico Cilliers"),
    "island_tree_02": ("Coastal Island Tree 02（濱海小喬木）", "Rico Cilliers, Rob Tuytel"),
    "calathea_orbifolia_01": ("Calathea orbifolia（青蘋果竹芋）", "Rico Cilliers, Rob Tuytel"),
    "anthurium_botany_01": ("Anthurium（觀葉花燭）", "Rico Cilliers, Rob Tuytel"),
    "fern_02": ("Fern 02（蕨類）", "Rico Cilliers, Rob Tuytel"),
    "searsia_lucida": ("Searsia lucida（革葉漆樹灌木）", "James Ray Cock, Jenelle van Heerden"),
    "shrub_02": ("Shrub 02（披針葉灌木）", "Rico Cilliers"),
    "grass_medium_01": ("Grass Medium 01（觀賞草叢）", "Rico Cilliers, Rob Tuytel"),
    "flower_gazania": ("Gazania（勳章菊）", "James Ray Cock, Jenelle van Heerden"),
    "periwinkle_plant": ("Periwinkle（長春花）", "Amal Kumar"),
    "wood_chips": ("Wood Chips 樹皮覆蓋貼圖", "eye-candy.xyz"),
    "farm_soil": ("Farm Soil 培養土貼圖", "Amal Kumar"),
}

# source variant -> object names (as imported)
def _letters(prefix, letters, suffix=""):
    return {l: [f"{prefix}_{l}{suffix}"] for l in letters}

VARIANTS = {
    "pachira_aquatica_01": {l: [f"pachira_aquatica_01_bark_{l}", f"pachira_aquatica_01_leaves_{l}"] for l in "abcd"},
    "potted_plant_01": {"main": ["potted_plant_01_leaves", "potted_plant_01_pebbles", "potted_plant_01_pot", "potted_plant_01_stem"]},
    "potted_plant_02": {"main": ["potted_plant_02_dirt", "potted_plant_02_leaves", "potted_plant_02_pot"]},
    "tree_small_02": {"main": ["tree_small_02_LOD0"]},
    "island_tree_02": {"main": ["island_tree_02_LOD0"]},
    "calathea_orbifolia_01": _letters("calathea_orbifolia_01", "abcde"),
    "anthurium_botany_01": {"a": ["anthurium_botany_01_a"], "b": ["anthurium_botany_01_b"], "c": ["anthurium_botany_01_c"],
                            "d": ["anthurium_botany_04_d"], "e": ["anthurium_botany_05_e"], "f": ["anthurium_botany_06_f"]},
    "fern_02": _letters("fern_02", "abcd"),
    "searsia_lucida": _letters("searsia_lucida", "abcdefg", "_LOD0"),
    "shrub_02": _letters("shrub_02", "abcd", "_LOD0"),
    "grass_medium_01": {f"{s}_{l}": [f"grass_medium_01_{s}_{l}_LOD0"] for s, ls in
                        (("large", "abc"), ("mid", "abc"), ("tall", "abc"), ("small", "ab")) for l in ls},
    "flower_gazania": _letters("flower_gazania", "abcdefgh", "_LOD0"),
    "periwinkle_plant": {f"{i:02d}": [f"periwinkle_plant_{i:02d}_LOD0"] for i in range(1, 7)},
}

def ensure_col(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent is not None and c.name not in parent.children:
        parent.children.link(c)
    return c

def move_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# ------------------------------------------------------------------ textures: unpack to project folder
def externalize_images():
    os.makedirs(TEX, exist_ok=True)
    keys = tuple(SOURCES)
    n = 0
    for im in bpy.data.images:
        base = os.path.basename(bpy.path.abspath(im.filepath)) or (im.name + ".png")
        if not any(k in base or k in im.name for k in keys):
            continue
        dst = os.path.join(TEX, base)
        if im.packed_file:
            with open(dst, "wb") as fh:
                fh.write(im.packed_file.data)
            im.filepath = dst
            im.unpack(method="REMOVE")
        elif not os.path.exists(dst):
            src = bpy.path.abspath(im.filepath)
            if os.path.exists(src):
                import shutil; shutil.copyfile(src, dst)
            im.filepath = dst
        else:
            im.filepath = dst
        im.reload(); n += 1
    return n

# ------------------------------------------------------------------ planter materials and geometry
def planter_materials():
    def m(name, col, rough, noise_scale, bump, var=0.06):
        mt = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise_scale; nz.inputs["Detail"].default_value = 8.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (col[0]*(1-var), col[1]*(1-var), col[2]*(1-var), 1)
        ramp.color_ramp.elements[1].color = (min(1, col[0]*(1+var)), min(1, col[1]*(1+var)), min(1, col[2]*(1+var)), 1)
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
        bs.inputs["Roughness"].default_value = rough
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
        mt.use_fake_user = True
        return mt
    return {
        "charcoal": m("PL_fiberstone_charcoal", (0.055, 0.055, 0.06), 0.62, 180.0, 0.25),
        "white": m("PL_ceramic_matte_white", (0.80, 0.79, 0.76), 0.38, 90.0, 0.08, 0.03),
        "sand": m("PL_fiberstone_sand", (0.55, 0.50, 0.42), 0.7, 160.0, 0.3),
        "corten": m("PL_corten_steel", (0.30, 0.12, 0.05), 0.75, 40.0, 0.35, 0.25),
    }

def soil_material(kind):
    name = {"mulch": "wood_chips", "soil": "farm_soil"}[kind]
    mt = bpy.data.materials[name]; mt.use_fake_user = True
    return mt

def lathe(name, profile, seg=56):
    """profile: list of (r, z) from outer bottom, up the outside, over the rim, down the inside."""
    bm = bmesh.new(); rings = []
    for (r, z) in profile:
        ring = []
        for i in range(seg):
            a = 2*math.pi*i/seg
            ring.append(bm.verts.new((r*math.cos(a), r*math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    bm.faces.new(list(reversed(rings[0])))           # bottom cap
    bm.faces.new(rings[-1])                          # inner floor (under soil)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (math.atan2(co.y, co.x)/(2*math.pi) + 0.5, co.z)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def round_planter(name, r, h, mat, soil="soil", taper=0.82):
    t = 0.03
    prof = [(r*taper, 0.0), (r*taper + 0.004, 0.012), (r - 0.002, h - 0.02), (r + 0.006, h - 0.006),
            (r + 0.004, h), (r - t, h), (r - t - 0.004, h - 0.07)]
    me = lathe(name, prof)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    # soil disc just below the rim
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=r - t - 0.002, segments=48)
    for v in bm.verts: v.co.z = h - 0.045
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops: lp[uv].uv = (lp.vert.co.x/2 + 0.5, lp.vert.co.y/2 + 0.5)
    sm = bpy.data.meshes.new(name + "_soil"); bm.to_mesh(sm); bm.free()
    sm.materials.append(soil_material(soil))
    so = bpy.data.objects.new(name + "_soil", sm)
    return ob, so, h - 0.045

def trough_planter(name, w, d, h, mat, soil="mulch"):
    """Long rectangular planter: walls 4 cm, soil 5 cm below the rim, small radius on edges."""
    bm = bmesh.new()
    t = 0.04
    def box(x0, y0, z0, x1, y1, z1):
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
    box(-w/2, -d/2, 0, w/2, -d/2 + t, h); box(-w/2, d/2 - t, 0, w/2, d/2, h)
    box(-w/2, -d/2 + t, 0, -w/2 + t, d/2 - t, h); box(w/2 - t, -d/2 + t, 0, w/2, d/2 - t, h)
    box(-w/2 + t, -d/2 + t, 0, w/2 - t, d/2 - t, 0.03)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.x, co.y) if abs(n.z) > 0.5 else ((co.y, co.z) if abs(n.x) > 0.5 else (co.x, co.z))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bev = ob.modifiers.new("Bevel", "BEVEL"); bev.width = 0.008; bev.segments = 2; bev.limit_method = "ANGLE"
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co.x *= (w - 2*t) ; v.co.y *= (d - 2*t); v.co.z = h - 0.05
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops: lp[uv].uv = (lp.vert.co.x/2, lp.vert.co.y/2)
    sm = bpy.data.meshes.new(name + "_soil"); bm.to_mesh(sm); bm.free()
    sm.materials.append(soil_material(soil))
    so = bpy.data.objects.new(name + "_soil", sm)
    return ob, so, h - 0.05

# ------------------------------------------------------------------ build
def build_library():
    random.seed(SEED)
    n_img = externalize_images()
    root = ensure_col("VEG_LIBRARY")
    src_root = ensure_col("VEG_SRC", root); prod_root = ensure_col("VEG_PRODUCTS", root)
    src = {}
    # 1. source variants: one collection per variant, base centred at the origin
    for aid, vs in VARIANTS.items():
        for v, names in vs.items():
            objs = [bpy.data.objects[n] for n in names]
            pts = []
            for o in objs:
                if o.type != "MESH": continue
                mw = o.matrix_basis
                zs = [(mw @ vv.co) for vv in o.data.vertices]
                zmin = min(p.z for p in zs)
                pts += [p for p in zs if p.z < zmin + 0.06]
            zmin = min(p.z for p in pts)
            cx = sum(p.x for p in pts)/len(pts); cy = sum(p.y for p in pts)/len(pts)
            col = ensure_col(f"SRC_{aid}_{v}", src_root)
            for o in objs:
                o.location -= Vector((cx, cy, zmin))
                move_to(o, col)
            src[(aid, v)] = col
    mats = planter_materials()
    products = {}

    def product(name, parts, planter=None, meta=None):
        col = ensure_col(f"PROD_{name}", prod_root)
        for o in list(col.objects): col.objects.unlink(o)
        base_z = 0.0
        if planter:
            kind, args = planter
            ob, so, base_z = (round_planter if kind == "round" else trough_planter)(f"PL_{name}", *args)
            col.objects.link(ob); col.objects.link(so)
        for (aid, v, x, y, rot, s) in parts:
            e = bpy.data.objects.new(f"I_{name}_{aid}_{v}_{len(col.objects)}", None)
            e.instance_type = "COLLECTION"; e.instance_collection = src[(aid, v)]
            e.location = (x, y, base_z - 0.01); e.rotation_euler.z = rot; e.scale = (s, s, s)
            col.objects.link(e)
        products[name] = {"collection": col.name, "planter": planter[0] if planter else None, **(meta or {})}
        return col

    R = lambda: random.uniform(0, math.tau)
    # --- indoor
    product("IND_MoneyTree_L", [("pachira_aquatica_01", "d", 0, 0, R(), 1.0)], ("round", (0.30, 0.55, mats["charcoal"], "soil")),
            {"zh": "發財樹（大型）", "use": "indoor", "category": "medium_indoor_pot"})
    product("IND_MoneyTree_M", [("pachira_aquatica_01", "c", 0, 0, R(), 1.0)], ("round", (0.25, 0.46, mats["white"], "soil")),
            {"zh": "發財樹（中型）", "use": "indoor", "category": "medium_indoor_pot"})
    product("IND_MoneyTree_S", [("pachira_aquatica_01", "a", 0, 0, R(), 1.0)], ("round", (0.2, 0.34, mats["sand"], "soil")),
            {"zh": "發財樹（小型）", "use": "indoor", "category": "small_indoor_pot"})
    product("IND_FloorPlant_Terracotta", [("potted_plant_01", "main", 0, 0, 0, 1.0)], None,
            {"zh": "扇葉觀葉植物（陶製高腳盆）", "use": "indoor", "category": "medium_indoor_pot"})
    product("IND_Variegated_Terracotta", [("potted_plant_02", "main", 0, 0, 0, 1.0)], None,
            {"zh": "斑葉心形葉植物（陶盆）", "use": "indoor", "category": "small_indoor_pot"})
    product("IND_Calathea_Bowl", [("calathea_orbifolia_01", "a", 0, 0, R(), 1.0)], ("round", (0.3, 0.32, mats["charcoal"], "soil", 0.7)),
            {"zh": "青蘋果竹芋（矮缽）", "use": "indoor", "category": "small_indoor_pot"})
    product("IND_Anthurium_Pot", [("anthurium_botany_01", "b", 0, 0, R(), 1.0)], ("round", (0.27, 0.42, mats["white"], "soil")),
            {"zh": "花燭（白瓷盆）", "use": "indoor", "category": "small_indoor_pot"})
    product("IND_Fern_Bowl", [("fern_02", "b", 0, 0, R(), 0.9)], ("round", (0.34, 0.36, mats["sand"], "soil", 0.7)),
            {"zh": "蕨類（矮缽）", "use": "indoor", "category": "small_indoor_pot"})
    product("IND_LandscapeTree_XL", [("tree_small_02", "main", 0, 0, R(), 1.0)], ("round", (0.95, 0.7, mats["charcoal"], "mulch")),
            {"zh": "大型室內景觀樹（野丁香，挑高空間專用）", "use": "indoor_atrium", "category": "large_indoor_tree"})
    for i, L in enumerate((2.0, 3.0)):
        parts = []; x = -L/2 + 0.25
        pool = [("calathea_orbifolia_01", "b"), ("calathea_orbifolia_01", "c"), ("anthurium_botany_01", "c"),
                ("anthurium_botany_01", "d"), ("fern_02", "a"), ("fern_02", "d"), ("calathea_orbifolia_01", "a")]
        while x < L/2 - 0.2:
            aid, v = random.choice(pool)
            parts.append((aid, v, x, random.uniform(-0.05, 0.05), R(), random.uniform(0.85, 1.05)))
            x += random.uniform(0.32, 0.45)
        product(f"IND_Trough_{int(L)}m", parts, ("trough", (L, 0.5, 0.62, mats["charcoal"], "mulch")),
                {"zh": f"長型植栽槽 {L:.0f} m（竹芋＋花燭＋蕨類）", "use": "indoor", "category": "trough"})
    # --- outdoor
    product("OUT_Tree_Burkea", [("tree_small_02", "main", 0, 0, 0, 1.0)], None,
            {"zh": "景觀喬木（野丁香）", "use": "outdoor", "category": "outdoor_tree"})
    product("OUT_Tree_Coastal", [("island_tree_02", "main", 0, 0, 0, 1.0)], None,
            {"zh": "景觀小喬木（濱海樹形）", "use": "outdoor", "category": "outdoor_tree"})
    for v in "abcdefg":
        product(f"OUT_Shrub_Searsia_{v}", [("searsia_lucida", v, 0, 0, 0, 1.0)], None,
                {"zh": "革葉灌木（綠籬用）", "use": "outdoor", "category": "shrub_hedge"})
    for v in "abcd":
        product(f"OUT_Shrub_Lanceolate_{v}", [("shrub_02", v, 0, 0, 0, 1.0)], None,
                {"zh": "披針葉灌木", "use": "outdoor", "category": "shrub_hedge"})
    for v in VARIANTS["grass_medium_01"]:
        product(f"OUT_Grass_{v}", [("grass_medium_01", v, 0, 0, 0, 1.0)], None,
                {"zh": "觀賞草叢", "use": "outdoor", "category": "grass_flower"})
    for v in "abcdefgh":
        product(f"OUT_Flower_Gazania_{v}", [("flower_gazania", v, 0, 0, 0, 1.0)], None,
                {"zh": "勳章菊", "use": "outdoor", "category": "grass_flower"})
    for v in VARIANTS["periwinkle_plant"]:
        product(f"OUT_Flower_Periwinkle_{v}", [("periwinkle_plant", v, 0, 0, 0, 1.0)], None,
                {"zh": "長春花", "use": "outdoor", "category": "grass_flower"})
    return src, products, n_img

def measure(products):
    """Real geometry extents of every product (instances expanded) for placement and validation."""
    out = {}
    # evaluate each product separately through its own temporary view layer
    for name, info in products.items():
        col = bpy.data.collections[info["collection"]]
        xs = []; ys = []; zs = []; tris = 0; low = []
        def walk(c, M):
            nonlocal tris
            for o in c.objects:
                Mo = M @ o.matrix_basis
                if o.instance_type == "COLLECTION" and o.instance_collection:
                    walk(o.instance_collection, Mo)
                elif o.type == "MESH":
                    me = o.data
                    tris += sum(len(p.vertices) - 2 for p in me.polygons)
                    import numpy as np
                    co = np.empty(len(me.vertices)*3, dtype=np.float32); me.vertices.foreach_get("co", co)
                    co = co.reshape(-1, 3)[::max(1, len(me.vertices)//4000)]
                    W = np.array(Mo, dtype=np.float64)
                    P = co @ W[:3, :3].T + W[:3, 3]
                    xs.extend(P[:, 0].tolist()); ys.extend(P[:, 1].tolist()); zs.extend(P[:, 2].tolist())
        from mathutils import Matrix
        walk(col, Matrix.Identity(4))
        info.update({
            "height_m": round(max(zs), 3),
            "footprint_m": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3)],
            "canopy_radius_m": round(max(math.hypot(x, y) for x, y in zip(xs, ys)), 3),
            "triangles": tris,
        })
    return products

def write_library(src, products):
    cols = {bpy.data.collections["VEG_LIBRARY"]}
    cols |= {bpy.data.collections[n] for n in ("VEG_SRC", "VEG_PRODUCTS")}
    cols |= set(src.values()) | {bpy.data.collections[p["collection"]] for p in products.values()}
    os.makedirs(os.path.dirname(LIB), exist_ok=True)
    bpy.data.libraries.write(LIB, cols, path_remap="RELATIVE_ALL", fake_user=True, compress=True)

def write_manifest(products):
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    data = {
        "library": "blender/assets/vegetation_library.blend",
        "textures": "blender/assets/vegetation/textures/",
        "seed": SEED,
        "sources": {k: {"name": v[0], "author": v[1], "url": f"https://polyhaven.com/a/{k}", "license": "CC0 1.0",
                        "resolution_downloaded": "2k", "provider": "Poly Haven"} for k, v in SOURCES.items()},
        "products": products,
    }
    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    src, products, n_img = build_library()
    products = measure(products)
    write_library(src, products)
    write_manifest(products)
    print("images", n_img, "src", len(src), "products", len(products))
