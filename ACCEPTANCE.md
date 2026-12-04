# ACCEPTANCE — 各 Phase 驗收標準與 Gate 狀態

| Gate | 狀態 | 批准者／日期 |
|---|---|---|
| Gate A：建築格局驗收 | **已批准**（使用者，2026-12-03；驗收版本 commit 883d89b） | 使用者 |
| Gate B：美術品質驗收 | **已批准**（使用者，2026-12-03；驗收版本 commit 4517001） | 使用者 |
| Gate C：網頁視覺及互動驗收 | **已批准**（使用者，2026-12-03；驗收版本 commit 861500f） | 使用者 |
| Gate D：完整功能驗收 | **已由使用者批准（2026-12-04）** | 使用者原話：「批准並部署」 |

AI 不得自行批准 Gate。使用者說「繼續」不等於批准。

## Gate D 驗收清單（Phase 7）— **已由使用者批准（2026-12-04）**

使用者在看過 Phase 8 結果後回覆「批准並部署」（2026-12-04），同時同意依 `deploy/DEPLOY_V3.md` 正式部署。

使用者 2026-12-04 原話：「跨裝置同步測試先不做，先完成本基的即可，可以直接進入Phase 8，不用等我回復直接接著做」。
（當時 Phase 8 先開始，Gate D 直到上述批准前都沒有記為已批准。）

產生日期 2026-12-04。測試命令與報告：

- `node scripts/test_ecosystem.mjs` → `validation/ECOSYSTEM_TEST.md`：85 PASS／0 FAIL（另 1 項真實跨裝置依使用者指示暫不做）
- `node scripts/test_runtime.mjs` → `validation/RUNTIME_NAV_TEST.md`：重跑，全 PASS
- 網頁：`validation/WEB_LIVE_PHASE7.md`
- 規格：`specifications/AGENT_ECOSYSTEM_SPEC.md`

| # | Gate D 項目（§50） | 結果 | 證據 |
|---|---|---|---|
| 1 | 動態樓層測試（§44：0p0e、1p1e、2p4e、3p5e、5p10e、10p25e，再縮回） | PASS | ECOSYSTEM_TEST B 段：9 個階段＋堆疊規則與藍圖 6 情境逐一一致（A 段）。切換時 14 人正在電梯或樓梯上，全程違規 0 |
| 2 | 電梯及樓梯測試 | PASS | RUNTIME_NAV_TEST（重跑）：電梯 A／B 到所有樓層、樓梯逐層與雙向、停用重新指派 |
| 3 | 多人行為測試 | PASS | RUNTIME_NAV_TEST：1–50 人共 7 組，違規 0；ECOSYSTEM_TEST B.people、H.violations |
| 4 | 跨專案測試（§30） | PASS | ECOSYSTEM_TEST C 段 12 項：短暫讀取不搬移、拜訪、臨時支援、協作、組員隨行、明確轉調、返回、合併來回事件、Unknown、單一實例 |
| 5 | 住宅分配測試（§31） | PASS | ECOSYSTEM_TEST D 段 13 項：組員增減不影響住宅層、短工作階段不分配、重新整理、Collector 重啟、離線、閒置、結束 7 天後才釋放、保留、重用、新增辦公層不改住宅 ID、不壓縮 |
| 6 | 真實 Agent 事件測試 | PASS（Claude Code） | ECOSYSTEM_TEST J.realEvents：本機真實紀錄經 Collector → 後端，偵測到正在工作的工作階段。截圖 `renders/phase7/live_working.png`（不進 Git） |
| 6b | Codex／Gemini 事件 | NOT TESTED | 尚未取得真實事件來源，介面標示「未支援」 |
| 7a | 跨裝置同步合約（本機參考後端＋兩個模擬裝置） | PASS | ECOSYSTEM_TEST I 段 15 項：驗證、即時推播、重新連線、去重、排序、持久化、裝置綁定、撤銷、Project Mapping、心跳 → Offline／Unknown、CORS；J 段：暫存與補送、HTTPS 規則 |
| 7b | 真實跨裝置（公司 Mac＋家中 Windows） | NOT TESTED（使用者指示本階段不做） | 使用者 2026-12-04：「跨裝置同步測試先不做，先完成本基的即可」。需要雲端後端；未建立任何付費服務 |
| 8 | 既有功能回歸 | PASS | validate_geometry 110／110、validate_clearance 244／244、validate_navigation 317／317（2026-12-04 重跑，結果不變）；網頁測試模式截圖 `test_mode_regression.png` |

已知限制：

- 25 種外觀是「服裝色 × 膚色 × 身高 × 體型 × 髮型 × 配件」的程序化人形，不是寫實角色資產（§32 允許另列角色資產改善階段）。
- GitHub Pages 為 https 靜態頁，連不到本機 http 後端，跨裝置即時顯示要等雲端後端。

---

## Phase 8 紀錄（2026-12-04；無 Gate；已正式部署）

| 項目（§50） | 結果 | 證據 |
|---|---|---|
| LOD | PASS | 遠距樓層合批＋屋頂植栽 LOD1；合批與否畫面差 0.136% 像素 |
| 貼圖壓縮／資產最佳化 | PASS（WebP＋Draco）；KTX2／meshopt NOT TESTED | 無 toolchain |
| FPS 測試 | PASS（RTX 4070：所有畫質與視角達 67 fps 上限）；行動裝置 NOT TESTED | `validation/PERF_PHASE8.md`、`PERF_before/after.json` |
| 記憶體測試 | JS Heap 192–222 MB；GPU 記憶體不可測量 | 同上 |
| 載入時間 | PASS：本機冷載入 5.9 s（原 8.8 s）；正式網址冷載入 9.5 s（本機網路、傳輸 49 MB） | 同上、`PERF_pages_live.json` |
| 完整回歸 | PASS | test_runtime、test_ecosystem 85 PASS、test_web 35 PASS（含 Pages 子路徑） |
| GitHub Pages 部署 | PASS（使用者 2026-12-04「批准並部署」） | https://jeff11142.github.io/ai-green-tower/v3/；Actions run 47256979727 成功、GLB sha256 驗證通過 |
| 部署後驗證 | PASS | 正式網址 22 個檔案與部署包位元組相同；`test_web.mjs` 對正式網址 35 PASS（`validation/WEB_REGRESSION_PAGES.md`） |
| 可還原版本 | PASS | 部署前的 v1 正式版 `fc70661`＝遠端 tag `checkpoint/pre-vegetation-column-free`；本次部署＝遠端 tag `deployed/v3.1-phase8`（d5f5370）；還原步驟見 `deploy/DEPLOY_V3.md` |

---

## Phase 6 驗收紀錄（無 Gate；2026-12-04）

- Headless：`node scripts/test_runtime.mjs` → `validation/RUNTIME_NAV_TEST.md`
  - 靜態路徑（Runtime 導航網格，r 0.28／0.35／0.40）：117 PASS／0 FAIL（含禁止路徑：入戶門上鎖時 A、B 戶陽台不連通）
  - 動態行為：20 PASS／0 FAIL（電梯 A／B 到所有樓層、樓梯逐層、六條跨樓層路線、走廊雙向、集體下班、排隊與先出後進、樓梯雙向、娛樂中心、住宅門禁、座位不足、途中取消、電梯停用重新規劃、樓層增減）
  - 多人 1／2／4／8／15／25／50 人各 600 s：7 PASS；每步違規（穿牆、重疊、瞬移、懸空、電梯規則、門）皆為 0
- 網頁整合：`validation/WEB_RUNTIME_PHASE6.md`（測試角色、車廂、門扇、姿勢、導航除錯層）
- 仍為 INCONCLUSIVE：實機 FPS（測試窗格背景時不渲染）
- 已知限制：大量人物持續跨樓層時等電梯時間長（50 人／26 層 p95 約 7 分鐘，屬壓力情境）；人物為程序化簡化人形

---

## Gate A 驗收清單

### A. 規格書 §50 要求提供的項目

| # | 項目 | 證據 | 自評 |
|---|---|---|---|
| 1 | 所有正式平面圖 | `drawings/plans/A-101`～`A-106`（A-104 主圖＋`A-104-K` 尺寸校核圖＋`A-104-R` 目標對照圖）（SVG＋PNG）、`drawings/building/A-001`～`A-003` | 已提供 |
| 2 | 建築尺寸計算 | `validation/BUILDING_SIZE_CALC.md` | 已提供 |
| 3 | 交通核心剖面 | `drawings/core/A-005`、`A-006`、`drawings/building/A-003`；`renders/phase2/GB_section_stair.png`、`GB_section_core.png` | 已提供 |
| 4 | Graybox | `blender/master/ai_green_tower_v3_graybox.blend`；`renders/phase2/GB_ext_*`、`GB_cut_*`、`GB_plan_FL-RES-001.png` | 已提供 |
| 5 | 住宅面積報告 | `validation/RESIDENTIAL_AREA_REPORT.md`（A 20.19 坪、B 20.13 坪；配置依 references/A104_目標配置.png，D-17；陽台外伸、拿掉餐桌，D-18） | PASS |
| 6 | 核心對齊報告 | `validation/CORE_ALIGNMENT_REPORT.md`、`drawings/core/A-007` 疊合比對圖 | PASS |
| 7 | 人員動線圖 | `drawings/analysis/*-C`（動線）、`*-F`（家具占位）、`*-D`（門扇）、`*-W`（淨寬）、`*-X`（碰撞）、`*-N`（導航除錯） | 已提供 |
| 8 | 路徑可達性報告 | `validation/PATH_REACHABILITY_REPORT.md`、`renders/phase2/nav/*_nav_debug.png` | PASS |

### B. Step 14 驗證項目

| 驗證 | 結果 |
|---|---|
| 樓梯上下層連續（每層抵達高度＝樓高） | PASS |
| 雙電梯上下層對齊 | PASS |
| 樓板開口 | PASS |
| 電梯等候區 | PASS |
| 公共走廊 | PASS |
| 所有房間入口 | PASS |
| 家具占位 | PASS |
| 門扇開啟 | PASS |
| 兩戶住宅室內面積 | PASS |
| 露台通行 | PASS |
| 無獨立室內柱體 | PASS |
| 所有必要靜態路徑可達 | PASS |

總計 678 項靜態檢查：678 PASS。明細見 `validation/PHASE2_VALIDATION_REPORT.md`。

### C. 未通過項目

無。兩戶陽台已依使用者指示往外加大（A 19.89 m²、B 20.70 m²，D-18），AREA.*.TERRACE 改為 PASS。

### D. 尚未測試項目（NOT TESTED）

- ~~多人動態行為、電梯 Runtime、排隊避讓、門扇互動（Phase 6）~~ → 已於 Phase 6 測試，見下方「Phase 6 驗收紀錄」
- 網頁端 Smart Cutaway 不影響碰撞（Phase 5／6）
- ~~動態樓層 Runtime 增減（Phase 7）~~ → 已測，見 Gate D 清單
- 跨 Provider（Codex、Gemini）：沒有真實事件來源，NOT TESTED；真實跨裝置：BLOCKED（無雲端後端）

### E. 已知問題與限制

1. 柵格 5 cm 採保守判定，量測淨寬可能比實際少最多約 5 cm（偏安全）。
2. 大型家具（床、沙發、跑步機）的錨點用接近距離規則（D-08），屬建模假設。
3. 本機沒有 Recast、shapely、pytest、Playwright，導航用自寫演算法。
4. 規格書假設 Mac M4，實際是 Windows／RTX 4070。
5. Graybox 不含結構計算。外牆與核心承重的合理性在 Phase 4 以結構表現呈現。
6. 圖面局部文字重疊（例：A-104 的 B 戶露台標籤橫直重複、A 戶露台尺寸字與面積字重疊、小房間內的家具標籤擠在一起），屬排版問題，不影響幾何與數值，Gate A 後修正。
7. `renders/phase2/F*_circulation_analysis.png` 是 v2 舊檔，與 V3 無關，保留作為歷史。

### F. 需要使用者決定

1. 辦公層樓高 4.5 m（V3.1）或 4.0 m（v2 時的指示）→ D-02
2. 18 × 14 m 主體、兩戶不鏡像的配置 → D-03、D-04
3. 梯井用玻璃欄杆取代全高牆 → D-05
4. Phase 2 graybox、渲染、圖集納入 Git → D-14

### G. 建議修正

暫無阻擋性問題。若使用者對房間比例或家具配置有意見，在 Gate A 期間修改 `blueprint_v3.py`，再重跑全套驗證。

### H. 下一階段（Gate A 通過後才做）

Phase 3 Golden Floor 只做兩個空間，用於 Gate B 驗收：

- 一層標準辦公層
- 一戶 20 坪住宅（A 戶）

內容：

- 硬裝、PBR、高品質家具、寫實植栽（沿用 v2 植栽庫）、燈光
- 白天與夜間、第一人稱、材質近拍渲染
- GLB 匯出測試

---

## Gate B 驗收清單（Phase 3 Golden Floor）— **已由使用者批准（2026-12-03）**

狀態：使用者於 2026-12-03 回覆「批准 Gate B」（驗收版本 commit 4517001）。可進入 Phase 4。

範圍：標準辦公層 `FL-OFF-P001`（3F）＋ 雙戶住宅層 `FL-RES-001`（5F，A／B 兩戶，各 ≥ 20 坪）。
模型：`blender/master/ai_green_tower_v3_golden.blend`（由 `scripts/build_golden_floor.py` 從 graybox 重建）。

### A. 規格書 §45 渲染清單（全部是 Blender Cycles 實際算圖，非 AI 生圖）

Preview 預設：1920×1080、64 spp、OptiX 降噪。檔案在 `renders/phase3/`，相機與參數記錄在 `renders/phase3/render_log.json`。

| # | 項目 | 檔案 | 狀態 |
|---|---|---|---|
| 1 | 全棟外觀 | `01_exterior_day.png` | PASS（已出圖） |
| 2–5 | 45° 等角剖切 前／後／左／右（住宅層） | `02_cut_res_front` `03_cut_res_back` `04_cut_res_left` `05_cut_res_right` | PASS |
| 2b–5b | 45° 等角剖切 前／後／左／右（辦公層） | `02b…05b_cut_off_*` | PASS |
| 6 | 俯視 | `06_top_res` `06b_top_off` | PASS |
| 7 | 室內第一人稱 | `07_fp_a_living_day` `07b_fp_a_bedroom` `07c_fp_b_living` `07d_fp_office_open` `07e_fp_office_meeting` | PASS |
| 8 | 走廊第一人稱 | `08_corridor_res` | PASS |
| 9 | 電梯廳 | `09_lift_lobby_off` | PASS |
| 10 | 樓梯間 | `10_stairwell` | PASS |
| 11 | 白模（Clay） | `11_clay_res` | PASS |
| 12 | 線框 | `12_wire_res` | PASS |
| 13 | 材質特寫 | `13_mat_kitchen` `13b_mat_bath` | PASS |
| 14 | 白天 | `14_day_a_living`（＋所有 day 圖） | PASS |
| 15 | 夜間 | `15_night_a_living` `15b_exterior_night` | PASS |
| 16 | 碰撞／NavMesh 除錯 | `16_nav_debug_res` `16b_nav_debug_off`（紅＝碰撞體、紫＝門扇迴轉、藍＝人員、綠＝通行淨空） | PASS |
| — | Final 預設（3840×2160、256 spp） | `renders/phase3/final/`：`02_cut_res_front` `07b_fp_a_bedroom` `07d_fp_office_open` `15_night_a_living`（不進 Git，見 D-20） | PASS（4 張已出圖） |

### B. 驗證

| 項目 | 結果 | 證據 |
|---|---|---|
| Graybox 幾何（藍圖修正後重跑） | PASS 110／110 | `validation/geometry_results.json` |
| 通行淨寬 | PASS 244／244 | `validation/clearance_results.json` |
| 導航路徑（3 種人物半徑） | PASS 317／317 | `validation/navigation_results.json` |
| Golden 模型對藍圖（家具在範圍內、高度、植栽盆器在種植區、壁畫位置、窗不被擋、燈具、材質、貼圖） | PASS 177／177 | `validation/golden_results.json`（`scripts/validate_golden.py`） |
| GLB 匯出測試（兩層各自匯出再匯回，三角面一致、點／聚光燈一致） | PASS 2／2 | `validation/GLB_EXPORT_TEST.md` |

### C. 已知差異與限制

- 辦公「虎尾蘭」「橡膠樹」沒有 CC0 模型，暫以觀葉盆栽代替（D-21，待確認是否購買付費植栽）。
- GLB：面光源（辦公線型燈、櫃下燈、浴鏡燈，共 17 盞）不屬於 glTF 規格，未匯出；程序化材質（牆面漆凹凸、壁畫色塊）匯出後只剩底色；單層 GLB 約 45–47 MB，網頁版需再減面、降貼圖（Phase 4 以後處理）。
- 渲染的暖色調：住宅 3000K、辦公 3800K，室內圖用 AgX＋白平衡校正；若希望更白／更暖，請告知。
- 只有 Golden 兩層做了精細模型，其他樓層仍是 graybox 立面＋材質（符合 Phase 3 範圍）。

### D. 需要使用者決定

1. ~~是否批准 Gate B~~：已批准（2026-12-03）。
2. D-19 藍圖小修：隨 Gate B 一併批准。
3. D-21 是否要購買付費植栽資產以取得指定物種（需另行同意）。

## Phase 4 完成紀錄（無 Gate；供 Gate C 參考）

- Golden 驗證（五種樓層）301／301 PASS → `validation/golden_results.json`
- Phase 2 全套重跑（D-23 藍圖修正後）：幾何 110、淨寬 244、導航 317 全 PASS
- 動態樓層組裝（6 情境）71 PASS／0 FAIL／6 NOT TESTED → `validation/ASSEMBLY_TEST.md`
- 模組清單 → `blueprints/ModuleManifest.json`；組裝外觀 → `renders/phase4/`
- 影響已批准 Gate B 畫面的錯誤修正（會議椅方向、茶几尺寸）見 D-24，請使用者過目

## Gate C 驗收清單（Phase 5）— **已由使用者批准（2026-12-03）**

狀態：使用者於 2026-12-03 回覆「批准 Gate C」（驗收版本 commit 861500f）。可進入 Phase 6。

本機網頁：launch 設定 `ai-tower` → `http://localhost:8765/v3/index.html`。

- 第一次使用前，需先在背景 Blender 執行 `scripts/export_runtime.py`，產生 `web/v3/assets/`。
- 自動驗證：`validation/WEB_VIEWER_TEST.md`，46 PASS／0 FAIL；FPS 為 INCONCLUSIVE（測試窗格會降頻，請以實機 HUD 為準）。

| # | 規格 §50 驗證項目 | 怎麼看 | 自評 |
|---|---|---|---|
| 1 | 完整建築外觀 | 「整棟」：拖曳 360°，日間／夜間各看一次 | PASS |
| 2 | 各樓層正確呈現 | 右側樓層導航逐層點選：只顯示該層、天花板拿掉 | PASS |
| 3 | 智慧剖切 | 樓層模式旋轉相機：面向你的外牆降到 1.15 m，背側保留，轉動時不閃爍 | PASS |
| 4 | 牆體恢復 | 回「整棟」或進「第一人稱」：牆與天花板完整 | PASS |
| 5 | 360 度旋轉 | 整棟、樓層、房間模式都可 | PASS |
| 6 | 房間查看 | 樓層或俯視模式點房間：聚焦、邊框、面積卡片 | PASS |
| 7 | 攝影機切換 | 上方工具列 5 種模式平滑切換；跟隨 Agent 可跨樓層 | PASS |

已知限制見 `validation/WEB_VIEWER_TEST.md` §4。重點：

- 示範 Agent 不是真實資料。
- 剖切相機是窄視角透視，不是正交相機。
- 尚未部署到 GitHub Pages。

## 其他 Gate 驗收標準

見規格書 §50–§51、§45（Golden Floor 美術驗收）、§46（測試結果標準）。在對應 Phase 開始時展開為清單。
