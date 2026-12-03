# V3.1 GitHub Pages 部署程序（Phase 8）

狀態：**部署包已準備並在本機驗證；尚未部署。**

- Gate D 尚未由使用者正式批准。
- 依專案規則，驗收完成前不覆蓋 `main` 與 GitHub Pages 正式版（目前正式版是 v1，`main` = `fc70661`）。
- 本階段沒有推送任何分支，也沒有建立 Release。

## 1. 目前正式版（還原點）

| 項目 | 值 |
|---|---|
| 正式網址 | `https://jeff11142.github.io/ai-green-tower/`（v1） |
| 部署方式 | `main` 上的 `.github/workflows/pages.yml`，push 到 `main` 時自動部署 |
| 正式版 commit | `fc70661`（`origin/main`） |
| 還原用 tag | 遠端 `checkpoint/pre-vegetation-column-free`、本機 `legacy-v1-deployed`，都指向 `fc70661` |

還原方式：

1. 在 GitHub 的 Actions 頁面，對 `main`（`fc70661`）重新執行「Deploy to GitHub Pages」。
2. 如果 `main` 已被改動，改用：

   ```
   git push origin legacy-v1-deployed:main --force-with-lease
   ```

   這需要使用者同意，因為會改寫 `main`。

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

尚未驗證：

- 真正的 GitHub Pages 網址（NOT TESTED，因為尚未部署）。
- 經網際網路的實際下載時間：53.6 MB 以 50 Mbps 估算約 9 s，以 10 Mbps 約 43 s。這是估算，未實測。

## 4. 正式部署步驟（等使用者批准 Gate D 與部署後才執行）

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
