# Phase 5 網頁檢視驗證（Gate C 證據）

- 日期：2026-12-03
- 頁面：`web/v3/index.html`。本機開法：launch 設定 `ai-tower` → `http://localhost:8765/v3/index.html`
- v1 網站 `web/index.html` 與 `main` 分支未變動。
- 資產來源：`scripts/export_runtime.py`（背景 Blender，從 `ai_green_tower_v3_modules.blend` 輸出）
  - `web/v3/assets/*.glb`（不進 Git，需先執行腳本）
  - `web/v3/data/runtime.json`
- 測試方式：在內建瀏覽器（Chromium）中，以頁面的 `window.app` 測試掛鉤驅動。
  - 掛鉤只改變視角，不改變 Agent 狀態。
  - 結果標準依規格 §46。

## 1. Runtime 資產（§40）

| 模組 | Blender 原始 GLB | Runtime GLB | 說明 |
|---|---|---|---|
| LobbyModule | 36.6 MB | 7.74 MB | Draco、WebP |
| RecreationModule | 32.8 MB | 8.50 MB | 同上 |
| OfficeModule | 47.0 MB | 10.68 MB | 同上 |
| ResidentialModule | 44.7 MB | 10.81 MB | 同上 |
| RooftopModule | 251.5 MB | 12.35 MB | 另有 3 棵景觀樹 LOD：每棵約 9 萬面（原始 1.2–2.3 M 面） |
| 電梯車廂 ×2、機頂、底坑 | 1.6 MB | 0.27 MB | |
| **合計** | **412 MB** | **50.3 MB** | |

資產處理規則：

- **貼圖：** 一般 ≤ 1K；地板、牆面材質 ≤ 2K。
- **燈具：** 不匯出燈光物件，燈具清單寫入 `runtime.json`，供夜間模式使用。
- **物件：** 每面牆、門、家具都保留為獨立節點，不合併成單一 Mesh（§19、§25）。
  - 牆體 ID（`wall_id`、`wall_kind`、`category`）以 glTF extras 帶到網頁。
- **原始模型：** Blender 原始檔保留完整細節，不因 Runtime 而降低品質。

## 2. 功能驗證結果

| ID | 結果 | 說明 |
|---|---|---|
| EXT.ALL_FLOORS | PASS | 整棟模式 9 層全部顯示（情境 S3） |
| EXT.CEILINGS | PASS | 整棟模式天花板完整 |
| EXT.NO_CUT | PASS | 整棟模式外牆沒有任何剖切 |
| FLOOR.1F–RF.ISOLATED（9 項） | PASS ×9 | 點選樓層後只顯示該層，其他樓層隱藏；不是只放大整棟 |
| FLOOR.1F–RF.CEILING_HIDDEN（9 項） | PASS ×9 | 該層天花板與吸頂燈具隱藏（1F 6 件、2F 5 件、辦公／住宅各 4 件、RF 涼亭頂 1 件） |
| CUT.AZ0／90／180／270 | PASS ×4 | 相機轉到前、右、後、左，依序只剖切面向相機的外牆，降到 1.15 m；背側保留完整高度 |
| CUT.AZ*.NOT_ALL | PASS ×4 | 任一角度最多剖切 2 面，從不全部隱藏 |
| CUT.HYSTERESIS | PASS | 逐幀追蹤：右牆在 az ≥ 23° 才剖切、≤ 9° 才恢復；在 12°–22° 間來回擺動 9 次狀態不變，不會閃爍 |
| TOP.VIEW | PASS | 俯視：相機在樓板上方約 70 m（窄視角 16°），只顯示單層，房間標籤可點 |
| ROOM.FOCUS | PASS | 點「開放辦公區」進入房間模式：聚焦房間中心、加綠色邊框、顯示面積與用途 |
| ROOM.ROTATE | PASS | 房間模式可 360° 旋轉 |
| FP.WALLS_RESTORED | PASS | 第一人稱恢復全部牆體與天花板，所有樓層可見 |
| FP.EYE | PASS | 眼高 = 樓板 + 1.6 m（3F：12.40 m） |
| FP.LIFT | PASS | 在電梯廳按「上樓」：3F → 4F，電梯車廂跟著移動 |
| FP.STAIR | PASS | 在樓梯間按「下樓」：4F → 3F |
| FP.CLIMB_ONLY_AT_CORE | PASS | 在辦公區中間按「上樓」不會換樓層，會提示先走到樓梯或電梯廳 |
| FP.COLLISION | PASS | 朝外牆走 3 秒，停在 y = −6.25（牆內面 −6.75）；不受剖切狀態影響 |
| FOLLOW.CAMERA | PASS | 跟隨示範 Agent，能隨 Agent 跨樓層（搭電梯時自動切換顯示樓層） |
| NIGHT.ON | PASS | 夜間：暗色背景、月光、12 盞燈池依目前樓層的實際燈具位置配置 |
| AGENTS.CONTINUOUS | PASS | 連續切換整棟、樓層、俯視、房間、第一人稱、跟隨模式後，Agent 的路線進度只前進、不重設（§38） |
| SCN.S0／S3／S10 | PASS ×3 | 動態樓層：情境 S0 為 5 層、S3 為 9 層、S10 為 26 層，切換時重新組裝 |

**合計：46 PASS / 0 FAIL。**

第一輪自動測試另有 3 項 FAIL：

- `CUT.HYSTERESIS`、`FP.EYE`、`FP.LIFT`。
- 原因：瀏覽器窗格沒有焦點時只有約 6 fps，鏡頭轉場還沒結束，測試就讀了值。
- 處理：
  - 改成依實際時間計算轉場，測試也改成「等轉場結束再量」。
  - 重測後全部 PASS。

## 3. 效能（§40）

### 3.1 繪製量

瀏覽器為 Chromium，視窗 1024×768。

| 畫面 | Draw calls | 三角面 |
|---|---|---|
| 整棟 S3（High／Ultra） | 2,947 | 5.18 M |
| 整棟 S3（Low／Medium，遠距細節隱藏） | 988 | 2.04 M |
| 整棟 S10（Low／Medium／High） | 2,654 | 2.57 M |
| 整棟 S10（Ultra，全部細節） | 9,544 | 12.96 M |
| 樓層 1F／2F／3F／6F／RF | 168／195／282／449／313 | 0.38／0.14／0.51／0.38／1.80 M |
| 第一人稱 3F（全部樓層可見） | 300 | 0.96 M |

遠距樓層細節規則（整棟模式）：

- 家具、門、盆栽、地毯、踢腳板只在離相機一定距離內的樓層顯示。
- 距離門檻：Low 0 m、Medium 60 m、High 95 m、Ultra 無限。
- 屋頂景觀樹一律保留。

### 3.2 單層面數

單層三角面全部落在規格初始預算「單層 20 萬–60 萬面」內，唯一例外是 RF：

- RF 為 1.80 M，其中 3 棵景觀樹約 27 萬面，其餘來自花台植栽實例。
- 屋頂植栽需在 Phase 8 再做距離 LOD。

### 3.3 其他指標

| 指標 | 結果 | 說明 |
|---|---|---|
| 載入時間 | 1.1–1.4 s | 本機伺服器、已快取；50 MB 首次下載時間依網路而定 |
| JS Heap | 105–280 MB | Chromium `performance.memory` |
| GPU 記憶體 | 不可測量 | WebGL 未提供 |
| FPS | **INCONCLUSIVE** | 見下方說明 |

FPS 判定為 INCONCLUSIVE 的原因：

- 測試用的內建瀏覽器窗格會降頻，沒有焦點時只有約 6 fps，數據不代表實機。
- 窗格在畫面上時，HUD 讀到的值：
  - 樓層模式 67–92 fps。
  - 整棟 S3 約 70 fps。
- 請在實際裝置上看右下角 HUD 確認。

## 4. 已知限制

1. **樓層剖切相機：** 用窄視角（30°／俯視 16°）透視相機，接近等角，不是真正的正交相機。
2. **剖切斷面：** 用背面著色（深灰）表現牆厚，不是幾何封口。
   - 外牆以外的室內隔間不剖切，保留完整高度，以保留格局。
3. **第一人稱碰撞：** 用射線檢查牆、家具、外牆；門洞可通過。
   - 正式的 Collision Mesh、NavMesh 屬 Phase 6。
4. **示範 Agent：** 4 個示範 Agent 只在電梯廳、核心附近走固定路線並搭電梯，用來驗證跟隨攝影機。
   - 真實 Agent 事件屬 Phase 6–7；卡片上標示「示範」。
5. **夜間燈光：** 用 12 盞燈池近似。Blender 每層實際有 19–76 盞，Runtime 未逐盞重現。
6. **外部依賴：** three.js 0.170 與 Draco 解碼器從 unpkg CDN 載入，需要網路。
7. **GLB 不進 Git：** 新電腦需先跑 `export_runtime.py`（約 2 分鐘）。
8. **尚未部署：** 未部署到 GitHub Pages，正式版 `main` 沒有變動。部署屬 Gate C 之後的工作。
