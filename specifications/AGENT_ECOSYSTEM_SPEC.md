# Agent 生態與同步規格（Phase 7）

上位規格：`AI_GREEN_TOWER_V3_MASTER_SPEC.md` §29–§32、§36、§37、§44。有衝突時以上位規格為準。

## 1. 組成

| 元件 | 檔案 | 角色 |
|---|---|---|
| Collector | `tools/tower_collector.py` | 讀本機 Claude Code 紀錄（沿用 `ai_monitor.py` 解析），產生只含 Metadata 的事件。以對外連線送出，暫存並補送 |
| 同步後端（本機參考版） | `tools/tower_relay.mjs` | 驗證、授權、事件持久化、即時推播（SSE）、Project Mapping、Token 撤銷。資料夾在 repo 之外 |
| 生態核心 | `web/v3/ecosystem.js` | 身分、專案、跨專案、座位、住宅、生命週期、動態樓層堆疊。後端、網頁、測試共用同一份程式 |
| 行為對應 | `web/v3/behavior.js` | 真實狀態 → 人物行為（只決定走去哪裡，不改真實狀態） |
| 網頁 | `web/v3/app.js` | 「即時 Agent（同步後端）」資料來源。另保留「測試模擬」（測試角色） |

資料流：

```
Claude Code 紀錄 → Collector（只送 Metadata）
  → 同步後端 /v1/ingest（裝置 Token）
  → ecosystem.js（去重、排序、套用政策）
  → /v1/stream（SSE，檢視者 Token）
  → 網頁（behavior.js → sim.js）
```

雲端後端：使用者於 2026-12-04 選擇先只做本機參考後端，未建立任何雲端服務或帳號。日後若改用 Supabase 或其他雲端後端，必須提供第 6 節的同一組合約，並先取得使用者同意。

## 2. ID 作用域與生命週期（§29）

| 欄位 | 來源 | 作用域 | 生命週期 |
|---|---|---|---|
| provider | Collector 常數（`claude_code`） | 全域 | 固定 |
| deviceId | Collector 首次執行隨機產生，存在 `~/.ai-green-tower-collector/config.json` | 全域 | 同一台電腦固定；刪除設定檔後視為新裝置 |
| sessionId | Claude 工作階段 UUID 加鹽雜湊（鹽只在該裝置） | provider × device | 同一個對話紀錄檔固定 |
| agentId | 後端由 `provider:device:session[:subagent]` 雜湊而成（`S-…`／`SA-…`） | 全域 | 直到封存（Archived） |
| parentAgentId | 組員（Subagent）所屬組長的 agentId | 全域 | 同上 |
| employeeId | 同一身分鍵的另一個雜湊（`E-…`），供住宅分配使用 | 全域 | 直到封存；Collector 重啟、網頁重新整理都不變 |
| appearanceId | 首次出現時選用最少人使用的外觀（`APP-01`～`APP-25`），之後固定 | 全域 | 直到封存；跨樓層不換 |
| homeProjectId | 第一個看到的專案；組員沿用組長的專案 | 全域 | 只有明確轉調（admin `reassign`）才改變 |
| currentProjectId | 依事件停留時間判定（第 4 節） | 全域 | 隨工作變動 |
| homeFloorId／currentFloorId | `FL-OFF-<projectId>` | 樓層 Stable ID | 專案有 Agent 期間存在 |
| targetFloorId／movementState | 網頁端 sim.js 的視覺狀態 | 單一檢視器 | 不回寫後端 |
| assignedDeskId／temporaryDeskId | Desk Registry（第 5 節） | `FL-OFF-…/錨點[#位]` | 固定座位保留到封存；臨時座位在不工作時釋放 |
| dormRoomId | `FL-RES-nnn-A／B` | 住宅 Stable ID | 保留到封存或明確釋放（第 5 節） |
| currentTask／currentTool | 只有工具名稱（例如 `Edit`），不含 Prompt 或參數 | 單一 Agent | 每個事件更新 |
| status／lastSeenAt | 事件 | 單一 Agent | 每個事件更新 |

不同 Provider 的 Session ID 不視為同一語意：身分鍵一律帶 provider 與裝置前綴。

專案鍵：

- 有 git remote 時：專案鍵為正規化 origin URL 的 SHA-256。不同裝置上的同一個 repo 會得到相同的鍵，因此共用同一層樓。
- 沒有 remote 時：專案鍵為「裝置專屬的加鹽路徑雜湊」，需要用 Project Mapping（admin `map`）才能跨裝置合併。
- 不使用 cwd 字串直接判定跨裝置身分。

## 3. 生命週期與 Offline／Unknown

| 狀態 | 條件 |
|---|---|
| New | 首次出現 60 秒內 |
| Active | status 為 working、waiting 或 error |
| Idle | status 為 idle |
| TemporarilyOffline | 工作階段閒置超過 6 小時（Collector 回報 offline），或裝置心跳中斷 90 秒～15 分鐘 |
| Disconnected | 裝置心跳中斷超過 15 分鐘 |
| Ended | 組員任務完成，或工作階段 72 小時沒有活動 |
| Archived | Ended 滿 7 天。此時才釋放座位與住宅 |

`realStatus` 是網頁可以宣稱的狀態：

- Ended 時為 `ended`。
- 心跳中斷 90 秒以上為 `unknown`，15 分鐘以上為 `offline`。
- 其餘時候等於事件中的 status。

已結束或失聯的 Agent 永遠不會顯示為工作中。

## 4. 跨專案（§30）

只有在其他專案持續出現事件時，人物才會移動：

- 至少 2 個事件，且持續 90 秒。
- 回到本專案需要持續 60 秒（遲滯）。

由此可以處理以下情況：

- 單次短暫讀取：記為 blip，不搬移、不建立樓層。
- 交替事件：合併處理，不會來回搭電梯。

關係判定：

| 關係 | 條件 |
|---|---|
| visit（短暫拜訪） | 前往其他專案 |
| assignment（臨時支援） | 拜訪持續 30 分鐘 |
| collaboration（跨專案協作） | 事件帶 `relation: "collab"`，或組員跟著組長在別的專案工作 |
| permanent（已轉調） | 只有明確的 admin `reassign` |
| home | 回到本專案 |
| unknown | 沒有專案資訊。不虛構樓層，在 1F 臨時工作區 |

跨專案只改變位置，不賦予任何檔案存取權限。同一身分只會有一個人物實例。

## 5. 座位與住宅（§31、§32）

### Desk Registry

座位來自 `nav.json` 辦公層錨點的 interaction 類型，程式中不寫死座位 ID：

| 類型 | 錨點 | 數量 |
|---|---|---|
| Assigned | lead_work、agent_work | 6 |
| Visitor | visitor_work | 2 |
| Temporary | focus_work | 1 |
| Shared | collaborate | 4 個位置 |

座位分配規則：

- 組長在本專案層取得固定座位，前兩位使用主管座位。
- 組員、超額的組長與跨專案訪客，只在工作時取得臨時座位：
  - 訪客依序使用訪客 → 臨時 → 共用座位。
  - 本專案成員依序使用臨時 → 共用 → 訪客座位。
- 每個座位同時只有一人使用。
- 座位不足時人物仍然顯示，站立工作，不會被隱藏。

座位狀態：

| 狀態 | 意義 |
|---|---|
| Occupied | 正在工作的人坐在這裡 |
| Reserved | 固定座位的主人暫時不在 |
| Available | 空位 |

### 住宅

- **資格：** 只有存在 5 分鐘以上、尚未結束的組長（Session）有資格。組員不分配住宅，所以短暫的組員不會造成住宅層反覆增減。
- **分配：** 取最低樓層的空戶。
- **保留：** 以下情況都不會移動住宅：網頁重新整理、後端或 Collector 重啟、裝置離線、閒置、Ended 未滿 7 天。
- **釋放：** 只在封存（Archived），或使用者明確 `release` 時釋放。`hold` 可設定永不自動釋放。
- **住宅層數：** `max(1, ceil(住戶/2), 已分配的最高樓層)`。
  - 不壓縮：釋放中間樓層的戶時，其他人不會搬家。
  - 只有最上層清空時才會減少樓層。
- 新增辦公層不改變住宅的 Stable ID。

### 動態樓層

- 堆疊規則與 `blueprint_v3.floor_stack` 相同，測試 A 段逐一比對 6 個情境。
- 專案只有在有存活 Agent（以它為本專案或目前專案）時才有樓層。
- 樓層變動時，網頁用 `sim.setFloors` 依 Stable ID 對應：
  - 正在搭電梯或走樓梯的人不會落入不存在的樓層。
  - 位在被移除樓層上的人，經 Spawn Point 回到 1F。

## 6. 同步合約（雲端後端也必須提供）

| 端點 | 權限 | 說明 |
|---|---|---|
| `POST /v1/ingest` `{events:[…]}` | 裝置 Token | Token 在第一次使用時綁定 deviceId，之後不能替其他裝置送事件。每批最多 500 筆。回傳 accepted／duplicates／stale／rejected |
| `GET /v1/state` | 檢視者或管理者 Token（`--public-read` 時免 Token） | 目前生態 view |
| `GET /v1/stream` | 同上 | SSE `event: state`，以 `id` 作為版本。重新連線時帶 `Last-Event-ID`：已是最新就不重送，落後則立即補上目前狀態 |
| `POST /v1/admin` | 管理者 Token | 支援 `map`、`name`、`pin`、`reassign`、`hold`、`release`、`archive_project`、`revoke`。`advance` 只在測試時鐘下可用 |

安全與持久化：

- Token 只以 SHA-256 雜湊保存，可撤銷。前端不含任何 Token；檢視者 Token 由使用者貼上，只存在該瀏覽器的 localStorage。
- CORS 只允許設定的網頁來源。
- 事件去重以事件 ID 判斷。排序以（epoch, seq）判斷：舊序號不覆蓋新狀態。
- 裝置時鐘超前時，事件時間限制為後端時間。
- 持久化：`state.json`（整份生態，原子寫入）加上 `events.jsonl`（稽核紀錄）。

Collector 的規則：

- 非本機後端必須使用 HTTPS。
- 送不出去的事件存在 `spool.jsonl`，以指數退避補送。

## 7. 隱私（§37）

事件欄位白名單：

`v`、`id`、`device`、`epoch`、`seq`、`ts`、`type`、`provider`、`session`、`agent`、`parent`、`kind`、`project`、`alias`、`status`、`tool`、`relation`、`ended`

處理規則：

- 白名單以外的欄位會被丟棄，並計入 `dropped_fields`。
- ID 欄位只接受不透明字元，含路徑或空白就拒收。
- 專案名稱（alias）只有使用者在 Collector 設定檔中明確填寫時才會送出。

不會送出的內容：

- Prompt。
- 工作階段標題。
- 檔案內容。
- 路徑。
- Token 用量與費用。
- 憑證。

網頁只看得到雜湊後的 agentId 與 deviceId。

Provider 支援：

| Provider | 狀態 |
|---|---|
| Claude Code | 已用本機真實紀錄驗證 |
| Codex、Gemini | 標示「尚未取得真實事件來源」，不宣稱可監控 |

在公司裝置上部署前，必須先確認符合公司授權與資訊安全政策。

## 8. 使用方式（本機）

用 PowerShell 執行。在專案資料夾裡依序做以下步驟。

1. 建立裝置 Token。輸出的 token 只會顯示一次，請存到 repo 之外的檔案。

```powershell
node tools/tower_relay.mjs add-device my-pc
```

2. 啟動同步後端。只在本機看的話，可以加 `--public-read` 免檢視者 Token。

```powershell
node tools/tower_relay.mjs serve --public-read
```

3. 啟動 Collector。把 `<token 檔>` 換成第 1 步存 token 的檔案路徑。

```powershell
python tools/tower_collector.py --relay http://127.0.0.1:8780 --token-file <token 檔>
```

4. 開啟網頁 `http://localhost:8765/v3/index.html`，在左上角把資料來源切換為「即時 Agent（同步後端）」。

如果要合併沒有 git remote 的專案（`<專案鍵>` 換成實際的鍵）：

```powershell
node tools/tower_relay.mjs admin '{"op":"map","key":"<專案鍵>","project":"P001","name":"顯示名稱"}'
```
