# Phase 5 — optimized runtime assets for the web viewer (spec §40: High Quality Blender Source vs Optimized Runtime Assets).
# Run in a background Blender on the module master (nothing is saved back to the .blend):
#   blender.exe -b blender/master/ai_green_tower_v3_modules.blend --python scripts/export_runtime.py
# Output (git-ignored binaries, rebuilt by this script)
#   web/v3/assets/<Module>.glb        Draco meshes, WebP textures ≤ 1K (2K for floors / walls), no punctual lights,
#                                     per-object extras (wall_id, wall_kind, category, golden_part …) for Smart Cutaway
#   web/v3/data/runtime.json          module list, sizes, triangle counts, light fixtures (for night mode), rooms, scenarios
# Per-element objects are kept (one node per wall / door / furniture item) — nothing is merged (spec §19, §25).
import bpy, json, os, math, time

ROOT = r"C:\video\素材\ai-office-building"
OUT = os.path.join(ROOT, "web", "v3", "assets")
DATA = os.path.join(ROOT, "web", "v3", "data")
MM = json.load(open(os.path.join(ROOT, "blueprints", "ModuleManifest.json"), encoding="utf-8"))
RR = json.load(open(os.path.join(ROOT, "blueprints", "RoomRegistry.json"), encoding="utf-8"))["rooms"]
BB = json.load(open(os.path.join(ROOT, "blueprints", "BuildingBlueprint.json"), encoding="utf-8"))
FR = json.load(open(os.path.join(ROOT, "blueprints", "FloorRegistry.json"), encoding="utf-8"))
VC = json.load(open(os.path.join(ROOT, "blueprints", "VerticalCoreBlueprint.json"), encoding="utf-8"))
ASM = os.path.join(ROOT, "blueprints", "assembly")

TREE_TRIS = 90_000          # per realized roof tree (source 1.2–2.3 M): LOD for the web, Blender source keeps full detail
LOD1_MIN, LOD1_RATIO = 4_000, 0.15   # Phase 8: distance LOD1 for every plant above 4k tris (web switches by camera distance; extras lod_of)
TEX_MAX, TEX_MAX_BIG = 1024, 2048

def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons) if o.type == "MESH" else 0

def downscale_images():
    big = set()
    for m in bpy.data.materials:                       # floor / wall finishes are seen up close: allow 2K
        if m.name.startswith(("GF_floor", "GF_wood", "GF_marble", "GF_wall", "GF_deck", "GF_stone")) and m.node_tree:
            big |= {n.image.name for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    n = 0
    for img in bpy.data.images:
        if img.size[0] == 0 or img.source != "FILE": continue
        lim = TEX_MAX_BIG if img.name in big else TEX_MAX
        w, h = img.size
        if max(w, h) > lim:
            k = lim / max(w, h); img.scale(max(1, int(w * k)), max(1, int(h * k))); n += 1
    return n

def light_records(objs):
    out = []
    for o in objs:
        if o.type != "LIGHT": continue
        L = o.data; p = o.matrix_world.translation
        d = o.matrix_world.to_3x3() @ __import__("mathutils").Vector((0, 0, -1))
        out.append(dict(id=o.name.rsplit(".", 1)[0] if o.name.endswith(".001") else o.name, type=L.type,
                        pos=[round(p.x, 3), round(p.y, 3), round(p.z, 3)], dir=[round(d.x, 3), round(d.y, 3), round(d.z, 3)],
                        color=[round(c, 3) for c in L.color], power=round(L.energy, 1),
                        group=o.get("light_group") or o.get("group") or ""))
    return out

def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True); os.makedirs(DATA, exist_ok=True)
    ndown = downscale_images()
    rt = dict(version="v3.1-phase8", generated=time.strftime("%Y-%m-%d %H:%M"), coords="Blender Z-up metres; glTF/three.js: (x, z, -y)",
              body=BB["body"], core=dict(stair=VC["stair"]["box_interior"], lifts={k: VC["elevators"][k]["shaft"] for k in ("A", "B")}),
              textures_downscaled=ndown, modules={}, rooms=RR, floor_registry=FR, scenarios={})
    for f in sorted(os.listdir(ASM)):
        if f.endswith(".json"): rt["scenarios"][f[:-5]] = json.load(open(os.path.join(ASM, f), encoding="utf-8"))
    for mname, rec in MM["modules"].items():
        col = bpy.data.collections[rec["collection"]]
        obs = [o for o in col.all_objects if not any(c.name.endswith(".DATA") for c in o.users_collection)]
        lights = light_records(obs)
        mesh_obs = [o for o in obs if o.type != "LIGHT"]
        src_tris = sum(tris(o) for o in mesh_obs)
        lod = []
        for o in mesh_obs:                             # LOD for the realized roof trees only
            t = tris(o)
            if o.get("golden_part") == "plant" and t > TREE_TRIS:
                m = o.modifiers.new("WEB_LOD", "DECIMATE"); m.ratio = TREE_TRIS / t; m.use_collapse_triangulate = True
                lod.append(dict(object=o.name, source_tris=t, ratio=round(m.ratio, 4)))
        lod1 = []
        for o in list(mesh_obs):                       # Phase 8: a decimated far-distance copy of each larger plant
            t = tris(o)
            if o.get("golden_part") != "plant" or o.type != "MESH" or t < LOD1_MIN: continue
            c = o.copy(); c.data = o.data.copy(); c.name = o.name + "__LOD1"
            for col in o.users_collection: col.objects.link(c)
            for m in list(c.modifiers):
                if m.name == "WEB_LOD": c.modifiers.remove(m)
            base = TREE_TRIS if t > TREE_TRIS else t
            m = c.modifiers.new("WEB_LOD1", "DECIMATE"); m.ratio = max(0.01, LOD1_RATIO * base / t); m.use_collapse_triangulate = True
            c["lod_of"] = o.name; c["lod_level"] = 1
            lod1.append(c)
        bpy.ops.object.select_all(action="DESELECT")
        for o in mesh_obs + lod1:
            try: o.hide_set(False); o.select_set(True)
            except RuntimeError: pass
        path = os.path.join(OUT, f"{mname}.glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                                  export_lights=False, export_extras=True, export_yup=True,
                                  export_image_format="WEBP", export_image_quality=80,
                                  export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                                  export_draco_position_quantization=14, export_draco_normal_quantization=10,
                                  export_draco_texcoord_quantization=12)
        for o in mesh_obs:
            m = o.modifiers.get("WEB_LOD")
            if m: o.modifiers.remove(m)
        lod1_info = dict(count=len(lod1), tris=sum(round(tris(c) * c.modifiers["WEB_LOD1"].ratio) for c in lod1))
        for c in lod1:
            me = c.data; bpy.data.objects.remove(c, do_unlink=True); bpy.data.meshes.remove(me)
        rt["modules"][mname] = dict(stable_id=rec["stable_id"], floor_type=rec.get("floor_type"), glb=f"assets/{mname}.glb",
                                    mb=round(os.path.getsize(path) / 1e6, 2), source_glb_mb=rec.get("glb_mb"),
                                    source_tris=src_tris, lod=lod, lod1=lod1_info, lights=lights,
                                    floor_height=rec.get("floor_height"), ceiling_height=rec.get("ceiling_height"),
                                    reference=rec.get("reference"))
        print("runtime", mname, rt["modules"][mname]["mb"], "MB  (source", rec.get("glb_mb"), "MB)", len(lights), "lights")
    json.dump(rt, open(os.path.join(DATA, "runtime.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("runtime done", round(time.time() - t0, 1), "s")

main()
