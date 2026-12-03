# PROGRESS

## 目前狀態

- **Phase：** 3 Golden Floor 已完成，**Gate B 已由使用者批准**（2026-12-03，驗收版本 4517001）；可進入 Phase 4（Gate A 已於同日批准，版本 883d89b）
- **分支：** `v3-boutique-campus`（未推送）
- **線上版：** `main` 與 GitHub Pages 仍是 v1（`fc70661`），未更動

## Phase 1：已完成

- 稽核現有 Repository、模型、腳本、GLB、網頁、Collector → `validation/AUDIT_REPORT.md`
  - 「只有後牆」根因：v1／v2 立面只有 0.03 m 玻璃，沒有實牆與天花板（建模問題）。
- Git checkpoint，保留舊版的標籤：
  - `legacy-v1-deployed`
  - `legacy-v2-wip`
  - `checkpoint/pre-vegetation-column-free`
- Master Spec 存檔：`specifications/AI_GREEN_TOWER_V3_MASTER_SPEC.md`
- 需求差異 → `validation/GAP_REPORT.md`
- 需求 ID → `REQUIREMENTS.md`
- 追溯矩陣 → `validation/REQUIREMENTS_TRACEABILITY_MATRIX.md`
- 根目錄持久化文件 10 份

## Phase 2：已完成

1. 建築尺寸計算：18 × 14 m 可容納所有必要空間 → `validation/BUILDING_SIZE_CALC.md`
2. 藍圖 SSOT `scripts/blueprint_v3.py`，產生 `blueprints/*.json` 共 13 份：
   - BuildingBlueprint、VerticalCoreBlueprint、StaircaseSpec、ElevatorSpec
   - FloorRegistry、FloorLayouts、RoomRegistry、DeskRegistry
   - FurnitureAnchors、NavigationSpec、StructuralGrid、MaterialManifest、AssetManifest
3. 固定交通核心：最左雙跑樓梯（1F 為雙 U），以及中央雙電梯（井道、車廂、底坑、機房、呼叫按鈕）
4. 五種樓層格局：接待、娛樂、辦公、雙戶住宅、屋頂花園
5. 雙戶住宅：A 66.76 m²（20.19 坪）、B 66.55 m²（20.13 坪），陽台（內凹＋外伸）A 19.89／B 20.70 m²；配置依 references/A104_目標配置.png（D-17），兩戶不配置餐桌（D-18）
6. 正式圖集 43 張（SVG＋PNG）→ `drawings/`
   - 立面、剖面
   - 核心平面、樓梯、電梯、疊合
   - 6 張樓層平面
   - 每種樓層 6 張分析圖
7. Graybox 約 856 個物件：
   - 四面 0.25 m 實牆、窗、隔間、門（含開啟範圍）、天花板、露台欄杆
   - 家具、植栽、人物占位
   - 存檔 `blender/master/ai_green_tower_v3_graybox.blend`
8. 驗證 678 項，全部 PASS：
   - 幾何 110
   - 淨寬／淨空 244
   - 導航 324
   - Runtime 多人行為為 NOT TESTED
9. Blender 實際渲染：外觀前後、5 個樓層剖切、住宅俯視、樓梯／核心剖面 → `renders/phase2/`
10. 報告 → `validation/*.md`

## Phase 3：Golden Floor 已完成（Gate B 已批准）

範圍：標準辦公層 `FL-OFF-P001`（3F）＋雙戶住宅層 `FL-RES-001`（5F）。其他樓層維持 graybox（外牆、窗框已換正式材質）。

1. 資產：`scripts/fetch_golden_assets.py` 從 Poly Haven API 下載 14 組 2k PBR 貼圖＋4 個 glTF 模型（CC0，121.5 MB，不在 Git）→ `blueprints/GoldenAssetManifest.json`
2. 材質與共用工具：`scripts/golden_lib.py`（PBR 貼圖材質、公尺 UV、Kit 程序建模、色溫）
3. 家具：`scripts/golden_furniture.py`，34 種家具建模器，嚴格畫在藍圖家具範圍內；66 件家具、12 株植栽／植栽槽、4 幅壁畫
4. 建置：`scripts/build_golden_floor.py` → `blender/master/ai_green_tower_v3_golden.blend`
   - 立面材質、窗框分隔、地坪、踢腳板、門片與門框、玻璃隔間、陽台玻璃欄杆
   - 129 盞燈（嵌燈、辦公線型燈、吊燈、櫃下燈、浴鏡燈、檯燈、樓梯燈），住宅 3000K、衛浴 3500K、辦公 3800K
5. 藍圖小修（D-19）：A 主臥高窗、會議室窗拆兩段、B 廚房窗縮到水槽上方、植栽與壁畫位置；全套重跑後幾何 110、淨寬 244、導航 317 全 PASS
6. Golden 驗證 `scripts/validate_golden.py`：177／177 PASS → `validation/golden_results.json`
7. 渲染 `scripts/render_golden.py`：規格 §45 的 16 類共 28 張 Preview（1920×1080、64 spp）→ `renders/phase3/`；4 張 Final 4K（3840×2160、256 spp，每張 67–132 秒）→ `renders/phase3/final/`（不進 Git）
8. GLB 匯出測試 `scripts/export_golden_glb.py`：兩層 PASS → `validation/GLB_EXPORT_TEST.md`

## 新增或修改的檔案

- 新增腳本：
  - `scripts/blueprint_v3.py`
  - `build_architecture.py`、`build_floor_modules.py`、`build_vertical_core.py`
  - `validation_lib.py`
  - `validate_geometry.py`、`validate_clearance.py`、`validate_navigation.py`
  - `render_previews.py`、`generate_floor_plans.py`、`phase2_reports.py`
- 新增或覆寫 `blueprints/`：
  - BuildingBlueprint、StructuralGrid（覆寫 v2 版）
  - 其餘為新增
- 新增：`drawings/`、`renders/phase2/GB_*`、`renders/phase2/nav/`、`blender/master/`
- 新增 `validation/`：
  - AUDIT、GAP、TRACEABILITY、RESIDENTIAL_AREA、CORE_ALIGNMENT、PATH_REACHABILITY、BUILDING_SIZE_CALC、PHASE2_VALIDATION
  - 3 份 results.json
- 根目錄文件：
  - 改寫 CLAUDE.md、AGENTS.md（v2 內容已被取代）
  - 新增 DESIGN、REQUIREMENTS、ARCHITECTURE、DECISIONS、PROGRESS、ROADMAP、ACCEPTANCE、HANDOFF
- `specifications/`：新增 V3 子規格

## 尚未完成（屬後續 Phase）

- Phase 4–8 全部內容（見 ROADMAP.md）
- specifications/ 中的以下檔案，會在對應 Phase 補齊：
  - BUILDING_CUTAWAY_SPEC
  - MATERIAL_SPEC
  - AGENT_ECOSYSTEM_SPEC
- `scripts/export_assets.py`（Phase 4）
- 規格書 §47 列出的 `references/` 目錄（Phase 3 收集參考圖）

## 已知問題

見 `ACCEPTANCE.md` › E。

## 下一步

**Gate B 已批准（2026-12-03）。** 下一步為 Phase 4（見 ROADMAP.md）；仍待確認：D-21 付費植栽、D-02 等待確認決策。
