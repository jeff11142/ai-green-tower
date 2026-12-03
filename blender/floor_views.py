# 樓層視圖（E2 交付）：正交俯視、45° 等角剖切、第一人稱 — 改造前後用完全相同的相機與光源
# 用法（Blender 內）：exec 後呼叫 render_floor(k, tag, out_dir)
import bpy, math, os
from mathutils import Vector

FLOOR_Z = lambda k: 0.0 if k == 1 else 7.0 + (k - 2)*4.0
GROUPS = ["Site", "Roof"] + [f"F{k}" for k in range(1, 9)]

def _objs_of(group):
    e = bpy.data.objects.get(group)
    out = []
    if e is None: return out
    stack = list(e.children)
    while stack:
        o = stack.pop(); out.append(o); stack.extend(o.children)
    return out

def isolate(k, cut=True):
    """cut=True: hide everything above floor k (and its wood fins) for top / isometric views."""
    for g in GROUPS:
        hide = False
        if cut and g == "Roof": hide = True
        if cut and g.startswith("F") and int(g[1:]) > k: hide = True
        for o in _objs_of(g):
            h = hide or (cut and g == f"F{k}" and o.name.startswith(f"F{k}x_"))
            o.hide_render = h; o.hide_viewport = h

def _cam(name, loc, target, lens=None, ortho=None, clip_start=0.1):
    cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    else: cd.type = "PERSP"; cd.lens = lens or 24
    cd.clip_start = clip_start; cd.clip_end = 1000
    c = bpy.data.objects.get(name) or bpy.data.objects.new(name, cd)
    if c.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return c

def ceiling_lights(k, on=True):
    """Same 3.6 m grid of LED panels for before/after (the source model has no interior lighting)."""
    z = FLOOR_Z(k) + 3.45
    for o in [o for o in bpy.data.objects if o.name.startswith("LIGHT_ceiling_")]:
        bpy.data.objects.remove(o)
    if not on: return
    x0, y0, x1, y1 = (-17.2, -10.0, 14.0, 11.2)
    i = 0; x = x0 + 1.8
    while x < x1 - 1.0:
        y = y0 + 1.8
        while y < y1 - 1.0:
            ld = bpy.data.lights.new(f"LIGHT_ceiling_{i}", "AREA"); ld.shape = "RECTANGLE"; ld.size = 1.2; ld.size_y = 0.6
            ld.energy = 55; ld.color = (1.0, 0.96, 0.9)
            o = bpy.data.objects.new(f"LIGHT_ceiling_{i}", ld); o.location = (x, y, z)
            bpy.context.scene.collection.objects.link(o); i += 1
            y += 3.6
        x += 3.6

def views(k):
    z = FLOOR_Z(k)
    cx, cy = -1.6, 0.0
    az, el = math.radians(-35), math.radians(38)
    d = 80
    iso_dir = Vector((math.sin(az)*math.cos(el)*-1, -math.cos(az)*math.cos(el), math.sin(el)))
    return {
        "top": (dict(loc=(cx, cy, z + 60), target=(cx, cy + 0.0001, z), ortho=38.5), True),
        "iso45": (dict(loc=tuple(Vector((cx, cy, z)) + iso_dir*d), target=(cx, cy, z + 0.5), ortho=46), True),
        "fp_lobby": (dict(loc=(1.2, -1.8, z + 1.6), target=(-7.5, -8.5, z + 1.25), lens=18), False),
        "fp_corridor": (dict(loc=(12.6, 3.1, z + 1.6), target=(-12.0, 3.0, z + 1.3), lens=20), False),
    }

def render_floor(k, tag, out_dir, which=None, samples=128, res=(1800, 1200), fp_res=(1920, 1080)):
    sc = bpy.context.scene
    try: sc.render.engine = "CYCLES"
    except TypeError: pass
    pr = bpy.context.preferences.addons["cycles"].preferences
    try:
        pr.compute_device_type = "OPTIX"; pr.get_devices()
        for dv in pr.devices: dv.use = dv.type != "CPU"
        sc.cycles.device = "GPU"
    except Exception as e: print("gpu", e)
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = "PNG"
    try: sc.view_settings.view_transform = "AgX"
    except TypeError: pass
    os.makedirs(out_dir, exist_ok=True)
    done = []
    for name, (kw, cut) in views(k).items():
        if which and name not in which: continue
        isolate(k, cut)
        ceiling_lights(k, not cut)
        sc.view_settings.exposure = 0.0 if cut else 0.1
        c = _cam(f"CAM_F{k}_{name}", **kw)
        sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = res if cut else fp_res
        sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(out_dir, f"F{k}_{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)
        done.append(sc.render.filepath)
    isolate(k, False)
    return done
