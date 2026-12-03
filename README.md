# AI 監看大樓

> **開發中：AI Green Tower V3.1（分支 `v3-boutique-campus`）**。目前線上版仍是下方描述的 v1。V3 進度見 [PROGRESS.md](PROGRESS.md)，開發入口見 [CLAUDE.md](CLAUDE.md)。

用一棟 3D 綠建築辦公大樓監看 Claude Code 的工作狀態：每個工作階段是一位員工，它工作的資料夾是它的團隊，每個團隊佔一層樓。員工的上衣顏色和頭上的燈號就是它現在的狀態，點樓層看團隊，點員工看它正在做什麼。

## 監看真實狀態（在你的電腦上）

```bash
python tools/ai_monitor.py
```

然後用瀏覽器開 http://127.0.0.1:8770/ 。程式會讀取這台電腦的 `~/.claude/projects` 對話紀錄，每 3 秒更新一次。資料只在本機讀取，不會上傳到任何地方。

| 燈號 | 意思 | 員工動作 |
|---|---|---|
| 藍綠 工作中 | 回合進行中，最近 10 分鐘內有動靜 | 打字 |
| 橘 等你處理 | 在問你問題、等計畫核准，或停在權限確認 | 舉手揮動 |
| 紅 錯誤 | API 錯誤，或連續 3 次工具錯誤 | 抱頭 |
| 綠 待命 | 回合已結束，等下一個指令 | 靠在椅背上 |
| 灰 下班 | 超過 6 小時沒有活動 | 座位空著 |

從外面看時，每層天花板下的燈帶會顯示那層最緊急的狀態。

選項：`--days 3` 只顯示最近 3 天有活動的工作階段；`--lan` 讓同一個 Wi-Fi 的手機也能連（會讓區網看到任務內容）；`--dump` 印出一次狀態 JSON。

公開網站（GitHub Pages）和離線版沒有監看程式可以連，會顯示示範資料。

## 功能

- **外觀**：退縮式露台、花台與垂掛植栽、屋頂花園與太陽能板、周邊廣場與樹木
- **AI 員工**：每個工作階段與子代理坐在一張辦公桌，動作與燈號反映狀態；滑鼠移到員工身上會顯示它在做什麼
- **背景人物**：其他 300 位員工只是讓大樓有生氣的裝飾，可以從左上角關掉
- **樓層**：點大樓或右側樓層按鈕，只顯示該層；左下角列出這層所有 AI 和它們的狀態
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
| `blender/interior.py` | 室內設計：隔間牆、彩色門、主管辦公室、會議室、茶水間與細緻家具 |
| `blender/ai_green_tower.blend` | Blender 場景檔 |
| `textures/512/` | 網頁用貼圖（512 px） |
| `blender/campus_v2.py` | v2：無柱結構（核心筒剪力牆＋立面柱）、寫實植栽連結 |
| `blender/vegetation_library.py` | 建立寫實植栽資產庫（Poly Haven CC0，不進 Git） |
| `blender/validate_v2.py` | 淨寬、可達性、室內柱、植栽碰撞自動驗證 |
| `blueprints/`、`validation/`、`specifications/`、`renders/phase1/` | 第一階段藍圖、驗證報告、規範與 Cycles 渲染 |
| `tools/ai_monitor.py` | 監看伺服器：讀取 Claude Code 對話紀錄，提供 `/api/status` 與網頁 |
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
