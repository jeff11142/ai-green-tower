# Phase 3 GLB export test — run inside Blender with ai_green_tower_v3_golden.blend open.
# Exports each Golden floor (architecture + golden furniture / plants / lights) to exports/golden/<floor>.glb,
# re-imports it into a scratch scene and compares it with the source: objects, triangles, materials, textures, lights.
# Writes validation/GLB_EXPORT_TEST.json + .md. Nothing in the .blend is changed (the file is re-opened at the end).
import bpy, json, os, time

ROOT = r"C:\video\素材\ai-office-building"
OUT = os.path.join(ROOT, "exports", "golden")
SRC = os.path.join(ROOT, "blender", "master", "ai_green_tower_v3_golden.blend")
REP = json.load(open(os.path.join(ROOT, "validation", "golden_build_report.json"), encoding="utf-8"))
SKIP_CATS = {"PROXY_FURNITURE", "PROXY_HUMAN", "DOOR_SWEEP", "NAV_CLEARANCE", "NAV_OBSTACLES", "NAV_WALKABLE", "COLLISION",
             "CORE_MAIN_CORRIDOR", "CORE_ELEVATOR_LOBBY", "CORE_FLOOR_OPENINGS", "ASSET_ANCHORS"}

def tris(objs):
    dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for inst in dg.object_instances:
        o = inst.object
        if o.type != "MESH": continue
        top = inst.parent.original if inst.is_instance and inst.parent else o.original
        if top.name not in objs: continue
        me = o.data; n += sum(len(p.vertices) - 2 for p in me.polygons)
    return n

def procedural(m):
    """True when the material colour/bump comes from procedural nodes (noise, wireframe…) that glTF cannot carry."""
    if not m or not m.node_tree: return False
    return any(n.type in ("TEX_NOISE", "TEX_VORONOI", "TEX_WAVE", "WIREFRAME", "BUMP", "VALTORGB") for n in m.node_tree.nodes)

def export_floor(fid):
    sel = []
    for o in bpy.data.objects:
        if o.get("floor_id") != fid or o.hide_render or o.get("golden_hidden"): continue
        if o.get("category", "") in SKIP_CATS: continue
        if any(c.hide_render for c in o.users_collection): continue
        if o.type in ("MESH", "LIGHT", "EMPTY"): sel.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in sel:
        try: o.hide_viewport = False; o.hide_set(False); o.select_set(True)
        except RuntimeError: pass
    names = {o.name for o in sel}
    mats = {s.material for o in sel if o.type == "MESH" for s in o.material_slots if s.material}
    for o in sel:
        if o.type == "EMPTY" and o.instance_collection:
            for c in o.instance_collection.all_objects:
                mats |= {s.material for s in c.material_slots if s.material}
    src = dict(objects=len(sel), meshes=sum(o.type == "MESH" for o in sel), instances=sum(o.type == "EMPTY" for o in sel),
               lights=sum(o.type == "LIGHT" for o in sel),
               punctual_lights=sum(o.type == "LIGHT" and o.data.type != "AREA" for o in sel),
               area_lights=sum(o.type == "LIGHT" and o.data.type == "AREA" for o in sel), triangles=tris(names), materials=len(mats),
               procedural_materials=sorted(m.name for m in mats if procedural(m)))
    os.makedirs(OUT, exist_ok=True); path = os.path.join(OUT, f"{fid}.glb"); t0 = time.time()
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_lights=True,
              export_image_format="WEBP", export_image_quality=85, export_yup=True)
    try: bpy.ops.export_scene.gltf(**kw, export_gpu_instances=False)
    except TypeError: bpy.ops.export_scene.gltf(**kw)
    t_exp = round(time.time() - t0, 1); size = os.path.getsize(path)
    # re-import into an empty scene
    sc = bpy.data.scenes.new("GLB_CHECK"); bpy.context.window.scene = sc
    before = set(bpy.data.objects); t0 = time.time()
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    imats = {s.material for o in new if o.type == "MESH" for s in o.material_slots if s.material}
    imgs = {n.image for m in imats if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    dg = bpy.context.evaluated_depsgraph_get()
    itris = sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o in new if o.type == "MESH")
    xs = [ (o.matrix_world @ v.co) for o in new if o.type == "MESH" for v in list(o.data.vertices)[::50]]
    bbox = [round(min(p.x for p in xs), 2), round(min(p.y for p in xs), 2), round(min(p.z for p in xs), 2),
            round(max(p.x for p in xs), 2), round(max(p.y for p in xs), 2), round(max(p.z for p in xs), 2)] if xs else None
    imp = dict(objects=len(new), meshes=sum(o.type == "MESH" for o in new), lights=sum(o.type == "LIGHT" for o in new),
               triangles=itris, materials=len(imats), textures=len(imgs), bbox_m=bbox, import_s=round(time.time() - t0, 1))
    bpy.context.window.scene = bpy.data.scenes[0]
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.scenes.remove(sc)
    tri_ok = abs(imp["triangles"] - src["triangles"]) <= 0.01 * max(1, src["triangles"])
    light_ok = imp["lights"] == src["punctual_lights"]        # glTF has no area lights (KHR_lights_punctual)
    status = "PASS" if (tri_ok and light_ok and imp["meshes"] > 0) else "FAIL"
    return dict(floor=fid, file=os.path.relpath(path, ROOT).replace("\\", "/"), size_mb=round(size / 1e6, 2), export_s=t_exp,
                source=src, reimport=imp, triangles_match=tri_ok, lights_match=light_ok, status=status)

def main():
    out = dict(blender=bpy.app.version_string, floors=[])
    for fid in REP["floors"]:
        r = export_floor(fid); out["floors"].append(r); print(fid, r["status"], r["size_mb"], "MB")
    out["known_differences"] = [
        "程序化材質（牆面漆 noise bump、壁畫 noise 色塊）無法以 glTF 表達：匯出後只保留底色／粗糙度，凹凸與色塊消失。",
        "燈光：glTF KHR_lights_punctual 只支援點光／聚光／平行光；面光（Area：辦公線型燈、廚房櫃下燈、浴鏡燈）不會匯出，網頁端需以點光或 RectAreaLight 補回；瓦數換算為 cd，亮度需在網頁端重新校正。",
        "Cycles 的 AgX、白平衡、HDRI 世界光不隨 GLB 匯出，網頁端需自行設定環境貼圖與色調映射。",
        "植栽以 collection instance 放置：匯出時展開為實體網格（檔案較大），網頁端可再改用 instancing。",
        "貼圖以 WebP（品質 85，EXT_texture_webp）內嵌；檔案大小見上表。正式網頁版仍需降面數（植栽）、貼圖降至 1k 或 KTX2，並拆分樓層／延遲載入。"]
    json.dump(out, open(os.path.join(ROOT, "validation", "GLB_EXPORT_TEST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md = ["# GLB 匯出測試（Phase 3 Golden Floor）", "", f"Blender {out['blender']}；腳本 `scripts/export_golden_glb.py`。", "",
          "| 樓層 | 結果 | 檔案 | 大小 MB | 來源三角面 | 匯回三角面 | 來源點／聚光燈（面光） | 匯回燈 | 材質（來源→匯回） | 貼圖 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in out["floors"]:
        s, i = r["source"], r["reimport"]
        md.append(f"| {r['floor']} | {r['status']} | `{r['file']}` | {r['size_mb']} | {s['triangles']} | {i['triangles']} | {s['punctual_lights']}（{s['area_lights']}） | {i['lights']} | {s['materials']}→{i['materials']} | {i['textures']} |")
    md += ["", "## 程序化材質（匯出後會失去細節）", ""]
    for r in out["floors"]: md.append(f"- {r['floor']}：{', '.join(r['source']['procedural_materials']) or '無'}")
    md += ["", "## 已知差異", ""] + [f"- {d}" for d in out["known_differences"]]
    open(os.path.join(ROOT, "validation", "GLB_EXPORT_TEST.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    bpy.ops.wm.open_mainfile(filepath=SRC)          # leave the golden file untouched

if __name__ == "__main__":
    main()
