# V3.1 GitHub Pages 部署程序（Phase 8）

狀態：**已部署（2026-12-04；2026-12-05 三次重新部署）**：https://jeff11142.github.io/ai-green-tower/v3/。使用者在 Gate D 回覆「批准並部署」後首次部署；2026-12-05 使用者要求「重新部署」。

## 0. 部署紀錄

### 2026-12-05 第三次重新部署（使用者：「部署」）

內容：手機版修正（D-34：貼圖共用、手機縮圖、WebGL 環境遺失提示、手機版面）。只改網頁程式，GLB 與前一版相同。

| 步驟 | 結果 |
|---|---|
| Release | 沿用 `v3-assets-v3.1-20261205b`（9 個 GLB sha256 與新部署包相同） |
| `main` | 從 `5908492` 快轉到 `da45ad5`；遠端 tag `deployed/v3.1-20261205c` |
| Actions run 47469854198 | 成功；log 有「assets verified」 |
| 正式網址檔案比對 | 22／22 個檔案與部署包 sha256 相同 |
| 部署後回歸 | `test_web.mjs` 對正式網址 42 PASS（含 TEX.SHARED、MOBILE.PROFILE：手機模擬 3.9 s 載入） |
| 真實手機 | NOT TESTED（待使用者實測） |

### 2026-12-05 第二次重新部署（使用者：「以上這兩個需求做完不用問我，直接推送上去」）

內容：櫃台與專注桌椅子、住宅書桌座位（D-32）；一人一戶、閒暇多在自己家、剖切固定前右隱藏、電梯門上載客人數（D-33）。

| 步驟 | 結果 |
|---|---|
| Release `v3-assets-v3.1-20261205b` | 9 個 GLB＋`MANIFEST.json` |
| workflow | `ASSET_TAG` 改為 `v3-assets-v3.1-20261205b` |
| `main` | 從 `208c115` 快轉到 `206723f`；遠端 tag `deployed/v3.1-20261205b` |
| Actions run 47389814747 | 成功；log 有「assets verified」 |
| 正式網址檔案比對 | 22／22 個檔案與部署包 sha256 相同 |
| 部署後回歸 | `test_web.mjs` 對正式網址 40 PASS（`validation/WEB_REGRESSION_PAGES.md`） |

### 2026-12-05 重新部署（使用者：「重新部署」）

內容：整棟模式顯示人物、電梯門中分雙開、推拉門以關閉位置建模、屋頂花園門雙扇（D-30）；屋頂與共用沙發坐在椅面上、涼亭沙發重新配置（D-31）。

| 步驟 | 結果 |
|---|---|
| Release `v3-assets-v3.1-20261205` | 9 個 GLB＋`MANIFEST.json`（來源 commit `9845fe8`） |
| workflow | `ASSET_TAG` 改為 `v3-assets-v3.1-20261205` |
| `main` | 從 `395e8c5` 快轉到 `72734d0`；遠端 tag `deployed/v3.1-20261205` |
| Actions run 47377116335 | 成功；log 有「assets verified」 |
| 正式網址檔案比對 | 22／22 個檔案與部署包 sha256 相同（v1 根目錄不變） |
| 部署後回歸 | `test_web.mjs` 對正式網址 40 PASS（`validation/WEB_REGRESSION_PAGES.md`） |

### 2026-12-04 首次部署

| 步驟 | 結果 |
|---|---|
| Gate D | 使用者批准（「批准並部署」） |
| Release `v3-assets-v3.1-phase8` | 9 個 GLB＋`MANIFEST.json` |
| workflow 本機乾跑 | 產出 22 個檔案，與 `dist/pages` 完全相同；9 個 GLB sha256 相符 |
| `main` | 從 `fc70661` 快轉到 `d5f5370`（V3 分支；v1 檔案內容不變）；遠端 tag `deployed/v3.1-phase8` |
| Actions run 47256979727 | 成功（25 s）；log 有「assets verified」 |
| 正式網址檔案比對 | 22／22 個檔案與部署包 sha256 相同 |
| 部署後回歸 | `test_web.mjs` 對正式網址 35 PASS（`validation/WEB_REGRESSION_PAGES.md`） |
| 正式網址冷載入 | 9.5 s，傳輸 49 MB（這台電腦的網路；`validation/PERF_pages_live.json`） |

注意：Actions 提示 Node.js 20 的 actions 將淘汰（目前自動改用 Node 24 執行，仍成功）；日後可升級 actions 版本。

## 1. 還原點

| 項目 | 值 |
|---|---|
| 網址 | `https://jeff11142.github.io/ai-green-tower/`（v1 根目錄）、`…/v3/`（V3.1） |
| 部署方式 | `.github/workflows/pages.yml`，只能手動執行 |
| 目前部署 | `da45ad5`，遠端 tag `deployed/v3.1-20261205c`，Release `v3-assets-v3.1-20261205b`（前一版：`206723f`，tag `deployed/v3.1-20261205b`，同一 Release） |
| 部署前的 v1 正式版 | `fc70661`：遠端 tag `checkpoint/pre-vegetation-column-free`、本機 `legacy-v1-deployed` |

還原成部署前的 v1（需使用者同意，會改寫 `main`）：

```
git push origin legacy-v1-deployed:main --force-with-lease
```

- 舊 workflow 在 push 到 `main` 時會自動部署 v1。
- 若只想撤掉 V3 而保留 `main` 歷史：在 `main` 上 revert 到 v1 的 workflow 後手動執行。

還原到某次 V3 部署：對該次的 `deployed/…` tag 手動執行 Pages workflow；該 tag 的 workflow 會下載它自己的 `ASSET_TAG` Release（若 `github-pages` 環境只允許 `main`，先讓 `main` 回到該 tag）。

## 2. 部署包

用以下命令產生：

```
node scripts/build_pages.mjs
```

輸出到 `dist/pages/`（git-ignored）：

| 路徑 | 內容 |
|---|---|
| `/`、`offline.html` 等 | v1 原樣：用 `git show origin/main:…` 取出，和現在 Pages 上的檔案位元組相同 |
| `/v3/` | V3.1 檢視器：`index.html`、5 支 JS、`data/`（runtime、nav），以及 `assets/`（9 個 GLB，約 50 MB） |
| `MANIFEST.json` | 每個檔案的大小與 sha256、來源 commit、runtime 版本 |

- 合計 22 個檔案，92.8 MB。其中 v1 的兩個 gltf.json 約 31 MB。
- 單檔最大 14.2 MB（`RooftopModule.glb`），低於 GitHub 的 100 MB 限制。
- 外部相依：three.js 0.170.0 與 Draco 解碼器，都從 unpkg 載入。程式內沒有任何金鑰或 Token。

## 3. 本機驗證（模擬 Pages 子路徑）

`node scripts/build_pages.mjs --serve` 會在下列網址提供部署包，路徑和 GitHub Pages 的專案子路徑相同：

`http://localhost:8790/ai-green-tower/v3/index.html`

| 驗證 | 結果 |
|---|---|
| `node scripts/test_web.mjs --url …8790/ai-green-tower/v3/index.html --report WEB_REGRESSION_PAGES_LOCAL` | 35 PASS／0 FAIL（`validation/WEB_REGRESSION_PAGES_LOCAL.md`） |
| v1 根目錄 `/ai-green-tower/` | HTTP 200 |
| 冷載入（關閉快取，本機） | 5.7 s，下載 53.6 MB（`validation/PERF_pages_local.json`） |

正式網址的驗證見第 0 節。其他網路速度未實測：以 10 Mbps 估算約 40 s。

## 4. 部署步驟（2026-12-04 已依此執行；日後更新模型時照做，須使用者要求）

GLB 不進 Git 歷史（專案規則：不得擅自把大型二進位資產全部加入 Git），因此正式部署需要另一個來源提供 GLB。建議做法：

1. 使用者批准 Gate D 與部署。
2. 建立 GitHub Release `v3-assets-v3.1-phase8`，上傳 9 個 GLB 與 `MANIFEST.json`。這是對外發布，需要使用者同意。
3. 把 `v3-boutique-campus` 合併進 `main`，把 `deploy/pages_v3.yml.draft` 換成 `.github/workflows/pages.yml`。
   - 草稿只有手動觸發（`workflow_dispatch`）。
   - 草稿會下載 Release 的 GLB，並比對 sha256。
4. 到 Actions 手動執行，再到正式網址跑：

   ```
   node scripts/test_web.mjs --url https://jeff11142.github.io/ai-green-tower/v3/index.html --report WEB_REGRESSION_PAGES
   ```

5. 若失敗，依第 1 節還原。

其他選項（需使用者決定）：

| 選項 | 問題 |
|---|---|
| 把 GLB 直接 commit 進 `main` | 每次更新模型會讓 Git 歷史多 50 MB |
| Git LFS | GitHub Pages 不會提供 LFS 檔案的實際內容，Actions 需要另外 checkout lfs，且有流量額度 |
