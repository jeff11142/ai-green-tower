# VERTICAL_CORE_SPEC — 固定垂直交通核心規格（Phase 2 鎖定值）

> 上位：Master Spec §07–§09、§33。SSOT：`blueprints/VerticalCoreBlueprint.json`、`StaircaseSpec.json`、`ElevatorSpec.json`。
> 所有樓層只改變 Z 標高與踏階／平台；平面座標一律相同。狀態：Gate A 待確認。

## 樓梯（最左側）
- 樓梯間室內 x −8.75…−5.35、y −0.49…6.75；梯段 W x −8.75…−7.15、E x −6.95…−5.35（淨寬量測 1.5 m）。
- 梯井 x −7.15…−6.95：沿每一梯段設 1.0 m 玻璃欄杆，不做全高牆（D-05）。
- 前平台 y −0.49…1.31（深 1.8 m）；樓梯門在東牆 y 0.6、淨寬 1.2 m，開向公共走廊。
- 級深 0.28 m；級數／級高：1F 36／0.1667（四跑雙 U）、2F 28／0.1714、辦公 26／0.1731、住宅 24／0.175。
- 淨高 ≥ 2.1 m（實測最小 2.55 m，1F）；兩側扶手。

## 雙電梯（正中央）
- 中心線 x = 0；井道 A x −3.0…−0.2、B x 0.2…3.0，y 3.75…6.75（2.8 × 3.0 m）。
- 車廂淨 2.0 × 2.2 m、6 人；門淨寬 1.2 m，門中心 x ±1.6，朝 −Y。
- 底坑 1.5 m；頂部機房上方 1.4 m 緩衝；服務所有樓層＋RF。
- 電梯廳 x −3.2…3.2、y 0.55…3.55（淨深 ≥ 3.0 m）。出口淨空區在門前，排隊區在兩側，不得重疊。
- Runtime 狀態（Phase 6）：IDLE、MOVING_UP/DOWN、ARRIVING、DOOR_OPENING、ALIGHTING、BOARDING、DOOR_CLOSING、OUT_OF_SERVICE。

## 其他
- MEP 管道間 x −5.15…−3.2、y 3.55…6.75。
- 樓板開孔：樓梯（前平台除外）、電梯 A、B、MEP 立管；各層相同。
- 公共走廊 x −5.15…3.2、y −0.5…3.55。
- 錨點：STAIR_ENTRY/EXIT/LANDING、ELEVATOR_x_QUEUE/ENTRY/EXIT/CAR。
- 驗證：CORE.ALIGN、SHAFT、SLAB、STAIR.*（`validation/CORE_ALIGNMENT_REPORT.md`）；圖 A-004～A-007。
