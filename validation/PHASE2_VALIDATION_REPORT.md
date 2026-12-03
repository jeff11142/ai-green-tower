# Phase 2 驗證總報告

> 自動產生：`python scripts/phase2_reports.py`（2026-12-03）。資料來源為 `validation/*_results.json`（Blender 實際幾何量測）與 `blueprints/*.json`。請勿手改。

| 類別 | 子項 | 數量 | 結果 |
|---|---|---|---|
| 幾何（validate_geometry.py） | core | 7 | PASS 7 |
| 幾何（validate_geometry.py） | shafts_openings | 28 | PASS 28 |
| 幾何（validate_geometry.py） | stairs | 24 | PASS 24 |
| 幾何（validate_geometry.py） | envelope | 31 | PASS 31 |
| 幾何（validate_geometry.py） | columns | 7 | PASS 7 |
| 幾何（validate_geometry.py） | plants | 7 | PASS 7 |
| 幾何（validate_geometry.py） | areas | 6 | PASS 6 |
| 淨寬／淨空（validate_clearance.py） | checks | 134 | PASS 134 |
| 淨寬／淨空（validate_clearance.py） | furniture | 39 | PASS 39 |
| 淨寬／淨空（validate_clearance.py） | doors | 41 | PASS 41 |
| 淨寬／淨空（validate_clearance.py） | lifts | 28 | PASS 28 |
| 淨寬／淨空（validate_clearance.py） | units | 2 | PASS 2 |
| 導航（validate_navigation.py） | 路徑／反向／錨點／核心連通／跨樓層 | 324 | PASS 324 |
| Runtime 多人行為 | Phase 6 | — | NOT TESTED |

**總計：678 項；PASS 678。**

沒有 FAIL、BLOCKED 或 INCONCLUSIVE 的靜態項目。

## 淨寬檢查明細（clearance › checks）

| ID | 項目 | 要求 m | 量測 m | 結果 |
|---|---|---|---|---|
| 1F.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 6.65 | PASS |
| 1F.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 9.3 | PASS |
| 1F.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| 1F.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| 1F.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| 1F.L.MAIN_PATH | 一樓主要通道（入口→電梯廳） | 3.0 | 3.85 | PASS |
| 1F.L.MAIN_PATH2 | 一樓主要通道（電梯廳段） | 3.0 | 9.75 | PASS |
| 1F.L.ENTRANCE | 建築主要入口淨寬 | 2.4 | 3.0 | PASS |
| 1F.L.CORR_E | 東側公共走廊 | 2.4 | 2.5 | PASS |
| 1F.L.WC1 | 公共衛浴 1 入口 | 0.9 | 0.9 | PASS |
| 1F.L.WC2 | 公共衛浴 2 入口 | 0.9 | 0.9 | PASS |
| 2F.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 4.5 | PASS |
| 2F.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 4.95 | PASS |
| 2F.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| 2F.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| 2F.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| 2F.R.HALL | 公共主走廊（電梯廳前） | 2.4 | 4.4 | PASS |
| 2F.R.CORR_E | 東側公共走廊 | 2.4 | 2.55 | PASS |
| 2F.R.GYM_DOOR | 健身區入口 | 1.2 | 1.2 | PASS |
| 2F.R.BILLIARD_N | 撞球桌周圍操作空間（北） | 1.5 | 1.65 | PASS |
| 2F.R.BILLIARD_E | 撞球桌周圍操作空間（東） | 1.5 | 1.9 | PASS |
| 2F.R.CAFE_QUEUE | 咖啡吧排隊區 | 1.0 | 2.6 | PASS |
| 3F.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 5.65 | PASS |
| 3F.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 5.65 | PASS |
| 3F.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| 3F.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| 3F.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| 3F.O.HALL | 公共主走廊（電梯廳前） | 2.4 | 4.9 | PASS |
| 3F.O.CORR_E | 東側公共走廊 | 2.4 | 2.55 | PASS |
| 3F.O.AISLE_W | 會議室前次要走道 | 1.5 | 1.6 | PASS |
| 3F.O.AISLE_V | 訪客座位與團隊座位間次要走道 | 1.5 | 1.6 | PASS |
| 3F.O.AISLE_E | 團隊座位東側次要走道 | 1.5 | 3.15 | PASS |
| 3F.O.CHAIR_N | 辦公椅後方通行（北列） | 1.2 | 1.55 | PASS |
| 3F.O.CHAIR_S | 辦公椅後方通行（南列） | 1.2 | 2.05 | PASS |
| 3F.O.MEET_DOOR | 會議室入口 | 1.0 | 1.0 | PASS |
| 3F.O.FOCUS_DOOR | 專注室入口 | 0.9 | 0.9 | PASS |
| 3F.O.WC_DOOR | 衛浴入口 | 0.9 | 0.9 | PASS |
| 3F.O.PANTRY | 茶水間操作通道 | 1.2 | 2.1 | PASS |
| 4F.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 5.65 | PASS |
| 4F.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 5.65 | PASS |
| 4F.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| 4F.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| 4F.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| 4F.O.HALL | 公共主走廊（電梯廳前） | 2.4 | 4.9 | PASS |
| 4F.O.CORR_E | 東側公共走廊 | 2.4 | 2.55 | PASS |
| 4F.O.AISLE_W | 會議室前次要走道 | 1.5 | 1.6 | PASS |
| 4F.O.AISLE_V | 訪客座位與團隊座位間次要走道 | 1.5 | 1.6 | PASS |
| 4F.O.AISLE_E | 團隊座位東側次要走道 | 1.5 | 3.15 | PASS |
| 4F.O.CHAIR_N | 辦公椅後方通行（北列） | 1.2 | 1.55 | PASS |
| 4F.O.CHAIR_S | 辦公椅後方通行（南列） | 1.2 | 2.05 | PASS |
| 4F.O.MEET_DOOR | 會議室入口 | 1.0 | 1.0 | PASS |
| 4F.O.FOCUS_DOOR | 專注室入口 | 0.9 | 0.9 | PASS |
| 4F.O.WC_DOOR | 衛浴入口 | 0.9 | 0.9 | PASS |
| 4F.O.PANTRY | 茶水間操作通道 | 1.2 | 2.1 | PASS |
| 5F.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 4.05 | PASS |
| 5F.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 4.05 | PASS |
| 5F.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| 5F.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| 5F.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| 5F.H.HALL | 住宅公共走廊（電梯廳前） | 2.4 | 3.2 | PASS |
| 5F.H.A_DOOR | A戶住宅入口 | 1.0 | 1.0 | PASS |
| 5F.H.B_DOOR | B戶住宅入口 | 1.0 | 1.0 | PASS |
| 5F.H.B_DOOR_APPROACH | B戶入口前走廊側淨寬 | 1.0 | 3.2 | PASS |
| 5F.A.PATH | A戶玄關→客廳通道 | 1.2 | 2.5 | PASS |
| 5F.A.LIVING | A戶客廳通道（沙發與電視櫃之間） | 1.2 | 1.95 | PASS |
| 5F.A.HALL_W | A戶臥室／衛浴前通道 | 1.2 | 1.4 | PASS |
| 5F.A.BED_DOOR | A戶主臥入口 | 0.9 | 0.9 | PASS |
| 5F.A.BATH_DOOR | A戶衛浴入口 | 0.9 | 0.9 | PASS |
| 5F.A.CLOSET_DOOR | A戶更衣間入口 | 0.9 | 0.9 | PASS |
| 5F.A.BED_SIDE_N | A戶床側通行（北） | 0.8 | 0.85 | PASS |
| 5F.A.BED_SIDE_S | A戶床側通行（南，衣櫃前） | 0.8 | 0.85 | PASS |
| 5F.A.BED_END | A戶床尾通行 | 1.0 | 2.1 | PASS |
| 5F.A.KITCHEN | A戶廚房操作通道（廚具前） | 1.2 | 1.85 | PASS |
| 5F.A.DINING | A戶廚房側→陽台通道 | 1.2 | 4.7 | PASS |
| 5F.B.PATH | B戶玄關→客餐廳通道 | 1.2 | 5.45 | PASS |
| 5F.B.CORRIDOR | B戶主臥前通道 | 1.2 | 1.5 | PASS |
| 5F.B.LIVING | B戶客廳通道（沙發與電視櫃之間） | 1.2 | 1.4 | PASS |
| 5F.B.BED_DOOR | B戶主臥入口 | 0.9 | 0.9 | PASS |
| 5F.B.BATH_DOOR | B戶衛浴入口 | 0.9 | 0.9 | PASS |
| 5F.B.CLOSET_DOOR | B戶更衣間入口 | 0.9 | 0.9 | PASS |
| 5F.B.BED_SIDE_W | B戶床側通行（西） | 0.8 | 0.8 | PASS |
| 5F.B.BED_SIDE_E | B戶床側通行（東） | 0.8 | 1.1 | PASS |
| 5F.B.BED_END | B戶床尾通行 | 1.0 | 1.2 | PASS |
| 5F.B.KITCHEN | B戶廚房操作通道（廚具前） | 1.2 | 1.45 | PASS |
| 5F.A.TERRACE | A戶陽台通行（長向） | 1.2 | 3.9 | PASS |
| 5F.B.TERRACE | B戶陽台通行（長向） | 1.2 | 6.0 | PASS |
| 5F.A.TERRACE_OUT | A戶外伸陽台通行 | 1.2 | 6.3 | PASS |
| 5F.B.TERRACE_OUT | B戶外伸陽台通行 | 1.2 | 5.8 | PASS |
| 6F.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 4.05 | PASS |
| 6F.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 4.05 | PASS |
| 6F.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| 6F.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| 6F.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| 6F.H.HALL | 住宅公共走廊（電梯廳前） | 2.4 | 3.2 | PASS |
| 6F.H.A_DOOR | A戶住宅入口 | 1.0 | 1.0 | PASS |
| 6F.H.B_DOOR | B戶住宅入口 | 1.0 | 1.0 | PASS |
| 6F.H.B_DOOR_APPROACH | B戶入口前走廊側淨寬 | 1.0 | 3.2 | PASS |
| 6F.A.PATH | A戶玄關→客廳通道 | 1.2 | 2.5 | PASS |
| 6F.A.LIVING | A戶客廳通道（沙發與電視櫃之間） | 1.2 | 1.95 | PASS |
| 6F.A.HALL_W | A戶臥室／衛浴前通道 | 1.2 | 1.4 | PASS |
| 6F.A.BED_DOOR | A戶主臥入口 | 0.9 | 0.9 | PASS |
| 6F.A.BATH_DOOR | A戶衛浴入口 | 0.9 | 0.9 | PASS |
| 6F.A.CLOSET_DOOR | A戶更衣間入口 | 0.9 | 0.9 | PASS |
| 6F.A.BED_SIDE_N | A戶床側通行（北） | 0.8 | 0.85 | PASS |
| 6F.A.BED_SIDE_S | A戶床側通行（南，衣櫃前） | 0.8 | 0.85 | PASS |
| 6F.A.BED_END | A戶床尾通行 | 1.0 | 2.1 | PASS |
| 6F.A.KITCHEN | A戶廚房操作通道（廚具前） | 1.2 | 1.85 | PASS |
| 6F.A.DINING | A戶廚房側→陽台通道 | 1.2 | 4.7 | PASS |
| 6F.B.PATH | B戶玄關→客餐廳通道 | 1.2 | 5.45 | PASS |
| 6F.B.CORRIDOR | B戶主臥前通道 | 1.2 | 1.5 | PASS |
| 6F.B.LIVING | B戶客廳通道（沙發與電視櫃之間） | 1.2 | 1.4 | PASS |
| 6F.B.BED_DOOR | B戶主臥入口 | 0.9 | 0.9 | PASS |
| 6F.B.BATH_DOOR | B戶衛浴入口 | 0.9 | 0.9 | PASS |
| 6F.B.CLOSET_DOOR | B戶更衣間入口 | 0.9 | 0.9 | PASS |
| 6F.B.BED_SIDE_W | B戶床側通行（西） | 0.8 | 0.8 | PASS |
| 6F.B.BED_SIDE_E | B戶床側通行（東） | 0.8 | 1.1 | PASS |
| 6F.B.BED_END | B戶床尾通行 | 1.0 | 1.2 | PASS |
| 6F.B.KITCHEN | B戶廚房操作通道（廚具前） | 1.2 | 1.45 | PASS |
| 6F.A.TERRACE | A戶陽台通行（長向） | 1.2 | 3.9 | PASS |
| 6F.B.TERRACE | B戶陽台通行（長向） | 1.2 | 6.0 | PASS |
| 6F.A.TERRACE_OUT | A戶外伸陽台通行 | 1.2 | 6.3 | PASS |
| 6F.B.TERRACE_OUT | B戶外伸陽台通行 | 1.2 | 5.8 | PASS |
| RF.C.LOBBY_DEPTH_A | 電梯A等候區淨深 | 3.0 | 4.05 | PASS |
| RF.C.LOBBY_DEPTH_B | 電梯B等候區淨深 | 3.0 | 4.05 | PASS |
| RF.C.STAIR_DOOR | 樓梯間入口淨寬 | 1.2 | 1.2 | PASS |
| RF.C.LIFT_A_DOOR | 電梯A門淨寬 | 1.2 | 1.2 | PASS |
| RF.C.LIFT_B_DOOR | 電梯B門淨寬 | 1.2 | 1.2 | PASS |
| RF.RF.RING_S | 環狀步道（南） | 1.8 | 2.25 | PASS |
| RF.RF.RING_N | 環狀步道（北） | 1.8 | 1.95 | PASS |
| RF.RF.RING_W | 環狀步道（西） | 1.8 | 2.25 | PASS |
| RF.RF.RING_E | 環狀步道（東） | 1.8 | 2.25 | PASS |
| RF.RF.SPUR | 涼亭步道 | 1.8 | 2.25 | PASS |
| RF.RF.PH_DOOR | 屋頂梯廳南出口 | 1.2 | 1.6 | PASS |
| RF.RF.PH_DOOR_E | 屋頂梯廳東出口 | 1.2 | 1.2 | PASS |

## 外牆與無柱

| ID | 項目 | 量測 | 結果 |
|---|---|---|---|
| ENV.1F.FRONT | 1F FRONT 外牆（實牆＋窗）存在 | 實牆 25.7 m²（立面 102.2 m² 的 25%），窗 2 樘 | PASS |
| ENV.1F.BACK | 1F BACK 外牆（實牆＋窗）存在 | 實牆 93.9 m²（立面 102.2 m² 的 92%），窗 1 樘 | PASS |
| ENV.1F.LEFT | 1F LEFT 外牆（實牆＋窗）存在 | 實牆 50.7 m²（立面 76.7 m² 的 66%），窗 1 樘 | PASS |
| ENV.1F.RIGHT | 1F RIGHT 外牆（實牆＋窗）存在 | 實牆 39.7 m²（立面 76.7 m² 的 52%），窗 1 樘 | PASS |
| ENV.1F.CEILING | 1F 天花板 | 1 件，淨高 5.38 m | PASS |
| ENV.2F.FRONT | 2F FRONT 外牆（實牆＋窗）存在 | 實牆 22.1 m²（立面 80.6 m² 的 27%），窗 2 樘 | PASS |
| ENV.2F.BACK | 2F BACK 外牆（實牆＋窗）存在 | 實牆 77.6 m²（立面 80.6 m² 的 96%），窗 1 樘 | PASS |
| ENV.2F.LEFT | 2F LEFT 外牆（實牆＋窗）存在 | 實牆 45.6 m²（立面 60.5 m² 的 75%），窗 1 樘 | PASS |
| ENV.2F.RIGHT | 2F RIGHT 外牆（實牆＋窗）存在 | 實牆 39.6 m²（立面 60.5 m² 的 65%），窗 1 樘 | PASS |
| ENV.2F.CEILING | 2F 天花板 | 1 件，淨高 4.08 m | PASS |
| ENV.3F.FRONT | 3F FRONT 外牆（實牆＋窗）存在 | 實牆 27.1 m²（立面 75.2 m² 的 36%），窗 2 樘 | PASS |
| ENV.3F.BACK | 3F BACK 外牆（實牆＋窗）存在 | 實牆 71.7 m²（立面 75.2 m² 的 95%），窗 1 樘 | PASS |
| ENV.3F.LEFT | 3F LEFT 外牆（實牆＋窗）存在 | 實牆 51.9 m²（立面 56.4 m² 的 92%），窗 2 樘 | PASS |
| ENV.3F.RIGHT | 3F RIGHT 外牆（實牆＋窗）存在 | 實牆 34.5 m²（立面 56.4 m² 的 61%），窗 1 樘 | PASS |
| ENV.3F.CEILING | 3F 天花板 | 1 件，淨高 3.68 m | PASS |
| ENV.4F.FRONT | 4F FRONT 外牆（實牆＋窗）存在 | 實牆 27.1 m²（立面 75.2 m² 的 36%），窗 2 樘 | PASS |
| ENV.4F.BACK | 4F BACK 外牆（實牆＋窗）存在 | 實牆 71.7 m²（立面 75.2 m² 的 95%），窗 1 樘 | PASS |
| ENV.4F.LEFT | 4F LEFT 外牆（實牆＋窗）存在 | 實牆 51.9 m²（立面 56.4 m² 的 92%），窗 2 樘 | PASS |
| ENV.4F.RIGHT | 4F RIGHT 外牆（實牆＋窗）存在 | 實牆 34.5 m²（立面 56.4 m² 的 61%），窗 1 樘 | PASS |
| ENV.4F.CEILING | 4F 天花板 | 1 件，淨高 3.68 m | PASS |
| ENV.5F.FRONT | 5F FRONT 外牆（實牆＋窗）存在 | 實牆 50.5 m²（立面 69.8 m² 的 72%），窗 3 樘 | PASS |
| ENV.5F.BACK | 5F BACK 外牆（實牆＋窗）存在 | 實牆 69.8 m²（立面 69.8 m² 的 100%），窗 0 樘 | PASS |
| ENV.5F.LEFT | 5F LEFT 外牆（實牆＋窗）存在 | 實牆 52.4 m²（立面 52.4 m² 的 100%），窗 0 樘 | PASS |
| ENV.5F.RIGHT | 5F RIGHT 外牆（實牆＋窗）存在 | 實牆 26.3 m²（立面 52.4 m² 的 50%），窗 2 樘 | PASS |
| ENV.5F.CEILING | 5F 天花板 | 1 件，淨高 3.58 m | PASS |
| ENV.6F.FRONT | 6F FRONT 外牆（實牆＋窗）存在 | 實牆 50.5 m²（立面 69.8 m² 的 72%），窗 3 樘 | PASS |
| ENV.6F.BACK | 6F BACK 外牆（實牆＋窗）存在 | 實牆 69.8 m²（立面 69.8 m² 的 100%），窗 0 樘 | PASS |
| ENV.6F.LEFT | 6F LEFT 外牆（實牆＋窗）存在 | 實牆 52.4 m²（立面 52.4 m² 的 100%），窗 0 樘 | PASS |
| ENV.6F.RIGHT | 6F RIGHT 外牆（實牆＋窗）存在 | 實牆 26.3 m²（立面 52.4 m² 的 50%），窗 2 樘 | PASS |
| ENV.6F.CEILING | 6F 天花板 | 1 件，淨高 3.58 m | PASS |
| ENV.RF.RAIL | 屋頂周邊安全護欄（1.2 m） | 4 段 | PASS |
| COL.1F | 1F 室內無獨立柱體（幾何偵測） | 0 支 | PASS |
| COL.2F | 2F 室內無獨立柱體（幾何偵測） | 0 支 | PASS |
| COL.3F | 3F 室內無獨立柱體（幾何偵測） | 0 支 | PASS |
| COL.4F | 4F 室內無獨立柱體（幾何偵測） | 0 支 | PASS |
| COL.5F | 5F 室內無獨立柱體（幾何偵測） | 0 支 | PASS |
| COL.6F | 6F 室內無獨立柱體（幾何偵測） | 0 支 | PASS |
| COL.RF | RF 屋頂梯廳內無獨立柱體 | 0 支（戶外涼亭柱 4 支，屬戶外景觀構造） | PASS |

## 方法限制（誠實揭露）

- 柵格解析度 5 cm，採保守判定（牆邊格算障礙），量測值可能比真實少最多約 5 cm。
- 沙發、床、跑步機等大型家具的錨點採「接近距離」規則（家具邊緣 + 0.15 m + 人物半徑），屬建模假設，Phase 6 會改用 NavMesh 實測。
- 未使用 Recast NavMesh、shapely、pytest、Playwright（本機未安裝且未經同意不安裝）；導航以自寫柵格演算法完成。
- 多人動態行為、電梯 Runtime、排隊避讓：NOT TESTED（Phase 6）。
