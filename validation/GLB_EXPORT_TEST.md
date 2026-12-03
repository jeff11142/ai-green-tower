# GLB 匯出測試（Phase 3 Golden Floor）

Blender 5.3.0；腳本 `scripts/export_golden_glb.py`。

| 樓層 | 結果 | 檔案 | 大小 MB | 來源三角面 | 匯回三角面 | 來源點／聚光燈（面光） | 匯回燈 | 材質（來源→匯回） | 貼圖 |
|---|---|---|---|---|---|---|---|---|---|
| FL-OFF-P001 | PASS | `exports/golden/FL-OFF-P001.glb` | 46.99 | 518567 | 518567 | 42（8） | 42 | 45→53 | 72 |
| FL-RES-001 | PASS | `exports/golden/FL-RES-001.glb` | 44.67 | 393149 | 393149 | 66（9） | 66 | 49→56 | 63 |

## 程序化材質（匯出後會失去細節）

- FL-OFF-P001：GF_metal_dark, GF_paint_ceiling, GF_paint_wall, GF_screen_on, GF_steel, PL_fiberstone_charcoal, PL_fiberstone_sand
- FL-RES-001：GF_art_A.ART.BED, GF_art_A.ART.LIV, GF_art_B.ART.BED, GF_art_B.ART.LIV, GF_brass, GF_metal_dark, GF_paint_ceiling, GF_paint_wall, GF_screen_on, GF_steel, PL_ceramic_matte_white, PL_fiberstone_charcoal, PL_fiberstone_sand

## 已知差異

- 程序化材質（牆面漆 noise bump、壁畫 noise 色塊）無法以 glTF 表達：匯出後只保留底色／粗糙度，凹凸與色塊消失。
- 燈光：glTF KHR_lights_punctual 只支援點光／聚光／平行光；面光（Area：辦公線型燈、廚房櫃下燈、浴鏡燈）不會匯出，網頁端需以點光或 RectAreaLight 補回；瓦數換算為 cd，亮度需在網頁端重新校正。
- Cycles 的 AgX、白平衡、HDRI 世界光不隨 GLB 匯出，網頁端需自行設定環境貼圖與色調映射。
- 植栽以 collection instance 放置：匯出時展開為實體網格（檔案較大），網頁端可再改用 instancing。
- 貼圖以 WebP（品質 85，EXT_texture_webp）內嵌；檔案大小見上表。正式網頁版仍需降面數（植栽）、貼圖降至 1k 或 KTX2，並拆分樓層／延遲載入。
