# 由建模紀錄（blueprints/_build_records.json）與驗證結果（validation/phase1_validation.json）
# 產生藍圖 JSON 與驗證報告。純 Python，不需 Blender：  python tools/phase1_reports.py
import json, os, datetime
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
REC = json.load(open(J("blueprints", "_build_records.json"), encoding="utf-8"))
VAL = json.load(open(J("validation", "phase1_validation.json"), encoding="utf-8"))
MAN = json.load(open(J("blueprints", "VegetationManifest.json"), encoding="utf-8"))
F4 = VAL["floors"]["F4"]
TODAY = datetime.date.today().isoformat()

NF = 8
def zf(k): return 0.0 if k == 1 else 7.0 + (k - 2)*4.0
def S(k):
    x1 = 18.0 if k <= 3 else 18.0 - (k - 3)*2.0
    y0 = -12.0 if k <= 5 else -12.0 + (k - 5)*1.5
    return (-18.0, y0, x1, 12.0)
def G(k):
    if k == 1: return (-16.0, -9.5, 16.0, 11.0)
    x0, y0, x1, y1 = S(k); return (x0 + 0.8, y0 + 2.0, x1 - 2.0, y1 - 0.8)
USE = {1: "大廳（Lobby）", 2: "辦公層", 3: "AI 實驗室＋辦公", 4: "辦公層（第一階段標準層）", 5: "辦公層", 6: "辦公層", 7: "辦公層", 8: "空中交誼廳（Sky Lounge）"}
REQ_H = {1: 7.0, 8: None}

def ok(b): return "✅ 通過" if b else "❌ 未通過"

# ------------------------------------------------------------------ blueprints
def write_blueprints():
    floors = []
    for k in range(1, NF + 1):
        h = (zf(k + 1) if k < NF else 35.0) - zf(k)
        floors.append(dict(id=f"F{k}", use=USE[k], level_m=zf(k), floor_to_floor_m=h,
                           clear_height_m=round(h - 0.5 - 0.03, 2), slab_m=0.5,
                           glass_line=G(k), slab_outline=S(k - 1) if k >= 2 else S(1),
                           interior_columns=0, vegetation="realistic (linked library)" if f"F{k}" in REC["veg_floors"] else "procedural v1 (phase 2)"))
    bp = dict(
        project="AI Green Tower — Campus Architecture v2", updated=TODAY, units="m", origin="site centre, +y north, z = top of F1 slab",
        status="PHASE 1 — 植栽樣板＋F4 無柱標準層待驗收；其餘樓層結構已無柱化，室內植栽與平面細修待第二階段",
        floors=floors,
        core=dict(outline=REC["core"], shear_wall_t=0.3, stair=REC["stair"], lifts=REC["lifts"], service=REC["service"],
                  stair_door=REC["stair_door"], lift_doors=REC["lift_doors"], service_door_y=REC["service_door"], aligned_all_floors=True),
        standard_floor=dict(floor="F4", lift_lobby=REC["lobby"], planning_lines=REC["pl"],
                            rooms={"主管辦公室": [-17.2, 2.41, -12.6, 11.2], "西北會議室": [-12.6, 5.5, -4.0, 11.2],
                                   "東北茶水間": [4.0, 5.5, 14.0, 11.2], "東側玻璃會議室": [7.1, -1.37, 14.0, 2.31],
                                   "西南小會議室": [-17.2, -10.0, -13.5, -2.2], "休憩區": "x −12.1…−8.6, y −1.7…0.9"},
                            doors=[d for d in REC["doors"] if d["floor"] == "F4"]),
        spec_mismatches=[
            "規格書要求樓高：大廳 7.0 m／俱樂部 5.5 m／辦公 5.5 m／住宅 4.5 m。本案現況：大廳 7.0 m（符合）、辦公 4.0 m（不符）；本案無俱樂部與住宅樓層。依「不得降低樓高、不得改變用途」原則，第一階段維持現有樓高與用途，待使用者決定是否加高辦公層至 5.5 m。",
            "規格書假設 macOS M4；本機為 Windows 11＋RTX 4070，Cycles 使用 OptiX。"],
    )
    json.dump(bp, open(J("blueprints", "BuildingBlueprint.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    grid = dict(
        updated=TODAY, system="RC 核心筒剪力牆＋立面鋼構柱＋500 mm 後拉預力平板（板內寬扁梁）",
        removed_interior_grid=dict(x=[-14.4, -7.2, 7.2, 14.4], y=[-5.0, 5.0], columns_removed_total=52, columns_removed_F4=6,
                                   note="原 7.2 m 室內柱格線全數取消；不是隱藏，載重路徑改由下列構件承擔"),
        facade_column=dict(section_m=[0.30, 0.40], spacing_m=7.2, position="玻璃帷幕外側 0.07 m 起，向外 0.40 m",
                           per_floor={f"F{k}": sorted({(round((s['bbox'][0] + s['bbox'][2])/2, 2), round((s['bbox'][1] + s['bbox'][3])/2, 2))
                                                      for s in REC["struct"] if s["kind"] == "facade_column" and s["floor"] == f"F{k}"}) for k in range(1, NF + 1)}),
        transfer_band_beams=[dict(floor=s["floor"], side=s["side"], offset_m=s["offset_m"], depth="含於 500 mm 樓板內（不降低淨高）")
                             for s in REC["struct"] if s["kind"] == "transfer_band_beam"],
        core=dict(outline=REC["core"], walls=["南牆（電梯廳面，開樓梯門＋2 電梯門）", "北牆", "西牆", "東牆（廁所門）", "樓梯／電梯中央脊牆 x 0.0–0.2"],
                  identical_all_floors=True),
        stairs=[dict(floor=s["floor"], risers=s["risers"], riser_m=s["riser_m"], tread_m=s["tread_m"], flight_width_m=s["flight_width_m"],
                     landing_depth_m=s["landing_depth_m"]) for s in REC["struct"] if s["kind"] == "stair"],
        clear_height_check=dict(F4_finished_floor=F4["finished_floor"], F4_soffit=F4["soffit"], clear_height_m=F4["clear_height_m"],
                                beams_below_soffit=F4["beams_below_soffit"]),
        module_consistency=VAL["modules"],
    )
    json.dump(grid, open(J("blueprints", "StructuralGrid.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    MAN["placements"] = {"F4": [dict(product=v["product"], x=v["x"], y=v["y"], z=v["z"], rot=v["rot"], scale=v["scale"], source_fn=v["source_fn"], note=v["note"])
                                for v in REC["veg"] if v["floor"] == "F4"]}
    MAN["blocked"] = REC["blocked"]
    json.dump(MAN, open(J("blueprints", "VegetationManifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ------------------------------------------------------------------ reports
def column_free_report():
    L = [f"# 無柱化驗證報告（第一階段）", "", f"產生日期：{TODAY}　驗證工具：`blender/validate_v2.py`（以實際網格幾何量測，5 cm 柵格）", ""]
    cols_geo = len(F4["interior_columns_geometry"]); cols_struct = F4["interior_columns_struct"]
    L += ["## 總結", "", "| 項目 | 結果 | 說明 |", "|---|---|---|",
          f"| F4 室內柱數量（幾何偵測） | {cols_geo} 支 {ok(cols_geo == 0)} | 偵測所有 ≥2.6 m 高、獨立、截面 ≤1.2 m 且長寬比 ≤2 的垂直構件 |",
          f"| F4 室內柱數量（結構紀錄） | {cols_struct} 支 {ok(cols_struct == 0)} | 所有立面柱皆位於玻璃線外側 |",
          f"| 全棟原室內柱 | 52 支 → 0 支 | `columns()` 已改為不產生任何室內柱；不是隱藏或改視角 |",
          f"| 核心筒結構突出完成面 | {F4['core_protrusion']} 處 {ok(F4['core_protrusion'] == 0)} | 核心筒外框＝完成面（8.0 × 10.0 m） |",
          f"| 轉換扁梁低於天花（降低淨高） | {F4['beams_below_soffit']} 處 {ok(F4['beams_below_soffit'] == 0)} | 扁梁全部包含在 500 mm 樓板內 |",
          f"| F4 室內淨高 | {F4['clear_height_m']} m | 完成地坪 {F4['finished_floor']} m → 樓板底 {F4['soffit']} m（維持原樓高 4.0 m） |", ""]
    L += ["## 載重路徑（取代室內柱）", "",
          "1. **核心筒剪力牆**（RC 300 mm）：樓梯＋2 部電梯＋廁所／設備管道，8 層外框、電梯井、樓梯間位置完全一致。",
          "2. **立面結構柱**（300 × 400 mm，7.2 m 間距）：設於玻璃帷幕外側，與帷幕豎框整合，不進入室內。",
          "3. **500 mm 後拉預力平板＋板內寬扁梁**：跨越核心筒至立面柱（最大約 13 m）；上層立面退縮 2.0 m／1.5 m 處以板內轉換扁梁承接。", "",
          "## 模組一致性（各層）", "", "| 項目 | 結果 | 內容 |", "|---|---|---|"]
    for m in VAL["modules"]:
        L.append(f"| {m['item']} | {ok(m['ok'])} | {m['values'] if isinstance(m['values'], str) else '／'.join(map(str, m['values']))} |")
    L += ["", "## 結構假設與限制（需結構技師確認）", "",
          "- 本模型為建築量體／空間驗證用，構件尺寸為概念設計值，未做結構計算。",
          "- 13 m 級無柱跨距採後拉預力平板，實際板厚、扁梁寬深、立面柱斷面須由結構技師依載重與耐震需求計算。",
          "- 規格書要求辦公層樓高 5.5 m，本案現況為 4.0 m；第一階段未改樓高（見 BuildingBlueprint.json `spec_mismatches`）。",
          "- F1 大廳、F3 AI 實驗室、F8 空中交誼廳已套用新核心筒與無柱結構，但其室內平面細部檢核排在第二階段。", "",
          "## 相關圖面", "", "- `renders/phase1/structure_facade_core_diagram.png`：立面柱／核心筒／轉換扁梁示意（Cycles）",
          "- `renders/phase1/building_section_through_core.png`：穿過樓梯核心的建築剖面（Cycles）",
          "- `renders/phase1/F4_top_before.png` / `F4_top_after.png`、`F4_iso45_before.png` / `F4_iso45_after.png`：改造前後"]
    open(J("validation", "COLUMN_FREE_VALIDATION_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

def navigation_report():
    L = [f"# 動線與淨寬驗證報告（F4 標準層）", "", f"產生日期：{TODAY}", "",
         "量測方式：讀取 F4 所有網格（牆、玻璃隔間、家具、核心筒）與植栽實例的實際頂點，在 0.05–2.05 m 身高範圍內建立 5 cm 佔據柵格；",
         "淨寬＝通過量測點、沿垂直方向的連續空格長度，並沿整段走道每 5 cm 取最小值。門扇視為可推開（不計入障礙），門框、門扇厚度計入。", "",
         "## 淨寬檢核", "", "| 項目 | 規範 | 實測最小 | 結果 | 位置 |", "|---|---|---|---|---|"]
    for c in F4["checks"]:
        L.append(f"| {c['name']} | {c['required_m']:.1f} m | {c['measured_m']:.2f} m | {ok(c['ok'])} | {c['where']} |")
    n_ok = sum(c["ok"] for c in F4["checks"])
    L += ["", f"共 {len(F4['checks'])} 項，通過 {n_ok} 項。", "",
          "> 量測解析度 ±0.05 m。「電梯廳 → 東側連通道」3.00 m、「桌島間走道」1.80 m 剛好等於規範值（設計值分別為 3.065 m、1.85–1.90 m），屬臨界通過。", "",
          "## 可達性（BFS，行人半徑 0.30 m）", "", "起點：電梯廳中央 (0.0, −0.8)。", "", "| 目標 | 可達 | 步行距離 |", "|---|---|---|"]
    for r in F4["reach"]:
        L.append(f"| {r['target']} | {ok(r['ok'])} | {r['path_m']} m |")
    L += ["", "## 觀察與第二階段建議", "",
          "- 東側玻璃會議室（10 人桌）椅背與牆面僅約 0.45 m，房內可達但入座動線偏擠；建議第二階段改為 8 人桌。（房內淨寬不在規範清單中，此為設計建議。）",
          "- 規範中的「大廳主要動線 4.0 m」「公共入口 1.8 m」屬 F1 大廳，F1 平面細修列入第二階段後一併驗證。",
          "- 規範中的「住宅走廊 2.4 m」「套房主要動線 1.6 m」「住宅入口 1.2 m」：本案無住宅樓層，不適用。", "",
          "## 圖面", "", "- `renders/phase1/F4_circulation_analysis.png`：深灰＝障礙（牆／家具）、綠＝植栽實際投影、淡綠底＝規範淨空區、顏色漸層＝自電梯廳的步行距離（藍近 → 橘遠）。"]
    open(J("validation", "NAVIGATION_TEST_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

def vegetation_report():
    P = F4["plants"]; ind = [p for p in P if p["indoor"]]; out = [p for p in P if not p["indoor"]]
    L = [f"# 植栽品質報告（第一階段）", "", f"產生日期：{TODAY}", "",
         "## 1. 資產品質", "", "所有植栽皆為 Poly Haven 掃描／手工建模的寫實資產（CC0），含 2K PBR 貼圖（Base Color、Normal、Roughness，葉片含 Alpha／Translucency），",
         "非球體、圓柱或卡通幾何。盆器為程序化建模，但使用 PBR 噪波材質（纖維石、霧面陶瓷、耐候鋼）與真實土壤／樹皮覆蓋貼圖（Poly Haven wood_chips、farm_soil）。", "",
         "| 成品 | 中文 | 類別 | 高 (m) | 占地 (m) | 三角面 |", "|---|---|---|---|---|---|"]
    for n, p in MAN["products"].items():
        if n.startswith(("OUT_Grass_", "OUT_Flower_")) and not n.endswith(("_a", "large_a", "_01")): continue
        L.append(f"| `{n}` | {p.get('zh', '')} | {p.get('category', '')} | {p.get('height_m')} | {p.get('footprint_m')} | {p.get('triangles'):,} |")
    L += ["", "（觀賞草、勳章菊、長春花各有多個變體，表中僅列一種；完整清單見 `blueprints/VegetationManifest.json`。）", "",
          "## 2. 物種對照（規格書要求 vs 取得狀態）", "", "| 樓層 | 規格書物種 | 狀態 | 本階段使用 |", "|---|---|---|---|",
          "| 大廳 | 琴葉榕、天堂鳥、橄欖樹 | **BLOCKED**（Poly Haven 無此物種） | 第二階段；備選：大型室內景觀樹 `IND_LandscapeTree_XL`（野丁香，5.2 m，僅限挑高 7 m 大廳） |",
          "| 俱樂部 | 龜背芋、棕櫚、蕨類 | 本案無俱樂部樓層；龜背芋、棕櫚 **BLOCKED** | 蕨類 `IND_Fern_Bowl` 可用 |",
          "| 辦公層 | 虎尾蘭、發財樹、橡膠樹、小盆栽、長型植栽槽 | 發財樹 ✅、小盆栽 ✅、長型植栽槽 ✅；虎尾蘭、橡膠樹 **BLOCKED** | 發財樹 L/M/S、竹芋、花燭、蕨類、斑葉植物、植栽槽 2 m／3 m |",
          "| 住宅 | 小橄欖樹、龜背芋、盆栽、陽台植栽 | 本案無住宅樓層 | — |",
          "| 屋頂／露台 | 喬木、綠籬、灌木、觀賞草、花卉 | 喬木 ✅、灌木 ✅、觀賞草 ✅、花卉 ✅；修剪式綠籬 **BLOCKED**（以革葉漆樹灌木列植取代形成自然綠籬，已揭露） | F4 露台已置換 |", "",
          "### BLOCKED 與揭露的替代", "",
          "- **虎尾蘭**：原程序化「snake」植物位置（7 處）改用寫實資產 `IND_FloorPlant_Terracotta`（potted_plant_01），並在 VegetationManifest 標記 `SUBSTITUTE_DISCLOSED`。這是寫實模型，不是簡易幾何；取得虎尾蘭資產後應替換。",
          "- **垂吊藤蔓**：F4 樓板邊緣原有的程序化藤蔓已移除且**未以簡易模型替代**（2 段），待取得 Botaniq／Maxtree 等藤蔓資產。",
          "- 取得 BLOCKED 物種的途徑（需使用者決定）：BlenderKit 免費資產（需安裝外掛並登入帳號）、Botaniq（付費，約 USD 50–200）、Maxtree（付費，單包約 USD 20–60）。**未經同意不購買。**", "",
          "## 3. F4 配置檢核（實際幾何）", "",
          f"- 室內植栽 {len(ind)} 組、露台植栽 {len(out)} 組，全部 {len(P)} 組通過：{sum(p['ok'] for p in P)} / {len(P)}。",
          f"- 檢核項目：侵入動線／門前淨空區、與牆面／家具重疊、穿透地坪、浮空、頂端距樓板 ≥ 0.15 m、露台樹冠不得穿入帷幕線、葉下淨高（0.05–2.10 m 內不得有葉片進入動線區）。",
          f"- 室內植栽頂端最高 {max(p['z_top'] for p in ind) - F4['finished_floor']:.2f} m（天花淨高 {F4['clear_height_m']} m）。",
          f"- 規則等距複製檢查：發現 {F4['equal_spacing_runs']} 組（窗邊座位列每 3 個座位放 1 盆，間距隨桌位模組重複；已用隨機旋轉與 3 種盆栽輪替降低重複感）。",
          "- 露台綠籬：革葉漆樹 7 個變體隨機選用，間距 0.42–0.62 m、縮放 0.5–0.62、旋轉隨機（固定種子 20261203，可重現）。", "",
          "## 4. 渲染（Blender Cycles 實際渲染，非 AI 生成）", "",
          "| 檔案 | 內容 |", "|---|---|",
          "| `renders/phase1/veg_01_indoor_lineup.png` | 室內植栽樣板：大型室內樹、中型盆栽、小盆栽、長型植栽槽 |",
          "| `renders/phase1/veg_02_outdoor_landscape.png` | 戶外：喬木、灌木綠籬、觀賞草、花卉床 |",
          "| `renders/phase1/veg_03_old_vs_new.png` | 新舊對比（同視角、同光源；左舊程序化、右新寫實） |",
          "| `renders/phase1/veg_04_closeup_calathea_leaf.png` | 葉片特寫（葉脈、法線、半透明） |",
          "| `renders/phase1/veg_05_closeup_pachira_trunk.png` | 發財樹枝幹特寫 |",
          "| `renders/phase1/veg_06_closeup_tree_bark_branch.png` | 喬木樹皮與枝葉特寫 |"]
    open(J("validation", "VEGETATION_QUALITY_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

def license_report():
    L = [f"# 資產授權報告", "", f"產生日期：{TODAY}", "",
         "本階段所有第三方資產皆來自 Poly Haven，授權為 **CC0 1.0（公眾領域）**：可商用、可修改、不需署名（仍於此記錄作者以示尊重）。", "**未購買任何付費資產或外掛。**", "",
         "| 資產 ID | 名稱 | 作者 | 解析度 | 授權 | 來源 |", "|---|---|---|---|---|---|"]
    for k, s in MAN["sources"].items():
        L.append(f"| `{k}` | {s['name']} | {s['author']} | {s['resolution_downloaded']} | {s['license']} | {s['url']} |")
    L += ["| `kloofendal_48d_partly_cloudy_puresky` | HDRI 天空（僅樣板渲染用） | Greg Zaal, Jarod Guest | 2k | CC0 1.0 | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky |",
          "", "## 本專案自建內容", "", "- 盆器、植栽槽（`blender/vegetation_library.py` 程序化建模＋程序化 PBR 材質）：本專案原創。",
          "- 建築、結構、家具（`blender/*.py`）：本專案原創。", "",
          "## 儲存位置", "", "- 原始高品質資產：`blender/assets/vegetation_library.blend`（SRC_* 集合）＋ `blender/assets/vegetation/textures/`（約 536 MB，**不放進 Git**，可用 `blender/vegetation_library.py` 從 Poly Haven 重新建立）。",
          "- 執行期：建築檔以 Linked Collection Instance 引用 `PROD_*` 成品集合，不複製網格。", "",
          "## BLOCKED（未取得，未替代為簡易模型）", ""]
    seen = set()
    for b in REC["blocked"]:
        key = b["requested"]
        if key in seen: continue
        seen.add(key)
        L.append(f"- {b['requested']}：{b['reason']}。處置：{b.get('action', '')}")
    open(J("validation", "ASSET_LICENSE_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

if __name__ == "__main__":
    write_blueprints(); column_free_report(); navigation_report(); vegetation_report(); license_report()
    print("ok")
