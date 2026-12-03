# REQUIREMENTS — 已確認需求與 Requirement ID

來源：`specifications/AI_GREEN_TOWER_V3_MASTER_SPEC.md`（V3.1，最高優先）。

ID 規則：`R-<領域>-<序號>`。「§」指規格書章節。

追溯（需求 → 實作 → 驗證 → 證據）見 `validation/REQUIREMENTS_TRACEABILITY_MATRIX.md`。

## 核心（§03，不可違反）

| ID | 需求 |
|---|---|
| R-CORE-01 | 人員動線優先於室內設計及裝潢 |
| R-CORE-02 | 每個專案對應一層辦公樓層；沒有專案時至少保留一層辦公室 |
| R-CORE-03 | 同一專案可有不同 AI Provider 的 Agent；Agent 可跨專案、跨樓層 |
| R-CORE-04 | 所有樓層最左側固定一座連續樓梯 |
| R-CORE-05 | 所有樓層正中央固定兩部並排電梯 |
| R-CORE-06 | 電梯井及樓梯間完全上下對齊 |
| R-CORE-07 | 正常上下樓必須經過電梯或樓梯 |
| R-CORE-08 | 正式室內空間不得出現獨立柱體 |
| R-CORE-09 | 所有樓層具完整建築牆體及合理隔間 |
| R-CORE-10 | 所有房間具真實門洞及可通行入口 |
| R-CORE-11 | 每層住宅固定兩戶；沒有員工時至少保留一層雙戶住宅 |
| R-CORE-12 | 每戶室內淨使用面積 20 坪（≥ 66.12 m²） |
| R-CORE-13 | 每戶一房、一廳、一衛浴、開放式廚房、私人大露台 |
| R-CORE-14 | 屋頂永遠為空中花園 |
| R-CORE-15 | 智慧剖切只影響視覺，不影響碰撞及導航 |
| R-CORE-16 | 真實 Agent 事件優先；不得生成虛假 Agent |
| R-CORE-17 | 不得為通過測試降低驗收標準 |
| R-CORE-18 | 未經驗收不得大量製作精細樓層 |
| R-CORE-19 | 不得用 AI 生圖冒充 Blender 建模成果 |

## 建築（§04–§10）

| ID | 需求 |
|---|---|
| R-ARCH-01 | 樓層順序：1F 接待 → 2F 娛樂 → 辦公層 → 住宅層 → RF |
| R-ARCH-02 | officeFloors = max(1, projects)；residentialFloors = max(1, ceil(employees / 2)) |
| R-ARCH-03 | 主體約 18 × 14 m；不足時以幾何計算調整，不得恢復舊版大樓層 |
| R-ARCH-04 | 樓高 1F 6.0、2F 4.8、辦公 4.5、住宅 4.2 m；樓板 0.30–0.35 m；淨高扣樓板與天花 |
| R-ARCH-05 | 統一世界座標（Blender Z-up，原點 1F 地坪中心，前 = −Y） |
| R-ARCH-06 | 交通核心：樓梯、雙電梯、電梯廳、公共走廊、管道間位置固定 |
| R-ARCH-07 | 電梯：等候區、出口淨空區、門不正對住戶入口、井道與樓板開孔 |
| R-ARCH-08 | 樓梯：連續、級高合理、淨寬、淨高、平台、扶手 |
| R-ARCH-09 | 露台可在主體外延伸，須計入外觀與碰撞 |

## 樓層（§11–§15）

| ID | 需求 |
|---|---|
| R-FL-01 | 1F 接待中心：入口、接待櫃檯、等候、會客、臨時工作區、電梯廳 |
| R-FL-02 | 2F 娛樂中心：撞球、健身、閱讀、交誼、露台 |
| R-FL-03 | 辦公層：專案辦公區、會議室、專注室、休憩、訪客座位、露台 |
| R-FL-04 | 住宅層：公共走廊、A／B 兩戶、玄關、客廳、臥室、衛浴、廚房、露台 |
| R-FL-05 | RF：空中花園、環狀步道、機房、遮蔽涼亭 |

## 驗證（§41–§46）

| ID | 需求 |
|---|---|
| R-VAL-01 | 幾何驗證：核心對齊、井道、樓板開孔、樓梯連續、外牆、無柱 |
| R-VAL-02 | 家具與人物占位；淨寬與家具操作空間 |
| R-VAL-03 | 門扇開啟範圍不受阻 |
| R-VAL-04 | §42 強制路徑全部可達（多種人物半徑） |
| R-VAL-05 | 測試結果只能是 PASS／FAIL／BLOCKED／NOT TESTED／INCONCLUSIVE |
| R-VAL-06 | 多人行為測試（§43）、動態樓層測試（§44） |

## 文件、Git、流程（§47–§51）

| ID | 需求 |
|---|---|
| R-DOC-01 | 根目錄 10 份持久化文件與 specifications/ |
| R-GIT-01 | 不覆蓋未提交修改；保留舊版；Phase checkpoint；大型二進位不全加入歷史；驗收前不覆蓋 Pages |
| R-GATE-01 | Gate A–D 需使用者明確確認；AI 不得自行批准 |

## 美術、網頁、Agent（Phase 3 之後）

| ID | 需求 | 階段 |
|---|---|---|
| R-ART-01 | Golden Floor 精細建模、PBR、燈光、寫實植栽 | Phase 3／Gate B |
| R-WEB-01 | 模組化 GLB、Smart Cutaway、多視角、白天夜間 | Phase 5／Gate C |
| R-NAV-01 | NavMesh、Collision Mesh、電梯 Runtime、避障 | Phase 6 |
| R-AGT-01 | 多 Provider Collector、跨專案、跨裝置同步 | Phase 7 |
