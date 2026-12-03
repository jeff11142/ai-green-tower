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
