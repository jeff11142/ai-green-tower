# Phase 8 效能最佳化與回歸報告

日期：2026-12-04。對應規格 §40、§50（Phase 8）。

## 測量方式

- 命令：`node scripts/bench_web.mjs --label <名稱>`，結果寫入 `validation/PERF_<名稱>.json`。
- 瀏覽器：Chrome headless，透過 DevTools Protocol 控制，使用真實 GPU（NVIDIA GeForce RTX 4070，ANGLE D3D11）。視窗 1600×900，關閉快取。
- 情境：S10（10 專案、25 員工、26 層），也就是最大的情境。
- FPS：用 requestAnimationFrame 計 4 秒。瀏覽器把 rAF 限制在約 67 fps，所以「67 fps」代表已達上限，不是真正的最高值。
- 前後對照：
  - `PERF_before.json`：Phase 7 程式碼。
  - `PERF_after.json`：Phase 8。

## 1. 做了什麼

| 項目 | 做法 | 檔案 |
|---|---|---|
| 遠距樓層合批 | 整棟模式下，離相機遠的樓層把靜態、非細節網格依材質合併。每個模組每種材質只用一個 InstancedMesh，畫出所有同模組的遠距樓層。近的樓層保留完整物件（家具、門、Smart Cutaway 用的 ID）。單層、俯視、房間、跟隨、第一人稱模式都不使用合批。幾何只重新打包，沒有簡化（§40：不得為面數降低模型品質）。`?nobatch` 可關閉，用來做 A/B 比對 | `web/v3/app.js` |
| 屋頂植栽 LOD | `export_runtime.py` 為超過 4,000 面的植栽產生 `__LOD1`（減面到 15%）。網頁組成 THREE.LOD，切換距離 90 m。40 m 試過，樹冠會明顯變稀，所以放寬到 90 m | `scripts/export_runtime.py`、`app.js` |
| Ultra 細節距離 | Ultra 原本是「全部樓層都顯示細節」（無限距離），26 層時只有 15 fps。改成 140 m | `app.js` |
| 首張畫面卡頓 | 載入畫面期間先做著色器編譯（`compileAsync`）、上傳貼圖（`initTexture`）和一次預熱渲染。這段工作從「看得到畫面後卡 1.4 s」搬進載入畫面 | `app.js` |
| 貼圖壓縮 | 沿用 Phase 5：貼圖為 WebP、網格為 Draco | — |
| KTX2／Basis、meshopt | **未做**：本機沒有 toolchain（toktx、gltfpack），也不能未經同意下載執行檔 | — |

## 2. 結果

### 2.1 FPS 與繪製量（整棟模式，S10）

| 畫質 | 之前 FPS | 之後 FPS | 之前 Draw calls | 之後 Draw calls | 之前三角面 | 之後三角面 |
|---|---|---|---|---|---|---|
| Low | 44.9 | 67.3（上限） | 2,654 | 237 | 2.57 M | 2.29 M |
| Medium | 45.2 | 67.0（上限） | 2,654 | 237 | 2.57 M | 2.29 M |
| High | 37.8 | 67.0（上限） | 2,654 | 237 | 2.57 M | 2.29 M |
| Ultra | **15.6** | 67.0（上限） | 9,544 | 237 | 12.96 M | 2.29 M |

p95 frame time：之前 30.1 ms（Ultra 75.1 ms），之後全部 15.1 ms。

- 樓層模式（3F）與跟隨模式，前後都在 67 fps 上限。
- 在預設的整棟鏡頭距離下，S10 的 26 層都在 140 m 以外，所以 Ultra 也全部使用合批。拉近鏡頭時，近的樓層會換回完整細節。回歸測試 `EXT.MIXED_NEAR_FAR`：鏡頭距中心 40 m 時，21 層完整、5 層合批。

### 2.2 合批的畫面差異

同一個 Low 整棟畫面，比較合批開與關：

- 1,275,120 像素中有 1,729 像素不同（0.136%）。
- Draw calls 從 2,654 降到 237。
- 截圖：`renders/phase8/exterior_batch.png`、`exterior_nobatch.png`（不進 Git）。

### 2.3 載入時間（本機伺服器，關閉快取）

| 指標 | 之前 | 之後 |
|---|---|---|
| 開頁到可操作（wall） | 8.8 s | 5.9 s（Pages 子路徑模擬：5.7 s） |
| 首張看得到的畫面渲染 | 約 1,386 ms（卡頓） | 32 ms |
| 下載量 | 51.8 MB | 53.6 MB（多了植栽 LOD1，約 1.9 MB） |

之後版本的時間軸：

| 階段 | 時間 |
|---|---|
| GLB 載入完成 | 1.27 s |
| 組裝完成 | 1.38 s |
| 貼圖上傳完成 | 3.45 s |
| 著色器編譯完成 | 4.91 s |
| 第一張畫面 | 4.95 s |

### 2.4 人數與效能（S10 1F 樓層模式，High）

| 人數 | 0 | 12 | 25 | 50 | 100 |
|---|---|---|---|---|---|
| FPS | 66.8 | 67.1 | 67.3 | 67.7 | 67.8 |
| 模擬加渲染 1 秒的耗時 | 3.4 ms | 3.8 ms | 9.4 ms | 18.4 ms | 64.2 ms |

- 100 人時，模擬每秒耗時約 64 ms，約占每幀預算的 6%，FPS 仍在上限。

### 2.5 記憶體

| 指標 | 結果 |
|---|---|
| JS Heap | 之前 135–233 MB，之後 192–222 MB（合批幾何常駐，約多 30–50 MB） |
| GPU 記憶體 | **不可測量**：WebGL 未提供 |

## 3. 回歸

| 測試 | 結果 |
|---|---|
| `node scripts/test_runtime.mjs`（導航、電梯、樓梯、1–50 人） | 全 PASS（`RUNTIME_NAV_TEST.md`） |
| `node scripts/test_ecosystem.mjs` | 85 PASS／0 FAIL／1 NOT TESTED（真實跨裝置，使用者指示暫不做） |
| `node scripts/test_web.mjs`（新） | 35 PASS／0 FAIL（`WEB_REGRESSION_PHASE8.md`） |
| 同一測試跑在部署包（Pages 子路徑） | 35 PASS／0 FAIL（`WEB_REGRESSION_PAGES_LOCAL.md`） |
| 同一測試跑在正式網址 https://jeff11142.github.io/ai-green-tower/v3/（2026-12-04 部署後） | 35 PASS／0 FAIL（`WEB_REGRESSION_PAGES.md`）；正式網址冷載入 9.5 s、傳輸 49 MB（gzip），只代表這台電腦的網路（`PERF_pages_live.json`） |
| Blender `validate_geometry` 110／`validate_clearance` 244／`validate_navigation` 317 | PASS（2026-12-04 重跑）。Phase 8 沒有改藍圖或建模幾何，只改 GLB 匯出（加 LOD1） |

`test_web.mjs` 檢查以下項目：

- 整棟模式：每層只出現一次（完整或合批）、天花板、不剖切。
- 近遠混合。
- 6 個樓層的隔離：只顯示該層、沒有合批、天花板隱藏。
- 四個方向的剖切：1–2 面。
- 俯視、跟隨、第一人稱：全部樓層恢復。
- 回到整棟模式後合批重新啟用。
- 夜間、植栽 LOD、測試角色標示、沒有 console 錯誤。
- 情境 S0／S3／S10 為 5／9／26 層。

## 4. 未測或無法測量

| 項目 | 狀態 | 說明 |
|---|---|---|
| GPU 記憶體 | 不可測量 | WebGL 未提供 |
| 行動裝置與低階 GPU 的 FPS | NOT TESTED | 只有 RTX 4070 這台電腦。行動裝置預設 Medium |
| 超過 67 fps 的真實上限 | INCONCLUSIVE | rAF 被限制在顯示更新率 |
