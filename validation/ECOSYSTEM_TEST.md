# Phase 7 動態 Agent 生態測試

產生：2026-12-04T15:53（`node scripts/test_ecosystem.mjs`）

結果：**85 PASS／0 FAIL／0 BLOCKED**

合成事件一律使用 `fx-` 開頭的測試裝置；真實事件（J）只記錄數量，不記錄任何 Session ID、標題、Prompt 或路徑。

## A 樓層堆疊規則（與 blueprint_v3.floor_stack 一致）

| ID | 結果 | 說明 |
|---|---|---|
| A.S0_empty | PASS | 5 層，RF z 19.5 m |
| A.S10_10p_25e | PASS | 26 層，RF z 110.4 m |
| A.S1_1p_1e | PASS | 5 層，RF z 19.5 m |
| A.S2_2p_4e | PASS | 7 層，RF z 28.2 m |
| A.S3_3p_5e | PASS | 9 層，RF z 36.9 m |
| A.S5_5p_10e | PASS | 13 層，RF z 54.3 m |

## B 動態樓層（§44，含移動中人物）

| ID | 結果 | 說明 |
|---|---|---|
| B.0p0e | PASS | 5 層（辦公 1、住宅 1）；Agent 0、已分配住宅 0 |
| B.1p1e | PASS | 5 層（辦公 1、住宅 1）；Agent 1、已分配住宅 1 |
| B.2p4e | PASS | 7 層（辦公 2、住宅 2）；Agent 4、已分配住宅 4 |
| B.3p5e | PASS | 8 層（辦公 2、住宅 3）；Agent 5、已分配住宅 5 |
| B.5p10e | PASS | 13 層（辦公 5、住宅 5）；Agent 10、已分配住宅 10 |
| B.10p25e | PASS | 26 層（辦公 10、住宅 13）；Agent 25、已分配住宅 25 |
| B.3p5e | PASS | 8 層（辦公 2、住宅 3）；Agent 5、已分配住宅 5 |
| B.1p1e | PASS | 5 層（辦公 1、住宅 1）；Agent 1、已分配住宅 1 |
| B.0p0e | PASS | 5 層（辦公 1、住宅 1）；Agent 0、已分配住宅 0 |
| B.people | PASS | 切換樓層當下有 14 人在電梯／樓梯上；全程每步違規 0 |
| B.core | PASS | 各樓層類型的電梯 A／B 入口座標相同（[-1.6,3.3] [1.6,3.3]）；樓梯平面位置由 Phase 2／4 驗證固定 |

## C 跨專案工作（§30）

| ID | 結果 | 說明 |
|---|---|---|
| C.blip | PASS | 單次讀取其他專案：目前專案仍為 P001，記為短暫事件 1 次，未搭電梯 |
| C.visit | PASS | 持續 95 s → 前往 P002（visit），使用訪客座位 FL-OFF-P002/ANC.DSK.V1；原固定座位保留 FL-OFF-P001/ANC.DSK.N1 |
| C.keep | PASS | 身分、外觀、Provider、裝置、組長關係、原專案、原座位、住宅皆不變 |
| C.deskReserved | PASS | 外出時原座位狀態為 Reserved（不給他人） |
| C.assignment | PASS | 拜訪超過 30 分鐘 → assignment |
| C.return | PASS | 回到本專案，訪客座位 FL-OFF-P002/ANC.DSK.V1 已釋放 |
| C.merge | PASS | 10 分鐘內 30 次交替事件 → 實際搬移 0 次（合併短時間重複事件） |
| C.collab | PASS | 事件標示協作 → collaboration |
| C.subagent | PASS | 組員隨組長到 P002 工作：原屬 P001、關係 collaboration、parent 正確 |
| C.permanent | PASS | 明確轉調 → 本專案 P002、新固定座位 FL-OFF-P002/ANC.DSK.S1、住宅不變 FL-RES-001-B |
| C.unknown | PASS | 沒有專案資訊 → 保持 Unknown（unknown），在 1F 臨時工作區，不虛構樓層 |
| C.single | PASS | 4 個身分 → 4 個人物，無重複實例 |

## D 住宅分配（§31）

| ID | 結果 | 說明 |
|---|---|---|
| D.subagentChurn | PASS | 200 個短暫組員建立／結束 → 住宅 1 戶、住宅層 1 層（不反覆增減） |
| D.short | PASS | 存在不到 5 分鐘的工作階段不分配住宅 |
| D.refresh | PASS | 儲存／重新載入（網頁重新整理、後端重啟）後住宅與座位完全相同 |
| D.collectorRestart | PASS | Collector 重啟（新 epoch）→ 同一身分、住宅 FL-RES-001-A；舊 epoch 的遲到事件被視為過期 |
| D.offline | PASS | 裝置 2 分鐘無心跳 → TemporarilyOffline/unknown；2 小時 → Disconnected/offline；住宅保留 FL-RES-001-A |
| D.idle | PASS | 閒置 3 天 → Idle，住宅保留 |
| D.ended | PASS | 已結束 6.96 天仍保留 FL-RES-001-B；滿 7 天封存後釋放 |
| D.hold | PASS | 設定保留（hold）的員工封存後住宅仍保留 |
| D.reuse | PASS | 新員工取得最低的空戶 FL-RES-001-B（回收的容量被重用） |
| D.officeAdd | PASS | 辦公層 1 → 5；住宅層 Stable ID 與分配不變（FL-RES-001,FL-RES-002） |
| D.release | PASS | 明確釋放後立即回收，且不再自動重新分配 |
| D.noCompaction | PASS | 5 戶 → 3 層；釋放 2 樓層的一戶仍 3 層（其他人不搬家）；頂層清空後 2 層 |

## E 座位管理（§32）

| ID | 結果 | 說明 |
|---|---|---|
| E.assign | PASS | 8 位組長：6 個固定座位（前兩位在主管座位）、2 位使用臨時／共用座位 |
| E.unique | PASS | 8 個使用中座位，每位 Agent 只占一個、每個座位只一人 |
| E.visitor | PASS | 跨專案訪客優先使用訪客座位：visitor、visitor、shared、shared |
| E.noSeat | PASS | 18 人在同一層工作、座位 13 個：5 人座位不足，仍顯示人物（站立工作） |
| E.release | PASS | 組員任務結束 → 臨時座位 （當時已滿） 釋放 |
| E.idleReserved | PASS | 閒置去生活模擬時，固定座位顯示 Reserved |
| E.states | PASS | 座位狀態：使用中 12、保留 5、空位 9 |

## F 生命週期、Offline 與 Unknown

| ID | 結果 | 說明 |
|---|---|---|
| F.lifecycle | PASS | New → Active → Idle → Active |
| F.dormant | PASS | 工作階段 6 小時無活動（Collector 報 offline）→ 暫時離線 |
| F.dedupOrder | PASS | 同一事件送兩次只套用一次；序號較舊的事件不覆蓋較新的狀態 |
| F.future | PASS | 裝置時鐘超前的事件時間被限制為後端時間 |
| F.unknown | PASS | 工作中的 Agent 裝置失聯 200 s → unknown/TemporarilyOffline；20 分鐘 → offline/Disconnected（不再宣稱工作中） |
| F.ended | PASS | 已結束 → realStatus ended，人物離開，不顯示為工作中 |
| F.archived | PASS | 封存後不再出現在大樓中 |

## G 隱私：只同步 Metadata（§37）

| ID | 結果 | 說明 |
|---|---|---|
| G.drop | PASS | 白名單外欄位被丟棄：prompt、file、token、cost |
| G.reject | PASS | 路徑、含空白的 ID、非法工具名、未知狀態等 7/7 種皆拒收 |
| G.view | PASS | 網頁看到的只有雜湊後的 Agent／裝置 ID，不含原始 Session／裝置 ID |
| G.collector | PASS | Collector 不讀取 Prompt／標題送出；路徑只以加鹽雜湊形式成為專案鍵 |
| G.providers | PASS | Codex、Gemini 標示為「尚未取得真實事件來源」，不宣稱可監控 |

## H 真實工作與生活模擬分離（§36）

| ID | 結果 | 說明 |
|---|---|---|
| H.life | PASS | 6/6 位閒置 Agent 的行為標示「生活模擬：」 |
| H.immediate | PASS | 移動中（walk）收到工作事件：真實狀態同一刻變為 working，行為立即重新規劃到 FL-OFF-P001/ANC.DSK.N1 |
| H.desk | PASS | 人物抵達自己的座位並坐下（interact，ANC.DSK.N1） |
| H.ended | PASS | 結束後行為：「已結束工作，離開大樓」 |
| H.violations | PASS | 全程每步違規 0 |

## I 本機參考同步後端（tower_relay.mjs）

| ID | 結果 | 說明 |
|---|---|---|
| I.tokenHash | PASS | Token 只以 SHA-256 雜湊保存；資料夾在 repo 之外 |
| I.auth | PASS | 無 Token 401、檢視者 Token 寫入 401、未授權讀取 401 |
| I.ingest | PASS | 裝置 Token 寫入：2 筆接受 |
| I.realtime | PASS | SSE 即時推播 6 ms 後收到新狀態 |
| I.binding | PASS | A 裝置的 Token 不能冒充 B 裝置送事件 |
| I.dedup | PASS | 重送同一事件 → 計為重複，不重複套用 |
| I.order | PASS | 序號 9 在 10 之後才到 → 不覆蓋（status 維持 waiting） |
| I.sameRepo | PASS | 裝置 A、B 的同一 repo → 同一專案樓層；B 的本機資料夾鍵另成一個專案（共 2 個） |
| I.mapping | PASS | Project Mapping：把 P002 的本機鍵對應到 P001 → 合併為同一樓層 |
| I.heartbeat | PASS | 裝置 A 停止心跳：6 分鐘後其 Agent 為 unknown，26 分鐘後裝置 offline（offline、offline） |
| I.reconnect | PASS | 重新連線：帶最新 Last-Event-ID（15）不重送；帶舊 ID 立即補上目前狀態（15） |
| I.persist | PASS | 後端重啟：Agent、住宅、座位、專案完全相同；重啟前的事件 ID 仍被去重 |
| I.revoke | PASS | 撤銷裝置 Token 後寫入 → 401 |
| I.cors | PASS | CORS 只允許設定的網頁來源 |
| I.noSecret | PASS | 前端程式碼不含任何 Token |

## J Collector 與真實 Claude Code 事件（只記錄數量）

| ID | 結果 | 說明 |
|---|---|---|
| J.httpsOnly | PASS | 非本機後端使用 http → Collector 拒絕啟動（雲端必須 HTTPS） |
| J.spool | PASS | 後端無法連線 → 2 筆事件暫存於本機 |
| J.resend | PASS | 重新連線後補送完畢（剩 0 筆） |
| J.realEvents | PASS | 本機 Claude Code 紀錄 → 後端：1 個工作階段、0 個子代理；其中 1 個為 working（含正在執行本測試的工作階段） |
| J.metadataOnly | PASS | 後端事件紀錄中沒有 Prompt、路徑或使用者資料夾 |
| J.crossDevice | NOT TESTED | 真實跨裝置（公司 Mac ＋ 家中 Windows）：使用者 2026-12-04 指示本階段不做（需要雲端後端）；同一合約已用兩個模擬裝置驗證（I.sameRepo、I.mapping） |
