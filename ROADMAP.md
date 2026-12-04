# ROADMAP — 開發階段與驗收關卡

依規格書 §50。這 8 個 Phase 是唯一正式順序。

| Phase | 內容 | 前置 | 關卡 | 狀態 |
|---|---|---|---|---|
| 1 | 現有專案稽核與規格鎖定 | — | — | ✅ 完成 |
| 2 | 固定交通核心、平面圖、Graybox、住宅面積、動線驗證 | Phase 1 | **Gate A：建築格局驗收** | ✅ 完成，**Gate A 已批准**（2026-12-03） |
| 3 | Golden Floor：一層標準辦公＋一戶 20 坪住宅精細建模（硬裝、PBR、家具、植栽、燈光、剖切） | Gate A | **Gate B：美術品質驗收** | ✅ 完成，**Gate B 已批准**（2026-12-03） |
| 4 | 整棟精細建模、模組化 Blender／GLB、動態組裝 | Gate B | — | ✅ 完成（2026-12-03） |
| 5 | 網頁渲染、Smart Cutaway、多視角、白天夜間 | Phase 4 | **Gate C：網頁視覺及互動驗收** | ✅ 完成，**Gate C 已批准**（2026-12-03） |
| 6 | NavMesh、Collision、電梯 Runtime、樓梯導航、避障、門扇與家具互動、多人行為 | Gate C | — | ✅ 完成（2026-12-04） |
| 7 | 動態 Agent 生態：動態樓層、Agent Identity、跨專案、座位、住宅分配、真實事件、跨裝置同步 | Phase 6 | **Gate D：完整功能驗收** | ✅ 完成；**Gate D 已由使用者批准（2026-12-04）** |
| 8 | 效能最佳化（LOD、貼圖壓縮、FPS／記憶體／載入）、回歸測試、GitHub Pages 正式部署 | Gate D | — | ✅ 完成（2026-12-04）：已部署 GitHub Pages https://jeff11142.github.io/ai-green-tower/v3/，部署後回歸 35 PASS（`validation/PERF_PHASE8.md`、`deploy/DEPLOY_V3.md`） |

## 平行規則（§53）

- Gate A 前不平行。
- Gate A 後可平行三項：Golden Floor、資產準備、導航工具。
- Gate B 後可平行製作各樓層模組。
