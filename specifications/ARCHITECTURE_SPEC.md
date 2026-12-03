# ARCHITECTURE_SPEC — 建築主體規格（Phase 2 鎖定值）

> 上位：Master Spec §04–§06、§16–§17。數值 SSOT：`scripts/blueprint_v3.py` → `blueprints/BuildingBlueprint.json`、`FloorRegistry.json`、`StructuralGrid.json`。
> 狀態：Gate A 待確認。

## 主體
- 外框 18.0 × 14.0 m（x −9…9、y −7…7）；室內 17.5 × 13.5 m。
- 牆厚：外牆 0.25、核心牆 0.20、分戶牆 0.20、室內隔間／玻璃隔間 0.12 m；樓板 0.32 m。
- 室內柱：0（StructuralGrid.interior_columns = 0）；外牆＋核心牆＋分戶牆承重。

## 樓層類型
| 類型 | Stable ID 樣式 | 樓高 | 天花內管線空間 | 淨高 |
|---|---|---|---|---|
| LOBBY | FL-LOBBY | 6.0 | 0.3 | 5.38 |
| REC | FL-REC | 4.8 | 0.4 | 4.08 |
| OFFICE | FL-OFF-<專案> / FL-OFF-VACANT-nn | 4.5 | 0.5 | 3.68 |
| RES | FL-RES-nnn | 4.2 | 0.3 | 3.58 |
| ROOF | FL-ROOF | 機房 3.6 | — | — |

## 樓層組合規則
- 順序：1F LOBBY → 2F REC → OFFICE × max(1, 專案數) → RES × max(1, ceil(員工數/2)) → RF。
- Stable ID 與樓層編號分離（樓層增減時 ID 不變）。
- 情境 S0／S1／S2_2p_4e（graybox）／S3／S5／S10 定義於 FloorRegistry.scenarios。

## 外殼
- 四面外牆皆為實牆＋窗洞（窗為獨立玻璃物件，歸 ARCH_WINDOWS）；每層有天花板（核心區除外）。
- 露台：REC 前側全寬、OFFICE 前側 x 2.0…8.6、RES A 戶前側、B 戶右側；欄杆 1.1 m。
- 驗證：`validate_geometry.py` ENV.*、COL.*。
