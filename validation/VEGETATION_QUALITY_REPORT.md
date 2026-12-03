# 植栽品質報告（第一階段）

產生日期：2026-12-03

## 1. 資產品質

所有植栽皆為 Poly Haven 掃描／手工建模的寫實資產（CC0），含 2K PBR 貼圖（Base Color、Normal、Roughness，葉片含 Alpha／Translucency），
非球體、圓柱或卡通幾何。盆器為程序化建模，但使用 PBR 噪波材質（纖維石、霧面陶瓷、耐候鋼）與真實土壤／樹皮覆蓋貼圖（Poly Haven wood_chips、farm_soil）。

| 成品 | 中文 | 類別 | 高 (m) | 占地 (m) | 三角面 |
|---|---|---|---|---|---|
| `IND_MoneyTree_L` | 發財樹（大型） | medium_indoor_pot | 2.394 | [0.969, 0.881] | 28,931 |
| `IND_MoneyTree_M` | 發財樹（中型） | medium_indoor_pot | 1.554 | [0.972, 0.974] | 21,377 |
| `IND_MoneyTree_S` | 發財樹（小型） | small_indoor_pot | 1.587 | [0.669, 0.799] | 23,993 |
| `IND_FloorPlant_Terracotta` | 扇葉觀葉植物（陶製高腳盆） | medium_indoor_pot | 1.34 | [0.585, 0.632] | 96,030 |
| `IND_Variegated_Terracotta` | 斑葉心形葉植物（陶盆） | small_indoor_pot | 0.831 | [0.701, 0.657] | 69,806 |
| `IND_Calathea_Bowl` | 青蘋果竹芋（矮缽） | small_indoor_pot | 0.689 | [0.612, 0.618] | 6,730 |
| `IND_Anthurium_Pot` | 花燭（白瓷盆） | small_indoor_pot | 0.841 | [0.757, 0.684] | 1,785 |
| `IND_Fern_Bowl` | 蕨類（矮缽） | small_indoor_pot | 0.69 | [0.936, 0.841] | 3,210 |
| `IND_LandscapeTree_XL` | 大型室內景觀樹（野丁香，挑高空間專用） | large_indoor_tree | 5.199 | [3.103, 4.009] | 2,063,313 |
| `IND_Trough_2m` | 長型植栽槽 2 m（竹芋＋花燭＋蕨類） | trough | 0.871 | [2.0, 0.503] | 11,280 |
| `IND_Trough_3m` | 長型植栽槽 3 m（竹芋＋花燭＋蕨類） | trough | 0.93 | [3.088, 0.812] | 12,524 |
| `OUT_Tree_Burkea` | 景觀喬木（野丁香） | outdoor_tree | 4.544 | [2.845, 4.198] | 2,062,487 |
| `OUT_Tree_Coastal` | 景觀小喬木（濱海樹形） | outdoor_tree | 3.36 | [3.795, 4.012] | 1,072,213 |
| `OUT_Shrub_Searsia_a` | 革葉灌木（綠籬用） | shrub_hedge | 2.29 | [1.746, 1.961] | 113,405 |
| `OUT_Shrub_Searsia_b` | 革葉灌木（綠籬用） | shrub_hedge | 1.962 | [1.44, 1.508] | 88,629 |
| `OUT_Shrub_Searsia_c` | 革葉灌木（綠籬用） | shrub_hedge | 1.627 | [1.436, 1.189] | 77,603 |
| `OUT_Shrub_Searsia_d` | 革葉灌木（綠籬用） | shrub_hedge | 1.365 | [1.047, 0.925] | 56,320 |
| `OUT_Shrub_Searsia_e` | 革葉灌木（綠籬用） | shrub_hedge | 1.012 | [1.012, 0.71] | 27,701 |
| `OUT_Shrub_Searsia_f` | 革葉灌木（綠籬用） | shrub_hedge | 0.729 | [0.658, 0.483] | 7,232 |
| `OUT_Shrub_Searsia_g` | 革葉灌木（綠籬用） | shrub_hedge | 0.777 | [0.382, 0.325] | 6,302 |
| `OUT_Shrub_Lanceolate_a` | 披針葉灌木 | shrub_hedge | 1.362 | [1.066, 1.333] | 7,590 |
| `OUT_Shrub_Lanceolate_b` | 披針葉灌木 | shrub_hedge | 1.214 | [0.902, 1.04] | 5,242 |
| `OUT_Shrub_Lanceolate_c` | 披針葉灌木 | shrub_hedge | 1.058 | [1.436, 1.857] | 9,234 |
| `OUT_Shrub_Lanceolate_d` | 披針葉灌木 | shrub_hedge | 0.989 | [0.878, 0.892] | 5,188 |
| `OUT_Grass_large_a` | 觀賞草叢 | grass_flower | 0.137 | [0.317, 0.327] | 6,422 |
| `OUT_Grass_mid_a` | 觀賞草叢 | grass_flower | 0.208 | [0.216, 0.221] | 2,287 |
| `OUT_Grass_tall_a` | 觀賞草叢 | grass_flower | 0.313 | [0.161, 0.159] | 290 |
| `OUT_Grass_small_a` | 觀賞草叢 | grass_flower | 0.13 | [0.185, 0.162] | 833 |
| `OUT_Flower_Gazania_a` | 勳章菊 | grass_flower | 0.035 | [0.138, 0.133] | 416 |
| `OUT_Flower_Periwinkle_01` | 長春花 | grass_flower | 0.387 | [0.261, 0.321] | 11,252 |

（觀賞草、勳章菊、長春花各有多個變體，表中僅列一種；完整清單見 `blueprints/VegetationManifest.json`。）

## 2. 物種對照（規格書要求 vs 取得狀態）

| 樓層 | 規格書物種 | 狀態 | 本階段使用 |
|---|---|---|---|
| 大廳 | 琴葉榕、天堂鳥、橄欖樹 | **BLOCKED**（Poly Haven 無此物種） | 第二階段；備選：大型室內景觀樹 `IND_LandscapeTree_XL`（野丁香，5.2 m，僅限挑高 7 m 大廳） |
| 俱樂部 | 龜背芋、棕櫚、蕨類 | 本案無俱樂部樓層；龜背芋、棕櫚 **BLOCKED** | 蕨類 `IND_Fern_Bowl` 可用 |
| 辦公層 | 虎尾蘭、發財樹、橡膠樹、小盆栽、長型植栽槽 | 發財樹 ✅、小盆栽 ✅、長型植栽槽 ✅；虎尾蘭、橡膠樹 **BLOCKED** | 發財樹 L/M/S、竹芋、花燭、蕨類、斑葉植物、植栽槽 2 m／3 m |
| 住宅 | 小橄欖樹、龜背芋、盆栽、陽台植栽 | 本案無住宅樓層 | — |
| 屋頂／露台 | 喬木、綠籬、灌木、觀賞草、花卉 | 喬木 ✅、灌木 ✅、觀賞草 ✅、花卉 ✅；修剪式綠籬 **BLOCKED**（以革葉漆樹灌木列植取代形成自然綠籬，已揭露） | F4 露台已置換 |

### BLOCKED 與揭露的替代

- **虎尾蘭**：原程序化「snake」植物位置（7 處）改用寫實資產 `IND_FloorPlant_Terracotta`（potted_plant_01），並在 VegetationManifest 標記 `SUBSTITUTE_DISCLOSED`。這是寫實模型，不是簡易幾何；取得虎尾蘭資產後應替換。
- **垂吊藤蔓**：F4 樓板邊緣原有的程序化藤蔓已移除且**未以簡易模型替代**（2 段），待取得 Botaniq／Maxtree 等藤蔓資產。
- 取得 BLOCKED 物種的途徑（需使用者決定）：BlenderKit 免費資產（需安裝外掛並登入帳號）、Botaniq（付費，約 USD 50–200）、Maxtree（付費，單包約 USD 20–60）。**未經同意不購買。**

## 3. F4 配置檢核（實際幾何）

- 室內植栽 14 組、露台植栽 140 組，全部 154 組通過：154 / 154。
- 檢核項目：侵入動線／門前淨空區、與牆面／家具重疊、穿透地坪、浮空、頂端距樓板 ≥ 0.15 m、露台樹冠不得穿入帷幕線、葉下淨高（0.05–2.10 m 內不得有葉片進入動線區）。
- 室內植栽頂端最高 2.41 m（天花淨高 3.47 m）。
- 規則等距複製檢查：發現 1 組（窗邊座位列每 3 個座位放 1 盆，間距隨桌位模組重複；已用隨機旋轉與 3 種盆栽輪替降低重複感）。
- 露台綠籬：革葉漆樹 7 個變體隨機選用，間距 0.42–0.62 m、縮放 0.5–0.62、旋轉隨機（固定種子 20261203，可重現）。

## 4. 渲染（Blender Cycles 實際渲染，非 AI 生成）

| 檔案 | 內容 |
|---|---|
| `renders/phase1/veg_01_indoor_lineup.png` | 室內植栽樣板：大型室內樹、中型盆栽、小盆栽、長型植栽槽 |
| `renders/phase1/veg_02_outdoor_landscape.png` | 戶外：喬木、灌木綠籬、觀賞草、花卉床 |
| `renders/phase1/veg_03_old_vs_new.png` | 新舊對比（同視角、同光源；左舊程序化、右新寫實） |
| `renders/phase1/veg_04_closeup_calathea_leaf.png` | 葉片特寫（葉脈、法線、半透明） |
| `renders/phase1/veg_05_closeup_pachira_trunk.png` | 發財樹枝幹特寫 |
| `renders/phase1/veg_06_closeup_tree_bark_branch.png` | 喬木樹皮與枝葉特寫 |
