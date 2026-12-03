# 植栽樣板場景（E1 交付）— 在 Blender 內以空白檔執行
#   以 Linked Collection 引用 vegetation_library.blend 的 PROD_* 成品，
#   並用 build_office.py / interior.py 原本的程序化植物函式重建「舊版」作同角度、同光源對照。
# 產出：renders/phase1/veg_*.png（Cycles，實際渲染）
import bpy, os, math, random
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
LIB = os.path.join(ROOT, "blender", "assets", "vegetation_library.blend")
HDRI = os.path.join(ROOT, "blender", "assets", "hdri", "kloofendal_48d_partly_cloudy_puresky_2k.hdr")
OUT = os.path.join(ROOT, "renders", "phase1")
SAMPLES = 256
random.seed(7)
bpy.ops.wm.read_homefile(use_empty=True)
if hasattr(bpy.context.scene, "blendermcp_use_polyhaven"): bpy.context.scene.blendermcp_use_polyhaven = True

# ------------------------------------------------------------------ old procedural helpers (unchanged originals)
src = open(os.path.join(ROOT, "blender", "build_office.py"), encoding="utf-8").read()
src = src[:src.rindex("\nexec(open(")]
OLD = {"__name__": "old_build"}
exec(src, OLD)
exec(open(os.path.join(ROOT, "blender", "interior.py"), encoding="utf-8").read(), OLD)
OLD["make_materials"](); OLD["interior_materials"]()
_t = {"__name__": "apply_textures"}
exec(open(os.path.join(ROOT, "blender", "apply_textures.py"), encoding="utf-8").read(), _t)
_t["apply_all"]()
MATS = OLD["MATS"]; A = OLD["A"]
sc = bpy.context.scene

# ------------------------------------------------------------------ link library products
with bpy.data.libraries.load(LIB, link=True) as (src_d, dst_d):
    dst_d.collections = [c for c in src_d.collections if c.startswith("PROD_")]
    dst_d.materials = ["farm_soil", "wood_chips"]
PROD = {c.name[5:]: c for c in dst_d.collections if c}
MATS["farm_soil"], MATS["wood_chips"] = dst_d.materials

def place(name, x, y, rot=None, s=1.0, z=0.0):
    e = bpy.data.objects.new(f"{name}@{x:.1f},{y:.1f}", None)
    e.instance_type = "COLLECTION"; e.instance_collection = PROD[name]
    e.location = (x, y, z); e.rotation_euler.z = random.uniform(0, math.tau) if rot is None else rot
    e.scale = (s, s, s)
    sc.collection.objects.link(e)
    return e

def slab(name, m, x0, y0, x1, y1, z0=-0.1, z1=0.0):
    me = bpy.data.meshes.new(name)
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x, co.y) if abs(n.z) > 0.5 else ((co.y, co.z) if abs(n.x) > 0.5 else (co.x, co.z))
    me.materials.append(MATS[m])
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    return ob

# ------------------------------------------------------------------ station 1: indoor line-up (x = 0)
slab("S1_floor", "wood_floor", -16, -9, 16, 5.6)
slab("S1_wall", "concrete", -16, 5.6, 16, 5.9, 0, 7.0)
place("IND_LandscapeTree_XL", -5.0, 2.3, 0.4)
INDOOR = [("IND_MoneyTree_L", -2.2, 1.2), ("IND_FloorPlant_Terracotta", -1.0, 0.3), ("IND_MoneyTree_M", 0.2, 1.5),
          ("IND_Variegated_Terracotta", 0.5, -0.3), ("IND_Anthurium_Pot", 1.6, 0.6), ("IND_Calathea_Bowl", 2.6, -0.2),
          ("IND_Fern_Bowl", 3.6, 0.8), ("IND_MoneyTree_S", 4.3, -0.4)]
for n, x, y in INDOOR: place(n, x, y)
place("IND_Trough_3m", 6.6, 2.4, 0.0)

# ------------------------------------------------------------------ station 2: outdoor landscape (x = 60)
X2 = 60.0
slab("S2_ground", "grass", X2 - 25, -12, X2 + 25, 20)
place("OUT_Tree_Burkea", X2 - 4.5, 5.0, 0.3)
place("OUT_Tree_Coastal", X2 + 5.0, 6.5, 1.9)
x = X2 - 5.2
while x < X2 + 5.4:                                 # hedge: Searsia variants, irregular spacing/scale
    place(f"OUT_Shrub_Searsia_{random.choice('abcdefg')}", x, 1.6 + random.uniform(-0.12, 0.12), s=random.uniform(0.78, 0.95))
    x += random.uniform(0.5, 0.68)
for (dx, dy) in ((-6.8, 3.2), (-2.2, 4.4), (2.0, 4.0), (7.6, 4.2), (3.6, 7.8)):
    place(f"OUT_Shrub_Lanceolate_{random.choice('abcd')}", X2 + dx, dy, s=random.uniform(0.9, 1.15))
grass = [k for k in PROD if k.startswith("OUT_Grass_")]
for i in range(90):                                  # ornamental grass drifts in front of the hedge
    side = -1 if i % 2 else 1
    place(random.choice(grass), X2 + side*random.uniform(0.6, 6.0), random.uniform(-1.4, 1.0), s=random.uniform(0.9, 1.2))
slab("S2_bed", "farm_soil", X2 - 4.4, -4.6, X2 + 4.4, -2.4, -0.1, 0.04)
flowers = [k for k in PROD if k.startswith("OUT_Flower_")]
for i in range(420):                                 # dense flower bed on soil, jittered grid
    gx = -4.2 + (i % 35)*0.24 + random.uniform(-0.08, 0.08); gy = -4.4 + (i // 35)*0.17 + random.uniform(-0.06, 0.06)
    place(random.choice(flowers), X2 + gx, gy, s=random.uniform(0.95, 1.2), z=0.04)

# ------------------------------------------------------------------ station 3: old vs new, same camera and light (x = 120)
X3 = 120.0
slab("S3_floor", "stone_floor", X3 - 16, -9, X3 + 16, 5.6)
slab("S3_wall", "concrete", X3 - 16, 5.6, X3 + 16, 5.9, 0, 7.0)
slab("S3_divider", "concrete_dark", X3 - 0.03, -9, X3 + 0.03, 5.6, 0.0, 0.006)
g = "OLD"
root = bpy.data.objects.new(g, None); sc.collection.objects.link(root)
OLD["random"].seed(11)
OLD["plant"](g, X3 - 6.0, 0.8, 0, "tall"); OLD["plant"](g, X3 - 4.6, 0.2, 0, "snake")
OLD["plant"](g, X3 - 3.3, 0.6, 0, "round"); OLD["pot_plant"](g, X3 - 1.8, 0.3, 0)
OLD["tree"](g, X3 - 8.4, 3.3, 0, 4.5, 1.6)
OLD["bush_row"](g, X3 - 6.0, 3.2, X3 - 1.6, 3.2, 0.0)
A.build({g: root})
place("IND_MoneyTree_L", X3 + 6.0, 0.8); place("IND_FloorPlant_Terracotta", X3 + 4.6, 0.2)
place("IND_Calathea_Bowl", X3 + 3.3, 0.6); place("IND_Variegated_Terracotta", X3 + 1.8, 0.3)
place("OUT_Tree_Burkea", X3 + 8.4, 3.6, 2.6, s=0.95)
x = X3 + 1.6
while x < X3 + 6.0:
    place(f"OUT_Shrub_Searsia_{random.choice('abcdefg')}", x, 3.2 + random.uniform(-0.1, 0.1), s=random.uniform(0.6, 0.72))
    x += random.uniform(0.45, 0.6)

# ------------------------------------------------------------------ lighting and render settings
w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(HDRI, check_existing=True)
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value[2] = math.radians(200)
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 1.0
out = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
nt.links.new(env.outputs["Color"], bg.inputs["Color"]); nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

try: sc.render.engine = "CYCLES"
except TypeError as e: print(e)
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = t; pr.get_devices()
        if any(d.type == t for d in pr.devices): break
    except TypeError: pass
for d in pr.devices: d.use = d.type != "CPU"
sc.cycles.device = "GPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 32
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.image_settings.file_format = "PNG"
try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
except TypeError: pass

def cam(name, loc, target, lens=35, dof=None, fstop=2.8):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    if dof:
        cd.dof.use_dof = True; cd.dof.focus_distance = dof; cd.dof.aperture_fstop = fstop
    c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return c

SHOTS = {
    "veg_01_indoor_lineup": cam("C_indoor", (0.8, -7.4, 1.45), (0.8, 1.2, 1.15), 21),
    "veg_02_outdoor_landscape": cam("C_outdoor", (X2, -9.6, 1.5), (X2, 2.0, 1.5), 22),
    "veg_03_old_vs_new": cam("C_compare", (X3, -7.4, 1.45), (X3, 1.4, 1.25), 21),
    "veg_04_closeup_calathea_leaf": cam("C_leaf", (2.6 + 0.15, -0.2 - 0.75, 0.95), (2.6, -0.2, 0.55), 70, 0.86, 2.8),
    "veg_05_closeup_pachira_trunk": cam("C_trunk", (-2.05, 2.25, 1.0), (-2.2, 1.2, 0.85), 70, 1.06, 4.0),
    "veg_06_closeup_tree_bark_branch": cam("C_bark", (X2 - 4.5 + 0.2, 5.0 - 2.2, 1.6), (X2 - 4.5, 5.0, 2.1), 70, 2.25, 3.5),
}

# soft key light used only for the trunk close-up (wall and canopy shade the stems)
ld = bpy.data.lights.new("L_trunk_fill", "AREA"); ld.energy = 90; ld.size = 1.2
lf = bpy.data.objects.new("L_trunk_fill", ld); sc.collection.objects.link(lf)
lf.location = (-1.3, 2.4, 1.6)
lf.rotation_euler = (Vector((-2.2, 1.2, 0.85)) - lf.location).to_track_quat("-Z", "Y").to_euler()
FILL = {"veg_05_closeup_pachira_trunk": lf}

def render(names=None):
    os.makedirs(OUT, exist_ok=True)
    for n, c in SHOTS.items():
        if names and n not in names: continue
        for k, l in FILL.items(): l.hide_render = (k != n)
        sc.camera = c; sc.render.filepath = os.path.join(OUT, n + ".png")
        bpy.ops.render.render(write_still=True)
        print("rendered", n)

if __name__ == "__main__":
    render()
