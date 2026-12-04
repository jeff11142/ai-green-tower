# AI Green Tower V3.1 — Claude Session 開發入口

## 專案目標

精品垂直 AI 園區（Boutique Vertical AI Campus），由以下三部分組成：

- **建築模型**：18 × 14 m 小型大樓，樓層數隨專案數與員工數動態增減，用 Blender Python 腳本程序化建模。
- **網頁 3D 檢視**：在網頁上檢視這棟大樓。
- **AI Agent 工作狀態**：把 Agent 的真實工作狀態呈現在大樓中。

最高規格是 `specifications/AI_GREEN_TOWER_V3_MASTER_SPEC.md`，有衝突時以它為準。不要把整份規格書複製到這裡。

## 目前階段

**Phase 1–8 全部完成；V3.1 已部署到 GitHub Pages（2026-12-04）：https://jeff11142.github.io/ai-green-tower/v3/。** Gate A、B、C、D 均已由使用者批准。

- 再次部署（推送 `main`、建 Release、執行 Pages workflow）須使用者要求；程序見 `deploy/DEPLOY_V3.md`。
- 使用者說「繼續」不等於批准 Gate。
- 每個 Gate 只有使用者能批准，不得自行批准。

## 最高優先級規則（摘要，完整見規格書 §03、§58）

1. 人員動線優先；淨寬不足時移動隔間或家具，**不得**縮減住宅面積、樓梯尺寸或降低驗收標準。
2. 樓梯固定在最左側，兩部電梯固定在正中央並排。
   - 兩者每層上下對齊，座標只來自 `blueprints/VerticalCoreBlueprint.json`。
3. 室內不得有獨立柱。每層要有完整四面外牆、隔間、門洞與天花板。
4. 每層住宅 2 戶，每戶室內淨面積 ≥ 20 坪（66.12 m²）。
5. 單一資料來源（SSOT）是 `scripts/blueprint_v3.py`。
   - 它產生 `blueprints/*.json`；模型、圖面、驗證都只讀 JSON。
   - **改尺寸只改這個檔**，不要在建模或繪圖腳本裡寫死數字。
6. 測試結果只能是 PASS、FAIL、BLOCKED、NOT TESTED、INCONCLUSIVE。不得把未測說成通過。
7. 不得用 AI 生圖冒充 Blender 成果。付費資產或服務須先取得使用者同意。
8. Git 規則：
   - 未經使用者要求不得推送 `main` 或重新部署 GitHub Pages。
   - 不推送，除非使用者要求。
   - commit 使用 noreply 身分。
   - 不得放入使用者 email 或真實 Session 資料。
9. 一律用繁體中文（台灣用語）回覆使用者。

## 文件索引

| 檔案 | 內容 |
|---|---|
| `REQUIREMENTS.md` | 需求 ID |
| `DESIGN.md` | 建築與樓層設計 |
| `ARCHITECTURE.md` | 技術架構與資料流 |
| `DECISIONS.md` | 設計決策 |
| `PROGRESS.md` | 進度 |
| `ROADMAP.md` | 階段規劃 |
| `ACCEPTANCE.md` | Gate 驗收清單 |
| `HANDOFF.md` | 交接 |
| `AGENTS.md` | 分工與檔案所有權 |
| `specifications/` | 各子系統規格 |
| `validation/` | 稽核、差異、追溯矩陣、各驗證報告 |
| `drawings/INDEX.json` | 正式圖集索引 |

## 建置與測試命令

Blender 端在 Blender 5.3 內執行，透過 MCP 的 `execute_blender_code` 呼叫：

```python
exec(open(r"C:\video\素材\ai-office-building\scripts\<檔名>.py", encoding="utf-8").read(), {"__name__": "__main__"})
```

依序執行：

1. `python scripts/blueprint_v3.py`（系統 Python）
   - 產生 `blueprints/*.json`。
2. Blender：`build_architecture.py`
   - 建出整棟 graybox。
   - 存檔 `blender/master/ai_green_tower_v3_graybox.blend`。
3. Blender：`validate_geometry.py`、`validate_clearance.py`、`validate_navigation.py`
   - 輸出 `validation/*_results.json`。
   - 導航約需 20 秒。
4. Blender：`render_previews.py`
   - 先設定 `VIEWS = [...]` 與 `SAMPLES`。
   - 輸出到 `renders/phase2/`。
   - 單次 MCP 呼叫建議少於 180 秒。
5. `python scripts/generate_floor_plans.py`
   - 產生 `drawings/` 的 SVG 與 PNG（PNG 由 headless Chrome 轉檔）。
6. `python scripts/phase2_reports.py`
   - 產生 `validation/*.md` 報告。

Phase 3 Golden Floor（在上面全部 PASS 之後）：

7. `python scripts/fetch_golden_assets.py`（只在 `blender/assets/golden/` 不存在時需要）
8. Blender：`build_golden_floor.py` → `blender/master/ai_green_tower_v3_golden.blend`
9. Blender：`validate_golden.py` → `validation/golden_results.json`
10. 渲染：背景執行最快（每張 5–10 秒）：
    `blender.exe -b blender/master/ai_green_tower_v3_golden.blend --python scripts/render_golden_bg.py -- preview`（不列視角＝全部；`final` 為 4K／256 spp，可在後面列視角名稱）。
11. Blender：`export_golden_glb.py` → `exports/golden/*.glb`、`validation/GLB_EXPORT_TEST.md`

Phase 4（背景 Blender；`B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"`）：

12. `"$B" -b --python scripts/build_golden_floor.py`（五種樓層精細化；第 8 步同一支）
13. `"$B" -b blender/master/ai_green_tower_v3_golden.blend --python scripts/validate_golden.py`
14. `"$B" -b blender/master/ai_green_tower_v3_golden.blend --python scripts/build_modules.py` → `ai_green_tower_v3_modules.blend`、`exports/modules/*.glb`、`blueprints/ModuleManifest.json`
15. `"$B" -b blender/master/ai_green_tower_v3_modules.blend --python scripts/assemble_tower.py -- render` → `ai_green_tower_v3_assembled.blend`、`blueprints/assembly/`、`validation/ASSEMBLY_TEST.md`、`renders/phase4/`
16. （選用）`"$B" -b --factory-startup --python scripts/export_plant_preview.py` → `web/plants/`，用 launch 設定 `ai-tower` 開 `/plants/`

Phase 5（網頁）：

17. `"$B" -b blender/master/ai_green_tower_v3_modules.blend --python scripts/export_runtime.py` → `web/v3/assets/*.glb`（不進 Git）、`web/v3/data/runtime.json`
18. 用 launch 設定 `ai-tower` 開 `http://localhost:8765/v3/index.html`；測試掛鉤 `window.app`（只改視角，不改 Agent 狀態），驗證 → `validation/WEB_VIEWER_TEST.md`

Phase 6（導航與交通）：

19. `"$B" -b blender/master/ai_green_tower_v3_graybox.blend --python scripts/export_navgrid.py` → `web/v3/data/nav.json`（改格局後必跑）
20. `node scripts/test_runtime.mjs` → `validation/RUNTIME_NAV_TEST.md`／`.json`（靜態路徑、動態行為、1–50 人多人測試）
21. 網頁人物為 sim.js 驅動的「測試角色」；背景窗格用 `app.advance(秒)` 推進，截圖用 headless Chrome 開 `index.html?shot=1&t=60&pick=sit`（見 `validation/WEB_RUNTIME_PHASE6.md`）

Phase 7（Agent 生態與同步，詳見 `specifications/AGENT_ECOSYSTEM_SPEC.md`）：

22. `node scripts/test_ecosystem.mjs` → `validation/ECOSYSTEM_TEST.md`／`.json`（動態樓層、跨專案、住宅、座位、生命週期、隱私、後端合約、真實事件）
23. 本機即時：`node tools/tower_relay.mjs add-device <名稱>`（Token 只顯示一次）→ `node tools/tower_relay.mjs serve --public-read` → `python tools/tower_collector.py --relay http://127.0.0.1:8780 --token-file <檔>`；網頁左上資料來源切「即時 Agent」
24. 即時截圖：headless Chrome 開 `index.html?shot=1&src=live&pick=working&t=90`（見 `validation/WEB_LIVE_PHASE7.md`）

Phase 8（效能與部署，見 `validation/PERF_PHASE8.md`、`deploy/DEPLOY_V3.md`）：

25. 第 17 步 `export_runtime.py` 會同時產生屋頂植栽 `__LOD1`（減面 15%）
26. `node scripts/bench_web.mjs --label <名稱> [--quick]` → `validation/PERF_<名稱>.json`（真 GPU headless Chrome）
27. `node scripts/test_web.mjs [--url … --report …]` → `validation/WEB_REGRESSION_PHASE8.md`（網頁回歸，含合批）
28. `node scripts/build_pages.mjs [--serve]` → `dist/pages/`（不進 Git；`--serve` 在 `http://localhost:8790/ai-green-tower/` 模擬 Pages）。正式部署須使用者要求

輸出中文時，系統 Python 需要 `PYTHONIOENCODING=utf-8`，因為主控台是 GBK 編碼。

## Session 恢復流程

1. 讀 `HANDOFF.md`。
2. 讀 `PROGRESS.md`。
3. 讀 `ACCEPTANCE.md`，確認 Gate 狀態。
4. `git status`、`git log --oneline -5`。目前分支應為 `v3-boutique-campus`。
5. 用 `get_scene_info` 確認 Blender 開的是 `ai_green_tower_v3_graybox.blend`，若不是就重跑建置。
6. 只做目前 Phase 允許的工作。
