# AGENTS — 分工、檔案所有權與平行限制

共同守則見 `CLAUDE.md`；完整職責見規格書 §52–§53。

Phase 1–2 由 Main Agent 單獨依序執行，沒有啟動任何 Subagent。

## 角色與檔案所有權

| 角色 | 負責 | 擁有（可寫）的檔案 |
|---|---|---|
| Main | 規格、座標、分工、整合、Gate 管理 | 根目錄文件、`specifications/`、`scripts/blueprint_v3.py`（SSOT） |
| Architecture | 格局、尺寸、核心、平面圖、住宅面積 | `scripts/generate_floor_plans.py`、`drawings/` |
| Blender | 建模、模組化資產、幾何品質、GLB 匯出 | `scripts/build_*.py`、`scripts/render_previews.py`、`blender/master/`、`renders/` |
| Navigation | 動線、Collision、NavMesh、路徑、避障 | `scripts/validate_navigation.py`、`scripts/validation_lib.py`（共用，修改要通知 QA） |
| Material | PBR、燈光、植栽、授權 | `blender/materials/`、`blender/vegetation/`、`validation/ASSET_LICENSE_REPORT.md`（Phase 3 起） |
| Runtime | 網頁、攝影機、Smart Cutaway、電梯 Runtime | `web/`（Gate C 前不得部署） |
| Integration | Agent 事件、跨專案、動態樓層、跨裝置 | `tools/`（Phase 7 起） |
| QA | 獨立驗收、回歸、證據 | `scripts/validate_geometry.py`、`scripts/validate_clearance.py`、`scripts/phase2_reports.py`、`validation/` |

## 依賴順序

```
blueprint_v3.py
  → blueprints/*.json
      → build_architecture.py（含 build_floor_modules、build_vertical_core）
          → validate_*.py
              → phase2_reports.py
      → generate_floor_plans.py（只依賴 JSON，可與 Blender 端平行）
```

## 平行執行限制

- Gate A 通過前，不得平行製作不同樓層。
- Gate A 通過後，以下三項可平行（必須使用同一份 Blueprint）：
  - Golden Floor 建模
  - 合法資產準備
  - 導航工具
- Gate B 通過後，才可平行製作各樓層模組。
- 兩個 Agent 不得同時修改同一檔案。只有 Main 可以改 `blueprint_v3.py`；其他角色提需求給 Main。
- 不得假裝已啟動不存在的 Subagent。

## 測試要求

- 改任何幾何後，必須重跑以下流程，全部 PASS 才能 commit：
  1. 重建
  2. 三支驗證
  3. 報告
- 驗證失敗時修改設計，不修改 `check()` 的需求數值。若需要修改需求數值，先記入 `DECISIONS.md` 並取得使用者同意。
