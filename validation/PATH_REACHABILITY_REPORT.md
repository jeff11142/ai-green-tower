# 路徑可達性報告（Path Reachability Report）

> 自動產生：`python scripts/phase2_reports.py`（2026-12-03）。資料來源為 `validation/*_results.json`（Blender 實際幾何量測）與 `blueprints/*.json`。請勿手改。

測試半徑：0.28, 0.35, 0.4 m（人物占位圓柱半徑）。方法：在 Blender 實際幾何（牆、門框、家具占位、人物占位）的 5 cm 柵格上，計算精確歐氏距離場；可走 = 離障礙 ≥ 半徑；以 4 向連通 BFS 找路徑。路徑寬度 = 整條路徑上可通過的最大半徑 × 2。

**Runtime 多人行為：NOT TESTED**：多人動態行為、電梯排隊與避讓屬 Phase 6（Runtime），本階段只做靜態路徑

## 1F（FL-LOBBY）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 入口→接待櫃檯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 7.3 | PASS |
| 入口→電梯A | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.3 | PASS |
| 入口→電梯B | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.3 | PASS |
| 入口→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.5 | PASS |
| 接待區→授權處理區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 12.1 | PASS |
| 等候區→公共衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 23.7 | PASS |
| 等候區→公共衛浴2 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 26.6 | PASS |
| 電梯→臨時工作區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 10.6 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.RCP.STAFF1 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.RCP.STAFF2 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.RCP.GUEST1 | ANCHOR_CHARACTER_SPAWN | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.WAIT.S1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.WAIT.S2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.TMP.D1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.TMP.D2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.PRM.DESK | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.PRM.S1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.PRM.S2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 129.1 m²。除錯圖：`renders/phase2/nav/1F_nav_debug.png`

## 2F（FL-REC）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 電梯→咖啡吧 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.9 | PASS |
| 電梯→休憩區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.5 | PASS |
| 電梯→電玩區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.4 | PASS |
| 電梯→撞球區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 9.6 | PASS |
| 電梯→健身區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 10.2 | PASS |
| 電梯→跑步機 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 13.9 | PASS |
| 電梯→公共衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 5.9 | PASS |
| 電梯→更衣室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 8.7 | PASS |
| 電梯→閱讀區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.7 | PASS |
| 電梯→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 16.2 | PASS |
| 樓梯→咖啡吧 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.9 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.BIL.1 | ANCHOR_BILLIARD_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.BIL.2 | ANCHOR_BILLIARD_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.CAFE.COFFEE | ANCHOR_COFFEE_MACHINE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.CAFE.WATER | ANCHOR_COFFEE_MACHINE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.S1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.S2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.TV | ANCHOR_TV | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.CONSOLE | ANCHOR_GAME_CONSOLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.ARCADE1 | ANCHOR_GAME_CONSOLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.BISTRO1 | ANCHOR_DINING_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.GYM.TREAD | ANCHOR_GYM_EQUIPMENT | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.GYM.BIKE | ANCHOR_GYM_EQUIPMENT | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.GYM.WEIGHTS | ANCHOR_GYM_EQUIPMENT | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.READ.1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.READ.2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 110.0 m²。除錯圖：`renders/phase2/nav/2F_nav_debug.png`

## 3F（FL-OFF-P001）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 電梯→DSK.N1 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 7.9 | PASS |
| 電梯→DSK.N2 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 9.2 | PASS |
| 電梯→DSK.N3 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.7 | PASS |
| 電梯→DSK.S1 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.1 | PASS |
| 電梯→DSK.S2 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 12.9 | PASS |
| 電梯→DSK.S3 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 14.2 | PASS |
| 電梯→DSK.V1 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.0 | PASS |
| 電梯→DSK.V2 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.9 | PASS |
| DSK.N1→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 13.0 | PASS |
| DSK.N1→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 9.6 | PASS |
| DSK.N1→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 13.4 | PASS |
| DSK.N1→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.4 | PASS |
| DSK.N1→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 15.1 | PASS |
| DSK.N1→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 9.1 | PASS |
| DSK.N2→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 15.0 | PASS |
| DSK.N2→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.0 | PASS |
| DSK.N2→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 12.0 | PASS |
| DSK.N2→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 10.0 | PASS |
| DSK.N2→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 14.2 | PASS |
| DSK.N2→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.5 | PASS |
| DSK.N3→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 16.4 | PASS |
| DSK.N3→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 12.4 | PASS |
| DSK.N3→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 11.4 | PASS |
| DSK.N3→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.2 | PASS |
| DSK.N3→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 12.8 | PASS |
| DSK.N3→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.9 | PASS |
| DSK.S1→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 12.2 | PASS |
| DSK.S1→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.7 | PASS |
| DSK.S1→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 16.4 | PASS |
| DSK.S1→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 14.4 | PASS |
| DSK.S1→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 12.1 | PASS |
| DSK.S1→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.2 | PASS |
| DSK.S2→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 15.0 | PASS |
| DSK.S2→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 14.5 | PASS |
| DSK.S2→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 16.4 | PASS |
| DSK.S2→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 17.2 | PASS |
| DSK.S2→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 10.7 | PASS |
| DSK.S2→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 14.1 | PASS |
| DSK.S3→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 16.4 | PASS |
| DSK.S3→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 15.9 | PASS |
| DSK.S3→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 15.0 | PASS |
| DSK.S3→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 18.0 | PASS |
| DSK.S3→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 9.3 | PASS |
| DSK.S3→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 15.5 | PASS |
| DSK.V1→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 7.9 | PASS |
| DSK.V1→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 5.1 | PASS |
| DSK.V1→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 17.8 | PASS |
| DSK.V1→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 15.8 | PASS |
| DSK.V1→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 19.5 | PASS |
| DSK.V1→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.7 | PASS |
| DSK.V2→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 10.6 | PASS |
| DSK.V2→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 6.6 | PASS |
| DSK.V2→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 16.4 | PASS |
| DSK.V2→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 14.4 | PASS |
| DSK.V2→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 18.6 | PASS |
| DSK.V2→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.1 | PASS |
| 電梯B→協作區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.1 | PASS |
| 電梯→休憩區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 12.1 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.DSK.N1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N1.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S1.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N2.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S2.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N3 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N3.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S3 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S3.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V1.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V2.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.0 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.1 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.2 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.3 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.4 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.5 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.FOCUS | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.COL.1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.PANTRY | ANCHOR_COFFEE_MACHINE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 107.6 m²。除錯圖：`renders/phase2/nav/3F_nav_debug.png`

## 4F（FL-OFF-P002）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 電梯→DSK.N1 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 7.9 | PASS |
| 電梯→DSK.N2 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 9.2 | PASS |
| 電梯→DSK.N3 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.7 | PASS |
| 電梯→DSK.S1 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.1 | PASS |
| 電梯→DSK.S2 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 12.9 | PASS |
| 電梯→DSK.S3 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 14.2 | PASS |
| 電梯→DSK.V1 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.0 | PASS |
| 電梯→DSK.V2 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.9 | PASS |
| DSK.N1→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 13.0 | PASS |
| DSK.N1→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 9.6 | PASS |
| DSK.N1→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 13.4 | PASS |
| DSK.N1→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.4 | PASS |
| DSK.N1→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 15.1 | PASS |
| DSK.N1→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 9.1 | PASS |
| DSK.N2→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 15.0 | PASS |
| DSK.N2→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.0 | PASS |
| DSK.N2→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 12.0 | PASS |
| DSK.N2→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 10.0 | PASS |
| DSK.N2→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 14.2 | PASS |
| DSK.N2→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 10.5 | PASS |
| DSK.N3→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 16.4 | PASS |
| DSK.N3→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 12.4 | PASS |
| DSK.N3→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 11.4 | PASS |
| DSK.N3→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.2 | PASS |
| DSK.N3→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 12.8 | PASS |
| DSK.N3→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.9 | PASS |
| DSK.S1→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 12.2 | PASS |
| DSK.S1→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 11.7 | PASS |
| DSK.S1→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 16.4 | PASS |
| DSK.S1→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 14.4 | PASS |
| DSK.S1→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 12.1 | PASS |
| DSK.S1→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.2 | PASS |
| DSK.S2→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 15.0 | PASS |
| DSK.S2→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 14.5 | PASS |
| DSK.S2→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 16.4 | PASS |
| DSK.S2→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 17.2 | PASS |
| DSK.S2→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 10.7 | PASS |
| DSK.S2→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 14.1 | PASS |
| DSK.S3→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 16.4 | PASS |
| DSK.S3→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 15.9 | PASS |
| DSK.S3→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 15.0 | PASS |
| DSK.S3→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 18.0 | PASS |
| DSK.S3→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 9.3 | PASS |
| DSK.S3→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 15.5 | PASS |
| DSK.V1→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 7.9 | PASS |
| DSK.V1→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 5.1 | PASS |
| DSK.V1→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 17.8 | PASS |
| DSK.V1→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 15.8 | PASS |
| DSK.V1→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 19.5 | PASS |
| DSK.V1→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.7 | PASS |
| DSK.V2→會議室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 10.6 | PASS |
| DSK.V2→專注室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 6.6 | PASS |
| DSK.V2→茶水間 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.2 | 16.4 | PASS |
| DSK.V2→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 14.4 | PASS |
| DSK.V2→露台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.0 | 18.6 | PASS |
| DSK.V2→樓梯 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.1 | PASS |
| 電梯B→協作區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.1 | PASS |
| 電梯→休憩區 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 12.1 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.DSK.N1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N1.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S1.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N2.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S2.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N3 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.N3.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S3 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.S3.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V1.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V2 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.DSK.V2.STAND | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.0 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.1 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.2 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.3 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.4 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.MEET.5 | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.FOCUS | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.LNG.2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.COL.1 | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.PANTRY | ANCHOR_COFFEE_MACHINE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 107.6 m²。除錯圖：`renders/phase2/nav/4F_nav_debug.png`

## 5F（FL-RES-001）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 電梯→A戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 7.9 | PASS |
| 電梯→B戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 4.9 | PASS |
| 樓梯→A戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 3.2 | PASS |
| 樓梯→B戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 9.2 | PASS |
| A 玄關→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 2.7 | PASS |
| A 玄關→客廳 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 3.4 | PASS |
| A 客廳→臥室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.8 | PASS |
| A 臥室→琴房 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.2 | PASS |
| A 臥室→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 10.0 | PASS |
| A 客廳→廚房 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.2 | PASS |
| A 廚房→餐區 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.1 | PASS |
| A 餐區→陽台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.9 | PASS |
| A 客廳→床邊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 8.6 | PASS |
| A 玄關→沙發 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.8 | PASS |
| A 客廳→書桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.4 | PASS |
| A 客廳→鋼琴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 4.4 | PASS |
| A 廚房→餐桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 4.5 | PASS |
| A 露台→戶外座椅 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.2 | PASS |
| A 住宅→公共走廊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 7.7 | PASS |
| B 玄關→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 3.2 | PASS |
| B 玄關→客廳 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.0 | PASS |
| B 客廳→琴房 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.6 | PASS |
| B 客廳→臥室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 8.2 | PASS |
| B 臥室→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 9.1 | PASS |
| B 客廳→廚房 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 3.3 | PASS |
| B 廚房→陽台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.7 | PASS |
| B 客廳→床邊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 10.7 | PASS |
| B 玄關→沙發 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 19.2 | PASS |
| B 客廳→書桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.9 | PASS |
| B 客廳→鋼琴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.7 | PASS |
| B 廚房→餐桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 1.4 | PASS |
| B 露台→戶外座椅 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.8 | PASS |
| B 住宅→公共走廊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 6.7 | PASS |

反向測試（不應連通）：

| 項目 | 說明 | 結果 |
|---|---|---|
| A 露台↛B 露台 | 公共走廊封閉後，兩戶（含露台）不可互通 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.A.BED | ANCHOR_BED | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.PIANO | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.STUDY | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.SOFA | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.DINE | ANCHOR_DINING_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.PIANO | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.STUDY | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.BED | ANCHOR_BED | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.SOFA | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.DINE | ANCHOR_DINING_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.TERRACE | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.TERRACE | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 86.5 m²。除錯圖：`renders/phase2/nav/5F_nav_debug.png`

## 6F（FL-RES-002）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 電梯→A戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 7.9 | PASS |
| 電梯→B戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 4.9 | PASS |
| 樓梯→A戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 3.2 | PASS |
| 樓梯→B戶 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 9.2 | PASS |
| A 玄關→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 2.7 | PASS |
| A 玄關→客廳 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 3.4 | PASS |
| A 客廳→臥室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.8 | PASS |
| A 臥室→琴房 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.2 | PASS |
| A 臥室→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 10.0 | PASS |
| A 客廳→廚房 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.2 | PASS |
| A 廚房→餐區 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.1 | PASS |
| A 餐區→陽台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.9 | PASS |
| A 客廳→床邊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 8.6 | PASS |
| A 玄關→沙發 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.8 | PASS |
| A 客廳→書桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.4 | PASS |
| A 客廳→鋼琴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 4.4 | PASS |
| A 廚房→餐桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 4.5 | PASS |
| A 露台→戶外座椅 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.2 | PASS |
| A 住宅→公共走廊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 7.7 | PASS |
| B 玄關→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 3.2 | PASS |
| B 玄關→客廳 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 4.0 | PASS |
| B 客廳→琴房 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.6 | PASS |
| B 客廳→臥室 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 8.2 | PASS |
| B 臥室→衛浴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.8 | 9.1 | PASS |
| B 客廳→廚房 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 3.3 | PASS |
| B 廚房→陽台 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.7 | PASS |
| B 客廳→床邊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 10.7 | PASS |
| B 玄關→沙發 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 19.2 | PASS |
| B 客廳→書桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.9 | PASS |
| B 客廳→鋼琴 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 5.7 | PASS |
| B 廚房→餐桌 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 1.4 | PASS |
| B 露台→戶外座椅 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.8 | PASS |
| B 住宅→公共走廊 | 0.28:PASS／0.35:PASS／0.4:PASS | 0.9 | 6.7 | PASS |

反向測試（不應連通）：

| 項目 | 說明 | 結果 |
|---|---|---|
| A 露台↛B 露台 | 公共走廊封閉後，兩戶（含露台）不可互通 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.A.BED | ANCHOR_BED | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.PIANO | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.STUDY | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.SOFA | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.DINE | ANCHOR_DINING_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.PIANO | ANCHOR_CHAIR | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.STUDY | ANCHOR_DESK | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.BED | ANCHOR_BED | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.SOFA | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.DINE | ANCHOR_DINING_TABLE | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.A.TERRACE | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.B.TERRACE | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 86.5 m²。除錯圖：`renders/phase2/nav/6F_nav_debug.png`

## RF（FL-ROOF）

| 路徑 | 各半徑結果 | 路徑淨寬 m | 長度 m | 結果 |
|---|---|---|---|---|
| 電梯A→花園 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.7 | PASS |
| 電梯B→花園 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 5.7 | PASS |
| 樓梯→花園 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.9 | PASS |
| 步道→西側長椅 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.0 | PASS |
| 步道→東側長椅 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 6.0 | PASS |
| 電梯→涼亭 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 8.5 | PASS |
| 環狀步道 西南角 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.8 | PASS |
| 環狀步道 東南角 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 11.8 | PASS |
| 環狀步道 西北角 | 0.28:PASS／0.35:PASS／0.4:PASS | 1.5 | 7.8 | PASS |

互動錨點可達：

| 錨點 | 類型 | 各半徑 | 結果 |
|---|---|---|---|
| ANC.RF.BENCH1 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.RF.BENCH2 | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |
| ANC.RF.PAVILION | ANCHOR_SOFA | 0.28:PASS／0.35:PASS／0.4:PASS | PASS |

核心連通（樓梯＋雙電梯門口同一可走區）：{'ELEVATOR_A_EXIT': True, 'ELEVATOR_B_EXIT': True, 'STAIR_EXIT': True, 'STAIR_LANDING': True}；r = 0.35 可走面積 110.3 m²。除錯圖：`renders/phase2/nav/RF_nav_debug.png`

## 跨樓層

| 項目 | 組成 | 結果 |
|---|---|---|
| 1F 至任一辦公樓層 | 1F 入口→電梯A ＋ 電梯A 各層服務 ＋ 各辦公層 電梯→座位 | PASS |
| 辦公室A 至辦公室B | 3F 座位↔電梯 ＋ 4F 電梯↔座位 | PASS |
| 辦公室 至娛樂中心 | 辦公層 座位↔電梯 ＋ 2F 電梯→咖啡吧 | PASS |
| 辦公室 至私人住宅 | 辦公層 座位↔電梯 ＋ 住宅層 電梯→A/B戶 | PASS |
| 私人住宅 至屋頂 | 住宅層 A戶↔電梯 ＋ RF 電梯→花園 | PASS |
| 屋頂 至一樓出口 | RF 花園↔電梯／樓梯 ＋ 1F 電梯↔入口；樓梯逐層連續 | PASS |
| 透過電梯A 抵達所有樓層 | 每層電梯A門淨寬 1.2 m ＋ 出口區連通公共走廊 ＋ 井道自底坑至屋頂淨空 | PASS |
| 透過電梯B 抵達所有樓層 | 每層電梯B門淨寬 1.2 m ＋ 出口區連通公共走廊 ＋ 井道淨空 | PASS |
| 透過樓梯逐層抵達所有樓層 | 每段樓梯抵達上一層標高、頭部淨高 ≥ 2.2 m、每層樓梯門→樓梯平台連通 | PASS |

合計樓層路徑 210 條：PASS 210。
