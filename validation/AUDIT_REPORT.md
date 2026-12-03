# 現有專案問題稽核報告（Phase 1 Audit）

> 稽核日期：2026-12-03。對象：V3.1 開工前的 Repository、Blender 模型、建模腳本、GLB、網頁 Runtime、Agent Collector、部署。

## 1. Repository 與 Git

| 項目 | 狀態 |
|---|---|
| 遠端正式版 | `origin/main` = `fc70661`（GitHub Pages 部署中），已打標籤 `legacy-v1-deployed` |
| v2 未完成工作 | `e0fefc4`（整棟植栽推廣到一半中斷）已提交並打標籤 `legacy-v2-wip`；`b806bb3` 有 `checkpoint/pre-vegetation-column-free` |
| V3 開發分支 | `v3-boutique-campus`（自 v2 WIP 分出）。**未推送**；`main` 與 Pages 未更動 |
| 未提交修改 | 開工時沒有使用者未提交的修改被覆蓋（v2 中斷的工作先完整提交才分支） |
| 大型檔 | `blender/assets/`（植栽庫約 536 MB）已列入 `.gitignore`；`web/` 約 54 MB（v1/v2 GLB，已在歷史中） |

## 2. Blender 模型與建模腳本（v1／v2）

| 檔案 | 問題 |
|---|---|
| `blender/build_office.py` | 8 層 50 × 36 m 大型辦公樓，比例與 V3「精品小型」定位不符 |
| 外牆 | 立面只有 0.03 m 玻璃面板，**沒有實牆、沒有天花板**；只有後側核心牆是實體量體 |
| 核心筒 | 樓梯、電梯在 v2 雖逐層同位，但不是「最左側連續樓梯＋正中央雙電梯」 |
| 柱 | v1 有 52 支室內柱，v2 只有 F4 改無柱 |
| 住宅 | 無住宅樓層、無 20 坪雙戶 |
| 資料來源 | 尺寸常數散在 `build_office.py`、`interior.py`、`campus_v2.py`，沒有單一藍圖 |

## 3. 「只看得到後方牆體」的根因

結論：**來源是建模，不是匯出或 Runtime。**

- `blender/build_office.py` 的立面只建 0.03 m 厚的透明玻璃板，前、左、右三面沒有任何不透明牆量體，各層也沒有天花板。
- 唯一的實體垂直量體是後側核心牆，所以任何視角都只看得到後方牆。
- 匯出後玻璃仍是透明材質，網頁看起來就像沒有牆。
- Runtime（`web/index.html`）只做顯示，沒有刪牆或剖切邏輯，與此問題無關。
- 修正方式（V3）：外牆為 0.25 m 實牆，窗戶為開口加玻璃，每層都有天花板，並以 `validate_geometry.py` 的 `ENV.*` 檢查四面外牆實牆面積（31 項 PASS）。

## 4. GLB 與網頁 Runtime

- `web/tower.glb`、`tower.gltf.json`：v1 整棟單一 GLB，沒有分樓層模組，不支援動態樓層。
- `web/index.html`：Three.js 檢視器，有人物（`people.json`）與簡單電梯動畫，但沒有 NavMesh、沒有碰撞、人物會穿牆。電梯動畫與樓梯不連動。
- 沒有 Smart Cutaway，沒有牆體智慧顯示。
- V3 在 Phase 5 重寫，本階段**不碰**網頁與部署。

## 5. Agent Collector

- `tools/ai_monitor.py`：本機執行，只讀 Claude Code 工作階段，沒有其他 AI Provider。
- 沒有跨裝置同步與後端。
- 公開 repo 不得放真實 Session 資料（現況符合）。
- 跨 Provider 與跨裝置屬 Phase 7（跨裝置同步）與 Phase 8（正式部署），本階段不動。

## 6. 開發環境

| 項目 | 狀態 |
|---|---|
| 平台 | Windows 11、RTX 4070 ×2。規格書假設 Mac M4，實際不同，不影響 Phase 2 |
| Blender | 5.3，透過 MCP 控制；Cycles GPU 可用；內建 numpy |
| 系統 Python | 3.12，**沒有** numpy／shapely／PIL／pytest；未經同意不安裝套件 |
| 繪圖 | SVG 由純 Python 產生，PNG 以 headless Chrome 轉檔（Edge headless 不輸出檔案） |
| Recast NavMesh、Playwright | 未安裝 → Phase 2 以自寫柵格導航驗證；NavMesh 屬 Phase 6 |

## 7. 結論

舊版無法透過修補達到 V3.1：比例、核心位置、住宅、無柱、單一資料來源都要重建。

因此 V3 從新的藍圖 SSOT（`scripts/blueprint_v3.py`）重新建置。舊模型、舊網頁與部署以標籤保留，不刪除。
