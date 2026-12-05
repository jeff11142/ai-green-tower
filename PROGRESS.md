# PROGRESS

## 目前狀態

- **Phase：** 8 效能最佳化與正式部署已完成（2026-12-04）：V3.1 已上線 https://jeff11142.github.io/ai-green-tower/v3/。Gate D 已由使用者批准（2026-12-04）。Phase 6 已完成（無 Gate）。Gate C 已批准（861500f），Gate B 已批准（4517001），Gate A 已批准（883d89b）
- **分支：** `v3-boutique-campus`（未推送）
- **線上版：** `main` 與 GitHub Pages 仍是 v1（`fc70661`），未更動

## Phase 1：已完成

- 稽核現有 Repository、模型、腳本、GLB、網頁、Collector → `validation/AUDIT_REPORT.md`
  - 「只有後牆」根因：v1／v2 立面只有 0.03 m 玻璃，沒有實牆與天花板（建模問題）。
- Git checkpoint，保留舊版的標籤：
  - `legacy-v1-deployed`
  - `legacy-v2-wip`
  - `checkpoint/pre-vegetation-column-free`
- Master Spec 存檔：`specifications/AI_GREEN_TOWER_V3_MASTER_SPEC.md`
- 需求差異 → `validation/GAP_REPORT.md`
- 需求 ID → `REQUIREMENTS.md`
- 追溯矩陣 → `validation/REQUIREMENTS_TRACEABILITY_MATRIX.md`
- 根目錄持久化文件 10 份

## Phase 2：已完成

1. 建築尺寸計算：18 × 14 m 可容納所有必要空間 → `validation/BUILDING_SIZE_CALC.md`
2. 藍圖 SSOT `scripts/blueprint_v3.py`，產生 `blueprints/*.json` 共 13 份：
   - BuildingBlueprint、VerticalCoreBlueprint、StaircaseSpec、ElevatorSpec
   - FloorRegistry、FloorLayouts、RoomRegistry、DeskRegistry
   - FurnitureAnchors、NavigationSpec、StructuralGrid、MaterialManifest、AssetManifest
3. 固定交通核心：最左雙跑樓梯（1F 為雙 U），以及中央雙電梯（井道、車廂、底坑、機房、呼叫按鈕）
4. 五種樓層格局：接待、娛樂、辦公、雙戶住宅、屋頂花園
5. 雙戶住宅：A 66.76 m²（20.19 坪）、B 66.55 m²（20.13 坪），陽台（內凹＋外伸）A 19.89／B 20.70 m²；配置依 references/A104_目標配置.png（D-17），兩戶不配置餐桌（D-18）
6. 正式圖集 43 張（SVG＋PNG）→ `drawings/`
   - 立面、剖面
   - 核心平面、樓梯、電梯、疊合
   - 6 張樓層平面
   - 每種樓層 6 張分析圖
7. Graybox 約 856 個物件：
   - 四面 0.25 m 實牆、窗、隔間、門（含開啟範圍）、天花板、露台欄杆
   - 家具、植栽、人物占位
   - 存檔 `blender/master/ai_green_tower_v3_graybox.blend`
8. 驗證 678 項，全部 PASS：
   - 幾何 110
   - 淨寬／淨空 244
   - 導航 324
   - Runtime 多人行為為 NOT TESTED
9. Blender 實際渲染：外觀前後、5 個樓層剖切、住宅俯視、樓梯／核心剖面 → `renders/phase2/`
10. 報告 → `validation/*.md`

## Phase 3：Golden Floor 已完成（Gate B 已批准）

範圍：標準辦公層 `FL-OFF-P001`（3F）＋雙戶住宅層 `FL-RES-001`（5F）。其他樓層維持 graybox（外牆、窗框已換正式材質）。

1. 資產：`scripts/fetch_golden_assets.py` 從 Poly Haven API 下載 14 組 2k PBR 貼圖＋4 個 glTF 模型（CC0，121.5 MB，不在 Git）→ `blueprints/GoldenAssetManifest.json`
2. 材質與共用工具：`scripts/golden_lib.py`（PBR 貼圖材質、公尺 UV、Kit 程序建模、色溫）
3. 家具：`scripts/golden_furniture.py`，34 種家具建模器，嚴格畫在藍圖家具範圍內；66 件家具、12 株植栽／植栽槽、4 幅壁畫
4. 建置：`scripts/build_golden_floor.py` → `blender/master/ai_green_tower_v3_golden.blend`
   - 立面材質、窗框分隔、地坪、踢腳板、門片與門框、玻璃隔間、陽台玻璃欄杆
   - 129 盞燈（嵌燈、辦公線型燈、吊燈、櫃下燈、浴鏡燈、檯燈、樓梯燈），住宅 3000K、衛浴 3500K、辦公 3800K
5. 藍圖小修（D-19）：A 主臥高窗、會議室窗拆兩段、B 廚房窗縮到水槽上方、植栽與壁畫位置；全套重跑後幾何 110、淨寬 244、導航 317 全 PASS
6. Golden 驗證 `scripts/validate_golden.py`：177／177 PASS → `validation/golden_results.json`
7. 渲染 `scripts/render_golden.py`：規格 §45 的 16 類共 28 張 Preview（1920×1080、64 spp）→ `renders/phase3/`；4 張 Final 4K（3840×2160、256 spp，每張 67–132 秒）→ `renders/phase3/final/`（不進 Git）
8. GLB 匯出測試 `scripts/export_golden_glb.py`：兩層 PASS → `validation/GLB_EXPORT_TEST.md`

## Phase 5：網頁渲染與智慧剖切已完成（Gate C 已批准）

頁面 `web/v3/`（v1 不動）：

- `index.html`：介面。
- `app.js`：three.js 0.170、GLTFLoader + Draco、OrbitControls。

完成的功能：

1. Runtime 資產 `scripts/export_runtime.py`：412 MB → 50 MB（D-26）。
2. 整棟模式：依 FloorRegistry 情境動態組裝（S0／S3／S10 可切換），點建築任一層即可進入該層。
3. 樓層剖切模式：只顯示該層、拿掉天花板，外牆依相機方向自動剖切到 1.15 m（每面牆獨立、遲滯防閃爍、背面著色保留牆厚）。
4. 房間模式：點房間即聚焦，加邊框，顯示面積與用途卡片，可 360° 旋轉。
5. 俯視模式：窄視角正上方，顯示房間標籤。
6. 第一人稱：牆與天花板恢復，眼高 1.6 m；WASD 移動，拖曳轉頭，撞牆會停；在電梯廳或樓梯間可換樓層，電梯車廂會跟著動。
7. 跟隨 Agent：4 個示範 Agent 跨樓層搭電梯，相機跟隨；切換視角不會重設 Agent。
8. 其他：
   - 日間／夜間（夜間依實際燈具位置配置 12 盞燈池）。
   - 全螢幕。
   - 畫質 Low／Medium／High／Ultra（解析度、陰影、遠距細節）。
   - 效能 HUD。
   - 手機版面。
9. 驗證 `validation/WEB_VIEWER_TEST.md`：46 PASS／0 FAIL；FPS 為 INCONCLUSIVE（測試窗格降頻）。

## Phase 4：全棟精細建模已完成

範圍：五種樓層全部精細化（接待 `FL-LOBBY`、娛樂 `FL-REC`、辦公 `FL-OFF-P001`、住宅 `FL-RES-001`、屋頂 `FL-ROOF`），其餘同類樓層由模組實例組成。

1. 建置 `build_golden_floor.py` 擴充到五種樓層：大廳大理石＋等候／臨時工作區木地板、娛樂層健身房橡膠地板、屋頂木平台；挑高吊燈（下垂到人體尺度）、屋頂花台步道燈與樹木投光燈；共 242 盞燈、108 件家具
2. 家具 22 種新建模器（接待櫃檯、報到機、授權櫃台、撞球桌、咖啡吧台、電視櫃、街機、跑步機、飛輪、啞鈴架、書架、置物櫃、水景、戶外長椅、涼亭、戶外沙發、花台…）＋Poly Haven 單椅
3. 植栽：依藍圖物種自動對應 CC0 產品，替代品 11 筆全部記錄（補上 Phase 3 漏記的 3 筆，D-21）；屋頂 3 棵景觀樹修枝提冠（D-22）；4 座花台撒佈灌木、觀賞草、花卉 126 株
4. 藍圖修正 D-23（2F 西窗縮短）；全套重跑：幾何 110、淨寬 244、導航 317 全 PASS
5. 錯誤修正 D-24（模型旋轉、茶几尺寸，影響 Gate B 畫面）
6. Golden 驗證 301／301 PASS（新增：樹幹在花台內、樹冠步道淨高 ≥ 2.2 m、未超出建築、花台植栽、屋頂物件高度）
7. 渲染：新增 14 張（大廳、娛樂層、屋頂剖切／室內／夜景）→ `renders/phase3/20_*`–`25c_*`；全部 Preview 重算
8. 模組化 `scripts/build_modules.py`：5 個樓層模組＋電梯車廂、機頂、底坑；14 類子模組；每個模組有 Stable ID、原點、BBox、樓高、連接錨點（23 個）、碰撞與導航資料、資產清單 → `blueprints/ModuleManifest.json`、`exports/modules/*.glb`
9. 動態組裝 `scripts/assemble_tower.py`：6 個情境（0–10 專案）→ `blueprints/assembly/*.json`、`validation/ASSEMBLY_TEST.md`：71 PASS／0 FAIL／6 NOT TESTED（乘客於重組時的安全需執行期模擬）；外觀 → `renders/phase4/`
10. 植栽網頁預覽：`scripts/export_plant_preview.py` → `web/plants/`（GLB 不進 Git，需先執行腳本）

## 新增或修改的檔案

- 新增腳本：
  - `scripts/blueprint_v3.py`
  - `build_architecture.py`、`build_floor_modules.py`、`build_vertical_core.py`
  - `validation_lib.py`
  - `validate_geometry.py`、`validate_clearance.py`、`validate_navigation.py`
  - `render_previews.py`、`generate_floor_plans.py`、`phase2_reports.py`
- 新增或覆寫 `blueprints/`：
  - BuildingBlueprint、StructuralGrid（覆寫 v2 版）
  - 其餘為新增
- 新增：`drawings/`、`renders/phase2/GB_*`、`renders/phase2/nav/`、`blender/master/`
- 新增 `validation/`：
  - AUDIT、GAP、TRACEABILITY、RESIDENTIAL_AREA、CORE_ALIGNMENT、PATH_REACHABILITY、BUILDING_SIZE_CALC、PHASE2_VALIDATION
  - 3 份 results.json
- 根目錄文件：
  - 改寫 CLAUDE.md、AGENTS.md（v2 內容已被取代）
  - 新增 DESIGN、REQUIREMENTS、ARCHITECTURE、DECISIONS、PROGRESS、ROADMAP、ACCEPTANCE、HANDOFF
- `specifications/`：新增 V3 子規格

## 尚未完成（屬後續 Phase）

- Phase 4–8 全部內容（見 ROADMAP.md）
- specifications/ 中的以下檔案，會在對應 Phase 補齊：
  - BUILDING_CUTAWAY_SPEC
  - MATERIAL_SPEC
- `scripts/export_assets.py`（Phase 4）
- 規格書 §47 列出的 `references/` 目錄（Phase 3 收集參考圖）

## Phase 6：人物導航與交通系統已完成（2026-12-04）

- `scripts/export_navgrid.py`（背景 Blender，graybox）：從實際幾何烘焙 0.05 m 淨距網格（與 Phase 2 導航驗證同解析度）、門、錨點、房間、樓梯踏階、電梯幾何 → `web/v3/data/nav.json`（約 1 MB）。
- `web/v3/sim.js`：A*（8 鄰、不切角、靠牆加權、視線平滑）、門（開關、入戶門只給住戶、設備門禁止）、電梯狀態機（集選控制、容量 6、FIFO、先出後進、ETA 派梯、停用時重新指派、車廂內左右兩列＋中央走道）、樓梯（實際踏階的連續高度，上行內側／下行外側不交會）、避障（預測轉向＋硬性不重疊＋卡住重新規劃／讓路／請站著的人讓開）、家具互動（名額保留、多人家具分位置、坐／躺／站）、途中改任務、樓層增減（依 stable id 對應，被移除樓層的人經 Spawn Point 回 1F）。
- `scripts/test_runtime.mjs`：靜態 117、動態 20、多人 7 組全 PASS，違規 0 → `validation/RUNTIME_NAV_TEST.md`。
- 網頁：示範 Agent 換成 sim.js 驅動的測試角色（程序化人形、步行／站／坐／躺／爬樓梯動畫）、門扇鉸鏈動畫、車廂跟隨電梯高度、電梯 Runtime 面板、導航網格除錯層 → `validation/WEB_RUNTIME_PHASE6.md`。

## Phase 7：動態 Agent 生態已完成（2026-12-04，Gate D 已批准）

- `web/v3/ecosystem.js`：身分登錄（§29 欄位）、Project Mapping、跨專案（停留判定、遲滯、拜訪／支援／協作／轉調）、Desk Registry、住宅分配與保留、生命週期（New … Archived）、Offline／Unknown、動態樓層堆疊。
- `tools/tower_relay.mjs`：本機參考同步後端（Token 雜湊、裝置綁定、撤銷、SSE 即時、去重、排序、持久化、CORS）。使用者選擇先不建雲端。
- `tools/tower_collector.py`：從本機 Claude Code 紀錄產生只含 Metadata 的事件，對外連線、暫存補送，非本機必須 HTTPS。
- `web/v3/behavior.js`＋`app.js`：資料來源「即時 Agent」；真實狀態驅動人物（工作坐自己的座位、閒置為「生活模擬」、離線回住處、已結束離開），卡片分開顯示真實狀態與畫面行為。
- 測試：`scripts/test_ecosystem.mjs` 85 PASS／0 FAIL；真實跨裝置依使用者指示暫不做；Phase 6 與 Phase 2 驗證全部重跑 PASS。

## Phase 8：效能最佳化、回歸、正式部署已完成（2026-12-04）

- 遠距樓層合批（每模組每材質一個 InstancedMesh）、屋頂植栽 LOD1（90 m）、Ultra 細節距離 140 m、載入畫面內預熱編譯與貼圖上傳。
- RTX 4070、S10 26 層整棟：FPS 15.6–45 → 67（rAF 上限），Draw calls 2,654（Ultra 9,544）→ 237；冷載入 8.8 s → 5.9 s；首張畫面卡頓 1.4 s → 32 ms。詳見 `validation/PERF_PHASE8.md`。
- 新測試：`scripts/bench_web.mjs`（效能）、`scripts/test_web.mjs`（網頁回歸 35 PASS）。`test_runtime`、`test_ecosystem` 重跑 PASS。
- 部署包：`node scripts/build_pages.mjs` → `dist/pages/`（v1 根目錄原樣＋`/v3/`），Pages 子路徑模擬回歸 35 PASS。
- 正式部署（使用者 2026-12-04「批准並部署」）：`main` 快轉到 V3 分支（d5f5370），GLB 放在 GitHub Release `v3-assets-v3.1-phase8`，workflow 手動執行成功並驗證 sha256。正式網址 https://jeff11142.github.io/ai-green-tower/v3/：22 個檔案與部署包位元組相同，部署後回歸 35 PASS（`validation/WEB_REGRESSION_PAGES.md`），網際網路冷載入 9.5 s、傳輸 49 MB。v1 仍在根目錄，內容不變。還原見 `deploy/DEPLOY_V3.md`。
- 未做：KTX2／meshopt（無 toolchain）；GPU 記憶體不可測量；行動裝置、正式網址 NOT TESTED。

## 已知問題

見 `ACCEPTANCE.md` › E。

## 下一步

**手機版修正（2026-12-05，已部署，tag `deployed/v3.1-20261205c`，正式網址 42 PASS）：** 貼圖共用＋手機縮圖，顯示記憶體估計 3,060 MB → 桌機 819 MB／手機 185 MB；WebGL 環境遺失時顯示說明；手機版面精簡（D-34）。`test_web.mjs` 42 PASS（新增 TEX.SHARED、MOBILE.PROFILE：手機模擬 3.4 s 載入）；模擬中階手機（CPU 降速 4 倍）7.7 s 可操作。真實手機 NOT TESTED（本機沒有手機可測）。

**2026-12-05 第二次重新部署**（D-32、D-33；Release `v3-assets-v3.1-20261205b`，正式網址 40 PASS）。**住宅、剖切、電梯人數：** 一人一戶、閒暇多在自己家；樓層剖切固定前右隱藏；電梯門上顯示載客「A 3/6」（D-33）。`test_runtime.mjs` 新增住宅測試（S10 25 人 30 分鐘：住宅不重複 25/25、在自己家平均 80%、闖入別戶 0）；修正電梯口讓路卡住後，靜態 117、動態 26、多人 7 全 PASS（50 人最長停滯 8 s）；`test_ecosystem.mjs` 85 PASS／1 NOT TESTED；`test_web.mjs` 40 PASS（剖切四個方向都只隱藏前、右）。

**座位補椅子（2026-12-05）：** 權限櫃台、專注桌補椅子，住宅書桌座位點移到椅子上（D-32）；座位測試涵蓋全部 5 種樓層共 41 人全 PASS；`test_runtime.mjs` 靜態 117、動態 25、多人 7 全 PASS；`test_ecosystem.mjs` 85 PASS／1 NOT TESTED；`test_web.mjs` 40 PASS；灰模 110／244／317、Golden 305 PASS。

**2026-12-05 已重新部署**（D-30、D-31；Release `v3-assets-v3.1-20261205`，正式網址 40 PASS，見 `deploy/DEPLOY_V3.md` §0）。**屋頂座位修正：** 多人座位坐到椅面上、屋頂長椅與涼亭沙發重新配置（D-31）；`test_runtime.mjs` 新增「坐在椅面上」兩項，全 PASS（靜態 117、動態 22、多人 7）；`test_ecosystem.mjs` 85 PASS／1 NOT TESTED；`test_web.mjs` 40 PASS；灰模 110／244／317、Golden 301 PASS。

**Phase 8 後修正（2026-12-04）：** 整棟模式顯示人物、電梯門中分雙開、屋頂花園玻璃門雙扇、推拉門以關閉位置建模（D-30）。驗證：灰模 110／244／317、Golden 301 全 PASS；`test_web.mjs` 40 PASS（新增 `EXT.AGENTS_VISIBLE`、`DOOR.*`）；`test_runtime.mjs` 全 PASS；`test_ecosystem.mjs` 85 PASS／1 NOT TESTED。正式網址仍是先前的版本，重新部署須使用者要求（新 Release 標籤與 workflow `ASSET_TAG`）。

**Phase 8 完成，V3.1 已部署（2026-12-04）：https://jeff11142.github.io/ai-green-tower/v3/。** 主規格的 Phase 1–8 全部完成。後續候選（需使用者決定）：真實跨裝置需要雲端後端，須先取得使用者同意。仍待確認：D-21 付費植栽、D-24 請過目、D-02 等待確認決策。已知限制：網頁 Runtime 資產 50 MB 不進 Git（`export_runtime.py` 重建；更新模型時要建新的 Release 並改 workflow 的 `ASSET_TAG`）；行動裝置效能未實測。
