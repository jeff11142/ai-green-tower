# Phase 6 Runtime 導航與交通測試報告

產生：`node scripts/test_runtime.mjs`（2026-12-04T17:38 UTC，模擬步長 0.05 s，固定亂數種子，可重現）。
測試對象：`web/v3/sim.js`（網頁實際使用的同一份 Runtime），導航資料 `web/v3/data/nav.json`（由 `scripts/export_navgrid.py` 從 graybox.blend 實際幾何烘焙，0.05 m 格）。
所有人物皆為 **測試角色**（kind = test），不代表任何真實員工或 Agent 狀態（§43）。

## 總結

| 類別 | PASS | FAIL | 其他 |
|---|---|---|---|
| 靜態路徑（Runtime 導航網格，§42） | 117 | 0 | 0 |
| 動態 Runtime 行為測試（§43） | 26 | 0 | 0 |
| 多人壓力測試 1–50 人 | 7 | 0 | 0 |

靜態測試與動態測試分開記錄：靜態只證明網格上路徑存在；動態測試是在模擬中實際讓人物走完，並在每個步長檢查下列不變量。

每步檢查的違規類型：穿牆（人物中心所在格的淨距 < 身體半徑）、人物重疊（同高度兩人距離 < 半徑和 − 2 cm）、瞬移（單步位移 > 2 m/s × dt，Spawn／樓層重排事件除外）、懸空（地面上人物 z ≠ 樓板）、電梯門未開時進出、先進後出、超載、搭乘時 z 不跟車廂、穿過關閉的門、穿過上鎖的入戶門。

## 動態 Runtime 行為測試

| 結果 | 項目 | 說明 |
|---|---|---|
| PASS | 透過電梯A抵達所有樓層 | 抵達 2F 3F 4F 5F 6F 7F 8F RF（8/8） |
| PASS | 透過電梯B抵達所有樓層 | 抵達 2F 3F 4F 5F 6F 7F 8F RF（8/8） |
| PASS | 透過樓梯逐層抵達所有樓層 | 逐層 2F 3F 4F 5F 6F 7F 8F RF（8/8）；高度沿實際踏階連續變化 |
| PASS | 1F至任一辦公樓層 | 1F → 4F，52.8 s |
| PASS | 辦公室A至辦公室B | 3F → 5F，42.0 s |
| PASS | 辦公室至娛樂中心 | 3F → 2F，36.0 s |
| PASS | 辦公室至私人住宅 | 4F → 7F，39.2 s |
| PASS | 私人住宅至屋頂 | 8F → RF，32.8 s |
| PASS | 屋頂至一樓出口 | RF → 1F，53.9 s |
| PASS | 跨樓層測試中的違規 | 穿牆 0、重疊 0、瞬移 0、懸空 0、電梯狀態 0、先出後進 0 |
| PASS | 公共走廊雙向通行 | 10 人分兩群對向穿越 1F 大廳走廊，10/10 抵達，最長 19.4 s，讓路 0 次；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 多人同時離開辦公室（搭電梯） | 3F 8 人同時下班到 1F，8/8 抵達；兩部電梯運量 A 2 趟、B 1 趟；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 電梯排隊、先出後進、兩部電梯同時運作 | 16 人，16 抵達；兩部電梯都運行（是）；出現狀態 DOOR_OPENING、ALIGHTING、BOARDING、DOOR_CLOSING、MOVING_UP、ARRIVING、MOVING_DOWN、IDLE；最大同時載客 6（上限 6，未超載）；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 樓梯雙向通行 | 2F↔3F 各 4 人同時上下樓，8/8 抵達（上下行各走踏階右側）；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 多人進入娛樂中心 | 10 人從 1F／3F／4F／5F 前往 2F 各設施，10/10 完成互動（咖啡機、沙發、撞球、健身器材、電玩…）；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 多人返回住宅（門禁） | 6 位住戶回到各自 A／B 戶臥室：6/6；非住戶前往 A 戶：被門禁擋下（無法規劃路徑 65 次，未進入）；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 座位不足 | 16 人同時要求同一個座位（3F 共 10 個工作位置、13 個名額，協作高桌 4 人站立）：13 人入座／就位，名額不重複 13，彼此最近 0.53 m；其餘 3 人自動改為站立等候；違規 0（穿牆 0、重疊 0、瞬移 0、門 0、電梯 0） |
| PASS | 任務提前完成（途中取消並重新規劃） | 搭乘中改目的地 → 下一站下車後改搭往 2F（現在 2F）；走樓梯途中取消 → 走完該段後回 3F（3F）；工作中提前結束 → 起身離開座位；違規 0 |
| PASS | 移動途中重新規劃（電梯 A 停用） | 6 人指定電梯 A 排隊時 A 改為 OUT_OF_SERVICE → 重新指派電梯 B：6/6 抵達，重新規劃 9 次；違規 0 |
| PASS | 樓層新增與移除（電梯與人物） | 9 層 → 13 層 → 5 層；被移除樓層上（含 1 人搭乘中前往被移除樓層）的 4 人經安全 Spawn Point 回到 1F（記錄為 SPAWN，非正常移動）；全部重新抵達；電梯呼叫隨樓層更新；違規 0 |
| PASS | 座位：1F 大廳所有座位／床，人都在家具上 | ANC.WAIT.S1×1、ANC.WAIT.S2×1、ANC.TMP.D1×1、ANC.TMP.D2×1、ANC.PRM.DESK×1、ANC.PRM.S1×1、ANC.PRM.S2×1：7/7 人就位，皆在家具上（椅面／坐墊／床）、姿勢正確、朝向符合錨點、各自不同位置；違規 0 |
| PASS | 座位：娛樂中心所有座位／床，人都在家具上 | ANC.LNG.S1×1、ANC.LNG.S2×1、ANC.READ.1×1、ANC.READ.2×1：4/4 人就位，皆在家具上（椅面／坐墊／床）、姿勢正確、朝向符合錨點、各自不同位置；違規 0 |
| PASS | 座位：辦公層所有座位／床，人都在家具上 | ANC.DSK.N1×1、ANC.DSK.S1×1、ANC.DSK.N2×1、ANC.DSK.S2×1、ANC.DSK.N3×1、ANC.DSK.S3×1、ANC.DSK.V1×1、ANC.DSK.V2×1、ANC.FOCUS×1、ANC.LNG.1×1、ANC.LNG.2×1：11/11 人就位，皆在家具上（椅面／坐墊／床）、姿勢正確、朝向符合錨點、各自不同位置；違規 0 |
| PASS | 座位：住宅所有座位／床，人都在家具上 | ANC.A.BED×1、ANC.A.SOFA×3、ANC.A.DESK×2、ANC.B.BED×1、ANC.B.DESK×2、ANC.B.SOFA×3：12/12 人就位，皆在家具上（椅面／坐墊／床）、姿勢正確、朝向符合錨點、各自不同位置；違規 0 |
| PASS | 座位：屋頂所有座位／床，人都在家具上 | ANC.RF.BENCH1×2、ANC.RF.BENCH2×2、ANC.RF.PAVILION×3：7/7 人就位，皆在家具上（椅面／坐墊／床）、姿勢正確、朝向符合錨點、各自不同位置；違規 0 |
| PASS | 住宅：一人一戶、閒暇多在自己家 | S10 25 人、26 戶：住宅互不重複 25/25；30 分鐘模擬中待在自己家的時間平均 80%（最少 15%、最多 100%）；進入別人住宅 0 次；違規 0 |

## 多人壓力測試（每人隨機生活行程：工作、娛樂、回家、屋頂、大廳；600 s 模擬）

| 人數 | 情境 | 結果 | 抵達次數 | 行程 p95 (s) | 等電梯 p95／最長 (s) | 最長無進展 (s) | 重新規劃 | 讓路 | 違規 | 運算時間 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | S3_3p_5e | PASS | 4 | 102.1 | 19.7／19.7 | 0.8 | 0 | 0 | 0 | 101 |
| 2 | S3_3p_5e | PASS | 6 | 268.1 | 19.7／19.7 | 1.4 | 0 | 0 | 0 | 89 |
| 4 | S3_3p_5e | PASS | 9 | 272.5 | 19.7／19.7 | 1.4 | 0 | 0 | 0 | 100 |
| 8 | S3_3p_5e | PASS | 32 | 290 | 28.4／28.4 | 1.1 | 0 | 0 | 0 | 417 |
| 15 | S3_3p_5e | PASS | 76 | 229.4 | 66.9／84.5 | 5.1 | 3 | 1 | 0 | 884 |
| 25 | S3_3p_5e | PASS | 108 | 228.4 | 120.3／226.8 | 4.9 | 4 | 0 | 0 | 1266 |
| 50 | S10_10p_25e | PASS | 93 | 387.4 | 376.2／393.3 | 8.2 | 21 | 6 | 0 | 2545 |

「最長無進展」不含排隊等電梯、搭乘中、互動中與等待門開；判定 FAIL 門檻為 60 s。等電梯時間另列，因為隨機生活行程讓每個人幾乎不停地跨樓層移動，是遠高於真實使用的壓力情境（50 人在 26 層、2 部電梯）。

## 靜態路徑（Runtime 導航網格）

與 `validate_navigation.py` 相同的判定：錨點以「base + r」範圍內任一格為抵達，房間以其範圍內任一格為抵達；r = 0.28／0.35／0.40 m 都必須連通。禁止路徑在入戶門上鎖時必須不連通。

| 結果 | 樓層 路徑 | 半徑 |
|---|---|---|
| PASS | LOBBY 入口→接待櫃檯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 入口→電梯A | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 入口→電梯B | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 入口→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 接待區→授權處理區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 等候區→公共衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 等候區→公共衛浴2 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | LOBBY 電梯→臨時工作區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→咖啡吧 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→休憩區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→電玩區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→撞球區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→健身區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→跑步機 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→公共衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→更衣室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→閱讀區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 電梯→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | REC 樓梯→咖啡吧 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.N1 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.N2 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.N3 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.S1 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.S2 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.S3 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.V1 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→DSK.V2 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N1→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N1→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N1→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N1→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N1→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N1→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N2→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N2→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N2→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N2→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N2→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N2→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N3→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N3→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N3→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N3→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N3→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.N3→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S1→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S1→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S1→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S1→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S1→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S1→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S2→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S2→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S2→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S2→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S2→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S2→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S3→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S3→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S3→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S3→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S3→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.S3→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V1→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V1→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V1→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V1→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V1→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V1→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V2→會議室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V2→專注室 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V2→茶水間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V2→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V2→露台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE DSK.V2→樓梯 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯B→協作區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | OFFICE 電梯→休憩區 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 電梯→A戶 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 電梯→B戶 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 樓梯→A戶 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 樓梯→B戶 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 玄關→客廳 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 客廳→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 客廳→主臥 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 主臥→更衣間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 主臥→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 客廳→餐區廚房 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 餐區→陽台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 客廳→床邊 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 玄關→沙發 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 客廳→書桌 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 餐區→陽台定點 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES A 住宅→公共走廊 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 公共區→A戶陽台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 玄關→客餐廳 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 玄關→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 客餐廳→主臥 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 主臥→更衣間 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 主臥→衛浴 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 客餐廳→廚房 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 客餐廳→陽台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 客餐廳→床邊 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 玄關→沙發 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 客餐廳→書桌 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 客餐廳→陽台定點 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES B 住宅→公共走廊 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 公共區→B戶陽台 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | RES 禁止路徑 A 陽台↛B 陽台 | 入戶門上鎖時 ANC.A.TERRACE ↛ ANC.B.TERRACE（正確不連通） |
| PASS | ROOF 電梯A→花園 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 電梯B→花園 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 樓梯→花園 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 步道→西側長椅 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 步道→東側長椅 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 電梯→涼亭 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 環狀步道 西南角 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 環狀步道 東南角 | r0.28:PASS r0.35:PASS r0.4:PASS |
| PASS | ROOF 環狀步道 西北角 | r0.28:PASS r0.35:PASS r0.4:PASS |

## 已知限制

- 人物是程序化的簡化人形（非骨架動畫資產），用於驗證動線與狀態，不代表最終人物美術。
- 避障為「預測轉向 + 硬性不重疊約束 + 卡住時重新規劃／讓路」，不是完整 ORCA；極端擁擠時以等待取代穿越，不會重疊。
- 大量人物同時跨樓層時，等電梯時間會變長（見上表）；目前派梯為兩車 ETA 比較加集選控制，未做尖峰模式。
- 測試在 Node 以固定步長執行；網頁中使用相同 sim.js，以實際影格時間推進（上限 0.05 s／步）。
