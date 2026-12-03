# AI Green Tower — 給 AI 代理的工作守則

這份守則寫給在本專案工作的 AI 代理（Claude Code、Codex 等）。`AGENTS.md` 內容相同，指向本檔。

## 專案是什麼

- 程序化生成的 8 層 AI 綠建築辦公大樓（Blender 5.x Python 腳本）。
- 一個網頁 3D 檢視器（`web/`，GitHub Pages）。
- AI 工作狀態監看（`tools/ai_monitor.py`）。

## 目前階段：Campus Architecture v2 — 第一階段（待使用者驗收）

- **已完成：** 寫實植栽樣板，以及 F4 無柱標準層。全棟結構已無柱化（52 支室內柱全數取消）。
- **未完成：** F4 以外樓層的植栽置換、平面細修，以及網頁模型重新匯出（`EXPORT_WEB=False`）。
- **規則：** 使用者驗收通過前，**不得**把同一套規範套用到整棟（規格書 E4）。

## 鐵則

1. **不得偷偷降級。**
   - 寫實資產取得失敗時，標記 BLOCKED，記入 `blueprints/_build_records.json` 的 `blocked` 與 `blueprints/VegetationManifest.json`，並告知使用者。
   - 不得用球體、圓柱或程序化幾何冒充。
2. **付費資產或外掛**：先提供費用、授權與理由，等使用者同意後才能購買或安裝。
3. **不得用改變相機角度的方式遮住柱子。** 室內柱數量以 `blender/validate_v2.py` 的幾何偵測為準，必須為 0。
4. **不得以縮小房間、降低樓高或改變用途的方式通過驗證。** 淨寬不足時移動隔間或家具，並重新驗證。
5. **核心筒 CORE、樓梯、電梯、設備管道在每一層位置都相同**（常數在 `blender/campus_v2.py`）。
6. 所有第三方資產都要記錄來源與授權（`validation/ASSET_LICENSE_REPORT.md`）。
7. **隱私：**
   - 公開 repo 不得包含使用者的電子郵件或真實 Claude Code 工作階段資料。
   - commit 使用 noreply 身分。

## 建置流程（在 Blender 內，透過 MCP 執行）

1. `blender/vegetation_library.py`：從 Poly Haven 匯入的資產建立 `blender/assets/vegetation_library.blend`。
   - 這個檔案不進 Git，約 536 MB。
2. `blender/build_office.py`：建出整棟大樓，並儲存 `blender/ai_green_tower.blend`。
   - 會依序 exec `interior.py` 與 `campus_v2.py`。
   - 會寫出 `blueprints/_build_records.json`。
3. `blender/validate_v2.py`：產生 `validation/phase1_validation.json` 與動線分析圖。
4. `blender/floor_views.py`、`blender/structure_views.py`、`blender/vegetation_samples.py`：產生 Cycles 渲染，輸出到 `renders/phase1/`。
5. `python tools/phase1_reports.py`：產生藍圖 JSON 與 `validation/*.md` 報告（純 Python，不需 Blender）。

## 規格

- `specifications/VEGETATION_ASSET_SPEC.md`
- `specifications/COLUMN_FREE_ARCHITECTURE_SPEC.md`
