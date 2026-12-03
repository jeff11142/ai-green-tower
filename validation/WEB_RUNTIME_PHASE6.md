# Phase 6 網頁 Runtime 整合檢查

日期：2026-12-04。對象：`web/v3/`（`app.js` 使用與 headless 測試相同的 `sim.js`）。
所有人物都是 **測試角色**（`TEST-01…`，卡片標示「測試角色 · 非真實員工／Agent」），不代表任何真實員工或 Agent 狀態（§43）。

## 驗證方式

- 內建瀏覽器窗格在背景時不執行 `requestAnimationFrame`，因此加入測試掛鉤 `app.advance(秒)`：同步推進模擬並重繪一次。
- 畫面證據改用 headless Chrome（SwiftShader）開 `index.html?shot=1&t=<秒>&pick=<姿勢或 ID>&d=&az=&el=&nav=1`：先模擬到找到指定狀態的人物，凍結模擬後截圖。
- 截圖存在 `renders/phase6/`（不進 Git，與 Phase 4 review 圖相同處理）。

## 結果

| 項目 | 結果 | 證據／說明 |
|---|---|---|
| 網頁載入 `nav.json` 並建立 Sim（S3，12 位測試角色） | PASS | `app.agents()` 回傳 12 人，kind = test |
| 網頁中執行 120 s 模擬（含電梯、樓梯、家具互動） | PASS | 12 次抵達；瀏覽器端每步檢查：穿牆 0、重疊 0；運算 0.53 s／120 s 模擬 |
| 電梯車廂跟隨 Runtime 高度 | PASS | `app.lifts()`：cabinY = z（例 A 32.28 m、B 1.26 m） |
| 電梯面板（狀態、樓層、載客、候梯人數） | PASS | 右下「電梯 Runtime」面板 |
| 門扇依 Runtime 開關 | PASS | 擺門以鉸鏈旋轉（模型為開啟 90° 建模，關閉 = ±90°）；玻璃拉門沿牆平移；電梯層門依車廂 door 值收合。`app.doors()` |
| 坐姿（工作座位） | PASS | `sit.png`：坐在椅上、面向桌面（修正錨點 rot 換算：yaw = 90° − rot） |
| 躺姿（住戶床） | PASS | `lie2.png`：頭在枕頭側 |
| 走樓梯（高度沿踏階連續） | PASS | `climb.png`：1F 大廳挑高樓梯上的角色 |
| 搭電梯（車廂內站立，面向門） | PASS | `ride.png` |
| 導航網格除錯層 | PASS | `nav.png`：綠＝可站（r 0.28／0.40）、橘＝門格、藍圈＝排隊位、彩線＝路徑 |
| 角色卡片（位置、行動、狀態、目的地、住處、資料來源）與跟隨 | PASS | 卡片標示「測試角色」；資料來源寫明 sim.js 測試行為模擬，真實事件於 Phase 7 接入 |
| 切換情境時樓層增減（保留人物） | PASS（headless） | `sim.setFloors` 以 stable id 對應樓層；被移除樓層上的人經 Spawn Point 回 1F（SPAWN 事件）。網頁同一路徑，見 RUNTIME_NAV_TEST |
| 實機 FPS | INCONCLUSIVE | 窗格背景時不渲染；請在實際裝置看右下 HUD |

## 已知限制

- 人物為程序化簡化人形（膠囊體＋擺動四肢），不是骨架動畫資產。
- 拉門無法拆出單一活動扇（GLB 中固定扇與活動扇是同一網格），以整組沿牆平移表示開啟。
- 躺下時身體位置以床的錨點為準，腳端未完全對齊床尾。
