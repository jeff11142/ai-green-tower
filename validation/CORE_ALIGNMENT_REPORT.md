# 交通核心對齊報告（Core Alignment Report）

> 自動產生：`python scripts/phase2_reports.py`（2026-12-03）。資料來源為 `validation/*_results.json`（Blender 實際幾何量測）與 `blueprints/*.json`。請勿手改。

## 固定核心幾何（VerticalCoreBlueprint.json）

| 元件 | 平面範圍 (x0, y0, x1, y1) m | 備註 |
|---|---|---|
| 樓梯間（室內） | (-8.75, -0.49, -5.35, 6.75) | 雙跑梯段 W [-8.75, -7.15]、E [-6.95, -5.35]；梯井 [-7.15, -6.95]：梯井 0.20 m：沿每一梯段設 1.0 m 高玻璃欄杆（不做全高梯井牆，避免 1F 雙 U 平台被上層梯井牆壓低淨高） |
| 電梯核心外框 | (-3.2, 3.55, 3.2, 6.75) | 雙電梯並排，中心線 x = 0 |
| 設備管道間 MEP | (-5.15, 3.55, -3.2, 6.75) | 垂直管道 |
| 電梯廳 | (-3.2, 0.55, 3.2, 3.55) | 等候區＋出口淨空區 |
| 公共走廊 | (-5.15, -0.5, 3.2, 3.55) | 連接樓梯門、電梯廳與各戶／各室 |
| 電梯 A 井道 | (-3.0, 3.75, -0.2, 6.75) | 車廂淨尺寸 (-2.6, 3.95, -0.6, 6.15)；門中心 x -1.6，淨寬 1.2 m，門朝 -Y |
| 電梯 B 井道 | (0.2, 3.75, 3.0, 6.75) | 車廂淨尺寸 (0.6, 3.95, 2.6, 6.15)；門中心 x 1.6，淨寬 1.2 m，門朝 -Y |
| 樓板開孔 | stair (-8.75, 1.31, -5.35, 6.75)；lift_A (-3.0, 3.75, -0.2, 6.75)；lift_B (0.2, 3.75, 3.0, 6.75)；mep_riser (-4.95, 4.0, -3.4, 6.55) | 各層相同 |

所有樓層的樓梯、雙電梯井、管道間平面座標都直接讀同一份核心 JSON，模型、平面圖與驗證腳本共用同一個來源。

## 各層平面位置一致（PASS 7）

| ID | 項目 | 量測 | 要求 | 結果 |
|---|---|---|---|---|
| CORE.ALIGN.CORE.LIFT.E | CORE.LIFT.E 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |
| CORE.ALIGN.CORE.LIFT.MID | CORE.LIFT.MID 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |
| CORE.ALIGN.CORE.LIFT.S | CORE.LIFT.S 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |
| CORE.ALIGN.CORE.LIFT.W | CORE.LIFT.W 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |
| CORE.ALIGN.CORE.MEP.S | CORE.MEP.S 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |
| CORE.ALIGN.CORE.STAIR.E | CORE.STAIR.E 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |
| CORE.ALIGN.CORE.STAIR.S | CORE.STAIR.S 各層水平位置一致 | 7 層，1 種平面位置 | 1 種 | PASS |

## 井道淨空與樓板開孔（PASS 28）

| ID | 項目 | 量測 | 要求 | 結果 |
|---|---|---|---|---|
| CORE.SHAFT_A | 電梯A井道自底坑至屋頂淨空（無樓板／構件侵入） | 0 個侵入物件 | 0 | PASS |
| CORE.SHAFT_B | 電梯B井道自底坑至屋頂淨空（無樓板／構件侵入） | 0 個侵入物件 | 0 | PASS |
| SLAB.1F.lift_A | 1F 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.1F.lift_B | 1F 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.2F.stair | 2F 樓板開口 stair | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.2F.lift_A | 2F 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.2F.lift_B | 2F 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.2F.mep_riser | 2F 樓板開口 mep_riser | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.3F.stair | 3F 樓板開口 stair | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.3F.lift_A | 3F 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.3F.lift_B | 3F 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.3F.mep_riser | 3F 樓板開口 mep_riser | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.4F.stair | 4F 樓板開口 stair | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.4F.lift_A | 4F 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.4F.lift_B | 4F 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.4F.mep_riser | 4F 樓板開口 mep_riser | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.5F.stair | 5F 樓板開口 stair | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.5F.lift_A | 5F 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.5F.lift_B | 5F 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.5F.mep_riser | 5F 樓板開口 mep_riser | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.6F.stair | 6F 樓板開口 stair | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.6F.lift_A | 6F 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.6F.lift_B | 6F 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.6F.mep_riser | 6F 樓板開口 mep_riser | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.RF.stair | RF 樓板開口 stair | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.RF.lift_A | RF 樓板開口 lift_A | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.RF.lift_B | RF 樓板開口 lift_B | 0.00 m² 被樓板覆蓋 | 0 | PASS |
| SLAB.RF.mep_riser | RF 樓板開口 mep_riser | 0.00 m² 被樓板覆蓋 | 0 | PASS |

## 樓梯連續、級高、寬度與淨高（PASS 24）

| ID | 項目 | 量測 | 要求 | 結果 |
|---|---|---|---|---|
| STAIR.CONT.1F | 1F→2F 樓梯連續（36 級 × 16.67 cm） | 抵達 6.001 m | 6.000 m | PASS |
| STAIR.RISER.1F | 1F 級高／級深 | 16.67 / 28 cm | 16–18 / 28–30 cm | PASS |
| STAIR.WIDTH.1F | 1F 梯段扶手間淨寬 | [1.5, 1.5] | ≥ 1.50 m | PASS |
| STAIR.HEAD.1F | 1F 梯段／平台頭部淨高 | 2.55 | ≥ 2.20 m | PASS |
| STAIR.CONT.2F | 2F→3F 樓梯連續（28 級 × 17.14 cm） | 抵達 10.799 m | 10.800 m | PASS |
| STAIR.RISER.2F | 2F 級高／級深 | 17.14 / 28 cm | 16–18 / 28–30 cm | PASS |
| STAIR.WIDTH.2F | 2F 梯段扶手間淨寬 | [1.5, 1.5] | ≥ 1.50 m | PASS |
| STAIR.HEAD.2F | 2F 梯段／平台頭部淨高 | 4.034 | ≥ 2.20 m | PASS |
| STAIR.CONT.3F | 3F→4F 樓梯連續（26 級 × 17.31 cm） | 抵達 15.301 m | 15.300 m | PASS |
| STAIR.RISER.3F | 3F 級高／級深 | 17.31 / 28 cm | 16–18 / 28–30 cm | PASS |
| STAIR.WIDTH.3F | 3F 梯段扶手間淨寬 | [1.5, 1.5] | ≥ 1.50 m | PASS |
| STAIR.HEAD.3F | 3F 梯段／平台頭部淨高 | 4.05 | ≥ 2.20 m | PASS |
| STAIR.CONT.4F | 4F→5F 樓梯連續（26 級 × 17.31 cm） | 抵達 19.801 m | 19.800 m | PASS |
| STAIR.RISER.4F | 4F 級高／級深 | 17.31 / 28 cm | 16–18 / 28–30 cm | PASS |
| STAIR.WIDTH.4F | 4F 梯段扶手間淨寬 | [1.5, 1.5] | ≥ 1.50 m | PASS |
| STAIR.HEAD.4F | 4F 梯段／平台頭部淨高 | 3.733 | ≥ 2.20 m | PASS |
| STAIR.CONT.5F | 5F→6F 樓梯連續（24 級 × 17.50 cm） | 抵達 24.000 m | 24.000 m | PASS |
| STAIR.RISER.5F | 5F 級高／級深 | 17.50 / 28 cm | 16–18 / 28–30 cm | PASS |
| STAIR.WIDTH.5F | 5F 梯段扶手間淨寬 | [1.5, 1.5] | ≥ 1.50 m | PASS |
| STAIR.HEAD.5F | 5F 梯段／平台頭部淨高 | 3.75 | ≥ 2.20 m | PASS |
| STAIR.CONT.6F | 6F→RF 樓梯連續（24 級 × 17.50 cm） | 抵達 28.200 m | 28.200 m | PASS |
| STAIR.RISER.6F | 6F 級高／級深 | 17.50 / 28 cm | 16–18 / 28–30 cm | PASS |
| STAIR.WIDTH.6F | 6F 梯段扶手間淨寬 | [1.5, 1.5] | ≥ 1.50 m | PASS |
| STAIR.HEAD.6F | 6F 梯段／平台頭部淨高 | 3.455 | ≥ 2.20 m | PASS |

## 對應圖面

- `drawings/core/A-004`～`A-007`：核心放大平面、疊合比對（Overlay）、樓梯剖面、電梯剖面。
- `renders/phase2/GB_section_stair.png`、`GB_section_core.png`：Blender 實際模型剖面。
