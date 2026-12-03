# Plant preview for the web: exports a gallery of the vegetation_library products to web/plants/plants.glb
# + web/plants/plants.json (name, size, licence, where it is used). Run in a *background* Blender so the open scene
# is not touched:
#   blender.exe -b --factory-startup --python scripts/export_plant_preview.py
# The 2M-triangle trees (OUT_Tree_Burkea, IND_LandscapeTree_XL) are left out of the web gallery (too heavy for a
# browser preview); the 1M-triangle OUT_Tree_Coastal is included as the representative landscape tree.
import bpy, json, os, math

ROOT = r"C:\video\素材\ai-office-building"
LIB = os.path.join(ROOT, "blender", "assets", "vegetation_library.blend")
OUT = os.path.join(ROOT, "web", "plants")
VEG = json.load(open(os.path.join(ROOT, "blueprints", "VegetationManifest.json"), encoding="utf-8"))
REP_P = os.path.join(ROOT, "validation", "golden_build_report.json")
REP = json.load(open(REP_P, encoding="utf-8")) if os.path.exists(REP_P) else {"plants": []}

PICK = ["IND_MoneyTree_L", "IND_MoneyTree_M", "IND_MoneyTree_S", "IND_FloorPlant_Terracotta", "IND_Variegated_Terracotta",
        "IND_Calathea_Bowl", "IND_Anthurium_Pot", "IND_Fern_Bowl", "IND_Trough_2m",
        "OUT_Tree_Coastal", "OUT_Shrub_Searsia_c", "OUT_Shrub_Searsia_e", "OUT_Shrub_Lanceolate_a", "OUT_Shrub_Lanceolate_c",
        "OUT_Grass_large_a", "OUT_Grass_tall_a", "OUT_Flower_Gazania_h", "OUT_Flower_Periwinkle_01"]
GROUP = {"indoor": "室內盆栽", "indoor_atrium": "室內景觀樹", "outdoor": "戶外植栽"}

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(LIB, link=False) as (src, dst):
        dst.collections = [f"PROD_{p}" for p in PICK if f"PROD_{p}" in src.collections]
    sc = bpy.context.scene
    items, x, row_x, y = [], 0.0, {}, 0.0
    rows = {"indoor": 0.0, "outdoor": 4.5}
    cursor = {"indoor": 0.0, "outdoor": 0.0}
    for c in dst.collections:
        pid = c.name[5:]; p = VEG["products"][pid]
        use = "outdoor" if p["use"] == "outdoor" else "indoor"
        w = max(p["footprint_m"]) + 0.6
        cx = cursor[use] + w / 2; cursor[use] += w
        root = bpy.data.objects.new(pid, None); sc.collection.objects.link(root)
        for o in c.all_objects:
            n = o.copy()
            if o.data: n.data = o.data
            sc.collection.objects.link(n)
            if not o.parent: n.parent = root
        root.location = (cx, rows[use], 0.0)
        used = sorted({f"{q['floor']} {q['id']}" for q in REP["plants"] if q["product"] == pid})
        items.append(dict(id=pid, name=p["zh"], group=GROUP.get(p["use"], p["use"]), category=p["category"],
                          height_m=p["height_m"], footprint_m=p["footprint_m"], triangles=p["triangles"],
                          pos=[cx, rows[use]], used_in=used))
    # centre each row
    for use in rows:
        off = cursor[use] / 2
        for it in items:
            if (it["group"] == "戶外植栽") == (use == "outdoor"):
                bpy.data.objects[it["id"]].location.x -= off; it["pos"][0] = round(it["pos"][0] - off, 3)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "plants.glb"), export_format="GLB", use_selection=False,
                              export_apply=True, export_image_format="WEBP", export_image_quality=82, export_yup=True)
    src_list = VEG.get("sources")
    json.dump(dict(license="CC0 1.0（Poly Haven）", note="網頁預覽用；不含 200 萬面的兩棵大樹（野丁香）。",
                   sources=src_list, items=items),
              open(os.path.join(OUT, "plants.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("plants exported", len(items), round(os.path.getsize(os.path.join(OUT, "plants.glb")) / 1e6, 1), "MB")

main()
