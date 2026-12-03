# AI Green Tower V3.1
# Boutique Vertical AI Campus
# Master Development Specification & Execution Protocol

---

# PART A｜專案總體規格

## 01. 專案背景

目前專案名稱：AI Green Tower。

現有部署網站：

https://jeff11142.github.io/ai-green-tower/

本次任務為現有專案的完整建築重構、視覺品質提升、人物行為改善及動態 Agent 生態系統整合。

不是另外建立一個與現有專案無關的 Demo。

請先完整檢查現有本機 Repository、Blender 原始模型、建模腳本、GLB 資產、網頁 Runtime、Agent Collector、角色系統、導航系統及 GitHub Pages 部署架構。

保留所有仍然適用的既有功能。

不得因建築重構而破壞現有真實 Agent 監控功能。

本文件為最新且最高優先級的完整專案規格。

若先前任何文件、對話、平面圖、建模腳本或模型與本文件發生衝突，以本文件為準。

但不得擅自覆蓋使用者尚未提交的修改。

---

## 02. 產品定位

AI Green Tower 是一棟根據真實 AI Agent 工作事件運作的精品垂直辦公生活大樓。

整體定位：

- 精品小型專案辦公室。
- 現代精品飯店式接待中心。
- 員工私人娛樂會所。
- 高品質私人住宅。
- 屋頂空中花園。
- 寫實3D建築。
- 動態樓層系統。
- 跨專案 Agent 協作。
- 跨 AI Provider 監控。
- 跨裝置工作狀態同步。
- 具有合理生活行為的虛擬員工生態。

我不要大型企業總部，也不要每層擺放數十張辦公桌。

一般專案同時運作的 AI Agent 數量不會太多，因此辦公樓層應該採用精緻、緊湊的小型辦公室設計。

建築必須具有真正的室內空間，而不是只有地板、家具及後方背景牆的展示平台。

---

## 03. 不可違反的核心需求

以下為最高優先級：

1. 人員動線優先於室內設計及裝潢。
2. 每個專案對應一層辦公樓層。
3. 同一個專案可以存在不同 AI Provider 的 Agent。
4. 同一個 Agent 可以跨專案及跨樓層工作。
5. 所有樓層最左側固定一座連續樓梯。
6. 所有樓層正中央固定兩部並排電梯。
7. 所有樓層的電梯井及樓梯間必須完全上下對齊。
8. 所有人員正常上下樓必須經過電梯或樓梯。
9. 所有正式室內空間不得出現獨立柱體。
10. 所有樓層必須具有完整建築牆體及合理隔間。
11. 所有房間必須具有真實門洞及可通行入口。
12. 每層住宅固定兩戶。
13. 每戶住宅室內淨使用面積20坪。
14. 每戶住宅為一房、一廳、一衛浴、開放式廚房及一個私人大露台。
15. 沒有專案時至少保留一層辦公室。
16. 沒有員工時至少保留一層雙戶住宅。
17. 屋頂永遠為空中花園。
18. 智慧剖切只影響視覺，不影響碰撞及導航。
19. 真實 Agent 工作事件優先於人物視覺動畫。
20. 不得生成虛假 Agent 冒充真實員工。
21. 不得為了通過測試而降低驗收標準。
22. 不得未經驗收就大量製作所有精細樓層。
23. 不得使用 AI 生圖冒充 Blender 實際建模成果。

若空間不足，應調整建築外框及房間格局，不得縮減已確認的住宅面積或必要人員動線。

---

# PART B｜建築與樓層規格

## 04. 動態樓層架構

整棟建築由下至上：

### 1F：接待中心

固定存在。

### 2F：娛樂中心

固定存在。

### 3F起：專案辦公樓層

依實際專案數量動態增加。

每個獨立專案使用一層辦公室。

### 所有辦公樓層上方：員工住宅

每層固定兩戶私人住宅。

依有效住宅分配需求動態增加。

### RF：空中花園

永遠位於整棟建築最上方。

樓層計算：

officeFloorCount = max(1, projectCount)

minimumResidentialFloorCount = max(1, ceil(eligibleEmployeeCount / 2))

實際住宅樓層數量還必須考慮既有有效住宅分配及保留政策。

totalFloorCount = 2 + officeFloorCount + residentialFloorCount

屋頂花園不計入上述地上樓層數量。

### 初始狀態

0個專案、0位員工：

- 1F：接待中心。
- 2F：娛樂中心。
- 3F：空置辦公室。
- 4F：兩戶空置住宅。
- RF：空中花園。

### 動態擴充範例

2個專案、4位具有住宅資格的員工：

- 1F：接待中心。
- 2F：娛樂中心。
- 3F：專案A。
- 4F：專案B。
- 5F：住宅A、B。
- 6F：住宅C、D。
- RF：空中花園。

新增專案時，必須在辦公區增加樓層，而不是在住宅或屋頂上方增加辦公室。

所有住宅樓層始終位於辦公樓層上方。

樓層 Stable ID 與實際樓層編號必須分離。

不得因新增樓層而改變既有 Agent 身分、專案歸屬或住宅分配。

樓層刪除前必須確認沒有有效任務、住宅分配、人員或正在進行的交通行為。

---

## 05. 建築尺寸及比例

本次建築必須明顯小於舊版大型辦公樓層。

初始設計參數：

- 建築主體寬度：18m。
- 建築主體深度：14m。
- 標準樓層主體面積：約252㎡。
- 一樓 Floor-to-Floor Height：6m。
- 二樓 Floor-to-Floor Height：4.8m。
- 辦公樓層 Floor-to-Floor Height：4.5m。
- 住宅樓層 Floor-to-Floor Height：4.2m。
- 樓板厚度：0.30至0.35m。

上述尺寸為初始設計參數，不是已驗證的最終尺寸。

實際室內淨高須扣除樓板及天花板構造。

必須先計算以下項目能否合理共存：

- 左側連續樓梯。
- 中央雙電梯。
- 公共電梯廳。
- 公共走廊。
- 兩戶各20坪住宅。
- 完整牆體。
- 門窗。
- 家具操作空間。
- 人員通行空間。
- 私人大露台。

若18m × 14m不足，必須以幾何計算找出合理且緊湊的建築尺寸。

不得直接恢復舊版過大的樓層。

不得為了維持初始尺寸而縮減住宅面積、樓梯尺寸或必要通行空間。

住宅露台可在主體外框之外合理延伸，但須計入建築整體外觀、碰撞及結構視覺設計。

各樓層可以具有不同露台配置及外牆變化，但固定垂直交通核心不得移動。

---

## 06. 統一世界座標

Blender：

- X：建築左右方向。
- Y：建築前後方向。
- Z：建築垂直方向。
- 1 Blender Unit = 1 Meter。
- 建築中心線：X = 0。
- 建築正面：-Y。
- 建築後方：+Y。
- 一樓中心地坪為世界座標原點。

面向建築正面並朝建築內部觀察：

- 左側為負X。
- 右側為正X。

若 Runtime 使用 Three.js Y-Up：

- Runtime X = Blender X。
- Runtime Y = Blender Z。
- Runtime Z = -Blender Y。

確認 glTF 匯出器是否已處理座標轉換，避免重複轉換。

建築、碰撞、NavMesh、家具 Anchor、人物位置及樓層標高必須使用一致座標。

---

## 07. 固定垂直交通核心

所有樓層統一配置。

以面向建築正面為基準：

建築後側由左至右：

- 最左側：固定連續樓梯間。
- 正中央：Elevator A。
- 正中央：Elevator B。
- 最右側：依各樓層用途自由配置。

建築前方為主要使用空間及採光面。

兩部電梯並排配置。

兩部電梯組合的中心線必須對齊建築水平中心線。

樓梯固定於建築最左側。

電梯及樓梯出入口均連接公共交通區域。

所有樓層包含屋頂花園均須使用相同核心。

禁止：

- 改變樓梯水平位置。
- 改變電梯水平位置。
- 改變核心朝向。
- 鏡射核心。
- 旋轉核心。
- 不同樓層各自定義不同核心。
- 將樓梯或電梯入口設置於私人房間內。

建立 VerticalCoreBlueprint.json。

統一定義：

- 樓梯間 Bounding Box。
- 樓梯間入口。
- 電梯A Bounding Box。
- 電梯B Bounding Box。
- 電梯門位置及朝向。
- 電梯廳範圍。
- 排隊區。
- 公共走廊連接點。
- 樓板開口。
- 核心牆體。
- Navigation Anchors。
- Collision Bounds。

所有樓層必須引用同一份核心資料。

各樓層只允許改變核心模組的Z軸標高，以及依樓層高度調整樓梯踏階及平台。

---

## 08. 中央雙電梯

整棟建築只有兩部真正運行的電梯。

不得每個樓層各自生成兩個固定車廂。

初始尺寸：

- 單部電梯井：2.8m × 3m。
- 車廂內部：2m × 2.2m。
- 電梯門淨寬：1.2m。
- 電梯等候區淨深：至少3m。
- 單部初始容量：6人。

上述尺寸必須經實際幾何及人物占位驗證。

兩部電梯均須抵達所有樓層及屋頂。

建立：

- 連續電梯井。
- 獨立可移動車廂。
- 車廂門。
- 各樓層固定電梯門。
- 電梯門框。
- 車廂地板。
- 車廂內裝。
- 車廂燈光。
- 樓層顯示器。
- 呼叫按鈕。
- 排隊 Anchor。
- 進入 Anchor。
- 離開 Anchor。
- 車廂內站立位置。

電梯車廂、車廂門及樓層電梯門必須分離建模。

只有車廂抵達且門已開啟時才允許人物進出。

電梯井不得被樓板封住。

不得允許角色走入空電梯井。

電梯排隊不得阻擋：

- 公共主走廊。
- 樓梯入口。
- 另一部電梯出口。
- 房間入口。

---

## 09. 最左側連續樓梯

整棟建築只允許一座連續樓梯。

固定於最左側。

採用U型雙跑或合理多跑樓梯。

最低設計要求：

- 樓梯淨寬：1.5m。
- 平台淨深：1.8m。
- 頭部通行淨高：2.2m。
- 踏階高度：16至18cm。
- 踏階深度：28至30cm。
- 完整扶手。
- 完整安全護欄。
- 樓梯間牆體。
- 樓梯間門框及門扇。
- 正確樓板開口。

必須依每層實際高度計算踏階數量、梯段及平台。

以最高樓層的樓梯需求決定固定樓梯間外框。

不得直接將住宅樓層的樓梯複製至一樓挑高空間。

必須驗證各梯段之間的頭部淨高。

禁止：

- 樓梯通往牆壁。
- 樓梯穿越樓板。
- 樓梯侵入電梯井。
- 樓梯平台沒有出口。
- 樓梯上下層不連續。
- 人員穿越扶手。
- 人員懸空行走。

樓梯必須從一樓連續通往屋頂花園。

---

## 10. 人員動線優先

建築設計順序必須為：

1. 固定垂直交通核心。
2. 電梯廳。
3. 樓梯出入口。
4. 公共主走廊。
5. 次要走廊。
6. 房間出入口。
7. 房間格局。
8. 家具操作空間。
9. 門扇開啟範圍。
10. 植栽及裝飾。

所有樓層必須存在以下連續路徑：

樓梯出口 → 公共走廊 → 各房間。

電梯A出口 → 公共走廊 → 各房間。

電梯B出口 → 公共走廊 → 各房間。

不得要求人物穿越私人住宅、封閉會議室、接待櫃檯或其他私人區域才能抵達公共交通核心。

最低通行淨空設計目標：

| 項目 | 淨空 |
|---|---:|
| 一樓主要通道 | 3m |
| 公共主走廊 | 2.4m |
| 次要走廊 | 1.5m |
| 住宅公共走廊 | 2.4m |
| 住宅主要室內通道 | 1.2m |
| 電梯等候區淨深 | 3m |
| 樓梯淨寬 | 1.5m |
| 樓梯平台淨深 | 1.8m |
| 建築主要入口 | 2.4m |
| 公共房間入口 | 1.2m |
| 會議室入口 | 1m |
| 住宅入口 | 1m |
| 衛浴入口 | 0.9m |
| 辦公椅後方通行空間 | 1.2m |
| 撞球桌周圍操作空間 | 1.5m |
| 床側通行空間 | 0.8m |
| 床尾通行空間 | 1m |
| 廚房操作通道 | 1.2m |
| 屋頂主要步道 | 1.8m |

所有數值以完成牆面、門框、家具、裝潢、花盆及碰撞模型後的實際淨空計算。

不得使用牆體中心線距離冒充通行淨寬。

上述數值為虛擬建築角色通行設計目標，不代表現實建築法規認證。

---

# PART C｜各樓層詳細設計

## 11. 一樓：接待中心

設計定位：

精品飯店式挑高接待大廳。

空間包含：

- 大型玻璃主要入口。
- 入口門廊。
- 接待櫃檯。
- Agent報到區。
- 訪客等候區。
- Permission Request授權處理區。
- 未分配專案的臨時工作區。
- 企業展示牆。
- 公共衛浴。
- 左側固定樓梯。
- 中央雙電梯。
- 寫實室內景觀植栽。

右側優先安排授權處理區、公共衛浴及接待附屬空間。

主要入口必須直接連接公共交通區域。

不得讓人物穿越接待櫃檯或沙發區才能搭乘電梯。

未歸屬任何專案的Agent可以在接待中心使用臨時工作座位。

真實 Permission Request 可以驅動授權等待區的視覺行為，但不得虛構授權事件。

美術方向：

- 米白石材。
- 暖色木質。
- 深灰金屬。
- 精品接待櫃檯。
- 大面積玻璃。
- 間接照明。
- 自然植栽。
- 具有真正挑高空間感。

---

## 12. 二樓：娛樂中心

設計定位：

提供員工放鬆身心的小型精品私人會所。

不需要大型商業健身房、大型餐廳或大型電影院。

空間包含：

- 咖啡吧。
- 飲水區。
- 輕食區。
- 沙發休憩區。
- 電視娛樂區。
- 閱讀區。
- 電玩區。
- 街機或遊戲主機。
- 一張撞球桌。
- 小型健身區。
- 跑步機。
- 飛輪。
- 啞鈴區。
- 公共衛浴。
- 必要更衣空間。
- 景觀露台。
- 左側固定樓梯。
- 中央雙電梯。

右側可以安排健身、更衣及衛浴。

所有娛樂區必須實際可達。

撞球桌及健身器材操作空間不得侵入公共走廊。

咖啡吧排隊不得阻擋交通核心。

建立人物互動 Anchor：

- 坐下。
- 喝水。
- 喝咖啡。
- 閱讀。
- 看電視。
- 打電動。
- 打撞球。
- 跑步。
- 健身。
- 交談。
- 休息。

娛樂行為屬於視覺生活模擬，不得冒充真實AI工作事件。

---

## 13. 三樓起：小型專案辦公室

每個專案使用一層獨立辦公室。

同一個專案可以同時存在 Claude、Codex、Gemini及其他AI Provider。

不得因同一專案使用不同AI Provider而建立重複辦公樓層。

標準辦公樓層初始配置：

- 2個組長工作座位。
- 4個一般Agent工作座位。
- 2個跨專案訪客工作座位。
- 1間4至6人玻璃會議室。
- 1個小型開放協作區。
- 1間專注工作室。
- 1個小型茶水間。
- 1個休憩區。
- 1間公共衛浴。
- 1個景觀露台。
- 左側固定樓梯。
- 中央雙電梯。

初始共8個主要工作座位。

座位容量必須可配置，不得硬編碼。

每張辦公桌具有：

- 獨立進出路徑。
- 座椅操作空間。
- 電腦設備預留位置。
- 坐下 Anchor。
- 起身 Anchor。
- 工作互動 Anchor。

訪客工作區應靠近公共走廊。

跨專案Agent不得為了抵達訪客座位而穿越其他員工工作座位。

會議室必須具有實際玻璃隔間、門框、門扇及可通行門洞。

不得只使用地板顏色代表會議室。

座位不足時可以使用協作區或其他合理工作位置。

不得因座位不足而隱藏真實Agent。

沒有專案時保留一個空置辦公樓層。

沒有員工時座位保持空置。

美術方向：

- 精緻現代辦公室。
- 自然木質。
- 玻璃隔間。
- 高品質辦公桌椅。
- 真實電腦設備。
- 線型照明。
- 自然植栽。
- 明確公共走廊及房間邊界。

---

## 14. 員工住宅樓層

每層固定兩戶私人住宅。

每戶分配給一位具有有效住宅資格的員工。

不得採用多人宿舍、上下舖或共用臥室。

參考台灣精品新建案的一房一廳住宅格局。

每戶必須包含：

- 一間獨立臥室。
- 一間客廳。
- 一間乾濕分離衛浴。
- 一個開放式廚房及餐區。
- 一個玄關及收納區。
- 一個私人大露台。

每戶室內淨使用面積20坪，約66.1㎡。

每戶額外配置約6坪私人大露台，約19.8㎡。

露台面積不計入室內20坪。

公共走廊、電梯、樓梯、設備管道及牆體占用面積不得計入室內20坪。

### 初始面積分配

| 空間 | 面積 |
|---|---:|
| 玄關及收納 | 1.5坪 |
| 客廳 | 5.5坪 |
| 廚房及餐區 | 3坪 |
| 獨立臥室 | 5坪 |
| 衛浴 | 3坪 |
| 室內通道及其他收納 | 2坪 |
| 室內合計 | 20坪 |
| 額外私人露台 | 約6坪 |

各房間面積可依實際格局合理調整，但室內總淨使用面積不得低於20坪。

### 住宅公共區域

每層具有：

- A戶。
- B戶。
- 共用電梯廳。
- 公共走廊。
- 左側固定樓梯。
- 中央雙電梯。
- 必要設備管道。

兩戶均須具有獨立公共入口。

兩戶不得互相連通。

兩戶露台不得互相連通。

不得穿越另一戶住宅才能抵達自己的住宅。

住宅入口不得直接面向電梯車廂內部。

### 玄關

- 獨立住宅入口。
- 鞋櫃。
- 收納櫃。
- 合理落塵區。
- 避免從公共走廊直接看見床鋪。

### 客廳

- 精品沙發。
- 茶几。
- 電視牆。
- 電視櫃。
- 收納空間。
- 落地玻璃門。
- 私人露台入口。

### 獨立臥室

- 雙人床。
- 床頭櫃。
- 衣櫃。
- 書桌或梳妝台。
- 完整實體隔間。
- 獨立房門。
- 自然採光窗戶。

不得將床鋪直接放在客廳。

### 衛浴

- 洗手台。
- 鏡櫃。
- 馬桶。
- 獨立淋浴間。
- 乾濕分離玻璃隔間。
- 合理收納。
- 空間允許時配置浴缸。

衛浴不得只能透過臥室進入。

### 廚房及餐區

- 流理台。
- 電磁爐。
- 冰箱。
- 廚房收納。
- 小型餐桌或中島。

廚房及衛浴優先靠近共用設備管道。

### 私人大露台

- 戶外座椅。
- 小型茶几。
- 自然植栽。
- 景觀照明。
- 排水設計。
- 安全護欄。
- 足夠通行空間。

客廳及臥室均須具有自然採光。

### 住宅美術風格

可支援：

- Japandi。
- Modern Dark Luxury。
- Scandinavian。
- Futuristic Smart Suite。
- French Luxury。
- Industrial Loft。

不同裝潢風格必須使用相同基礎建築格局、碰撞及導航規格。

本階段先完成一種高品質住宅樣板，不需要同時製作全部風格。

沒有員工時，至少保留一層兩戶空置住宅。

---

## 15. RF：空中花園

屋頂永遠位於整棟建築最上方。

必須具有：

- 左側樓梯間出口。
- 中央雙電梯出口。
- 公共電梯廳。
- 環狀散步步道。
- 景觀休憩區。
- 戶外座位。
- 景觀涼亭。
- 自然景觀樹。
- 灌木。
- 觀賞草。
- 花卉。
- 景觀花台。
- 夜間景觀照明。
- 完整安全護欄。

空間允許時配置小型水景。

水景、花台、植栽及家具不得阻擋主要通行路徑。

環狀步道必須完整可通行。

所有休憩區必須實際可達。

必要涼亭支撐構件可以存在，但不得侵入主要通行空間。

---

# PART D｜完整建築、智慧剖切與美術品質

## 16. 完整建築模型

請參考我提供的等角室內建築圖片。

參考圖片主要用於理解：

- 完整室內空間。
- 真實牆體厚度。
- 室內隔間。
- 門框及門扇。
- 房間出入口。
- 公共走廊。
- 家具配置。
- Isometric Cutaway。
- Dollhouse View。

不要求複製圖片中的家具、配色或辦公室格局。

目前網站可能存在只保留後方牆體的問題。

請先檢查原因：

- Blender原始模型沒有建造完整牆體。
- GLB匯出時遺漏。
- Runtime主動隱藏。
- 材質背面剔除。
- 攝影機剖切設定錯誤。

確認原因後再實際修改。

不得直接重複生成已存在的牆體。

每一樓層正式建築模型必須具有：

- 前方外牆。
- 後方外牆。
- 左側外牆。
- 右側外牆。
- 完整樓板。
- 完整天花板。
- 室內隔間牆。
- 真實門洞。
- 門框。
- 門扇。
- 窗框。
- 玻璃。
- 地板踢腳板。
- 露台護欄。
- 公共走廊。
- 固定垂直交通核心。

屋頂花園及開放式露台等戶外空間依其用途保留合理開放邊界，不要求建立封閉外牆及天花板。

所有室內房間必須具有完整空間邊界。

初始牆體厚度：

- 外牆：0.20至0.30m。
- 室內隔間：0.10至0.15m。
- 核心牆體：依幾何及視覺結構需求設計。

不得使用單面Plane取代需要厚度的實體牆壁。

不得只依靠家具、地板顏色或文字標籤區分房間。

---

## 17. 全樓層無獨立柱體

所有正式室內使用空間不得出現獨立柱體。

必要結構應整合至：

- 建築外牆。
- 左側樓梯核心牆。
- 中央電梯核心牆。
- 固定隔間。
- 設備管道間。
- 樓板。
- 天花板內部結構。

可採用合理的長跨距梁或其他隱藏式結構視覺設計。

不得只將柱體隱藏。

不得保留不可見但阻擋人物的柱體碰撞模型。

不得因移除柱體而出現明顯不合理的懸空樓板。

本建築為虛擬建築，不宣稱符合現實建築結構、耐震及消防法規。

---

## 18. 智慧剖切系統 Smart Cutaway

Blender原始模型必須保留完整建築。

不得為了方便觀看室內而永久刪除前方外牆、側面外牆或天花板。

在Runtime根據攝影機位置及觀看模式控制牆體可見性。

### Exterior View

- 顯示完整外牆。
- 顯示完整玻璃及窗戶。
- 顯示所有樓層。
- 顯示完整屋頂。
- 顯示露台及植栽。
- 從外部觀看時具有真正建築外觀。

### Floor Cutaway View

點擊指定樓層後：

- 隱藏其他樓層的視覺模型。
- 隱藏目前樓層天花板。
- 隱藏或降低遮擋視線的外牆。
- 保留不影響觀看的外牆。
- 保留必要室內隔間。
- 保留門洞、門框及門扇。
- 保留樓梯及電梯核心的空間辨識。
- 保留牆體厚度及剖切邊緣。
- 保留地板、家具及露台。
- 使用等角或正交攝影機呈現。

呈現效果應接近使用者提供的等角室內參考圖片。

不得將所有牆體一次隱藏。

### Top-down View

- 從正上方觀看。
- 清楚呈現房間格局。
- 清楚呈現公共走廊。
- 顯示人物位置及移動路徑。
- 支援選擇房間及人物。

### First-person View

- 恢復完整牆體。
- 恢復完整天花板。
- 從人物高度觀看。
- 可以進入房間。
- 可以沿走廊移動。
- 可以搭乘電梯。
- 可以使用樓梯。

### Agent Follow View

- 跟隨指定Agent。
- 支援跨樓層跟隨。
- 根據人物及攝影機位置調整遮擋牆體。
- 不影響其他Agent的真實狀態。

### Room Detail View

- 點擊房間後聚焦指定房間。
- 保留房間完整空間邊界。
- 支援360度旋轉。
- 可查看家具及人物。

---

## 19. 牆體智慧顯示規則

每面牆必須具有獨立Wall ID。

不得將所有牆體合併成無法個別控制的單一Mesh。

攝影機旋轉時，必須重新判斷遮擋牆體。

不得永遠只顯示建築後方牆壁。

可採用：

- Wall Visibility Groups。
- Camera Occlusion Detection。
- Local Clipping Plane。
- Cutaway Mesh。
- Fade Transition。
- Hysteresis。

室內隔間在遮擋人物或重要家具時，可以暫時降低可見高度、淡出或局部剖切。

不得固定將所有牆體製作成半高牆。

正式模型必須保留完整高度。

剖切邊緣不得出現明顯破洞、錯誤法線或材質消失。

切換攝影機不得造成牆體頻繁閃爍。

隱藏其他樓層只影響渲染，不得停止其Agent狀態更新、導航及交通系統。

---

## 20. Render Mesh、Collision Mesh及Navigation Mesh分離

必須建立三套獨立資料。

### Render Mesh

負責：

- 建築外觀。
- 牆體。
- 材質。
- 家具。
- 植栽。
- 燈光。
- 智慧剖切。

### Collision Mesh

負責：

- 牆體碰撞。
- 家具碰撞。
- 門扇碰撞。
- 樓梯及扶手碰撞。
- 電梯井安全限制。
- 露台護欄。
- 植栽占位。

### Navigation Mesh

負責：

- 人物行走。
- 房間進出。
- 家具互動。
- 公共走廊。
- 跨樓層移動。
- 電梯連接。
- 樓梯連接。

即使牆體因智慧剖切而不可見：

- 牆體碰撞仍然存在。
- NavMesh不得因攝影機改變。
- 人物不得穿越牆壁。
- 人物必須透過門洞進出房間。
- 門扇真實開關狀態應控制通行條件。

牆壁可以看不見，但不能不存在。

---

## 21. 建築美術品質

採用 Photorealistic Architectural Visualization。

目標為高品質房地產3D室內展示及精品建築視覺化。

整體風格：

- 現代精品商辦。
- 高級飯店式住宅。
- 暖色木質。
- 米白石材。
- 深灰金屬。
- 大面積落地玻璃。
- 精緻門窗框。
- 真實木地板。
- 真實石材紋理。
- 間接照明。
- 線型燈光。
- 高品質天花板。
- 寫實自然植栽。
- 精緻家具。

避免：

- 卡通化建築。
- Low-poly視覺風格。
- 純色方塊家具。
- 大量未經細化的基本幾何物件。
- 無厚度牆壁。
- 球體樹冠。
- 螢光綠色植栽。
- 過度簡化門窗。
- 無細節的大面積純色表面。

所有正式構件應具有合理：

- 厚度。
- 接縫。
- 倒角。
- 材質。
- 紋理比例。
- 結構關係。

基本幾何物件可以用於Graybox，但不得直接冒充正式高品質資產。

---

## 22. PBR材質與燈光

使用Principled BSDF及標準PBR工作流程。

材質依需求支援：

- Base Color。
- Roughness。
- Metallic。
- Normal。
- Ambient Occlusion。
- Height或Displacement。

Base Color使用正確色彩空間。

Normal、Roughness等資料貼圖使用Non-Color。

木地板、石材、磁磚及牆板使用真實尺寸UV。

避免材質比例失真及明顯重複紋理。

初始倒角設計參考：

- 金屬細節：0.5至2mm。
- 木質細節：1至3mm。
- 石材細節：1至5mm。
- 大型建築構件：3至15mm。

依實際物件尺寸調整。

燈光初始色溫：

- 接待中心：3000至3500K。
- 娛樂中心：2700至3500K。
- 辦公室：3500至4000K。
- 住宅：2700至3000K。
- 衛浴：3000至4000K。
- 屋頂花園：2700至3000K。

支援白天及夜間模式。

Blender使用AgX色彩管理及合理曝光。

Runtime必須確認燈光、色彩管理、材質及玻璃呈現與Blender的差異。

不得直接假設Blender渲染效果會完整出現在GLB或網頁中。

---

## 23. 寫實植栽系統

不得再使用球體、圓錐及圓柱簡單堆疊作為正式植物資產。

優先評估經授權的成熟植物資產：

- Botaniq。
- BlenderKit。
- Poly Haven。
- Maxtree。
- 其他高品質植物資產庫。

使用前確認：

- Blender版本相容性。
- 資產是否可取得。
- 商業使用授權。
- 網頁及GLB再散布授權。
- 是否需要付費。
- 是否支援標準Mesh匯出。

未經使用者同意不得購買付費資產。

不得使用不允許網頁資產再散布的模型進行公開部署。

植物必須具有：

- 自然枝幹。
- 真實樹皮。
- 合理葉片形狀。
- 自然葉片分布。
- PBR材質。
- 合理色彩變化。
- 自然生長形態。

允許：

- Leaf Cards。
- Alpha Mask。
- Instancing。
- LOD。
- Deterministic Variation。

### 接待中心

- 琴葉榕。
- 天堂鳥。
- 橄欖樹。
- 大型室內觀葉植物。

### 娛樂中心

- 龜背芋。
- 棕櫚。
- 蕨類。

### 辦公室

- 虎尾蘭。
- 金錢樹。
- 橡膠樹。
- 小型桌面植物。

### 住宅

- 小型橄欖樹。
- 室內觀葉植物。
- 私人露台灌木。

### 屋頂

- 景觀樹。
- 自然灌木。
- 觀賞草。
- 花卉。

所有植物必須位於指定種植區。

不得阻擋走廊、門洞、電梯、樓梯及家具操作區。

建立VegetationManifest，記錄來源、授權、尺寸、LOD、材質及碰撞資料。

若無法取得合格植栽，標記BLOCKED，使用合法占位模型供開發，但不得宣稱已完成正式美術驗收。

---

# PART E｜Blender與資產架構

## 24. 建築與家具資產分離

正式建築必須使用Blender製作。

Three.js或現有Runtime負責載入資產、互動、攝影機、動畫及狀態管理。

不得使用HTML、CSS或Three.js基本幾何物件取代正式建築模型。

本階段優先完成：

- 正式建築。
- 硬裝。
- 完整牆體。
- 門窗。
- 交通核心。
- 人員動線。

家具、電腦設備、裝飾物、人物及動畫必須獨立管理。

即使正式家具尚未完成，也必須使用真實尺寸的Proxy Furniture驗證空間。

建立家具Anchor：

- ANCHOR_DESK
- ANCHOR_CHAIR
- ANCHOR_SOFA
- ANCHOR_BED
- ANCHOR_TV
- ANCHOR_DINING_TABLE
- ANCHOR_COFFEE_MACHINE
- ANCHOR_GYM_EQUIPMENT
- ANCHOR_GAME_CONSOLE
- ANCHOR_BILLIARD_TABLE
- ANCHOR_CHARACTER_SPAWN

每個Anchor具有：

- Stable ID。
- Position。
- Rotation。
- Floor ID。
- Room ID。
- Interaction Type。
- Required Clearance。
- Occupancy Capacity。

後續替換家具時必須重新驗證導航及互動位置。

---

## 25. Blender模組化架構

建立可獨立匯出的模組：

- LobbyModule。
- RecreationModule。
- OfficeModule。
- ResidentialModule。
- ResidentialUnitA。
- ResidentialUnitB。
- RooftopModule。
- StructuralCoreModule。
- StaircaseModule。
- ElevatorShaftModule。
- ElevatorCabinModule。
- ElevatorDoorModule。
- FacadeModule。
- WallModule。
- DoorModule。
- WindowModule。
- BalconyModule。
- LightingModule。
- VegetationModule。

每個模組具有：

- Stable ID。
- Origin。
- Bounding Box。
- Floor Height。
- Connection Anchors。
- Collision Data。
- Navigation Data。
- Asset Manifest。

不得將整棟建築合併成單一不可拆分Mesh。

同類模組應優先共用Mesh Data及Material。

---

## 26. Blender Collection規範

至少建立：

CORE_MASTER

CORE_STAIRCASE_LEFT

CORE_ELEVATOR_CENTER_A

CORE_ELEVATOR_CENTER_B

CORE_ELEVATOR_LOBBY

CORE_MAIN_CORRIDOR

CORE_STRUCTURAL_WALLS

CORE_FLOOR_OPENINGS

ARCH_STRUCTURE

ARCH_EXTERIOR

ARCH_INTERIOR

WALL_EXTERIOR_FRONT

WALL_EXTERIOR_BACK

WALL_EXTERIOR_LEFT

WALL_EXTERIOR_RIGHT

WALL_INTERIOR_PARTITIONS

WALL_CORE

WALL_CUTAWAY

ARCH_FLOORS

ARCH_CEILINGS

ARCH_DOORS

ARCH_WINDOWS

ARCH_BALCONIES

ARCH_LIGHTING

ARCH_VEGETATION

FURNITURE

PROXY_FURNITURE

PROXY_HUMAN

NAV_WALKABLE

NAV_OBSTACLES

NAV_CLEARANCE

DOOR_SWEEP

COLLISION

ASSET_ANCHORS

正式美術模型與占位、碰撞及導航模型必須分離。

Proxy Objects不得出現在正式美術渲染中。

門扇、電梯門及需要動畫的物件必須獨立建模。

---

## 27. 建築資料唯一來源

建立或更新：

- BuildingBlueprint.json
- VerticalCoreBlueprint.json
- StructuralGrid.json
- FloorRegistry.json
- FloorLayouts.json
- ElevatorSpec.json
- StaircaseSpec.json
- RoomRegistry.json
- DeskRegistry.json
- NavigationSpec.json
- FurnitureAnchors.json
- VegetationManifest.json
- MaterialManifest.json
- AssetManifest.json

Building Blueprint作為整棟建築Single Source of Truth。

Vertical Core Blueprint作為固定交通核心唯一來源。

以下所有項目必須引用一致資料：

- 正式平面圖。
- Blender模型。
- Collision Mesh。
- Navigation Mesh。
- GLB。
- 家具Anchor。
- Runtime樓層配置。

不得各自維護互相矛盾的座標。

動態新增樓層時：

- 延伸電梯井。
- 新增電梯門。
- 新增符合高度的樓梯段。
- 更新樓板開口。
- 更新樓層標高。
- 更新電梯服務樓層。
- 更新Navigation Graph。
- 更新碰撞模型。
- 更新屋頂花園標高。

不得改變核心水平位置。

---

## 28. 正式建築圖集

精細建模前必須產出實際PNG及SVG圖面。

至少包含：

- A-001：整棟建築正立面。
- A-002：整棟建築側立面。
- A-003：整棟建築垂直剖面。
- A-004：固定垂直交通核心平面圖。
- A-005：左側樓梯間詳細圖。
- A-006：中央雙電梯詳細圖。
- A-007：各樓層交通核心疊合比對圖。
- A-101：一樓接待中心平面圖。
- A-102：二樓娛樂中心平面圖。
- A-103：標準小型辦公樓層平面圖。
- A-104：雙戶住宅樓層平面圖。
- A-105：單戶20坪住宅詳細平面圖。
- A-106：屋頂空中花園平面圖。

每張圖標註：

- 建築外框尺寸。
- 房間名稱。
- 房間尺寸。
- 室內面積。
- 牆體厚度。
- 門洞位置。
- 門扇開啟方向。
- 窗戶位置。
- 電梯位置。
- 樓梯位置。
- 家具預留位置。
- 通道淨寬。
- 露台尺寸。

各樓層額外提供：

- 人員動線分析圖。
- 家具占位圖。
- 門扇開啟範圍圖。
- 通行淨空圖。
- 碰撞分析圖。
- Navigation Debug圖。

所有圖面必須使用相同座標及比例基準。

正式圖面必須由統一Blueprint或實際Blender幾何生成。

禁止使用彼此獨立的AI生圖作為正式建築平面圖。

---

# PART F｜AI Agent生態與跨專案系統

## 29. 專案與AI組織架構

Project對應辦公樓層。

AI Provider對應技術團隊。

Session對應工作小組組長。

Subagent對應工作小組組員。

同一個專案可以同時存在：

- Claude。
- Codex。
- Gemini。
- 其他未來支援的AI Provider。

同一個Agent可以前往其他專案樓層工作。

不同裝置上的相同專案應透過Project Mapping共用同一樓層。

不得單純使用本機cwd字串判定跨裝置專案身分。

Agent身分、原始所屬專案及目前工作位置必須獨立管理。

至少保留：

- provider
- deviceId
- sessionId
- agentId
- parentAgentId
- employeeId
- appearanceId
- homeProjectId
- currentProjectId
- homeFloorId
- currentFloorId
- targetFloorId
- assignedDeskId
- temporaryDeskId
- dormRoomId
- currentTask
- currentTool
- status
- lastSeenAt
- movementState

根據真實事件來源定義各ID的作用域及生命週期。

不得假設不同Provider的Session ID或Agent ID具有相同語意。

---

## 30. Agent跨專案工作

同一個Agent可以到其他專案樓層工作。

不得將Agent Identity與Floor ID永久綁定。

跨樓層後必須保留：

- Agent Identity。
- 人物外觀。
- AI Provider。
- Device ID。
- Session關係。
- 組長關係。
- 原始專案歸屬。
- 原始工作座位。
- 私人住宅。
- 工作紀錄。

區分：

- Temporary Visit。
- Cross-project Collaboration。
- Temporary Assignment。
- Permanent Project Reassignment。
- Return to Home Project。

跨專案行為應根據真實工作目錄、工具事件、檔案存取或明確任務資訊判斷。

單次短暫讀取其他專案檔案，不得直接判定為永久專案切換。

必要時合併短時間內重複跨專案事件，避免人物頻繁搭乘電梯。

無法可靠判斷時保留Unknown或原始歸屬，不得虛構跨專案事件。

跨專案工作不代表取得額外檔案存取權限。

同一Agent不得在兩個樓層同時生成兩個正式人物實例。

---

## 31. 員工身分與住宅管理

住宅分配應使用穩定的Employee Identity。

短暫建立及結束的Subagent不得造成住宅樓層反覆新增及刪除。

建立明確生命週期：

- New。
- Active。
- Idle。
- Temporarily Offline。
- Disconnected。
- Ended。
- Archived。

實際狀態應與現有Provider事件語意相容。

建立住宅資格、保留及釋放策略。

不得因以下情況立即重新分配住宅：

- 網頁重新整理。
- Collector重新啟動。
- 裝置暫時離線。
- Agent暫時閒置。
- Session短暫中斷。

不得因新增辦公樓層而改變既有住宅Stable ID。

只有明確釋放住宅資格且沒有保留分配時，才允許回收住宅容量。

---

## 32. 角色與工作座位管理

保留既有角色資產及角色管理系統。

保留25種角色外觀的設計目標。

角色外觀與AI Provider、專案及樓層位置獨立。

角色應具有不同：

- 性別外觀。
- 身高。
- 體型。
- 臉部特徵。
- 髮型。
- 膚色。
- 服裝。
- 配件。

不得只透過衣服顏色變化冒充不同人物。

跨樓層不得更換外觀。

若現有角色品質不足，另行列入角色資產改善階段，不得阻塞建築格局驗收。

建立Desk Registry：

- Assigned Desk。
- Temporary Desk。
- Visitor Desk。
- Shared Desk。
- Reserved Desk。
- Occupied Desk。
- Available Desk。

同一座位不得同時被多位Agent占用。

跨專案Agent優先使用訪客座位。

任務完成後釋放臨時座位。

座位不足不得隱藏真實Agent。

---

# PART G｜人物導航、交通與行為

## 33. 人員跨樓層移動

正常跨樓層移動只能透過：

- 中央Elevator A。
- 中央Elevator B。
- 最左側樓梯間。

### 電梯移動流程

1. 離開目前位置。
2. 沿公共走廊前往電梯廳。
3. 呼叫電梯。
4. 在指定位置排隊。
5. 等待車廂抵達。
6. 等待車廂門開啟。
7. 先讓車廂內人員離開。
8. 確認剩餘容量。
9. 走入車廂。
10. 電梯關門。
11. 車廂垂直移動。
12. 抵達目標樓層。
13. 電梯開門。
14. 人員走出車廂。
15. 沿公共走廊前往目的地。
16. 使用指定工作座位或互動位置。

### 樓梯移動流程

1. 離開目前位置。
2. 沿公共走廊前往最左側樓梯間。
3. 進入樓梯間。
4. 沿實際踏階移動。
5. 經過轉折平台。
6. 逐層上下樓。
7. 抵達目標樓層。
8. 離開樓梯間。
9. 沿公共走廊前往目的地。

禁止正常移動時：

- 穿牆。
- 穿越樓板。
- 穿越家具。
- 穿越電梯井。
- 懸空行走。
- 無理由瞬間傳送。

初始化、重新連線及異常恢復可以使用經驗證的安全Spawn Point，但不得冒充正常移動動畫。

---

## 34. 電梯Runtime

每部電梯至少具有：

- IDLE。
- MOVING_UP。
- MOVING_DOWN。
- ARRIVING。
- DOOR_OPENING。
- ALIGHTING。
- BOARDING。
- DOOR_CLOSING。
- OUT_OF_SERVICE。

支援：

- 樓層呼叫。
- 目的樓層選擇。
- 車廂容量。
- 排隊管理。
- 先出後進。
- 多人同時搭乘。
- 兩部電梯獨立調度。
- 任務取消。
- 動態重新規劃。
- 樓層新增。
- 樓層移除。

人物搭乘電梯時，位置必須跟隨實際車廂位置。

車廂移動時不得允許人物進出。

電梯導航連接使用受狀態控制的Dynamic Off-Mesh Links。

不得將所有樓層電梯入口永久互相連通。

---

## 35. Navigation系統

優先採用：

- NavMesh。
- A* Pathfinding。
- Navigation Graph。
- Local Avoidance。
- Dynamic Obstacles。
- Dynamic Off-Mesh Links。
- Smart Objects。
- Animation State Machine。
- Behavior Tree或合理的分層狀態機。
- IK。
- Route Replanning。

每層至少建立：

- FLOOR_ENTRY。
- FLOOR_EXIT。
- MAIN_CORRIDOR。
- ELEVATOR_A_QUEUE。
- ELEVATOR_A_ENTRY。
- ELEVATOR_A_EXIT。
- ELEVATOR_B_QUEUE。
- ELEVATOR_B_ENTRY。
- ELEVATOR_B_EXIT。
- STAIR_ENTRY。
- STAIR_EXIT。
- ROOM_ENTRY。
- ROOM_EXIT。
- DESK_INTERACTION。
- FURNITURE_INTERACTION。

導航必須根據真實建築幾何生成。

不得使用單純直線插值或固定Waypoint動畫冒充完整導航系統。

樓梯應具有連續高度變化的導航表面，或經驗證的逐段導航路徑。

人物遇到阻擋時必須重新規劃。

不得穿越其他人物或障礙物。

---

## 36. 真實工作與生活模擬分離

Agent真實工作狀態由Collector事件驅動。

生活行為僅作為視覺模擬。

Agent閒置時可以：

- 前往茶水間。
- 前往娛樂中心。
- 前往屋頂花園。
- 返回私人住宅。
- 坐下。
- 躺下。
- 喝水。
- 運動。
- 閱讀。
- 與其他人物進行模擬社交。

不得將模擬社交內容冒充AI真實對話。

收到真實工作事件時，立即更新真實狀態並重新規劃人物行為。

真實AI工作不得等待人物走路、搭電梯或完成動畫。

工作狀態與視覺位置必須解耦。

已結束的Agent不得繼續顯示為真實工作中。

---

# PART H｜跨裝置與網頁系統

## 37. GitHub Pages及跨裝置同步

保留目前GitHub Pages網站。

目標裝置：

- 公司Mac。
- 家中Windows。
- 未來其他裝置。

所有支援裝置可以將真實Agent工作狀態同步至同一棟AI Green Tower。

GitHub Pages為靜態前端。

不得假設GitHub Pages本身可以接收及保存Collector事件。

先檢查現有Cloud Backend。

若尚未建立，可評估Supabase或其他適合現有專案的服務。

後端應支援：

- HTTPS Event Ingestion。
- Authentication。
- Authorization。
- Realtime Subscription。
- Event Persistence。
- Device Identity。
- Project Mapping。
- Heartbeat。
- Event Deduplication。
- Event Ordering。
- Reconnect。
- Offline State。
- Unknown State。

本機Collector應採用Outbound HTTPS連線。

避免要求使用者開放公司或家中路由器的Inbound Port。

支援事件暫存及重新連線後補送。

裝置憑證應安全保存並可撤銷。

不得在前端公開API Secret、Service Role Key或裝置私密憑證。

不得未經使用者同意建立付費服務。

只同步必要工作狀態Metadata。

不得預設上傳：

- 公司原始碼。
- 完整Prompt。
- 私密檔案內容。
- 本機完整敏感路徑。
- 憑證。
- API Token。

Claude Code、Codex及其他AI Provider的支援能力必須透過實際事件驗證。

不得宣稱可以監控尚未取得真實事件來源的Claude Cowork、一般ChatGPT對話或其他未支援模式。

公司裝置的部署及資料同步必須符合公司授權與資訊安全政策。

---

## 38. 網頁觀看及互動

保留現有可用功能。

新增或改善：

- 整棟建築觀看。
- 點擊樓層。
- 樓層獨立展示。
- 點擊房間。
- 房間詳細觀看。
- 點擊Agent。
- Agent狀態資訊。
- Agent Follow。
- 360度旋轉。
- 平滑縮放。
- 平滑攝影機切換。
- Top-down View。
- First-person View。
- Smart Cutaway。
- 白天及夜間切換。
- 全螢幕模式。
- 樓層導航。
- 返回整棟建築。
- 專案資訊。
- Provider資訊。
- Device資訊。
- 真實連線狀態。

樓層選擇不應只是放大整棟建築。

進入樓層詳細模式時，應隱藏其他樓層的視覺模型，清楚展示目前樓層室內空間。

不得因切換攝影機而重新建立Agent或重置工作狀態。

---

# PART I｜開發環境、效能與工具

## 39. 本機技術環境

目前開發環境：

- macOS Apple Silicon。
- Apple M4 Pro。
- 16-Core GPU。
- 24GB Unified Memory。
- Blender 5.3.0。

先確認實際環境版本及可用工具。

優先使用：

- Blender Python API。
- Blender CLI。
- Blender MCP，若可用。
- Cycles Metal GPU。
- Eevee。
- Shapely。
- NetworkX。
- Blender BVH。
- Pytest。
- Recast Navigation或經驗證的等效工具。
- glTF 2.0。
- GLB。
- 現有Three.js Runtime。
- Playwright。

可評估：

- Home Builder。
- Archipack。
- BlenderKit。
- Botaniq。
- Poly Haven。
- ambientCG。

外掛使用前確認版本相容性、授權及匯出能力。

若外掛需要GUI Context或特殊Operator，先在隔離測試場景驗證。

不得直接假設外掛支援Blender Background Mode。

不得因外掛不可用而假裝已完成相關功能。

---

## 40. 效能及資產最佳化

必須區分：

High Quality Blender Source。

Optimized Runtime Assets。

Blender原始模型保留高品質細節。

Runtime資產使用：

- LOD。
- Instancing。
- Shared Mesh Data。
- Shared Materials。
- Texture Atlas。
- KTX2。
- Meshopt或適合現有Runtime的壓縮方案。
- Frustum Culling。
- Floor Visibility Management。
- Lazy Loading。

一般貼圖優先使用2K。

重要近距離資產可使用4K。

小型物件使用512至1K。

初始效能預算：

- 單層建築及室內資產：20萬至60萬Triangles。
- 植栽依距離使用不同LOD。
- 未觀看樓層降低渲染細節。
- 保留完整Agent狀態更新。

上述為初始預算，須依實際效能測量調整。

不得為追求面數指標而破壞模型品質。

支援：

- Low。
- Medium。
- High。
- Ultra。

測量：

- FPS。
- Frame Time。
- Draw Calls。
- JavaScript Heap。
- 可取得的GPU記憶體指標。
- Asset Loading Time。
- Agent數量增加時的效能變化。

無法取得的效能指標必須標記不可測量，不得虛構數據。

考量24GB Unified Memory，避免同時執行多個大型Blender渲染。

---

# PART J｜測試與品質驗收

## 41. 幾何及人物占位驗證

建立：

- Proxy Furniture。
- Human Capsule。
- Chair Pull-out Zone。
- Door Sweep。
- Furniture Interaction Zone。
- Plant Collision Zone。
- Elevator Queue Zone。
- Corridor Clearance Zone。

人物測試半徑：

- 0.28m。
- 0.35m。
- 0.40m。

人物測試高度：

- 1.5m至1.95m。

使用實際Blender幾何驗證：

- 牆體位置。
- 門洞尺寸。
- 家具碰撞。
- 人物頭部淨高。
- 樓梯淨寬。
- 電梯井對齊。
- 樓板開口。
- 住宅面積。
- 房間可達性。
- 公共走廊淨寬。
- 門扇開啟範圍。
- 植栽占位。
- 無獨立室內柱體。

所有路徑測試必須在加入家具及人物占位後執行。

不得只測試空房間。

---

## 42. 強制路徑驗收

### 接待中心

- 入口至接待櫃檯。
- 入口至電梯A。
- 入口至電梯B。
- 入口至樓梯。
- 接待區至授權處理區。
- 等候區至公共衛浴。

### 娛樂中心

- 電梯至咖啡吧。
- 電梯至休憩區。
- 電梯至電玩區。
- 電梯至撞球區。
- 電梯至健身區。
- 電梯至公共衛浴。
- 電梯至露台。

### 辦公樓層

- 電梯至每個工作座位。
- 電梯至每個訪客座位。
- 每個座位至會議室。
- 每個座位至專注工作室。
- 每個座位至茶水間。
- 每個座位至衛浴。
- 每個座位至露台。
- 每個座位至樓梯。

### 住宅樓層

- 電梯至A戶。
- 電梯至B戶。
- 樓梯至A戶。
- 樓梯至B戶。
- 玄關至客廳。
- 客廳至臥室。
- 客廳至衛浴。
- 臥室至衛浴。
- 客廳至廚房。
- 客廳至私人露台。
- 住宅至公共走廊。

### 屋頂

- 電梯A至花園。
- 電梯B至花園。
- 樓梯至花園。
- 環狀步道完整可通行。
- 所有休憩區可達。

### 跨樓層

- 1F至任一辦公樓層。
- 辦公室A至辦公室B。
- 辦公室至娛樂中心。
- 辦公室至私人住宅。
- 私人住宅至屋頂。
- 屋頂至一樓出口。
- 透過電梯A抵達所有樓層。
- 透過電梯B抵達所有樓層。
- 透過樓梯逐層抵達所有樓層。

所有必要路徑必須實際可達。

靜態路徑測試與Runtime動態人物測試必須分開報告。

---

## 43. 多人行為測試

測試人數：

- 1人。
- 2人。
- 4人。
- 8人。
- 15人。
- 25人。
- 50人。

驗證：

- 公共走廊雙向通行。
- 多人同時離開辦公室。
- 多人跨專案移動。
- 多人搭乘電梯。
- 電梯排隊。
- 電梯先出後進。
- 兩部電梯同時運作。
- 樓梯雙向通行。
- 多人進入娛樂中心。
- 多人返回住宅。
- 座位不足。
- 任務提前完成。
- 人物移動途中重新規劃。

測試角色必須與真實Agent隔離。

不得將測試角色顯示為真實員工。

尚未完成Runtime時，只能標記幾何及靜態路徑測試結果。

不得以靜態幾何測試冒充完整多人行為模擬。

---

## 44. 動態樓層測試

至少測試：

- 0個專案、0位員工。
- 1個專案、1位員工。
- 2個專案、4位員工。
- 3個專案、5位員工。
- 5個專案、10位員工。
- 10個專案、25位員工。

驗證：

- 最少一層辦公室。
- 最少一層住宅。
- 每層住宅固定兩戶。
- 辦公樓層位於住宅下方。
- 屋頂永遠位於最上方。
- 樓梯水平位置不變。
- 雙電梯水平位置不變。
- 電梯井正確延伸。
- 樓梯段正確延伸。
- 樓板開口正確。
- 樓層標高正確。
- 導航資料正確更新。
- 既有Agent身分保持一致。
- 既有住宅分配保持一致。

樓層重新配置時，不得讓正在搭乘電梯或使用樓梯的人員落入不存在的樓層。

---

## 45. Golden Floor美術驗收

不得一次大量生成所有精細樓層。

先完成：

- 一個標準小型辦公樓層。
- 一戶20坪私人住宅。

使用同一份正式Blender模型提供：

1. 完整外牆渲染。
2. 正面45度等角剖切渲染。
3. 背面45度等角剖切渲染。
4. 左側45度剖切渲染。
5. 右側45度剖切渲染。
6. 正上方俯視渲染。
7. 室內第一人稱渲染。
8. 公共走廊第一人稱渲染。
9. 電梯廳渲染。
10. 樓梯間渲染。
11. Clay Render。
12. Wireframe。
13. 材質近距離渲染。
14. 白天渲染。
15. 夜間渲染。
16. 碰撞及NavMesh Debug圖。

建議渲染設定：

Draft：

- 960 × 540。
- 16 Samples。

Preview：

- 1920 × 1080。
- 64 Samples。

Final：

- 3840 × 2160。
- 256 Samples。
- Denoise。

依實際硬體效能調整。

Golden Floor必須經使用者確認後，才能大量套用至其他樓層。

不得使用AI生圖冒充Blender實際渲染。

---

## 46. 測試結果標準

所有驗收項目使用：

- PASS：已執行且通過。
- FAIL：已執行但未通過。
- BLOCKED：缺少必要工具、資產、授權或權限。
- NOT TESTED：尚未執行。
- INCONCLUSIVE：證據不足以判定。

每項測試記錄：

- Test ID。
- 測試目標。
- 前置條件。
- 執行方式。
- 預期結果。
- 實際結果。
- 測試狀態。
- 證據檔案。
- 失敗原因。
- 修正方式。

不得將未執行、證據不足或被阻塞的測試標記為PASS。

---

# PART K｜專案管理與持久化文件

## 47. 專案文件

先檢查現有目錄結構。

避免無必要地重建整個Repository。

建立或更新：

### 根目錄

- CLAUDE.md
- AGENTS.md
- DESIGN.md
- REQUIREMENTS.md
- ARCHITECTURE.md
- DECISIONS.md
- PROGRESS.md
- ROADMAP.md
- ACCEPTANCE.md
- HANDOFF.md

### specifications/

- AI_GREEN_TOWER_V3_MASTER_SPEC.md
- ARCHITECTURE_SPEC.md
- VERTICAL_CORE_SPEC.md
- FLOOR_LAYOUT_SPEC.md
- RESIDENTIAL_SPEC.md
- BUILDING_CUTAWAY_SPEC.md
- NAVIGATION_SPEC.md
- VEGETATION_ASSET_SPEC.md
- MATERIAL_SPEC.md
- AGENT_ECOSYSTEM_SPEC.md
- ACCEPTANCE_CRITERIA.md

### blueprints/

保存建築及交通核心JSON。

### references/

- quality/
- architecture/
- interiors/
- floor-plans/
- materials/

### blender/

- master/
- floors/
- core/
- materials/
- vegetation/

### scripts/

- build_architecture.py
- build_vertical_core.py
- build_floor_modules.py
- generate_floor_plans.py
- validate_geometry.py
- validate_clearance.py
- validate_navigation.py
- render_previews.py
- export_assets.py

### 其他

- renders/
- validation/
- exports/

若現有專案已有等效目錄，優先沿用並建立清楚的文件對應。

---

## 48. 文件職責

### CLAUDE.md

作為未來所有Claude Session的開發入口。

記錄：

- 專案目標。
- 最高優先級規則。
- 文件索引。
- 開發階段。
- 測試命令。
- Session恢復流程。

不要將整份Master Spec重複寫入CLAUDE.md。

### AGENTS.md

記錄：

- Subagent分工。
- 檔案所有權。
- 工作依賴。
- 平行執行限制。
- 測試要求。

### DESIGN.md

記錄：

- 建築設計。
- 美術方向。
- 樓層配置。
- 交通核心。
- 材質及視覺規範。

### REQUIREMENTS.md

記錄所有已確認需求及Requirement ID。

### ARCHITECTURE.md

記錄技術架構、模組依賴及資料流程。

### DECISIONS.md

記錄：

- 設計決策。
- 決策原因。
- 替代方案。
- 使用者確認狀態。
- 被取代的舊決策。

### PROGRESS.md

記錄：

- 目前Phase。
- 已完成項目。
- 尚未完成項目。
- 修改檔案。
- 測試結果。
- 已知問題。
- 下一階段。

### ROADMAP.md

記錄完整開發階段、前置依賴及驗收關卡。

### ACCEPTANCE.md

記錄各Phase的驗收標準及Gate批准狀態。

### HANDOFF.md

記錄下一個Claude Session可以直接接手的資訊。

所有重要需求、決策、測試及進度必須寫入實際檔案。

不得只依賴Claude對話上下文。

---

## 49. Git管理

執行前檢查：

- Git Branch。
- Git Status。
- 未提交修改。
- 現有部署版本。
- 現有模型及資產。

不得覆蓋使用者尚未提交的修改。

建立安全的開發分支或等效隔離方式。

保留舊版正式模型。

每個完成且通過測試的重要工作項目建立適當Commit。

每個Phase結束時建立Checkpoint。

大型Blender及GLB資產應依現有Repository策略管理。

不得擅自將大型二進位資產全部加入Git歷史。

不得在驗收完成前覆蓋正式GitHub Pages部署版本。

不得將公司資料、憑證或敏感設定提交至Git。

---

# PART L｜分階段開發

## 50. 開發階段總覽

本文件為完整專案需求，不代表要求在單一Session一次完成所有功能。

以下8個Phase為唯一正式執行順序。

不得使用舊版Phase編號造成混淆。

### Phase 1：現有專案稽核與規格鎖定

檢查：

- 現有Repository。
- Blender模型。
- 建模腳本。
- GLB。
- 網頁Runtime。
- Agent Collector。
- 角色資產。
- 導航系統。
- 電梯及樓梯。
- 牆體缺失原因。
- GitHub Pages。

完成：

- Git Checkpoint。
- 保存Master Spec。
- 需求差異報告。
- 現有功能清單。
- 技術依賴清單。
- 持久化文件。
- Requirement Traceability Matrix。

### Phase 2：固定交通核心、平面圖及Graybox

依序完成：

1. 建築尺寸計算。
2. 左側連續樓梯。
3. 中央雙電梯。
4. 公共電梯廳。
5. 公共主走廊。
6. 各樓層房間格局。
7. 雙戶20坪住宅。
8. 正式PNG及SVG平面圖。
9. 完整牆體Graybox。
10. 家具占位。
11. 人物占位。
12. 碰撞及靜態路徑驗證。
13. 交通核心疊合比對。
14. 住宅面積驗證。

### Gate A：建築格局驗收

Phase 2完成後必須停止。

提供：

- 所有正式平面圖。
- 建築尺寸計算。
- 交通核心剖面。
- Graybox。
- 住宅面積報告。
- 核心對齊報告。
- 人員動線圖。
- 路徑可達性報告。

等待使用者確認。

未通過不得進入精細建模。

### Phase 3：Golden Floor精細建模

只完成：

- 一個標準小型辦公樓層。
- 一戶20坪私人住宅。

包含：

- 完整牆體。
- 室內隔間。
- 門窗。
- 硬裝。
- PBR材質。
- 高品質家具。
- 寫實植栽。
- 燈光。
- 剖切呈現。

可先製作必要的Runtime渲染測試，以驗證資產匯出品質。

### Gate B：美術品質驗收

提供：

- 實際Blender渲染。
- 材質近距離渲染。
- 等角剖切。
- 第一人稱。
- 白天及夜間。
- GLB匯出測試。

等待使用者確認。

未通過不得大量製作其他樓層。

### Phase 4：整棟建築精細建模

完成：

- 接待中心。
- 娛樂中心。
- 標準辦公模組。
- 雙戶住宅模組。
- 屋頂花園。
- 完整外牆。
- 動態樓層組裝。
- 模組化Blender及GLB資產。

### Phase 5：網頁渲染與智慧剖切

完成：

- GLB載入。
- 整棟建築模式。
- 樓層詳細模式。
- 房間詳細模式。
- Smart Cutaway。
- 360度旋轉。
- Top-down。
- First-person。
- Agent Follow的攝影機基礎功能。
- 白天及夜間模式。
- 樓層導航。

### Gate C：網頁視覺及互動驗收

提供可操作的本機網頁。

驗證：

- 完整建築外觀。
- 各樓層正確呈現。
- 智慧剖切。
- 牆體恢復。
- 360度旋轉。
- 房間查看。
- 攝影機切換。

等待使用者確認。

### Phase 6：人物導航與交通系統

完成：

- NavMesh。
- Collision Mesh。
- 電梯Runtime。
- 樓梯導航。
- 人物避障。
- 門扇互動。
- 家具互動。
- 多人行為。
- 動畫整合。

執行實際跨樓層及多人測試。

### Phase 7：動態Agent生態系統

完成：

- 動態專案樓層。
- 動態住宅樓層。
- Agent Identity。
- 跨專案工作。
- 座位管理。
- 住宅分配。
- 真實事件整合。
- 跨裝置同步。
- Offline及Unknown狀態。
- 真實工作與生活模擬分離。

### Gate D：完整功能驗收

執行：

- 動態樓層測試。
- 電梯及樓梯測試。
- 多人行為測試。
- 跨專案測試。
- 住宅分配測試。
- 真實Agent事件測試。
- 跨裝置同步測試。
- 既有功能回歸測試。

提供實際操作證據。

等待使用者確認。

### Phase 8：效能最佳化與正式部署

完成：

- LOD。
- 貼圖壓縮。
- 資產最佳化。
- FPS測試。
- 記憶體測試。
- 載入時間測試。
- 完整回歸測試。
- GitHub Pages正式部署。
- 部署後驗證。
- 可回復版本。
- 最終文件及交付物。

---

## 51. 強制Gate規則

Gate A、B、C、D均需要使用者明確確認。

不得自行批准Gate。

不得因使用者說繼續執行一般工作，就推定所有後續Gate均已批准。

每個Gate提供：

- 實際成果。
- 驗收清單。
- 測試結果。
- 未通過項目。
- 尚未測試項目。
- 已知問題。
- 建議修正。
- 下一階段預計工作。

等待批准期間可以整理文件及修正當前階段問題，但不得提前大量執行下一階段。

---

# PART M｜Subagent與Token管理

## 52. Subagent分工

若目前Claude環境支援Subagent，可以依工作性質分配。

### Main Agent

負責：

- 統一規格。
- 統一座標。
- 工作分配。
- 前置依賴。
- 檔案所有權。
- 最終整合。
- Gate管理。

### Architecture Agent

負責：

- 建築格局。
- 樓層尺寸。
- 固定交通核心。
- 正式平面圖。
- 住宅面積。

### Blender Agent

負責：

- Blender建模。
- 模組化資產。
- 幾何品質。
- GLB匯出。

### Navigation Agent

負責：

- 人員動線。
- Collision Mesh。
- Navigation Mesh。
- 路徑可達性。
- 多人避障。

### Material Agent

負責：

- PBR材質。
- 燈光。
- 寫實植栽。
- 資產授權。
- 美術品質。

### Runtime Agent

負責：

- 網頁渲染。
- 攝影機。
- Smart Cutaway。
- 電梯Runtime。
- 人物互動。

### Integration Agent

負責：

- Agent事件。
- 跨專案工作。
- 動態樓層。
- 跨裝置同步。

### QA Agent

負責：

- 獨立驗收。
- 規格符合性。
- 自動化測試。
- 回歸測試。
- 測試證據。

以上為職責分工，不代表必須同時啟動所有Subagent。

優先控制使用額度。

同一時間只啟動有明確工作及前置條件已滿足的Subagent。

禁止多個Subagent同時修改相同檔案而造成衝突。

若目前環境不支援Subagent，由Main Agent依相同職責順序執行。

不得假裝已啟動不存在的Subagent。

---

## 53. 平行執行限制

固定交通核心及平面圖尚未完成前，不得大量平行製作不同樓層。

Gate A通過後，可以平行執行：

- Golden Floor建模。
- 材質及合法資產準備。
- 導航驗證工具開發。

但必須使用相同Blueprint。

Gate B通過後，可以平行製作不同樓層模組。

建築幾何及資產介面穩定後，可以平行執行：

- 網頁Runtime。
- 人物導航。
- 電梯調度。
- Agent資料整合準備。

所有平行工作必須具有清楚的輸入、輸出及檔案所有權。

不得為了使用Subagent而建立不必要的工作。

---

## 54. Token及Context管理

避免在每個Session重複輸出完整Master Spec。

透過文件路徑及章節引用取得必要規格。

每個Subagent只載入與自身任務相關的規格及程式碼。

不要重複讀取：

- 大型Blender Binary。
- 大型GLB。
- 不相關的完整Repository。
- 已經存在的完整測試報告。
- 大量重複渲染圖片。

大型幾何計算、渲染及測試優先透過Script執行。

完整測試結果寫入報告檔案。

對話中只呈現：

- 重要結果。
- 失敗原因。
- 必要設計決策。
- 實際成果位置。
- 下一個工作。

不得為了節省Token而省略必要驗證。

不得因Context Autocompact而遺失已確認規格。

任何重要決策必須先寫入持久化文件。

---

## 55. Session恢復機制

每完成一個重要工作項目，立即更新PROGRESS.md及HANDOFF.md。

不得等到Session即將結束才更新。

HANDOFF.md至少記錄：

- Master Spec版本。
- 目前Phase。
- 目前工作項目。
- 已完成項目。
- 尚未完成項目。
- 已修改檔案。
- 最新Git Commit。
- 已通過測試。
- 失敗測試。
- 尚未執行測試。
- 已知問題。
- 尚未確認的設計決策。
- 正在執行的工具或程序。
- 下一個可直接執行的工作。
- 是否正在等待使用者驗收。
- 已批准的Gate。
- 實際成果位置。

未來任何新Claude Session必須：

1. 閱讀CLAUDE.md。
2. 閱讀PROGRESS.md。
3. 閱讀HANDOFF.md。
4. 閱讀ROADMAP.md。
5. 閱讀DECISIONS.md。
6. 閱讀目前Phase相關規格。
7. 檢查Git狀態。
8. 確認實際檔案及測試結果。
9. 從最近尚未完成的工作繼續。
10. 若正在等待Gate，先確認使用者是否批准。

不得重新開始已完成的階段。

不得重複建模。

不得修改已驗收的設計，除非使用者提出新需求或發現有證據支持的重大問題。

即使Claude Limit突然用完，下一個Session也必須能從最近的有效Checkpoint恢復。

---

## 56. 問題處理原則

遇到技術問題時：

1. 檢查錯誤。
2. 分析根本原因。
3. 檢查現有文件及程式。
4. 評估可行修正。
5. 實際修正。
6. 重新測試。
7. 記錄結果。

不得反覆執行相同失敗命令而沒有新的診斷。

只有涉及以下情況才要求使用者介入：

- 付費。
- 授權。
- 不可逆修改。
- 缺少必要權限。
- 公司資訊安全政策。
- 正式部署批准。
- 重大設計方向變更。
- 已確認規格互相衝突且無法合理解決。
- Gate驗收。

不得擅自降低品質或修改已確認的核心建築規範。

---

# PART N｜交付物與禁止事項

## 57. 最終交付物

完整專案最終必須提供：

- Blender原始檔。
- Master Scene。
- 各樓層獨立Blender模組。
- 固定垂直交通核心模組。
- 模組化GLB。
- 正式PNG平面圖。
- 正式SVG平面圖。
- 建築立面圖。
- 建築剖面圖。
- 核心對齊比對圖。
- 各樓層等角剖切渲染。
- 各樓層第一人稱渲染。
- 白天整棟建築渲染。
- 夜間整棟建築渲染。
- 電梯及樓梯詳細渲染。
- 住宅面積計算報告。
- 幾何驗證報告。
- 人員動線驗證報告。
- Navigation Mesh。
- Collision Mesh。
- Anchor資料。
- Asset Manifest。
- 資產授權報告。
- 效能測試報告。
- Runtime測試報告。
- 更新後的GitHub Pages。
- 更新後的專案文件。

所有交付物必須實際存在。

不得只提供預計檔名或尚未生成的檔案路徑。

---

## 58. 最終禁止事項

禁止：

- 只有後方背景牆的展示平台。
- 缺少室內隔間的房間。
- 不存在實際門洞的牆壁。
- 各樓層電梯位置不同。
- 各樓層樓梯位置不同。
- 每層生成兩個固定電梯車廂。
- 不連續樓梯。
- 被樓板封住的電梯井。
- 室內獨立柱體。
- 家具阻擋門洞。
- 植栽阻擋公共走廊。
- 人物穿牆。
- 人物穿越樓板。
- 正常跨樓層瞬間傳送。
- 因智慧剖切而移除碰撞。
- 因新增樓層而重新生成既有Agent。
- 因短暫離線而刪除住宅。
- 因座位不足而隱藏真實Agent。
- 生成虛假Agent冒充真實員工。
- 使用球體樹冠作為正式植栽。
- 使用AI生圖冒充Blender模型成果。
- 使用靜態路徑檢查冒充完整人群模擬。
- 未經同意購買付費資產。
- 未經驗證宣稱所有功能完成。
- 為了通過測試而降低驗收標準。
- 未經批准跳過Gate。
- 未經驗收覆蓋正式部署。
- 重複執行已完成且通過驗收的工作。

---

# PART O｜本次Session立即執行指令

## 59. 立即開始執行

現在開始。

本次Session只允許執行：

Phase 1：現有專案稽核與規格鎖定。

Phase 2：固定交通核心、正式平面圖、Graybox、住宅面積及人員動線驗證。

請依序執行：

### Step 1

檢查現有Repository、Git狀態及本機開發環境。

### Step 2

檢查現有Blender模型、GLB、建模腳本及網頁Runtime。

確認目前只有後方牆體的問題究竟來自建模、匯出或Runtime。

### Step 3

建立安全Git Checkpoint。

保留舊版正式模型及部署版本。

### Step 4

將本完整文件保存至：

specifications/AI_GREEN_TOWER_V3_MASTER_SPEC.md

### Step 5

建立或更新：

- CLAUDE.md。
- AGENTS.md。
- DESIGN.md。
- REQUIREMENTS.md。
- ARCHITECTURE.md。
- DECISIONS.md。
- PROGRESS.md。
- ROADMAP.md。
- ACCEPTANCE.md。
- HANDOFF.md。

### Step 6

產出現有專案問題稽核報告及需求差異報告。

### Step 7

計算合理且緊湊的建築尺寸。

驗證兩戶20坪住宅、左側樓梯、中央雙電梯及公共走廊可以合理共存。

### Step 8

建立新版BuildingBlueprint.json及VerticalCoreBlueprint.json。

### Step 9

使用Blender建立固定左側樓梯及中央雙電梯。

先確定交通核心，不要先製作房間裝潢。

### Step 10

確立所有樓層的人員動線。

### Step 11

完成所有樓層正式PNG及SVG平面圖。

### Step 12

建立具有完整四面外牆、室內隔間、門洞及天花板的Graybox。

戶外露台及屋頂花園保留合理開放空間。

### Step 13

加入真實尺寸家具占位及人物占位模型。

### Step 14

驗證：

- 樓梯上下層連續。
- 雙電梯上下層對齊。
- 樓板開口。
- 電梯等候區。
- 公共走廊。
- 所有房間入口。
- 家具占位。
- 門扇開啟。
- 兩戶住宅室內面積。
- 露台通行。
- 無獨立室內柱體。
- 所有必要靜態路徑可達。

### Step 15

產出實際Blender Graybox渲染及完整驗證報告。

### Step 16

更新PROGRESS.md、HANDOFF.md及ACCEPTANCE.md。

建立Phase 2 Git Checkpoint。

### Step 17

進入Gate A。

停止後續開發，等待我的確認。

---

## 60. 本次第一批交付物

必須實際提供：

1. 現有專案問題稽核報告。
2. 新舊需求差異報告。
3. Requirement Traceability Matrix。
4. 新版BuildingBlueprint.json。
5. 新版VerticalCoreBlueprint.json。
6. 固定左側樓梯及中央雙電梯模型。
7. 所有樓層正式PNG及SVG平面圖。
8. 完整四面牆體及室內隔間Graybox。
9. 全棟垂直交通核心剖面圖。
10. 各樓層交通核心疊合比對圖。
11. 雙戶住宅面積計算報告。
12. 家具占位及人員動線圖。
13. 幾何、碰撞及靜態路徑可達性測試結果。
14. 實際Blender Graybox渲染。
15. 更新後的PROGRESS.md。
16. 更新後的HANDOFF.md。
17. 最新Git Checkpoint。
18. Gate A驗收清單。

本次不得提前進行：

- 大量精細建模。
- 正式家具製作。
- 大量寫實植栽製作。
- 正式材質及燈光全面套用。
- 人物動畫重製。
- 電梯Runtime完整開發。
- 跨裝置後端重構。
- 正式GitHub Pages部署。

允許為驗證格局而使用必要占位模型及測試工具。

請實際執行，不要只回覆開發計畫。

若目前Claude環境缺少本機檔案、Terminal、Blender或其他必要工具權限，請明確列出缺少的權限，不得宣稱已完成。

最終目標是一棟真正具有完整建築空間、合理人員動線、動態樓層、寫實美術及跨專案Agent協作能力的精品AI Green Tower。

現在從Phase 1開始執行。
