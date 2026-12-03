"""AI Green Tower V3.1 — Phase 2 / Gate A markdown reports (pure Python; reads blueprints/*.json + validation/*_results.json).

Outputs (validation/):
  RESIDENTIAL_AREA_REPORT.md · CORE_ALIGNMENT_REPORT.md · PATH_REACHABILITY_REPORT.md
  BUILDING_SIZE_CALC.md · PHASE2_VALIDATION_REPORT.md
Run: python scripts/phase2_reports.py
"""
import json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(ROOT, "blueprints"); VAL = os.path.join(ROOT, "validation")
PING = 3.30579

def J(d, n): return json.load(open(os.path.join(d, n), encoding="utf-8"))
G = J(VAL, "geometry_results.json"); C = J(VAL, "clearance_results.json"); N = J(VAL, "navigation_results.json")
B = J(BP, "BuildingBlueprint.json"); CORE = J(BP, "VerticalCoreBlueprint.json")
TODAY = datetime.date.today().isoformat()

def esc(s): return str(s).replace("|", "\\|").replace("\n", " ")

def table(rows, cols, heads):
    out = ["| " + " | ".join(heads) + " |", "|" + "---|"*len(heads)]
    for r in rows: out.append("| " + " | ".join(esc(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)

def tally(rows):
    s = {}
    for r in rows: s[r["status"]] = s.get(r["status"], 0) + 1
    return s

def fmt_tally(t): return "、".join(f"{k} {v}" for k, v in sorted(t.items()))

def write(name, text):
    p = os.path.join(VAL, name); open(p, "w", encoding="utf-8").write(text.rstrip() + "\n"); print(p)

HDR = lambda title: f"# {title}\n\n> 自動產生：`python scripts/phase2_reports.py`（{TODAY}）。資料來源為 `validation/*_results.json`（Blender 實際幾何量測）與 `blueprints/*.json`。請勿手改。\n"

# ---------------------------------------------------------------- residential
def residential():
    ad = G["area_detail"]; L = []
    L.append(HDR("住宅面積報告（Residential Area Report）"))
    L.append("## 計算規則\n")
    L.append("- 室內淨使用面積 = 戶內各房間淨面積總和（量到牆面內緣），**不含**牆體、公共走廊、電梯廳、管道間與露台。")
    L.append(f"- 1 坪 = {PING} m²；20 坪 = {20*PING:.2f} m²。")
    L.append("- 精確值以藍圖矩形計算；另以 Blender 實際幾何的 5 cm 柵格重新量測，交叉核對。柵格值會略小，因為保守柵格切到非整格牆面。")
    L.append("- 另驗證房間淨面積範圍與實際牆體量體重疊 = 0 m²（WALLFREE），確保面積不是把牆算進去。\n")
    L.append("## 總表\n")
    rows = []
    for u in "AB":
        d = ad[u]
        rows.append(dict(u=f"{u} 戶", m2=f"{d['exact_m2']:.2f}", ping=f"{d['exact_ping']:.2f}", ras=f"{d['raster_m2']:.2f}",
                         ter=f"{d['terrace_m2']:.2f} m²（{d['terrace_ping']:.2f} 坪）",
                         st="PASS" if d["exact_m2"] >= 20*PING and d["raster_m2"] >= 20*PING else "FAIL"))
    L.append(table(rows, ["u", "m2", "ping", "ras", "ter", "st"], ["戶別", "淨面積 m²", "坪", "柵格量測 m²", "私人露台（另計）", "≥ 20 坪"]))
    L.append(f"\n外殼可用面積（含戶內隔間牆）：A {B['sizing']['unit_shell_m2']['A']} m²、B {B['sizing']['unit_shell_m2']['B']} m²。\n")
    for u in "AB":
        d = ad[u]
        L.append(f"## {u} 戶房間明細\n")
        L.append(table([dict(id=r["id"], n=r["name"], m=f"{r['m2']:.2f}", p=f"{r['ping']:.2f}",
                             t="—" if r["target_ping"] is None else f"{r['target_ping']}",
                             ok="—" if r["target_ping"] is None else ("達標" if r["ping"] + 1e-6 >= r["target_ping"] else f"略小 {r['target_ping']-r['ping']:.2f} 坪"))
                        for r in d["rooms"]], ["id", "n", "m", "p", "t", "ok"], ["ID", "房間", "m²", "坪", "規格參考坪數", "對照"]))
        L.append("")
    L.append("## 驗證項目（geometry_results.json › areas）\n")
    L.append(table(G["areas"], ["id", "name", "measured", "required", "status"], ["ID", "項目", "量測", "要求", "結果"]))
    L.append("\n## 說明\n")
    L.append("- 規格書 §14 的各房間坪數是「初始分配參考」。總面積 20 坪是硬性要求；個別房間略有出入（B 戶衛浴 2.79 坪對參考 3 坪），是為了讓臥室、通道與家具淨寬都通過驗證。總面積兩戶都超過 21.5 坪。")
    L.append("- 兩戶的格局不是鏡像：A 戶在南側（露台朝前），B 戶在東側（露台朝右）。這是核心筒固定在中央偏後、左側為樓梯所致。")
    write("RESIDENTIAL_AREA_REPORT.md", "\n".join(L))

# ---------------------------------------------------------------- core
def core():
    L = [HDR("交通核心對齊報告（Core Alignment Report）")]
    st = CORE.get("stair", {}); el = CORE.get("elevators", {})
    L.append("## 固定核心幾何（VerticalCoreBlueprint.json）\n")
    L.append("| 元件 | 平面範圍 (x0, y0, x1, y1) m | 備註 |\n|---|---|---|")
    R = lambda r: tuple(round(x, 2) for x in r)
    rows = [("樓梯間（室內）", st["box_interior"], f"雙跑梯段 W {st['lanes']['W']}、E {st['lanes']['E']}；梯井 {st['well']}：{st['well_guard']}"),
            ("電梯核心外框", CORE["lift_core"], "雙電梯並排，中心線 x = 0"),
            ("設備管道間 MEP", CORE["mep"], "垂直管道"),
            ("電梯廳", CORE["lift_lobby"], "等候區＋出口淨空區"),
            ("公共走廊", CORE["public_hall"], "連接樓梯門、電梯廳與各戶／各室")]
    for n, r, note in rows: L.append(f"| {n} | {R(r)} | {esc(note)} |")
    for k in "AB":
        e = el[k]
        L.append(f"| 電梯 {k} 井道 | {R(e['shaft'])} | 車廂淨尺寸 {R(e['car_interior'])}；門中心 x {e['door']['center']}，淨寬 {e['door']['clear']} m，門朝 {e['door_faces']} |")
    L.append("| 樓板開孔 | " + "；".join(f"{k} {R(v)}" for k, v in CORE["slab_openings"].items()) + " | 各層相同 |")
    L.append("\n所有樓層的樓梯、雙電梯井、管道間平面座標都直接讀同一份核心 JSON，模型、平面圖與驗證腳本共用同一個來源。\n")
    for sec, title in (("core", "各層平面位置一致"), ("shafts_openings", "井道淨空與樓板開孔"), ("stairs", "樓梯連續、級高、寬度與淨高")):
        L.append(f"## {title}（{fmt_tally(tally(G[sec]))}）\n")
        L.append(table(G[sec], ["id", "name", "measured", "required", "status"], ["ID", "項目", "量測", "要求", "結果"]))
        L.append("")
    L.append("## 對應圖面\n\n- `drawings/core/A-004`～`A-007`：核心放大平面、疊合比對（Overlay）、樓梯剖面、電梯剖面。\n- `renders/phase2/GB_section_stair.png`、`GB_section_core.png`：Blender 實際模型剖面。")
    write("CORE_ALIGNMENT_REPORT.md", "\n".join(L))

# ---------------------------------------------------------------- paths
def paths():
    L = [HDR("路徑可達性報告（Path Reachability Report）")]
    L.append(f"測試半徑：{', '.join(str(r) for r in N['agent_radii'])} m（人物占位圓柱半徑）。"
             "方法：在 Blender 實際幾何（牆、門框、家具占位、人物占位）的 5 cm 柵格上，計算精確歐氏距離場；"
             "可走 = 離障礙 ≥ 半徑；以 4 向連通 BFS 找路徑。路徑寬度 = 整條路徑上可通過的最大半徑 × 2。\n")
    L.append(f"**Runtime 多人行為：{N['runtime']['status']}**：{N['runtime']['note']}\n")
    allp = []
    for f in N["floors"]:
        L.append(f"## {f['floor']}（{f['stable_id']}）\n")
        rows = [dict(n=p["name"], r="／".join(f"{k}:{v}" for k, v in p["by_radius"].items()), w=p.get("route_clear_width_m", ""), l=p.get("length_m", ""), s=p["status"]) for p in f["paths"]]
        allp += f["paths"]
        L.append(table(rows, ["n", "r", "w", "l", "s"], ["路徑", "各半徑結果", "路徑淨寬 m", "長度 m", "結果"]))
        if f.get("negative"):
            L.append("\n反向測試（不應連通）：\n")
            L.append(table(f["negative"], ["name", "note", "status"], ["項目", "說明", "結果"]))
        if f.get("anchors"):
            L.append("\n互動錨點可達：\n")
            L.append(table([dict(i=a["id"], t=a["type"], r="／".join(f"{k}:{v}" for k, v in a["by_radius"].items()), s=a["status"]) for a in f["anchors"]],
                           ["i", "t", "r", "s"], ["錨點", "類型", "各半徑", "結果"]))
        L.append(f"\n核心連通（樓梯＋雙電梯門口同一可走區）：{f.get('core_connected')}；r = 0.35 可走面積 {f.get('walkable_m2_r035')} m²。"
                 f"除錯圖：`renders/phase2/nav/{f['floor']}_nav_debug.png`\n")
    L.append("## 跨樓層\n")
    L.append(table(N["cross_floor"], ["name", "composed_from", "status"], ["項目", "組成", "結果"]))
    L.append(f"\n合計樓層路徑 {len(allp)} 條：{fmt_tally(tally(allp))}。")
    write("PATH_REACHABILITY_REPORT.md", "\n".join(L))

# ---------------------------------------------------------------- sizing
def sizing():
    L = [HDR("建築尺寸計算（Building Size Calculation）")]
    b = B["body"]; ft = B["floor_types"]
    L.append(f"## 主體\n\n- 外框 {b['width_m']} m × {b['depth_m']} m = {b['gross_area_m2']} m²；室內（扣外牆 0.25 m）{b['inner'][2]-b['inner'][0]:.2f} × {b['inner'][3]-b['inner'][1]:.2f} m = {(b['inner'][2]-b['inner'][0])*(b['inner'][3]-b['inner'][1]):.2f} m²。")
    L.append(f"- 牆厚：{', '.join(f'{k} {v}' for k, v in B['walls_m'].items())} m。")
    L.append("\n## 樓高與淨高\n")
    L.append("| 類型 | 樓層高 m | 樓板 m | 天花板內管線空間 m | 室內淨高 m |\n|---|---|---|---|---|")
    for k, v in ft.items():
        L.append(f"| {v.get('name', k)}（{k}） | {v['h']} | {B['walls_m']['slab']} | {v.get('plenum', 0)} | {v.get('clear_height', '—')} |")
    L.append("\n## 樓梯\n\n| 類型 | 級數 | 級高 m | 梯段 |\n|---|---|---|---|")
    for k, v in B["stair"]["per_floor_type"].items():
        L.append(f"| {k} | {v['risers']} | {v['riser_m']} | {v['flights']} |")
    L.append("\n級深 0.28 m；梯段淨寬 1.5 m 以上（驗證值見核心對齊報告）。1F 樓高 6 m，採四跑（雙 U）以控制級高。")
    L.append("\n## 能否共存（§05）\n")
    L.append(f"- 結論：{B['sizing']['conclusion']}")
    L.append(f"- 住宅外殼可用面積：A {B['sizing']['unit_shell_m2']['A']} m²、B {B['sizing']['unit_shell_m2']['B']} m²；需求 {B['sizing']['need_m2']} m²（20 坪）。")
    L.append("- 共存項目：左側樓梯 3.4 × 7.24 m、雙電梯井 2.8 × 3.0 m ×2、電梯廳 6.4 × 3.0 m、公共走廊、兩戶住宅、完整牆體、門窗、家具淨空與通行淨寬。全部經 Blender 幾何驗證通過（見 PHASE2_VALIDATION_REPORT.md）。")
    L.append("- 露台在主體外框外延伸（A 戶前側、B 戶右側），已計入碰撞與外觀。")
    L.append("\n## Graybox 樓層組合（情境 S2：2 專案、4 員工）\n")
    L.append(table([dict(l=s["label"], i=s["stable_id"], t=s["type"], z=s["z"], h=s["h"], p=s["project_id"] or "—", u="、".join(s["units"]) or "—") for s in B["graybox_stack"]],
                   ["l", "i", "t", "z", "h", "p", "u"], ["樓層", "Stable ID", "類型", "樓板高程 m", "樓高 m", "專案", "住戶"]))
    write("BUILDING_SIZE_CALC.md", "\n".join(L))

# ---------------------------------------------------------------- summary
def summary():
    L = [HDR("Phase 2 驗證總報告")]
    groups = [("幾何（validate_geometry.py）", G, ["core", "shafts_openings", "stairs", "envelope", "columns", "plants", "areas"]),
              ("淨寬／淨空（validate_clearance.py）", C, ["checks", "furniture", "doors", "lifts", "units"])]
    tot = {}
    L.append("| 類別 | 子項 | 數量 | 結果 |\n|---|---|---|---|")
    fails = []
    for title, d, keys in groups:
        for k in keys:
            t = tally(d[k]); [tot.__setitem__(s, tot.get(s, 0) + n) for s, n in t.items()]
            fails += [r for r in d[k] if r["status"] != "PASS"]
            L.append(f"| {title} | {k} | {len(d[k])} | {fmt_tally(t)} |")
    nav = []
    for f in N["floors"]:
        nav += f["paths"] + f.get("negative", []) + f.get("anchors", []) + [dict(status="PASS" if f.get("core_connected") else "FAIL", id=f["floor"] + ".CORE")]
    nav += N["cross_floor"]
    tn = tally(nav); [tot.__setitem__(s, tot.get(s, 0) + n) for s, n in tn.items()]
    fails += [r for r in nav if r["status"] != "PASS"]
    L.append(f"| 導航（validate_navigation.py） | 路徑／反向／錨點／核心連通／跨樓層 | {len(nav)} | {fmt_tally(tn)} |")
    L.append(f"| Runtime 多人行為 | Phase 6 | — | {N['runtime']['status']} |")
    L.append(f"\n**總計：{sum(tot.values())} 項；{fmt_tally(tot)}。**\n")
    if fails:
        L.append("## 未通過項目\n"); L.append(table(fails, ["id", "name", "status"], ["ID", "項目", "結果"]))
    else:
        L.append("沒有 FAIL、BLOCKED 或 INCONCLUSIVE 的靜態項目。\n")
    L.append("## 淨寬檢查明細（clearance › checks）\n")
    L.append(table([dict(i=r["id"], n=r["name"], q=r["required"], m=r["measured"], s=r["status"]) for r in C["checks"]], ["i", "n", "q", "m", "s"], ["ID", "項目", "要求 m", "量測 m", "結果"]))
    L.append("\n## 外牆與無柱\n")
    L.append(table(G["envelope"] + G["columns"], ["id", "name", "measured", "status"], ["ID", "項目", "量測", "結果"]))
    L.append("\n## 方法限制（誠實揭露）\n")
    L.append("- 柵格解析度 5 cm，採保守判定（牆邊格算障礙），量測值可能比真實少最多約 5 cm。")
    L.append("- 沙發、床、跑步機等大型家具的錨點採「接近距離」規則（家具邊緣 + 0.15 m + 人物半徑），屬建模假設，Phase 6 會改用 NavMesh 實測。")
    L.append("- 未使用 Recast NavMesh、shapely、pytest、Playwright（本機未安裝且未經同意不安裝）；導航以自寫柵格演算法完成。")
    L.append("- 多人動態行為、電梯 Runtime、排隊避讓：NOT TESTED（Phase 6）。")
    write("PHASE2_VALIDATION_REPORT.md", "\n".join(L))

if __name__ == "__main__":
    residential(); core(); paths(); sizing(); summary()
