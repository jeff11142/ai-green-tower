"""AI Green Tower V3.1 — Phase 2 graybox renders (run inside Blender after build_architecture.py).

Real Cycles renders of the actual Blender graybox (no AI images). Cutaway views hide the floors above the
target floor, the target floor's ceiling and its front/right exterior walls — this is a camera-side section
for inspection only; the walls exist in the model (see validation: four exterior walls per floor).

    g = {"__name__": "__main__", "VIEWS": ["ext_front"]}; exec(open(path).read(), g)
"""
import bpy, json, math, os
from mathutils import Vector

ROOT = r"C:\video\素材\ai-office-building"
OUT = os.path.join(ROOT, "renders", "phase2")
BB = json.load(open(os.path.join(ROOT, "blueprints", "BuildingBlueprint.json"), encoding="utf-8"))
STACK = BB["graybox_stack"]
FL = {f["stable_id"]: f for f in STACK}
ORDER = [f["stable_id"] for f in STACK]

def cam(name, loc, target, lens=35, ortho=None, clip=(0.1, 500)):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); bpy.context.scene.collection.objects.link(c)
    c.location = loc
    d = Vector(target) - Vector(loc); c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens; c.data.clip_start, c.data.clip_end = clip
    if ortho: c.data.type = "ORTHO"; c.data.ortho_scale = ortho
    else: c.data.type = "PERSP"
    bpy.context.scene.camera = c
    return c

CUT_CATS = {"WALL_EXTERIOR_FRONT", "WALL_EXTERIOR_RIGHT"}
NEVER = {"NAV_WALKABLE", "NAV_OBSTACLES", "NAV_CLEARANCE", "COLLISION", "ASSET_ANCHORS", "CORE_FLOOR_OPENINGS", "CORE_MAIN_CORRIDOR"}

def visibility(top=None, cut=False, analysis=False, plan=False):
    """top: highest floor shown (stable id) or None for all. cut: hide target-floor ceiling + front/right exterior walls."""
    ti = ORDER.index(top) if top else len(ORDER) - 1
    for o in bpy.data.objects:
        if o.type in ("CAMERA", "LIGHT"): continue
        f = o.get("floor_id", ""); cat = o.get("category", "")
        show = True
        if f:
            fi = ORDER.index(f)
            if fi > ti: show = False
            if fi == ti and (cut or plan):
                if cat == "ARCH_CEILINGS": show = False
                if cut and (cat in CUT_CATS or (cat == "ARCH_WINDOWS" and o.get("wall_id") in ("EXT.FRONT", "EXT.RIGHT"))): show = False
                if plan and cat in ("WALL_EXTERIOR_FRONT", "WALL_EXTERIOR_BACK", "WALL_EXTERIOR_LEFT", "WALL_EXTERIOR_RIGHT"): show = True
        else:
            if top and o.name.startswith("CORE.LIFT.OVERRUN") and ti < len(ORDER) - 1: show = False
            if o.name.startswith("CORE.LIFT.") and o.name.endswith(".CAR"):
                pf = o.get("parked_floor", ""); show = (not top) or ORDER.index(pf) <= ti
        if cat in NEVER: show = False
        if cat in ("DOOR_SWEEP", "CORE_ELEVATOR_LOBBY") and not analysis: show = False
        o.hide_render = not show; o.hide_viewport = not show
    for lc in bpy.context.view_layer.layer_collection.children["V3_GRAYBOX"].children:
        lc.hide_viewport = False; lc.collection.hide_render = False
        if lc.name in NEVER: lc.collection.hide_render = True

def setup(samples=48, res=(1600, 1000)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try: sc.cycles.device = "GPU"
    except Exception: pass
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else sc.view_settings.view_transform

def shoot(name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".png"); bpy.context.scene.render.filepath = p
    bpy.ops.render.render(write_still=True); return p

def view(key):
    top_z = STACK[-1]["z"]
    if key == "ext_front":
        visibility(); cam("GB_Cam", (40, -66, 34), (0.5, 0, top_z*0.52), lens=40)
    elif key == "ext_back":
        visibility(); cam("GB_Cam", (-44, 58, 38), (0, 0, top_z*0.52), lens=40)
    elif key.startswith("cut_"):
        sid = key[4:]; f = FL[sid]; z = f["z"]
        visibility(top=sid, cut=True, analysis=False)
        cam("GB_Cam", (20, -24, z + 21), (0.5, 0.5, z + 0.6), lens=28)
    elif key.startswith("plan_"):
        sid = key[5:]; f = FL[sid]; z = f["z"]
        visibility(top=sid, plan=True, analysis=True)
        cam("GB_Cam", (1.2 if sid != "FL-ROOF" else 1.2, -1.2, z + 60), (1.2, -1.2, z), ortho=25.5, clip=(1, 200))
    elif key == "section_core":
        visibility(); cam("GB_Cam", (0, -60, top_z/2 - 1), (0, 0, top_z/2 - 1), ortho=max(36, top_z + 8), clip=(60 + 4.6, 200))
    elif key == "section_stair":
        visibility(); cam("GB_Cam", (-60, 1.8, top_z/2 - 1), (0, 1.8, top_z/2 - 1), ortho=max(36, top_z + 8), clip=(60 - 7.9, 200))
    return key

def run(keys, samples=48):
    setup(samples)
    out = []
    for k in keys:
        view(k)
        if k.startswith("plan_"): bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1400, 1400
        elif k.startswith("section"): bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1200, 1600
        else: bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1600, 1000
        sc = bpy.context.scene
        if k.startswith("section"):          # cut planes look into unlit shafts in Cycles -> flat studio-lit Workbench section
            sc.render.engine = "BLENDER_WORKBENCH"
            sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"
            sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = "WORLD"; sh.show_object_outline = True
            sc.display.render_aa = "16"
        else:
            sc.render.engine = "CYCLES"
        out.append(shoot("GB_" + k))
    visibility()
    return out

if __name__ == "__main__":
    print(run(globals().get("VIEWS", ["ext_front"]), globals().get("SAMPLES", 48)))
