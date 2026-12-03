# ARCHITECTURE — 技術架構與資料流

## 資料流

```
specifications/AI_GREEN_TOWER_V3_MASTER_SPEC.md（需求）
        │
scripts/blueprint_v3.py  ← 唯一可改尺寸的地方（純 Python）
        │ 寫出
blueprints/
  BuildingBlueprint.json   主體、牆厚、樓層類型、露台、graybox 樓層組合、尺寸結論
  VerticalCoreBlueprint.json  樓梯／電梯／MEP／電梯廳／開孔／錨點
  StaircaseSpec / ElevatorSpec / FloorRegistry（含情境 S0–S10）
  FloorLayouts.json        每種樓層：牆＋開口、房間、家具＋淨空區、檢查項、路徑、人物
  RoomRegistry / DeskRegistry / FurnitureAnchors / NavigationSpec
  StructuralGrid / MaterialManifest / AssetManifest
        │
        ├─→ Blender 5.3（MCP）
        │     build_architecture.py
        │       ├ build_floor_modules.py   樓板、牆、門窗、天花、露台、家具、植栽、人物占位
        │       └ build_vertical_core.py   樓梯、欄杆、電梯井、車廂、底坑、機房
        │     → blender/master/ai_green_tower_v3_graybox.blend
        │     → blueprints/_v3_build_records.json
        │     validation_lib.py（柵格／距離場／BFS 共用）
        │       ├ validate_geometry.py   → validation/geometry_results.json
        │       ├ validate_clearance.py  → validation/clearance_results.json
        │       └ validate_navigation.py → validation/navigation_results.json、renders/phase2/nav/
        │     render_previews.py → renders/phase2/GB_*.png
        │
        ├─→ generate_floor_plans.py（純 Python）→ drawings/**/*.svg → Chrome headless → *.png、drawings/INDEX.json
        │
        └─→ phase2_reports.py（純 Python，讀 results）→ validation/*.md
```

## Blender 場景結構

- 根 Collection `V3_GRAYBOX`，子 Collection 命名為 `<類別>|<樓層 stable_id>`。
- 類別依規格書 §26：
  - ARCH_*
  - CORE_*
  - FURNITURE
  - VEGETATION
  - HUMAN_PROXY
  - DOOR_SWEEP
  - COLLISION
  - NAV_WALKABLE
  - ASSET_ANCHORS
  - 其他 §26 類別
- 每個物件都有自訂屬性：`floor_id`、`element_id`、`module`、`category`、`collide`。
- Render、Collision、Navigation 分離（R-CORE-15）：
  - 剖切只切換可見性。
  - COLLISION 與 NAV_WALKABLE 是獨立網格，不受剖切影響。

## 驗證方法

- 以 5 cm 柵格對齊 0.05 m 模組。
- 每個獨立島（island）在 6 個高度（0.06–2.08 m）取剖面，用奇偶規則填滿；邊線穿過格子內部時，保守標為障礙。
- 可走條件：
  - 樓板頂面支撐（內縮 1 格）。
  - 精確歐氏距離 ≥ 人物半徑。
- 路徑以 4 向連通的 BFS 求解，路徑寬度取整條路徑上可通過的最大半徑 × 2。
- 跨樓層路徑由以下三段組合：
  1. 本層到核心
  2. 核心垂直連續
  3. 核心到目標

## 繪圖

- 純 Python 產生 SVG（Sheet class）。
- PNG 用 headless Chrome 轉檔：SVG 先複製到 ASCII 暫存路徑，再呼叫 `chrome --headless --screenshot`。Edge headless 回傳 0 但不輸出檔案。

## 網頁 Runtime（現況與規劃）

- 現況：`web/` 是 v1 單一 GLB 檢視器，已部署在 GitHub Pages（`main`），Phase 2 不更動。
- Phase 5 規劃：
  - 每樓層模組各自匯出 GLB，依 FloorRegistry 動態組裝。
  - 座標換算：Runtime Y = Blender Z、Runtime Z = −Blender Y。glTF 匯出器已處理，不得重複轉換。
