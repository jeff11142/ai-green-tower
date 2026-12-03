# NAVIGATION_SPEC — 人員導航規格

> 上位：Master Spec §20、§33–§35、§41–§43。SSOT：`blueprints/NavigationSpec.json`。報告：`validation/PATH_REACHABILITY_REPORT.md`。

## Phase 2（靜態，已實作）
- 人物半徑 0.28／0.35／0.40 m；身高 1.5–1.95 m；碰撞帶 0.05–1.95 m。
- 柵格 5 cm；障礙＝牆、門框、家具、人物占位在 6 個高度的剖面；支撐＝樓板頂面。
- 可走＝精確歐氏距離 ≥ 半徑；4 向連通 BFS；路徑淨寬＝整條路徑最大可通過半徑 × 2。
- 錨點到達：錨點在家具外 → 距離 ≤ 0.45 + r；錨點在家具內（床、沙發、跑步機）→ 距離 ≤ 最近邊距 + 0.15 + r（D-08）。
- 強制路徑（§42）各層全部列在 FloorLayouts.paths；反向測試：住宅兩戶在封閉公共走廊後不可互通。
- 跨樓層：本層→核心 ＋ 核心垂直連續 ＋ 核心→目標。
- 剖切只改可見性；COLLISION 與 NAV_WALKABLE 網格獨立。

## Phase 6（未實作，NOT TESTED）
- Recast NavMesh、Collision Mesh 匯出、電梯 Runtime 與排隊、樓梯導航、避障、門扇／家具互動、多人行為（§43）。
