# Phase 3 Golden Floor renders (spec §45 list) — real Cycles renders of blender/master/ai_green_tower_v3_golden.blend.
# Run inside Blender after build_golden_floor.py:
#     g = {"__name__": "__main__", "VIEWS": ["cut_res_front"], "PRESET": "preview"}; exec(open(path).read(), g)
# PRESET preview = 1920x1080 / 64 spp, final = 3840x2160 / 256 spp (both denoised, OptiX when available).
# Output: renders/phase3/<view>.png + renders/phase3/render_log.json (camera, preset, time per view).
import bpy, json, math, os, sys, time, importlib
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
OUT = os.path.join(ROOT, "renders", "phase3")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import golden_view as GV; importlib.reload(GV)

RES, OFF = "FL-RES-001", "FL-OFF-P001"
LOB, REC, ROOF = "FL-LOBBY", "FL-REC", "FL-ROOF"   # Phase 4
Z = {f["stable_id"]: f["z"] for f in GV.BB["graybox_stack"]}
PRESETS = {"preview": ((1920, 1080), 64), "final": ((3840, 2160), 256)}
SIDES = {"front": ("FRONT",), "back": ("BACK",), "left": ("LEFT",), "right": ("RIGHT",)}
# iso azimuth (deg, direction from target to camera) + the two façade walls facing the camera that are cut away
ISO = {"front": (-60, ("FRONT", "RIGHT")), "right": (30, ("RIGHT", "BACK")),
       "back": (120, ("BACK", "LEFT")), "left": (210, ("LEFT", "FRONT"))}
DEBUG_COLS = ["COLLISION", "NAV_OBSTACLES", "NAV_CLEARANCE", "PROXY_HUMAN", "DOOR_SWEEP"]
DEBUG_RGBA = {"COLLISION": (0.95, 0.12, 0.10, 0.45), "NAV_OBSTACLES": (1.0, 0.55, 0.05, 0.45),
              "NAV_CLEARANCE": (0.10, 0.85, 0.35, 0.30), "PROXY_HUMAN": (0.15, 0.45, 1.0, 0.9), "DOOR_SWEEP": (0.85, 0.2, 0.9, 0.35)}

def P(fid, x, y, z): return (x, y, Z[fid] + z)

# view: fid, mode(day/night), cam(loc, target, lens) or iso/top, cut(ceiling hidden?), style, exposure, white balance K
V = {
    "01_exterior_day":        dict(fid=None, mode="day", loc=(40, -58, 30), tgt=(0.5, 0, 15.0), lens=38, exp=0.0),
    "02_cut_res_front":       dict(fid=RES, mode="day", iso="front", exp=0.0),
    "03_cut_res_back":        dict(fid=RES, mode="day", iso="back", exp=0.0),
    "04_cut_res_left":        dict(fid=RES, mode="day", iso="left", exp=0.0),
    "05_cut_res_right":       dict(fid=RES, mode="day", iso="right", exp=0.0),
    "02b_cut_off_front":      dict(fid=OFF, mode="day", iso="front", exp=0.0),
    "03b_cut_off_back":       dict(fid=OFF, mode="day", iso="back", exp=0.0),
    "04b_cut_off_left":       dict(fid=OFF, mode="day", iso="left", exp=0.0),
    "05b_cut_off_right":      dict(fid=OFF, mode="day", iso="right", exp=0.0),
    "06_top_res":             dict(fid=RES, mode="day", top=True, exp=0.0),
    "06b_top_off":            dict(fid=OFF, mode="day", top=True, exp=0.0),
    "07_fp_a_living_day":     dict(fid=RES, mode="day", inside=True, loc=P(RES, -1.05, -3.05, 1.45), tgt=P(RES, 2.3, -1.25, 0.85), lens=18, exp=1.7, wb=4000),
    "07b_fp_a_bedroom":       dict(fid=RES, mode="day", inside=True, loc=P(RES, -4.85, -3.15, 1.5), tgt=P(RES, -8.1, -5.4, 0.75), lens=17, exp=1.7, wb=4000),
    "07c_fp_b_living":        dict(fid=RES, mode="day", inside=True, loc=P(RES, 4.55, -0.55, 1.5), tgt=P(RES, 8.2, -3.3, 0.9), lens=18, exp=1.7, wb=4000),
    "07d_fp_office_open":     dict(fid=OFF, mode="day", inside=True, loc=P(OFF, 8.2, -5.2, 1.55), tgt=P(OFF, 2.0, -3.3, 0.9), lens=18, exp=1.5, wb=5200),
    "07e_fp_office_meeting":  dict(fid=OFF, mode="day", inside=True, loc=P(OFF, -4.95, -2.95, 1.5), tgt=P(OFF, -7.6, -5.6, 0.8), lens=17, exp=1.6, wb=5000),
    "08_corridor_res":        dict(fid=RES, mode="day", inside=True, loc=P(RES, -4.75, 0.85, 1.6), tgt=P(RES, 3.0, 1.15, 1.3), lens=20, exp=1.9, wb=4400),
    "09_lift_lobby_off":      dict(fid=OFF, mode="day", inside=True, loc=P(OFF, 2.6, -0.1, 1.6), tgt=P(OFF, -1.0, 3.6, 1.3), lens=18, exp=1.9, wb=4400),
    "10_stairwell":           dict(fid=RES, mode="day", inside=True, loc=P(RES, -8.2, -0.25, 1.65), tgt=P(RES, -6.6, 5.0, -0.6), lens=16, exp=2.9, wb=4400),
    "11_clay_res":            dict(fid=RES, mode="day", iso="front", style="clay", exp=0.0),
    "12_wire_res":            dict(fid=RES, mode="day", iso="front", style="wire", exp=0.0),
    "13_mat_kitchen":         dict(fid=RES, mode="day", inside=True, loc=P(RES, 1.45, -4.05, 1.6), tgt=P(RES, 2.85, -4.95, 0.95), lens=32, exp=1.7, wb=4000),
    "13b_mat_bath":           dict(fid=RES, mode="day", inside=True, loc=P(RES, -3.6, -2.35, 1.6), tgt=P(RES, -4.05, -0.75, 1.05), lens=20, exp=0.3, wb=4800),
    "14_day_a_living":        dict(fid=RES, mode="day", inside=True, loc=P(RES, -2.9, -1.25, 1.55), tgt=P(RES, 2.4, -2.7, 0.8), lens=18, exp=1.7, wb=4800),
    "15_night_a_living":      dict(fid=RES, mode="night", inside=True, loc=P(RES, -2.9, -1.25, 1.55), tgt=P(RES, 2.4, -2.7, 0.8), lens=18, exp=0.9, wb=3700),
    "15b_exterior_night":     dict(fid=None, mode="night", loc=(40, -58, 30), tgt=(0.5, 0, 15.0), lens=38, exp=1.5),
    "16_nav_debug_res":       dict(fid=RES, mode="day", top=True, style="debug", exp=0.0),
    "16b_nav_debug_off":      dict(fid=OFF, mode="day", top=True, style="debug", exp=0.0),
    # Phase 4 — lobby, recreation, roof garden
    "20_cut_lobby_front":     dict(fid=LOB, mode="day", iso="front", exp=0.0),
    "20b_cut_lobby_back":     dict(fid=LOB, mode="day", iso="back", exp=0.0),
    "21_cut_rec_front":       dict(fid=REC, mode="day", iso="front", exp=0.0),
    "21b_cut_rec_back":       dict(fid=REC, mode="day", iso="back", exp=0.0),
    "22_roof_iso":            dict(fid=ROOF, mode="day", iso="front", exp=0.0),
    "22b_roof_iso_back":      dict(fid=ROOF, mode="day", iso="back", exp=0.0),
    "23_fp_lobby_reception":  dict(fid=LOB, mode="day", inside=True, loc=P(LOB, 1.6, -4.6, 1.6), tgt=P(LOB, -4.1, -2.2, 1.3), lens=18, exp=1.3, wb=4800),
    "23b_fp_lobby_waiting":   dict(fid=LOB, mode="day", inside=True, loc=P(LOB, -3.7, -2.9, 1.6), tgt=P(LOB, -7.4, -5.6, 0.8), lens=17, exp=1.3, wb=4800),
    "24_fp_rec_lounge":       dict(fid=REC, mode="day", inside=True, loc=P(REC, 2.7, -1.2, 1.6), tgt=P(REC, -0.8, -6.0, 0.9), lens=17, exp=1.4, wb=4800),
    "24b_fp_rec_billiard":    dict(fid=REC, mode="day", inside=True, loc=P(REC, -3.2, -2.5, 1.7), tgt=P(REC, -6.6, -5.2, 0.8), lens=17, exp=1.4, wb=4600),
    "24c_fp_rec_gym":         dict(fid=REC, mode="day", inside=True, loc=P(REC, 3.7, -1.0, 1.7), tgt=P(REC, 7.6, -5.6, 0.8), lens=17, exp=1.4, wb=5000),
    "25_roof_garden":         dict(fid=ROOF, mode="day", inside=True, loc=P(ROOF, -8.1, -1.3, 1.65), tgt=P(ROOF, 1.5, -4.6, 1.3), lens=20, exp=0.0, wb=5600),
    "25b_roof_pavilion":      dict(fid=ROOF, mode="day", inside=True, loc=P(ROOF, 3.75, -0.4, 1.65), tgt=P(ROOF, 7.4, 5.4, 1.4), lens=20, exp=0.0, wb=5600),
    "25c_roof_night":         dict(fid=ROOF, mode="night", inside=True, loc=P(ROOF, -8.1, -1.3, 1.65), tgt=P(ROOF, 1.5, -4.6, 1.3), lens=20, exp=1.5, wb=4000),
}

def camera(loc, tgt, lens=35, ortho=None):
    c = bpy.data.objects.get("GF_RENDER_CAM")
    if c is None:
        c = bpy.data.objects.new("GF_RENDER_CAM", bpy.data.cameras.new("GF_RENDER_CAM")); bpy.context.scene.collection.objects.link(c)
    c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens; c.data.clip_start = 0.05; c.data.clip_end = 600
    c.data.type = "ORTHO" if ortho else "PERSP"
    if ortho: c.data.ortho_scale = ortho
    bpy.context.scene.camera = c
    return c

def cut_walls(fid, sides):
    tags = [f"EXT.{s}" for s in sides]
    for o in bpy.data.objects:
        if o.get("floor_id") != fid: continue
        cat = o.get("category", ""); eid = o.get("element_id", "")
        if any(cat == f"WALL_EXTERIOR_{s}" for s in sides) or any(f".{t}." in eid + "." for t in tags):
            o.hide_render = o.hide_viewport = True

def override(style):
    vl = bpy.context.view_layer
    if style is None: vl.material_override = None; return
    name = f"GF_OVERRIDE_{style}"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfDiffuse")
        bs.inputs["Color"].default_value = (0.78, 0.78, 0.76, 1)
        if style == "clay":
            nt.links.new(bs.outputs[0], out.inputs["Surface"])
        else:
            wf = nt.nodes.new("ShaderNodeWireframe"); wf.use_pixel_size = True; wf.inputs["Size"].default_value = 1.6
            em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
            mx = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(wf.outputs[0], mx.inputs[0]); nt.links.new(bs.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
            nt.links.new(mx.outputs[0], out.inputs["Surface"])
    vl.material_override = m

def debug_mat(cat):
    name = f"GF_DEBUG_{cat}"; m = bpy.data.materials.get(name)
    if m: return m
    r, g, b, a = DEBUG_RGBA[cat]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader"); em.inputs["Color"].default_value = (r, g, b, 1); em.inputs["Strength"].default_value = 1.2
    mx.inputs[0].default_value = a
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m

DEBUG_STATE = {}
def debug_layers(fid, on):
    """Show the collision / nav proxies of fid only (their parent collections are hidden in the golden file)."""
    for c in bpy.data.collections:
        base, _, fl = c.name.partition("|")
        if base not in DEBUG_COLS: continue
        if on:
            DEBUG_STATE[c.name] = (c.hide_render, c.hide_viewport)
            show = fl in ("", fid)
            c.hide_render = c.hide_viewport = not show
            if fl != fid: continue
            for o in list(c.all_objects):
                if o is None: continue
                o.hide_render = False; o.hide_viewport = False
                if o.type == "MESH":
                    m = debug_mat(base)
                    if not o.material_slots: o.data.materials.append(m)
                    for sl in o.material_slots: sl.link = "OBJECT"; sl.material = m
        elif c.name in DEBUG_STATE:
            c.hide_render, c.hide_viewport = DEBUG_STATE.pop(c.name)
            if fl != fid: continue
            for o in list(c.all_objects):
                if o is None: continue
                for sl in o.material_slots: sl.link = "DATA"

def setup(preset, exp, wb):
    sc = bpy.context.scene; (rx, ry), spp = PRESETS[preset]
    sc.render.engine = "CYCLES"
    try: sc.cycles.device = "GPU"
    except Exception: pass
    sc.cycles.samples = spp; sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = "OPTIX"
    except Exception: pass
    sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    vs = sc.view_settings; vs.view_transform = "AgX"; vs.exposure = exp
    if hasattr(vs, "use_white_balance"):
        vs.use_white_balance = wb is not None
        if wb: vs.white_balance_temperature = wb; vs.white_balance_tint = 0.0

def frame_view(k, v):
    fid = v.get("fid")
    if fid is None:
        GV.reset()
        camera(v["loc"], v["tgt"], v["lens"]); return
    if v.get("inside"):
        GV.cutaway(fid, ceiling=True, above=False)        # full floor, ceiling kept, nothing cut
        camera(v["loc"], v["tgt"], v["lens"]); return
    GV.cutaway(fid, ceiling=False, above=True)
    cx, cy, cz = 1.2, -1.2, Z[fid] + 0.8
    if v.get("top"):
        camera((cx, cy, Z[fid] + 40), (cx, cy + 0.0001, Z[fid]), ortho=31.0); return
    az, cut = ISO[v["iso"]]; el = math.radians(42); a = math.radians(az); R = 70
    loc = (cx + R * math.cos(a) * math.cos(el), cy + R * math.sin(a) * math.cos(el), cz + R * math.sin(el))
    cut_walls(fid, cut)
    camera(loc, (cx, cy, cz), ortho=27.0)

def render(keys, preset="preview"):
    os.makedirs(OUT, exist_ok=True)
    logp = os.path.join(OUT, "render_log.json")
    log = json.load(open(logp, encoding="utf-8")) if os.path.exists(logp) else {}
    for k in keys:
        v = V[k]; t0 = time.time()
        frame_view(k, v)
        GV.lights(v["mode"])
        style = v.get("style")
        override(style if style in ("clay", "wire") else None)
        if style == "debug": debug_layers(v["fid"], True)
        setup(preset, v.get("exp", 0.0), v.get("wb"))
        d = OUT if preset == "preview" else os.path.join(OUT, preset); os.makedirs(d, exist_ok=True)
        p = os.path.join(d, f"{k}.png"); bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        if style == "debug": debug_layers(v["fid"], False)
        override(None)
        c = bpy.context.scene.camera
        log[k if preset == "preview" else f"{preset}/{k}"] = dict(file=os.path.relpath(p, ROOT).replace("\\", "/"), preset=preset, samples=bpy.context.scene.cycles.samples,
                      resolution=[bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y],
                      floor=v.get("fid"), mode=v["mode"], style=style or "beauty", camera=[round(x, 3) for x in c.location],
                      camera_type=c.data.type, seconds=round(time.time() - t0, 1))
        print(k, preset, round(time.time() - t0, 1), "s")
    json.dump(log, open(logp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    GV.reset()

if __name__ == "__main__":
    g = globals()
    render(g.get("VIEWS") or list(V), g.get("PRESET", "preview"))
