# Phase 7 網頁即時 Agent 整合檢查

日期：2026-12-04。

對象：

- `web/v3/app.js`：新增資料來源「即時 Agent（同步後端）」。
- `web/v3/behavior.js`。
- `web/v3/ecosystem.js`。

規格與合約見 `specifications/AGENT_ECOSYSTEM_SPEC.md`。

## 驗證方式

1. 在本機啟動參考同步後端，資料夾放在 scratchpad：`node tools/tower_relay.mjs serve --port 8780 --public-read --data <暫存>`。
2. 用 `tools/tower_collector.py --once --days 30` 把這台電腦的真實 Claude Code 紀錄送進後端。只送 Metadata。
3. 用 headless Chrome 開 `index.html?shot=1&src=live&pick=working&t=90`。頁面透過 `/v1/stream`（SSE）取得狀態，模擬 90 秒後凍結並截圖。
4. 截圖存在 `renders/phase7/`。截圖含真實工作階段的雜湊 ID，不進 Git。

## 結果

| 項目 | 結果 | 證據／說明 |
|---|---|---|
| 網頁經 SSE 連上同步後端，取得生態狀態 | PASS | 左上「即時 Agent · 同步後端」面板顯示「已連線（即時）」與 Agent 統計 |
| 樓層由生態堆疊動態產生 | PASS | 共 6 層：1F、2F、P001、P002、FL-RES-001、RF。樓層導航隨之更新；情境選單在即時模式下隱藏 |
| 真實 Agent 以人物呈現，工作中坐在自己的座位 | PASS | `live_working.png`：本機正在執行的 Claude Code 工作階段（Claude Code 組長 BF8Q）坐在 4F P002 的固定座位 ANC.DSK.S1 |
| 狀態色環 | PASS | 綠＝工作、黃＝等待、藍灰＝閒置、深灰＝離線、紫＝未知 |
| 真實狀態與畫面行為分開顯示 | PASS | 卡片「真實狀態：工作中・使用工具 Bash」與「畫面行為……位置與動作為視覺模擬」分列；標示「真實 Agent」 |
| 卡片欄位（§29） | PASS | 最後事件時間、生命週期、Provider、裝置（雜湊）、組長／組員關係、本專案／目前專案與關係、座位（固定／臨時）、住處、外觀 ID |
| 已結束的 Agent 不顯示為工作中 | PASS | 另外兩個已結束的工作階段 realStatus = ended，行為是「已結束工作，離開大樓」 |
| Provider 支援聲明 | PASS | 面板列出「Claude Code：已驗證 · Codex：未支援 · Gemini：未支援」 |
| 沒有事件時不虛構人物 | PASS | 程式路徑：view.agents 為空時顯示「目前沒有 Agent 事件（不顯示任何虛構人物）」 |
| 檢視者 Token 輸入 | PASS（程式路徑） | 後端要求 Token 時，面板顯示輸入框；Token 只存在該瀏覽器的 localStorage，不寫入程式或 URL |
| 25 種外觀 | PASS | `looks_25.png`：APP-01～APP-25 並排，各有不同組合 |
| 測試模擬模式回歸 | PASS | `test_mode_regression.png`：測試角色坐在座位上，卡片仍標示「測試角色・非真實員工／Agent」 |
| 狀態變化、重新連線、樓層增減的完整流程 | PASS（headless） | 與網頁使用同一份 ecosystem.js、behavior.js、sim.js：`validation/ECOSYSTEM_TEST.md` 的 B、H、I 段 |
| 真實跨裝置（兩台實體電腦） | NOT TESTED | 使用者指示本階段不做（需要雲端後端） |
| 實機 FPS | INCONCLUSIVE | 同 Phase 6：測試窗格在背景時不渲染 |

## 已知限制

- 25 種外觀是程序化人形的「服裝色 × 膚色 × 身高 × 體型 × 髮型／髮色 × 配件（眼鏡、耳機、背包、領帶）× 裙裝」組合（`looks_25.png`，用 `index.html?shot=1&looks=1` 產生），25 種彼此不同；仍沒有臉部五官。依 §32，寫實角色資產另列階段，不阻塞本階段。
- GitHub Pages 是靜態網站，無法連到本機後端：瀏覽器會擋下 https 頁面連 http 本機的混合內容。跨裝置即時顯示要等雲端後端（須使用者同意）。
