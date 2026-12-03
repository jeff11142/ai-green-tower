# Download the Phase 3 Golden Floor assets from Poly Haven (all CC0 1.0) into blender/assets/golden/.
# System Python:  python scripts/fetch_golden_assets.py
# The folder is git-ignored (blender/assets/); this script re-creates it. Sources + licence are written to
# blueprints/GoldenAssetManifest.json and validation/ASSET_LICENSE_REPORT.md lists them.
import json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "blender", "assets", "golden")
RES = "2k"
UA = {"User-Agent": "ai-green-tower-asset-fetch/1.0"}

# id -> purpose
TEXTURES = {
    "oak_veneer_01": "家具木皮（淺橡木）",
    "smoked_walnut_veneer": "家具木皮（深胡桃）",
    "marble_01": "米白大理石（衛浴、檯面）",
    "grey_cartago_02": "灰色石材地磚（公共走廊、茶水間）",
    "poly_wool_herringbone": "沙發布（灰色人字紋）",
    "cotton_jersey": "床品、抱枕（米色針織）",
    "rough_linen": "窗簾、地毯（亞麻）",
    "laminate_floor_02": "住宅木地板",
    "herringbone_parquet": "人字拼木地板（候選）",
    "laminate_floor_03": "辦公木地板（候選）",
    "white_plaster_02": "室內白色塗料牆",
    "beige_wall_001": "米白石材外牆／主題牆",
    "concrete_wall_008": "清水混凝土（候選）",
    "wood_floor_deck": "露台木棧板",
}
MAPS = ["Diffuse", "nor_gl", "Rough"]          # Base Color (sRGB), Normal GL + Roughness (Non-Color)
MODELS = {
    "modern_arm_chair_01": "現代扶手椅（住宅客廳、辦公休憩區）",
    "modern_coffee_table_01": "現代茶几（石材面＋木框）",
    "modern_ceiling_lamp_01": "現代吊燈（霧面玻璃球）",
    "dining_chair_02": "會議椅（皮革＋深色木腳）",
}

def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)

def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0: return os.path.getsize(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(path, "wb") as f:
        f.write(r.read())
    return os.path.getsize(path)

def main():
    man = dict(source="Poly Haven (https://polyhaven.com)", license="CC0 1.0", resolution=RES, textures={}, models={})
    total = 0
    for tid, use in TEXTURES.items():
        files = get_json(f"https://api.polyhaven.com/files/{tid}"); info = get_json(f"https://api.polyhaven.com/info/{tid}")
        rec = dict(use=use, name=info.get("name"), authors=list(info.get("authors", {}).keys()),
                   size_m=info.get("dimensions"), url=f"https://polyhaven.com/a/{tid}", maps={})
        for m in MAPS:
            f = files[m][RES]["jpg"]; p = os.path.join(OUT, "textures", os.path.basename(f["url"]))
            total += download(f["url"], p); rec["maps"][m] = os.path.relpath(p, ROOT).replace("\\", "/")
        man["textures"][tid] = rec; print("tex", tid)
    for mid, use in MODELS.items():
        files = get_json(f"https://api.polyhaven.com/files/{mid}"); info = get_json(f"https://api.polyhaven.com/info/{mid}")
        g = files["gltf"][RES]["gltf"]; d = os.path.join(OUT, "models", mid)
        main_p = os.path.join(d, os.path.basename(g["url"])); total += download(g["url"], main_p)
        for rel, inc in g["include"].items(): total += download(inc["url"], os.path.join(d, rel))
        man["models"][mid] = dict(use=use, name=info.get("name"), authors=list(info.get("authors", {}).keys()),
                                  url=f"https://polyhaven.com/a/{mid}", gltf=os.path.relpath(main_p, ROOT).replace("\\", "/"))
        print("model", mid)
    man["total_mb"] = round(total / 1e6, 1)
    json.dump(man, open(os.path.join(ROOT, "blueprints", "GoldenAssetManifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("total MB", man["total_mb"])

if __name__ == "__main__":
    main()
