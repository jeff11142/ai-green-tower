# Visibility helpers for the Golden Floor file (cutaways, day/night, debug layers). Run inside Blender.
import bpy, json, os

ROOT = r"C:\video\素材\ai-office-building"
BB = json.load(open(os.path.join(ROOT, "blueprints", "BuildingBlueprint.json"), encoding="utf-8"))
ORDER = [f["stable_id"] for f in BB["graybox_stack"]]

def floor_of(o):
    f = o.get("floor_id") if hasattr(o, "get") else None
    if f: return f
    head = o.name.split(".")[0]
    if head.startswith("GL"):                      # lights: GL.<floor>.nnn
        return o.name.split(".")[1]
    return head if head in ORDER else None

def reset():
    for o in bpy.data.objects:
        if o.get("golden_hidden"): o.hide_render = o.hide_viewport = True; continue
        o.hide_render = o.hide_viewport = False

def cutaway(fid, ceiling=False, above=True):
    """Hide every floor above fid (and its ceiling + ceiling fixtures unless ceiling=True)."""
    reset()
    i = ORDER.index(fid)
    hide_floors = ORDER[i + 1:] if above else []
    for o in bpy.data.objects:
        if o.get("golden_hidden"): continue
        f = floor_of(o)
        if f in hide_floors or (o.name in ("RF",) and above): o.hide_render = o.hide_viewport = True
        if above and o.name == "CORE.LIFT.OVERRUN": o.hide_render = o.hide_viewport = True
        pf = o.get("parked_floor")
        if above and pf in ORDER and ORDER.index(pf) > i: o.hide_render = o.hide_viewport = True
        if not ceiling and f == fid and (o.name.endswith(".CEILING") or o.name.endswith(".GF.CEILING_FIXTURES")
                                          or ".GF.PENDANT." in o.name):
            o.hide_render = o.hide_viewport = True

def lights(mode="day"):
    """day: office lights 100 %, home lights 60 %, sky on; night: all lights 100 %, dark sky."""
    w = bpy.context.scene.world; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    sun = bpy.data.objects.get("GB_Sun")
    for o in bpy.data.objects:
        if o.type != "LIGHT" or "base_power" not in o: continue
        g = o.get("light_group", ""); k = 1.0
        if mode == "day": k = 1.0 if g in ("office", "pendant") else 0.6
        o.data.energy = o["base_power"] * k
    if mode == "day":
        bg.inputs["Strength"].default_value = 1.0
        if sun: sun.hide_render = False; sun.data.energy = 3.2
    else:
        bg.inputs["Strength"].default_value = 0.015
        if sun: sun.hide_render = True
