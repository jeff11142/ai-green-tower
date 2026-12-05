# Phase 8 網頁回歸測試

產生：`node scripts/test_web.mjs`（真 GPU headless Chrome，遠距樓層合批開啟）。

網址：https://jeff11142.github.io/ai-green-tower/v3/index.html

合計：42 PASS。

| 項目 | 結果 | 說明 |
|---|---|---|
| SCN.S0 | PASS | 5 層（應為 5），batch 物件 186 |
| SCN.S3 | PASS | 9 層（應為 9），batch 物件 186 |
| SCN.S10 | PASS | 26 層（應為 26），batch 物件 186 |
| EXT.ALL_FLOORS.low | PASS | 26 層中完整 0、合批 26，每層只出現一次；可見合批物件 186 |
| EXT.CEILINGS.low | PASS | 完整顯示的樓層天花板全部可見（合批樓層的天花板在合批幾何內） |
| EXT.NO_CUT.low | PASS | 整棟模式不剖切 |
| EXT.ALL_FLOORS.medium | PASS | 26 層中完整 0、合批 26，每層只出現一次；可見合批物件 186 |
| EXT.CEILINGS.medium | PASS | 完整顯示的樓層天花板全部可見（合批樓層的天花板在合批幾何內） |
| EXT.NO_CUT.medium | PASS | 整棟模式不剖切 |
| EXT.ALL_FLOORS.high | PASS | 26 層中完整 0、合批 26，每層只出現一次；可見合批物件 186 |
| EXT.CEILINGS.high | PASS | 完整顯示的樓層天花板全部可見（合批樓層的天花板在合批幾何內） |
| EXT.NO_CUT.high | PASS | 整棟模式不剖切 |
| EXT.ALL_FLOORS.ultra | PASS | 26 層中完整 0、合批 26，每層只出現一次；可見合批物件 186 |
| EXT.CEILINGS.ultra | PASS | 完整顯示的樓層天花板全部可見（合批樓層的天花板在合批幾何內） |
| EXT.NO_CUT.ultra | PASS | 整棟模式不剖切 |
| EXT.LOW_ALL_BATCHED | PASS | Low：26／26 層使用合批 |
| EXT.MIXED_NEAR_FAR | PASS | S10 Medium、相機距中心 40 m：完整 21 層、合批 5 層，每層只出現一次 |
| FLOOR.1F.ISOLATED | PASS | 可見樓層 [1F]，合批 0，天花板隱藏 true |
| FLOOR.2F.ISOLATED | PASS | 可見樓層 [2F]，合批 0，天花板隱藏 true |
| FLOOR.3F.ISOLATED | PASS | 可見樓層 [3F]，合批 0，天花板隱藏 true |
| FLOOR.6F.ISOLATED | PASS | 可見樓層 [6F]，合批 0，天花板隱藏 true |
| FLOOR.13F.ISOLATED | PASS | 可見樓層 [13F]，合批 0，天花板隱藏 true |
| FLOOR.RF.ISOLATED | PASS | 可見樓層 [RF]，合批 0，天花板隱藏 true |
| CUT.AZ0 | PASS | 鏡頭方位 0°：隱藏 R、F（應固定為前 F、右 R；左、後全高） |
| CUT.AZ90 | PASS | 鏡頭方位 90°：隱藏 R、F（應固定為前 F、右 R；左、後全高） |
| CUT.AZ180 | PASS | 鏡頭方位 180°：隱藏 R、F（應固定為前 F、右 R；左、後全高） |
| CUT.AZ270 | PASS | 鏡頭方位 270°：隱藏 R、F（應固定為前 F、右 R；左、後全高） |
| TOP.ISOLATED | PASS | 俯視只顯示單層、無合批 |
| FOLLOW.ISOLATED | PASS | 跟隨模式只顯示 Agent 所在樓層、無合批 |
| FP.WALLS_RESTORED | PASS | 第一人稱：26／26 層完整可見、天花板可見、無合批 |
| EXT.RETURN | PASS | 回到整棟模式後合批重新啟用，每層只出現一次 |
| NIGHT.ON | PASS | 夜間模式開啟 |
| LOD.PLANTS | PASS | 屋頂植栽距離 LOD 物件 3 |
| AGENTS.TEST_LABEL | PASS | 25 個測試角色，皆無真實狀態欄位 |
| EXT.AGENTS_VISIBLE | PASS | 整棟模式可見人物 25／25 |
| DOOR.D.LIFT.A.CENTRE_OPENING | PASS | 2 扇；關門位移 0；全開時兩扇往反方向各移 -0.58、0.58 m |
| DOOR.D.LIFT.B.CENTRE_OPENING | PASS | 2 扇；關門位移 0；全開時兩扇往反方向各移 -0.58、0.58 m |
| DOOR.D.MAIN.CENTRE_OPENING | PASS | 2 扇；關門位移 0；全開時兩扇往反方向各移 -1.51、1.51 m |
| DOOR.ROOF_GARDEN.DOUBLE | PASS | 花園玻璃門 2 扇，全開時兩扇往反方向滑 0.61、-0.61 m |
| TEX.SHARED | PASS | 不重複貼圖 109 張，估計顯示記憶體 819 MB（共用前 372 張、約 3,060 MB） |
| MOBILE.PROFILE | PASS | 手機模擬載入 3.9 s；貼圖 109 張、最大 1K、估計 185 MB；畫質 medium；9 層 |
| CONSOLE.NO_ERRORS | PASS | 無 console error／例外 |
