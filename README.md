# AI 綠建築辦公大樓

可縮放、旋轉的 3D 互動網頁：一棟 8 層樓、高 35 公尺的退縮式綠建築辦公大樓。透過玻璃可以看到各層員工在工作，點擊任一樓層就會把那一層單獨拉出來看細節。

## 功能

- **外觀**：退縮式露台、花台與垂掛植栽、屋頂花園與太陽能板、周邊廣場與樹木
- **員工**：300 多位會動的員工，坐著打字、開會、簡報、走動；滑鼠移到人身上會顯示他在做什麼
- **樓層**：點大樓或右側樓層按鈕，只顯示該層；左下角列出這層的面積、人數與正在進行的活動
- **手機**：單指旋轉、雙指縮放與平移

| 樓層 | 內容 |
|---|---|
| 1F 挑高大廳 | 垂直綠牆、AI 全息接待台、咖啡區 |
| 2F、4F–7F | 開放辦公區與玻璃會議室 |
| 3F AI 實驗室 | 伺服器機櫃、全息會議桌、LED 牆 |
| 8F 空中交誼廳 | 吧台與沙發區 |
| RF 屋頂花園 | 草坪、涼亭、太陽能板 |

## 檔案

| 路徑 | 說明 |
|---|---|
| `web/` | 網頁（`index.html`）、模型（`tower.gltf.json`）、員工資料（`people.json`） |
| `AI綠建築辦公大樓_離線版.html` | 單一檔案離線版，下載後用 Chrome 或 Edge 直接開啟，不需網路 |
| `blender/build_office.py` | 在 Blender 內執行的程序化建模腳本，會一併匯出網頁用模型 |
| `blender/apply_textures.py` | 套用 PBR 貼圖 |
| `blender/ai_green_tower.blend` | Blender 場景檔 |
| `textures/512/` | 網頁用貼圖（512 px） |
| `tools/` | GLB 轉 glTF JSON、產生離線版的工具，以及內嵌用的 three.js r160 |

## 重新產生

1. 在 Blender 5.3 執行 `blender/build_office.py`（會輸出 `web/tower.gltf.json`、`web/people.json`）
2. 產生離線版：

   ```bash
   python -I tools/make_offline.py web tools/vendor/three-0.160.0 "AI綠建築辦公大樓_離線版.html"
   ```

3. 推送到 `main`，GitHub Actions 會自動部署到 GitHub Pages。

## 素材授權

貼圖來自 [Poly Haven](https://polyhaven.com)（CC0）：Plastered Wall 05、Oak Wood Planks、Leafy Grass、Square Tiles、Floor Tiles 04、Wood Floor、Asphalt 02。3D 引擎為 [three.js](https://threejs.org)（MIT）。
