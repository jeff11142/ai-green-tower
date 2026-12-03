# 建築剖面（相機裁切面切過樓梯核心）＋立面／核心結構示意圖（由 STRUCT 紀錄重建的結構模型）— 皆為 Cycles 實際渲染
import bpy, json, math, os
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
OUT = os.path.join(ROOT, "renders", "phase1")
REC = json.load(open(os.path.join(ROOT, "blueprints", "_build_records.json"), encoding="utf-8"))
FONT = r"C:\Windows\Fonts\msjh.ttc"

def _gpu(sc, samples):
    try: sc.render.engine = "CYCLES"
    except TypeError: pass
    pr = bpy.context.preferences.addons["cycles"].preferences
    try:
        pr.compute_device_type = "OPTIX"; pr.get_devices()
        for d in pr.devices: d.use = d.type != "CPU"
        sc.cycles.device = "GPU"
    except Exception as e: print(e)
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = "PNG"

def render_section(cut_x=-1.85, samples=96):
    """Orthographic section looking east; the camera clip plane removes everything west of cut_x."""
    sc = bpy.context.scene; _gpu(sc, samples)
    for o in bpy.data.objects:
        if o.type in ("MESH", "EMPTY"): o.hide_render = False
    cd = bpy.data.cameras.get("CAM_section") or bpy.data.cameras.new("CAM_section")
    cd.type = "ORTHO"; cd.ortho_scale = 50
    cam = bpy.data.objects.get("CAM_section") or bpy.data.objects.new("CAM_section", cd)
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    d = 80.0
    cam.location = (cut_x - d, 0.0, 18.5); cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
    cd.clip_start = d; cd.clip_end = d + 80
    sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = 2000, 1500
    sc.view_settings.exposure = 0.3
    # ceiling LED rows on every floor + stairwell lights (same fixtures as the floor views)
    lights = []
    zl = [0.0] + [7.0 + (k - 2)*4.0 for k in range(2, 9)]
    tops = zl[1:] + [35.0]
    for k, (z0, z1) in enumerate(zip(zl, tops), 1):
        for y in range(-9, 12, 3):
            if 1.2 <= y <= 11.2: continue
            ld = bpy.data.lights.new(f"SEC_L{k}_{y}", "AREA"); ld.size = 1.2; ld.energy = 120; ld.color = (1, 0.96, 0.9)
            o = bpy.data.objects.new(ld.name, ld); o.location = (cut_x + 3.0, y, z1 - 0.62); sc.collection.objects.link(o); lights.append(o)
        for y in (3.0, 8.0):
            ld = bpy.data.lights.new(f"SEC_S{k}_{y}", "POINT"); ld.energy = 60; ld.shadow_soft_size = 0.3
            o = bpy.data.objects.new(ld.name, ld); o.location = (-1.0, y, z0 + 2.6); sc.collection.objects.link(o); lights.append(o)
    sc.render.filepath = os.path.join(OUT, "building_section_through_core.png")
    try: bpy.ops.render.render(write_still=True)
    finally:
        for o in lights:
            d = o.data; bpy.data.objects.remove(o); bpy.data.lights.remove(d)
    return sc.render.filepath

def _mat(name, rgb, alpha=1.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 0.6
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    return m

def _box(col, name, b, m):
    x0, y0, x1, y1, z0, z1 = b
    me = bpy.data.meshes.new(name)
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    me.from_pydata(v, [], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o

def _unused_label(col, text, loc, size=1.2, m=None, rot=(math.radians(60), 0, math.radians(35))):
    cu = bpy.data.curves.new(text, "FONT"); cu.body = text; cu.size = size; cu.align_x = "CENTER"
    try: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    except Exception as e: print("font", e)
    o = bpy.data.objects.new("LBL_" + text, cu); o.location = loc; o.rotation_euler = rot
    if m: cu.materials.append(m)
    col.objects.link(o); return o

def render_structure(samples=128):
    NF = 8
    def zf(k): return 0.0 if k == 1 else 7.0 + (k - 2)*4.0
    def S(k):
        x1 = 18.0 if k <= 3 else 18.0 - (k - 3)*2.0
        y0 = -12.0 if k <= 5 else -12.0 + (k - 5)*1.5
        return (-18.0, y0, x1, 12.0)
    def G(k):
        if k == 1: return (-16.0, -9.5, 16.0, 11.0)
        x0, y0, x1, y1 = S(k); return (x0 + 0.8, y0 + 2.0, x1 - 2.0, y1 - 0.8)
    sc = bpy.data.scenes.get("STRUCTURE_DIAGRAM") or bpy.data.scenes.new("STRUCTURE_DIAGRAM")
    for o in list(sc.collection.objects): bpy.data.objects.remove(o)
    col = sc.collection
    m_slab = _mat("SD_slab", (0.62, 0.65, 0.70), 0.16)
    m_core = _mat("SD_core", (0.78, 0.22, 0.18))
    m_col = _mat("SD_column", (0.10, 0.36, 0.78))
    m_beam = _mat("SD_beam", (0.98, 0.58, 0.10), 1.0, 0.3)
    m_stair = _mat("SD_stair", (0.15, 0.62, 0.35))
    m_lift = _mat("SD_lift", (0.45, 0.45, 0.5))
    m_txt = _mat("SD_text", (0.08, 0.09, 0.1), 1.0, 0.0)
    m_glass = _mat("SD_glass", (0.55, 0.75, 0.85), 0.08)
    cx0, cy0, cx1, cy1 = REC["core"]; cw = 0.3
    for k in range(1, NF + 2):
        z = zf(k)
        if k >= 2:
            s = S(k - 1) if k <= NF else S(NF)
            _box(col, f"slab{k}", (s[0], s[1], s[2], s[3], z - 0.5, z), m_slab)
        if k <= NF:
            z1 = (zf(k + 1) if k < NF else 35.0) - 0.5
            g = G(k)
            # core shear walls
            for b in ((cx0, cy0, cx1, cy0 + cw), (cx0, cy1 - cw, cx1, cy1), (cx0, cy0, cx0 + cw, cy1), (cx1 - cw, cy0, cx1, cy1), (0.0, cy0, 0.2, cy1)):
                _box(col, f"core{k}", (*b, z, z1), m_core)
            for L in REC["lifts"]: _box(col, f"lift{k}", (L[0] + 0.05, L[1] + 0.05, L[2] - 0.05, L[3] - 0.05, z, z1), m_lift)
    for s in REC["struct"]:
        b = s["bbox"]
        if s["kind"] == "facade_column": _box(col, "col", b, m_col)
        elif s["kind"] == "stair":
            _box(col, "stair", (b[0] + 0.1, b[1], b[2] - 0.1, b[3], b[4], b[4] + 0.25), m_stair)
            _box(col, "stairH", (b[0] + 0.1, b[3] - 2.0, b[2] - 0.1, b[3], (b[4] + b[5])/2 - 0.25, (b[4] + b[5])/2), m_stair)
        elif s["kind"] == "transfer_band_beam":
            k = int(s["floor"][1:]); g = G(k); z = zf(k)
            if s["side"] == "E": _box(col, "beam", (g[2] - 0.6, g[1], g[2] + 0.6, g[3], z - 0.5, z - 0.02), m_beam)
            else: _box(col, "beam", (g[0], g[1] - 0.6, g[2], g[1] + 0.6, z - 0.5, z - 0.02), m_beam)
    # world, light, camera
    w = bpy.data.worlds.get("SD_world") or bpy.data.worlds.new("SD_world"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (0.97, 0.97, 0.96, 1); bg.inputs[1].default_value = 1.0
    ld = bpy.data.lights.get("SD_sun") or bpy.data.lights.new("SD_sun", "SUN"); ld.energy = 2.5
    sun = bpy.data.objects.new("SD_sun", ld); col.objects.link(sun); sun.rotation_euler = (math.radians(45), 0, math.radians(30))
    cd = bpy.data.cameras.new("SD_cam"); cd.type = "ORTHO"; cd.ortho_scale = 70
    cam = bpy.data.objects.new("SD_cam", cd); col.objects.link(cam)
    tgt = Vector((0, 0, 17)); d = Vector((0.62, -0.78, 0.55)).normalized()*120
    cam.location = tgt + d; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.clip_end = 400
    # legend facing the camera (bottom-left of the frame)
    R = cam.rotation_euler.to_matrix(); right = R @ Vector((1, 0, 0)); up = R @ Vector((0, 1, 0)); fwd = R @ Vector((0, 0, -1))
    base = cam.location + fwd*60 - right*32 + up*(-24)
    items = [("■ 核心筒剪力牆（樓梯＋2 部電梯＋設備／廁所，8 層完全對齊）", m_core), ("■ 立面結構柱（設於玻璃帷幕外側，與豎框整合）", m_col),
             ("■ 板內轉換扁梁（上層立面退縮處，梁深含於 500 mm 樓板內）", m_beam), ("■ 樓梯平台（每層 2.0 m）", m_stair),
             ("室內柱：0 支（原 7.2 m 格線室內柱全棟 52 支、F4 6 支，已全數取消）", m_txt)]
    for i, (t, m) in enumerate(items):
        cu = bpy.data.curves.new(f"lg{i}", "FONT"); cu.body = t; cu.size = 1.25
        try: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
        except Exception as e: print(e)
        bc = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value
        cu.materials.append(_mat(f"SD_lg{i}", tuple(c*0.45 for c in bc[:3]), 1.0, 0.0))
        o = bpy.data.objects.new(f"LG{i}", cu); o.rotation_euler = cam.rotation_euler
        o.location = base - up*(i*2.0); col.objects.link(o)
    sc.camera = cam; _gpu(sc, samples)
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1800
    try: sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = 0.0
    except TypeError: pass
    sc.render.filepath = os.path.join(OUT, "structure_facade_core_diagram.png")
    win = bpy.context.window
    prev = win.scene; win.scene = sc
    try: bpy.ops.render.render(write_still=True, scene=sc.name)
    finally: win.scene = prev
    return sc.render.filepath
