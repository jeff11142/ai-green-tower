# 資產授權報告

產生日期：2026-12-03

本階段所有第三方資產皆來自 Poly Haven，授權為 **CC0 1.0（公眾領域）**：可商用、可修改、不需署名（仍於此記錄作者以示尊重）。
**未購買任何付費資產或外掛。**

| 資產 ID | 名稱 | 作者 | 解析度 | 授權 | 來源 |
|---|---|---|---|---|---|
| `pachira_aquatica_01` | Pachira aquatica（發財樹／馬拉巴栗） | Rico Cilliers, Rob Tuytel | 2k | CC0 1.0 | https://polyhaven.com/a/pachira_aquatica_01 |
| `potted_plant_01` | Potted Plant 01（扇形葉觀葉植物＋陶盆） | Rico Cilliers | 2k | CC0 1.0 | https://polyhaven.com/a/potted_plant_01 |
| `potted_plant_02` | Potted Plant 02（斑葉心形葉植物＋陶盆） | Rico Cilliers | 2k | CC0 1.0 | https://polyhaven.com/a/potted_plant_02 |
| `tree_small_02` | Burkea africana（野丁香小喬木） | Rico Cilliers | 2k | CC0 1.0 | https://polyhaven.com/a/tree_small_02 |
| `island_tree_02` | Coastal Island Tree 02（濱海小喬木） | Rico Cilliers, Rob Tuytel | 2k | CC0 1.0 | https://polyhaven.com/a/island_tree_02 |
| `calathea_orbifolia_01` | Calathea orbifolia（青蘋果竹芋） | Rico Cilliers, Rob Tuytel | 2k | CC0 1.0 | https://polyhaven.com/a/calathea_orbifolia_01 |
| `anthurium_botany_01` | Anthurium（觀葉花燭） | Rico Cilliers, Rob Tuytel | 2k | CC0 1.0 | https://polyhaven.com/a/anthurium_botany_01 |
| `fern_02` | Fern 02（蕨類） | Rico Cilliers, Rob Tuytel | 2k | CC0 1.0 | https://polyhaven.com/a/fern_02 |
| `searsia_lucida` | Searsia lucida（革葉漆樹灌木） | James Ray Cock, Jenelle van Heerden | 2k | CC0 1.0 | https://polyhaven.com/a/searsia_lucida |
| `shrub_02` | Shrub 02（披針葉灌木） | Rico Cilliers | 2k | CC0 1.0 | https://polyhaven.com/a/shrub_02 |
| `grass_medium_01` | Grass Medium 01（觀賞草叢） | Rico Cilliers, Rob Tuytel | 2k | CC0 1.0 | https://polyhaven.com/a/grass_medium_01 |
| `flower_gazania` | Gazania（勳章菊） | James Ray Cock, Jenelle van Heerden | 2k | CC0 1.0 | https://polyhaven.com/a/flower_gazania |
| `periwinkle_plant` | Periwinkle（長春花） | Amal Kumar | 2k | CC0 1.0 | https://polyhaven.com/a/periwinkle_plant |
| `wood_chips` | Wood Chips 樹皮覆蓋貼圖 | eye-candy.xyz | 2k | CC0 1.0 | https://polyhaven.com/a/wood_chips |
| `farm_soil` | Farm Soil 培養土貼圖 | Amal Kumar | 2k | CC0 1.0 | https://polyhaven.com/a/farm_soil |
| `kloofendal_48d_partly_cloudy_puresky` | HDRI 天空（僅樣板渲染用） | Greg Zaal, Jarod Guest | 2k | CC0 1.0 | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky |

## 本專案自建內容

- 盆器、植栽槽（`blender/vegetation_library.py` 程序化建模＋程序化 PBR 材質）：本專案原創。
- 建築、結構、家具（`blender/*.py`）：本專案原創。

## 儲存位置

- 原始高品質資產：`blender/assets/vegetation_library.blend`（SRC_* 集合）＋ `blender/assets/vegetation/textures/`（約 536 MB，**不放進 Git**，可用 `blender/vegetation_library.py` 從 Poly Haven 重新建立）。
- 執行期：建築檔以 Linked Collection Instance 引用 `PROD_*` 成品集合，不複製網格。

## BLOCKED（未取得，未替代為簡易模型）

- 垂吊藤蔓（常春藤類）：Poly Haven 無寫實垂吊藤蔓；需 Botaniq / Maxtree 等外部資產。處置：此樓層不放置（不以簡易模型替代）
- Sansevieria 虎尾蘭：Poly Haven 無寫實虎尾蘭；BlenderKit/Botaniq 需使用者登入或授權。處置：以已公開記錄之寫實資產 potted_plant_01 暫代（非簡易模型），待取得資產後替換

## Phase 3 Golden Floor 資產（2026-12-03）

以 `scripts/fetch_golden_assets.py` 經 Poly Haven 公開 API 下載到 `blender/assets/golden/`（約 121.5 MB，不在 Git）。清單：`blueprints/GoldenAssetManifest.json`。全部 **CC0 1.0**，未購買任何付費資產。

| 資產 ID | 名稱 | 作者 | 類型 | 用途 | 來源 |
|---|---|---|---|---|---|
| `oak_veneer_01` | Oak Veneer 01 | Jenelle van Heerden | 貼圖 2k | 家具木皮（淺橡木） | https://polyhaven.com/a/oak_veneer_01 |
| `smoked_walnut_veneer` | Smoked Walnut Veneer | Jenelle van Heerden | 貼圖 2k | 家具木皮（深胡桃） | https://polyhaven.com/a/smoked_walnut_veneer |
| `marble_01` | Marble 01 | Rob Tuytel | 貼圖 2k | 米白大理石（衛浴、檯面） | https://polyhaven.com/a/marble_01 |
| `grey_cartago_02` | Grey Cartago 02 | Jenelle van Heerden, Lucas Sánchez Ros | 貼圖 2k | 灰色石材地磚（公共走廊、茶水間） | https://polyhaven.com/a/grey_cartago_02 |
| `poly_wool_herringbone` | Poly Wool Herringbone | colormass, Rico Cilliers | 貼圖 2k | 沙發布（灰色人字紋） | https://polyhaven.com/a/poly_wool_herringbone |
| `cotton_jersey` | Cotton Jersey | colormass, Rico Cilliers | 貼圖 2k | 床品、抱枕（米色針織） | https://polyhaven.com/a/cotton_jersey |
| `rough_linen` | Rough Linen | colormass, Rico Cilliers | 貼圖 2k | 窗簾、地毯（亞麻） | https://polyhaven.com/a/rough_linen |
| `laminate_floor_02` | Laminate Floor 02 | Dario Barresi, Charlotte Baglioni | 貼圖 2k | 住宅木地板 | https://polyhaven.com/a/laminate_floor_02 |
| `herringbone_parquet` | Herringbone Parquet | Jenelle van Heerden, Sergej Majboroda | 貼圖 2k | 人字拼木地板（候選） | https://polyhaven.com/a/herringbone_parquet |
| `laminate_floor_03` | Laminate Floor 03 | Dario Barresi, Charlotte Baglioni | 貼圖 2k | 辦公木地板（候選） | https://polyhaven.com/a/laminate_floor_03 |
| `white_plaster_02` | White Plaster 02 | Rob Tuytel | 貼圖 2k | 室內白色塗料牆 | https://polyhaven.com/a/white_plaster_02 |
| `beige_wall_001` | Beige Wall 001 | Dimitrios Savva, Rico Cilliers | 貼圖 2k | 米白石材外牆／主題牆 | https://polyhaven.com/a/beige_wall_001 |
| `concrete_wall_008` | Concrete Wall 008 | Dario Barresi, Charlotte Baglioni | 貼圖 2k | 清水混凝土（候選） | https://polyhaven.com/a/concrete_wall_008 |
| `wood_floor_deck` | Wood Floor Deck | Dimitrios Savva | 貼圖 2k | 露台木棧板 | https://polyhaven.com/a/wood_floor_deck |
| `modern_arm_chair_01` | Modern Arm Chair 01 | Vibrant Nordic | 模型 glTF 2k | 現代扶手椅（住宅客廳、辦公休憩區） | https://polyhaven.com/a/modern_arm_chair_01 |
| `modern_coffee_table_01` | Modern Coffee Table 01 | Amin | 模型 glTF 2k | 現代茶几（石材面＋木框） | https://polyhaven.com/a/modern_coffee_table_01 |
| `modern_ceiling_lamp_01` | Modern Ceiling Lamp 01 | James Ray Cock | 模型 glTF 2k | 現代吊燈（霧面玻璃球） | https://polyhaven.com/a/modern_ceiling_lamp_01 |
| `dining_chair_02` | Dining Chair 02 | James Ray Cock | 模型 glTF 2k | 會議椅（皮革＋深色木腳） | https://polyhaven.com/a/dining_chair_02 |

Phase 3 自建內容：家具（`scripts/golden_furniture.py`）、壁畫（程序化色塊，`build_golden_floor.py`）、門窗框、踢腳板、燈具、牆面漆材質，皆為本專案原創程式建模。
替代紀錄：辦公層「虎尾蘭」「橡膠樹」沒有 CC0 模型，暫以 `IND_Variegated_Terracotta`、`IND_FloorPlant_Terracotta` 代替（見 `validation/golden_build_report.json` 的 substitutions）。

## Phase 4 全棟精細建模資產（2026-12-03）

- 新增使用 `vegetation_library.blend` 的 CC0 植栽（Poly Haven）：IND_MoneyTree_L／M、IND_Fern_Bowl、OUT_Tree_Burkea、OUT_Shrub_Lanceolate_b／d、OUT_Shrub_Searsia_d／e、OUT_Grass_large_a／b、OUT_Grass_tall_a／b、OUT_Grass_mid_a、OUT_Flower_Gazania_f／h、OUT_Flower_Periwinkle_01／03。
- 新增 Poly Haven 模型使用：`modern_arm_chair_01`（大廳、閱讀區單椅）。均已在 `GoldenAssetManifest.json`。
- 其餘 22 種家具、花台、涼亭、水景為本專案程序建模（`scripts/golden_furniture.py`），無外部授權。
- 植栽替代品清單：`validation/golden_build_report.json` › substitutions（D-21）。未購買任何付費資產。
