# Requirement Traceability Matrix（Phase 2 / Gate A）

需求 ID 定義見 `REQUIREMENTS.md`。

狀態：
- PASS：已實作且 Blender 幾何驗證通過。
- NOT TESTED：屬後續 Phase。
- N/A：本階段不涉及。

| 需求 ID | 實作位置 | 驗證 | 證據 | 狀態 |
|---|---|---|---|---|
| R-CORE-01 | 先定核心與走廊，再放房間與家具（`blueprint_v3.py` 的 `layout_*`） | 淨寬 120 項、家具淨空 39 項、路徑 312 項 | `PHASE2_VALIDATION_REPORT.md`、`drawings/analysis/*-C/-F/-N` | PASS |
| R-CORE-02 | `floor_stack()` 的 `offices = max(1, projects)` | 情境 S0–S10 的樓層數由藍圖計算 | `blueprints/FloorRegistry.json` › scenarios | PASS（靜態）；動態樓層 Runtime 為 NOT TESTED |
| R-CORE-03 | — | — | — | NOT TESTED（Phase 7） |
| R-CORE-04 | `VerticalCoreBlueprint.stair`、`build_vertical_core.build_stair` | STAIR.CONT／RISER／WIDTH／HEAD 共 24 項 | `CORE_ALIGNMENT_REPORT.md`、A-005、`GB_section_stair.png` | PASS |
| R-CORE-05 | `VerticalCoreBlueprint.elevators` A/B，中心線 x = 0 | CORE.ALIGN、SHAFT 項目 | A-006、`GB_section_core.png` | PASS |
| R-CORE-06 | 所有樓層讀同一份核心 JSON | 7 層 × 7 元件位置一致；開孔 28 項 | A-007 疊合比對圖 | PASS |
| R-CORE-07 | 樓板只在樓梯、電梯、管道間開孔；跨樓層路徑必經核心 | cross_floor 9 項；SLAB openings | `PATH_REACHABILITY_REPORT.md` | PASS |
| R-CORE-08 | `StructuralGrid.interior_columns = 0`；外牆與核心承重 | COL.* 每層 0 支（幾何偵測） | `geometry_results.json` › columns | PASS |
| R-CORE-09 | 0.25 m 外牆＋窗、0.20 m 核心與分戶牆、0.12 m 隔間、天花板 | ENV.* 31 項 | `GB_ext_front.png`、`GB_ext_back.png` | PASS |
| R-CORE-10 | `door()` 洞口＋門框＋門扇（`build_floor_modules.build_door`） | 門扇開啟 37 項、各房間錨點可達 | `drawings/analysis/*-D` | PASS |
| R-CORE-11 | 住宅層 A／B 兩戶；`residential = max(1, ceil(employees / 2))` | 反向測試：兩戶不互通 | A-104 | PASS |
| R-CORE-12 | 分戶牆位置與房間計算 | AREA.A／B（精確＋柵格）、WALLFREE | `RESIDENTIAL_AREA_REPORT.md`、A-105 | PASS（A 21.56、B 21.93 坪） |
| R-CORE-13 | 一房、一廳、一衛（乾濕分離）、開放廚房、露台 | 臥床兩側、廚房走道、浴室入口、露台座位等淨寬 | A-104、A-105、`GB_cut_FL-RES-001.png` | PASS |
| R-CORE-14 | `layout_roof`：花園、環狀步道、機房、涼亭 | RF 路徑與環狀步道 | A-106、`GB_cut_FL-ROOF.png` | PASS |
| R-CORE-15 | 剖切以 Collection 可見性處理；碰撞與導航網格獨立（COLLISION／NAV_WALKABLE） | 驗證在全部牆體存在下執行 | `_v3_build_records.json` | PASS（Blender 端）；網頁端為 NOT TESTED（Phase 5） |
| R-CORE-16 | — | — | — | NOT TESTED（Phase 7） |
| R-CORE-17 | 測試標準由規格書數值寫死在 `check()`；失敗時改設計不改標準 | 修正紀錄見 `DECISIONS.md` D-09 | — | PASS |
| R-CORE-18 | Phase 2 只做 graybox 占位 | — | — | PASS |
| R-CORE-19 | 所有圖為 Blender Cycles／Workbench 實際渲染或程式繪圖 | — | `renders/phase2/` | PASS |
| R-ARCH-01 | `floor_stack()` 的順序 | — | FloorRegistry | PASS |
| R-ARCH-02 | 同 R-CORE-02／11 | — | FloorRegistry › scenarios | PASS |
| R-ARCH-03 | 18 × 14 m | 尺寸計算 | `BUILDING_SIZE_CALC.md` | PASS |
| R-ARCH-04 | `FLOOR_TYPES` 6.0／4.8／4.5／4.2；樓板 0.32 | 樓梯抵達高度＝樓高 | `BUILDING_SIZE_CALC.md` | PASS（辦公層 4.5 m 待使用者確認，見 D-02） |
| R-ARCH-05 | `BuildingBlueprint.coordinates` | — | — | PASS |
| R-ARCH-06 | 核心 JSON | 同 R-CORE-06 | A-004 | PASS |
| R-ARCH-07 | queue／exit_zone／門向 | LIFT 出口區 14 項、排隊區 14 項、戶門不正對電梯 2 項 | `clearance_results.json` › lifts、units | PASS |
| R-ARCH-08 | 級高 ≤ 17.5 cm、級深 0.28、淨寬 ≥ 1.5、淨高 ≥ 2.55 m（實測最小值）、扶手、玻璃梯井欄杆 | stairs 24 項 | A-005 | PASS |
| R-ARCH-09 | 露台（REC／OFFICE 前側；住宅 A 前側、B 右側） | 露台通行與座位淨寬 | 外觀渲染 | PASS |
| R-FL-01…05 | `layout_lobby`／`rec`／`office`／`res`／`roof` | 各層強制路徑（§42） | A-101…A-106 | PASS |
| R-VAL-01 | `validate_geometry.py` | 110 項 | `geometry_results.json` | PASS |
| R-VAL-02 | 家具與人物占位（HUMANS）；`validate_clearance.py` | 226 項 | `clearance_results.json` | PASS |
| R-VAL-03 | DOOR_SWEEP 物件 | 37 項 | 同上 | PASS |
| R-VAL-04 | `validate_navigation.py`（r = 0.28／0.35／0.40） | 312 項 | `navigation_results.json`、`renders/phase2/nav/` | PASS |
| R-VAL-05 | 所有結果欄位只用五種狀態 | — | — | PASS |
| R-VAL-06 | — | — | — | NOT TESTED（Phase 6） |
| R-DOC-01 | 根目錄 10 份文件＋specifications/ | — | — | PASS（部分 spec 檔在 Phase 3 以後補，見 HANDOFF） |
| R-GIT-01 | 分支 `v3-boutique-campus`、標籤、`.gitignore` | — | `git log` | PASS（未推送） |
| R-GATE-01 | 停在 Gate A | — | `ACCEPTANCE.md` | 等待使用者 |
| R-ART-01、R-WEB-01、R-NAV-01、R-AGT-01 | — | — | — | NOT TESTED（後續 Phase） |
