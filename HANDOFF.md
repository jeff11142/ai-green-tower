# HANDOFF — 給下一個 Claude Session

## 現在在哪

- **Phase 8 完成，V3.1 已部署到 GitHub Pages（2026-12-04）：https://jeff11142.github.io/ai-green-tower/v3/。** Gate D 已由使用者批准。
  - `main` 現在＝V3 分支（v1 頁面仍在網站根目錄）。Pages workflow 只能手動觸發（Actions →「Deploy to GitHub Pages」），GLB 來自 Release `v3-assets-v3.1-phase8`。改模型後：重跑 export_runtime → `build_pages.mjs` → 建新 Release → 改 workflow 的 `ASSET_TAG` → 手動部署 → `test_web.mjs --url <正式網址>`。推送與部署仍須使用者要求。
  - 報告：`validation/PERF_PHASE8.md`；部署程序與還原：`deploy/DEPLOY_V3.md`（實際使用的 workflow 是 `.github/workflows/pages.yml`）。
  - 效能：`node scripts/bench_web.mjs --label X`（需 ai-tower 伺服器在 8765）；回歸：`node scripts/test_web.mjs`；部署包：`node scripts/build_pages.mjs [--serve]`。
  - 網頁合批：`app.js` 的 `makeBatchParts`／`buildBatches`／`setBatch`／`flushBatches`；`?nobatch` 關閉做 A/B。改模組或細節規則（`isDetailRoot`）後要重跑 `test_web.mjs`。
- **Phase 7 動態 Agent 生態完成（2026-12-04），Gate D 已批准。**
  - 規格與使用方式：`specifications/AGENT_ECOSYSTEM_SPEC.md`。測試：`node scripts/test_ecosystem.mjs`（約 1 分鐘，會用 port 8791 起暫時的後端）。
  - 生態邏輯只有一份 `web/v3/ecosystem.js`（後端、網頁、測試共用）；人物行為對應在 `web/v3/behavior.js`。
  - 後端資料在 `~/.ai-green-tower-relay/`、Collector 設定在 `~/.ai-green-tower-collector/`，都不在 repo。不要把這兩處或真實截圖加入 Git。
  - 雲端後端（Supabase 等）尚未建立：使用者選擇先做本機參考後端；建立任何雲端服務前要先問使用者。
- **Phase 6 人物導航與交通系統完成（2026-12-04，無 Gate）。**
  - 導航資料：`scripts/export_navgrid.py`（背景 Blender 開 graybox）→ `web/v3/data/nav.json`；改格局後要重跑。
  - Runtime：`web/v3/sim.js`（純 ES module，Node 與網頁共用）。測試：`node scripts/test_runtime.mjs`（約 30 秒）→ `validation/RUNTIME_NAV_TEST.md`。
  - 網頁人物全是「測試角色」，Phase 7 接真實事件時要替換 `lifeTask` 的隨機行程，不得把測試角色當真實員工顯示。
  - 內建瀏覽器窗格在背景時完全不跑 rAF：用 `app.advance(秒)` 推進，或用 headless Chrome 開 `index.html?shot=1&...` 截圖（見 WEB_RUNTIME_PHASE6.md）。
- **Phase 5 網頁完成，Gate C 已由使用者批准（2026-12-03，commit 861500f）。** 網頁在 `web/v3/`；第一次需先跑 `scripts/export_runtime.py`（背景 Blender，約 2 分鐘）產生 `web/v3/assets/*.glb`。用 launch 設定 `ai-tower` 開 `/v3/`。內建瀏覽器窗格沒有焦點時會降頻到約 6 fps，自動測試要等 `app.busy()` 為 false 再讀值。Gate 狀態以 `ACCEPTANCE.md` 為準。
- **Phase 4 全棟精細建模完成（2026-12-03）。**
  - 精細範圍：五種樓層各一代表層（`GOLDEN` 清單在 `build_golden_floor.py`）；其餘樓層由 `build_modules.py` 的模組 + `assemble_tower.py` 組裝。
  - 背景 Blender 即可跑完整條：建置約 20 秒、驗證約 30 秒、模組約 3.5 分、組裝＋6 張外觀約 2 分。
  - 使用者若對美術提出修改：家具外觀改 `scripts/golden_furniture.py`、材質改 `scripts/golden_lib.py`、燈光／擺設改 `scripts/build_golden_floor.py`；位置與尺寸仍只改 `scripts/blueprint_v3.py`。
  - 改完依 `CLAUDE.md` 步驟 1–11 重跑，`validate_golden.py` 全 PASS 再重算圖。
- 使用者若要求修改格局：
  1. 只改 `scripts/blueprint_v3.py`。
  2. 依 `CLAUDE.md` 的命令順序重跑全套（藍圖 → 建置 → 三支驗證 → 渲染 → 圖集 → 報告）。
  3. 全部 PASS 後才 commit。

## 環境

- Windows 11；工作目錄 `C:\video\素材\ai-office-building`。
- Git 分支 `v3-boutique-campus`。不要推送；`main` 是線上正式版。
- Blender 5.3 透過 MCP 控制。Phase 3 場景為 `blender/master/ai_green_tower_v3_golden.blend`（不在 Git，用 `build_golden_floor.py` 重建；需先有 `blender/assets/golden/`）。
- 大量渲染用背景 Blender（`blender.exe -b`），GPU OptiX 每張 Preview 約 5–10 秒；MCP 內的互動 Blender 算同一張要 45–75 秒。
- 系統 Python 3.12，沒有 numpy、PIL。輸出中文要加 `PYTHONIOENCODING=utf-8`。
- PNG 轉檔用 Chrome headless（`generate_floor_plans.py` 已內建）。
- commit 身分（不得使用使用者的真實 email）：

  ```
  git -c user.name=jeff11142 -c user.email=22297200+jeff11142@users.noreply.github.com commit
  ```

## 關鍵事實（不要重新推導）

- 核心座標：見 `blueprints/VerticalCoreBlueprint.json`。
  - 樓梯室內 x −8.75…−5.35。
  - 電梯 A／B 井道 x −3.0…−0.2／0.2…3.0。
  - 電梯廳 y 0.55…3.55。
- 樓高 6.0／4.8／4.5／4.2 m。辦公 4.5 m 尚待使用者確認（D-02）。
- 驗證方法與限制：見 `ARCHITECTURE.md`、`validation/PHASE2_VALIDATION_REPORT.md`。
- 大型家具錨點的接近距離規則：見 D-08。
- 梯井用玻璃欄杆，不做全高牆（D-05）。改回全高牆會讓 1F 平台淨高只剩 1.5 m。
- 渲染：
  - `render_previews.run([...], samples)`，單次 MCP 呼叫少於 180 秒，大約 4–5 張 × 40 samples。
  - 剖面圖自動切換成 Workbench。
- v2 寫實植栽庫：`blender/assets/vegetation_library.blend`（536 MB，不在 Git），用 `blender/vegetation_library.py` 重建。Phase 3 可沿用。

## 不要做

- （已解除）Gate A 批准前不得開始精細建模、正式家具、大量植栽、正式材質燈光、人物動畫、電梯 Runtime、後端重構、Pages 部署。
- 不要修改驗證門檻來讓測試通過。
- 不要把 `blender/assets/` 或任何真實 Session 資料加入 Git。
