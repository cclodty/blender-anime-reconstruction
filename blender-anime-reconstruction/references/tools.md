# 隨附工具

在項目工作區開命令列。下例的 `S` 代表本技能的 `scripts` 資料夾，換成實際路徑，有空格的路徑要加引號。用系統或項目已有的 Python 3.10 以上環境。參考圖封存需要 Pillow，投影比較另需 NumPy 與 SciPy，局部求解使用 NumPy 與 SciPy 1.12 以上。可先執行 `python -c "import PIL,numpy,scipy; print(PIL.__version__,numpy.__version__,scipy.__version__)"`。無需修改 Blender 內置環境。

各節需要的環境見下表，Node 要 18 以上。`three` 和 `playwright-core` 不隨附，安裝前先得到使用者同意：在工作區執行 `npm install three@0.172 playwright-core`。`playwright-core` 不會另外下載瀏覽器，`shoot.mjs` 預設使用電腦已有的 Edge，只有 Chrome 時加 `--browser chrome`。

| 節 | 工具 | 執行環境 |
|---|---|---|
| 1 | `snapshot.py` | Python，圖片另需 Pillow |
| 2 | `compare.py` | Python、NumPy、SciPy、Pillow |
| 3 | `relief.py` | Python、NumPy、SciPy |
| 4 | `tress.py` | Blender 內置 Python |
| 5 | `views.py` | Python、NumPy、Pillow 10.1 以上，疊線另需 SciPy |
| 6 | `onepage.mjs`、`shoot.mjs`、`preview.mjs` | Node、three、playwright-core |
| 7 | `thin.py`、`survey.py` | Blender 5.2 試過 |
| 8 | `quiet.py` | Python 標準庫，只在 Windows 試過 |
| 9 | `ink.py`、`blind.py`、`same.py` | Python，前兩個另需 NumPy、SciPy、Pillow 10.1 以上 |
| 9 | `faces.py`、`facerig.py` | Blender 5.2 試過。`faces.py` 和 `weights.py` 放在同一層 |
| 9 | `weights.py` | Python 標準庫 |
| 10 | `sections.py`、`aperture.py`、`strokes.py` | Python、NumPy，可在 Blender 內匯入 |
| 10 | `iris.py` | Python、Pillow 10.1 以上 |

## 1　只封存指定檔案

```text
python S/snapshot.py make inputs --kind refs --item dressed source/full.png --item head source/turn.png
python S/snapshot.py check inputs
python S/snapshot.py make calibration --kind files --item reference source/front.png --item grid work/patch.npz
python S/snapshot.py make submitted --kind submission --item model out/actor.glb --item scene out/actor.blend --item evidence out/proof.zip
python S/snapshot.py check submitted --expect SAVED_SHA256
```

- 同一條 `make` 可重複加 `--item 角色代號 來源檔`。代號用小寫英數字、連字號或底線，開頭用英數字。用中性名稱表達資料用途。不會自行遍歷來源目錄。輸出資料夾必須未存在。
- 逐一複製原檔內容，改用代號和副檔名，產生 `manifest.json`。`refs` 僅接收單格圖片，會另記尺寸、模式及 EXIF 方向，配準前檢查方向。混合圖片、表面資料、遮罩參數等用 `files`，成品用 `submission`，這兩種只核對檔案位元及大小。依賴相對路徑的交件應先按原目錄結構打包再封存。
- 把終端顯示的 `manifest_sha256` 另存到製作區外的驗收記錄，以此取代 `SAVED_SHA256`。`check` 核對異動、加減檔案及可選的外部摘要。這是核對版本的工具，讀寫權限仍需靠工作區分隔。

## 2　固定投影的輪廓及相機法線

```text
python S/compare.py shape reference-mask.png render.png --out shape.json
python S/compare.py shape sheet.png render.png --ref-crop 0 0 400 600 --ref-key 208 208 208 20 --out front.json
python S/compare.py normal field.png projected.png --ref-mask valid.png --ref-green up --test-green up --erode 3 --roi 50 40 300 360 --out direction.json
```

量度第 6 節預覽頁的輪廓時，用 `mask` 模式另拍一套，白底黑色，不含描線：

```text
node S/shoot.mjs out/preview.html masks --views views.json --mode mask --zoom 1
python S/compare.py shape ref/head.png masks/head_front.png --ref-crop 80 100 440 560 --ref-key 208 208 208 20 --test-key 255 255 255 40 --masks work/masks.png --out work/front.json
```

`compare.py` 不縮放，所以照片要用 `--zoom 1`，`--ref-crop` 照抄 `views.json` 的 `crop`。白模的灰和底色太接近，成品的描線又令每邊多出約一至兩個像素，兩者都不適合直接量輪廓。

例子中的裁框、色值及腐蝕半徑只示範語法。在看候選結果前按該組圖鎖定設定。保存參數、遮罩、相機矩陣、模型摘要和原始截圖。

- 可用 8 位灰階遮罩（前景 ≥128）、二值圖或 RGBA（預設 alpha ≥128）。純 RGB 需另給同原圖尺寸的 `--ref-mask`，或用 `--ref-key R G B 距離` 保留與指定顏色的歐氏距離大於此值的像素。黑底法線可用 `--ref-black N` 保留最大通道大於 N 的像素。測試側將 `ref` 換成 `test`。外加遮罩優先於 alpha。若指定 `--alpha-min`，兩邊共用該界線。先加 `--masks work/masks.png` 看遮罩：白色是兩邊都有，紅色只有原圖有，藍色只有照片有。特別留意長髮、深膚、白衣及邊線，白衣配淺色底很容易整塊消失。
- `--ref-crop`、`--test-crop` 各在原圖座標取 `X Y 寬 高`，左上包含，右下不包含。裁後尺寸必須一致，工具不縮放、不尋優。`touches_frame` 提醒查截斷。`--out` 僅寫入新檔，省略仍會在終端顯示 JSON。
- `shape` 同時輸出原遮罩 `raw` 與填內孔 `filled`。IoU 為交集除聯集。邊界取原遮罩減一次四鄰域腐蝕，雙向尋最近邊界並合併像素距離。`edge95_px` 是合併距離第 95 百分位，另列各方向、平均、中位及除以參考高度的值。內孔涉及眼口、手指縫或髮間留白，不能只選填孔數據。
- `normal` 只接受相機方向 RGB，兩張圖各自聲明綠通道對應上下。比較單位向量夾角，保留反向像素。`--erode` 先對兩前景交集腐蝕，再套用裁後座標 `--roi X Y 寬 高`。`ref_covered`、`test_covered` 是未腐蝕覆蓋率，`sampled_ref_fraction` 是參考前景中最終參與計算的比例。留意樣本數、向量長度、負 Z 及角度尾部。方向相符而覆蓋極低，只能說明局部。比較多版時最好另用預先固定的共同支援區，並保留各版原始覆蓋數據。
- 淺色頭髮和灰色背景可能只差一二十級，單一色鍵會把髮內當成背景。先看遮罩。灰底可改用「與底色相差夠大，或三個通道本身有色彩傾向」來取前景，再用 `--ref-mask` 傳入。
- 若原遮罩的邊界距離異常大，先分開看兩個方向，檢查眼珠、灰色線稿及衣紋是否被誤判成背景小孔。原結果仍保留，另附修正遮罩的依據及兩版重算值。
- 這個比較工具不判斷角色相似度，不替你決定勝方。

## 3　可選的局部深度修正

只用於已配準、朝向相機、每一條視線只有一個要改的表面的區域。先測小塊，避免用整張高解像度圖求解。正面不能決定深層、背面、眼眶內壁或衣內的幾何。

```python
# 以下變數來自當次的正投影樣本及人工標記。先將間距換算到與 base 相同的單位。
import numpy as np
normal = rgb8[..., :3].astype(float) / 127.5 - 1
np.savez("patch.npz", base=base, normal=normal, confidence=weights, lock=protected)
```

| 欄位 | 意義 |
|---|---|
| `base` | H×W 基面深度，向鏡頭為正，列向下、欄向右，格點為正方形 |
| `normal` | H×W×3 帶符號方向，每個通道介乎 −1 與 1，紅向右、藍向鏡頭。綠方向看輸入 |
| `confidence` | H×W，0 至 1。背景、無可靠資料及不應作用的面設 0。缺資料位置仍填有限數 |
| `lock` | 選用 H×W 二值陣列。1 強制不動。保護眼眶、接縫和決定側影的點 |

```text
python S/relief.py patch.npz result.npz --green up --step 1 --limit 2 --taper 3
```

`step` 是相鄰取樣的實際距離，`limit` 是允許深度改動的上限，兩者與 `base` 同單位。例子是每格一個單位，最多改兩個單位。`taper` 是向固定區域淡出的格數。`anchor` 控制回復基面的力度，`bend` 抑制曲率跳動，`z-floor` 限制掠射角造成的斜率。先看 `--help`，用不同上限的小樣比較，勿直接套用到米制模型。

輸出 `delta`、`fitted`、`free`、`trust`、`report`。`fitted = base + delta`。讀回方式為 `np.load("result.npz", allow_pickle=False)`。以原註冊座標雙線性取樣 `delta`，只加一次，沿朝鏡頭的世界向量套到選定前表面，對鎖點再置零，保持拓撲和共用邊界。若基面有形態鍵，連同相關局部形態同步更新並重測。

`weighted_edge_rms_before/after` 衡量格內加權深度差殘差，不能代替真實深度或外觀驗收。看未參與求解的角度，確認輪廓、光影、眼睛和穿插。這是單一局部的通用求解器，進階多圖融合與鼻唇分頻見 [配準與面形](shape.md)。

## 4　沿自訂導線做單束頭髮

只需 NumPy。先在自己負責的場景副本建立導線。沿髮根到髮尖依次提供每點的 `[x,y,z,全寬,全厚,扭角度數]`。空間與寬厚沿用 Blender 物件座標和單位，由共同座標換過去時，導線和外向量都要先轉成 `(x, −z, y)`。寬厚須為正，末點可同時為零，以單一頂點收尖。扭角是相對沿途平行移動截面的絕對角度，跨越 180° 時展開成連續數列。

```python
import runpy
from pathlib import Path
tress = runpy.run_path(str(Path(scripts_dir) / "tress.py"))
# guide 由本次髮型測得，outward 為髮根希望朝外的三維向量。
geometry = tress["make"](guide, outward, rings=40, sides=32, arch=.14, crest=.12, groove=.08)
obj = tress["link"](name, geometry, collection)  # 在 Blender 內執行
```

`make` 回傳頂點、面和逐面角 UV。`link` 新增獨立物件，省略第三參數會放入當前場景。沒有自動保存、綁定、材質或碰撞修正。若導線在頭部物件的局部坐標，須將同一變換套到新物件。髮根的外向量避免與導線平行，完全平行時工具會選備用軸，務必檢查起始方向。

`rings` 是沿長度的採樣數，`sides` 是橫截面點數。`arch` 調兩側內彎量，`crest` 控制偏脊，`groove` 模擬沿束流動的淺槽，非零時至少用 24 個截面點。細束可以關掉刻槽和減少截面點。`FlowUV` 沿束長向增加 V，根部封面另佔小區。多束共用一張繪製圖時另排 UV。轉角過急要補導點、放寬彎曲半徑或減少寬厚。重開後檢查自交、側邊折面、近共面閃爍和相鄰部位。

## 5　鏡位表、讀點和並排對照

把每張設定圖的尺度寫進一個 `views.json`，之後讀點、拍照和量度都用這一份。圖檔路徑相對於 `views.json` 所在的資料夾。

```json
{
  "head_front": {"image": "ref/head.png", "yaw": 0,  "scale": 1000, "u0": 300,  "v0": 1900, "crop": [80, 100, 440, 560]},
  "head_side":  {"image": "ref/head.png", "yaw": 90, "scale": 1000, "u0": 1210, "v0": 1896, "crop": [1000, 96, 480, 560]}
}
```

- `yaw` 是角色轉了多少度：0 正面、90 看到角色左側、180 背面、−90 看到角色右側。`scale` 是每米像素。`u0` 是身體中軸所在的欄，`v0` 是地面所在的列，可以在圖外。以像素左上邊為整數，第一個像素的中心是 0.5。
- 世界座標以米計，`x` 指向角色左方、`y` 向上、`z` 向前。欄 = `u0 + scale × (x cos yaw − z sin yaw)`，列 = `v0 − scale × y`。只支援水平鏡頭。
- **近鏡圖看不到地面。** 先用全身圖量出兩個標記的高度，例如頭頂和下巴。`scale` = 兩者的列差 ÷ 高度差（米），`v0` = 標記的列 + `scale` × 該標記的高度。
- **斜面圖未知轉角。** 先填 `"yaw": 45, "u0": 0`，`grid` 印出的就是圖檔本身的欄號，可以直接交給 `turn`。量完把 `yaw` 和 `u0` 改成它的結果。

```text
python S/views.py grid views.json head_front eye.png --crop 340 330 70 50 --zoom 12
python S/views.py turn --point nose 0 100 446 --point eyeL 40 60 501 --point eyeR -40 60 434 --point mouth 18 80 471 --point chin 0 70 462
python S/views.py pair views.json shots pairs --overlay
```

- `grid` 放大並標出像素格。欄號由中軸起計，紅線是中軸。
- `turn` 求斜面圖的實際轉角。每點依次是名稱、`x`、`d`、斜面圖的欄，全部用像素，若斜面圖比例不同就加 `--scale`。`x` 照抄 `grid` 在正面圖印出的欄號，角色左方為正。`d` 是深度，向前為正：`yaw` 90 的側面圖要把 `grid` 的欄號反號，−90 的照抄。
- `turn` 輸出角度、中線欄、各點差距，以及假設 45 度時的誤差。看到角色右側時角度是負數。圖上看到左側而結果是負數，或 `rms_px` 比讀點誤差大很多，多數是 `d` 的正負號寫反。只有一點差距特別大，多數是認錯位置，或設定圖自己有矛盾。
- `pair` 把設定圖裁框和同名照片並排。`--overlay` 另加一格，把原圖的線以紅色疊在模型上。`--also 資料夾` 另加一格同名照片，例如白模。

## 6　預覽頁和同鏡位拍照

部件組裝好以後，由匯出到對照只需幾行，可以寫成一個試裝程式。`make/build.py` 是當次自己寫的組裝和匯出程式：

```text
blender -b --factory-startup --python-exit-code 1 --python make/build.py
node S/onepage.mjs out/actor.glb out/preview.html --three node_modules/three --settings look.json --title 角色名
node S/shoot.mjs out/preview.html shots --views views.json --zoom 2
python S/views.py pair views.json shots pairs --overlay
```

匯出前在 Blender 寫好附加欄，並連同自訂屬性匯出，否則預覽頁只會用一個通用的灰暗色：

```python
mat["light"], mat["shade"] = [0.98, 0.86, 0.78], [0.88, 0.72, 0.77]      # 每種材質各三個數
obj["line"] = 0                                                           # 這件不描線
bpy.ops.export_scene.gltf(filepath="out/actor.glb", export_format="GLB", export_extras=True)
```

- `light` 是亮部顏色，`shade` 是暗部除以亮部，各寫紅、綠、藍三個數，按 sRGB 0 至 1 計。純色材質的亮部取自 Principled BSDF 的 Base Color，要把同一顏色換成線性值填進去。`light` 只在有貼圖時使用，作用是避免貼圖上已畫的暗部再暗一次。它只代表一種底色，貼圖還有條紋時要分開材質，或不寫 `light` 而且不在貼圖畫暗部。
- `onepage.mjs` 把 three.js、模型和 `assets/preview.mjs` 嵌成一個網頁，雙擊就能開，不需要伺服器。可以轉動，切換成品、白模、線框、法線、頭髮，並由模型的形態鍵自動產生表情滑桿。
- 開頁時按檔案實際權重初始化。只有一個預設開啟就同步選中及強度，多個預設同時開啟則保留混合，不選任何單一按鈕。若各節點同名值不同或超出 0 至 1，先顯示原貌和提示，按「全部還原」才可同步操作。複製按鈕保存兩位小數，精確驗證用原檔。
- 形態鍵名稱含底線的會當作單項，例如 `眉_上抬`。模型有單項時，其他形態鍵變成按鈕，單項按底線前的字分組成滑桿。沒有單項就全部是滑桿。規則由 `fine` 設定。面板另有全部還原、複製數值和自動眨眼，`blink` 是眨眼用的形態鍵名。
- `--refs views.json` 加一個「對照原圖」按鈕，鏡頭會轉到該圖的角度。整張設定圖會嵌進網頁，不想外傳就不要用。
- 臉部常用的四項設定，單位是米，座標用 GLB 的 `x` 左、`y` 上、`z` 前：

```json
{"lidFade": 0.004, "over": ["^brow_", 0.04], "thin": [["^Head", [0, 1.48, 0.1], 0.025, 0.5]], "line": [["^Head", 0.6, 0.002, 1.5], [".", 0.6, 0]]}
```

- `lidFade`：閉眼時移動多少的皮膚完全不描線。`over`：材質名和深度，畫在前面不超過這個距離的東西之上。`thin`：物件名、中心、半徑、中心剩下多少線寬。`line` 的第四個數是這件的線寬倍數。
- 着色做法見 [畫面像原畫](look.md)。規則按名稱套用，預設值列在 `preview.mjs` 開頭的 `C`。`edge`、`unlit`、`ink` 比對材質名，`lids` 比對形態鍵名，其餘比對物件名，分大小寫。
- 名稱不同時寫一個 `look.json`，不用改程式。每一項會整項取代預設值，不會合併，所以只寫要改的項目，清單要連同仍然需要的預設值一起抄。下例加入臉的材質名 `head_skin`，並令外套只投影軀幹，`halfWidth` 是由中軸起計的米數：

```json
{"edge": [["(^|_)(face|ear|head_skin)(_|\\.|$)", -0.6], [".", 0.1]], "standIns": [["^Head", {"shrink": 0.009}], ["^Jacket$", {"halfWidth": 0.12}]]}
```

- 預設名稱以 `Hair` 開頭的物件會投影而不受影，`HairSide` 開頭的不投影，適合側髮和外翹髮尾。`Skirt` 會加一個隱形環去補平下襬的影子。`Collar` 會多畫一層領邊。

```text
node S/shoot.mjs out/preview.html shots --free "rear=-135,5,1.5,1.5" --free "top=0,80,1.5,1.5" --mode clay
node S/shoot.mjs out/preview.html bald --free "front=0,0,1.5,1.2" --free "side=90,0,1.5,1.2" --do "setHair(false)"
```

- `--views` 使用設定圖的鏡位。`--free` 依次是轉角、俯仰、注視高度、距離和可選的橫移，單位是度和米，俯仰為正即由上望下。畫面高度約為距離的 0.35 倍，看頭部用 1.2 米左右。`--size 700x700` 改變照片大小。
- 在 `--expr` 拍攝加 `--weight 0.5` 可試半量，接受 0 至 1，預設 1。每組另設輸出資料夾，以免同名覆蓋。只對 `--free` 逐鍵照片生效。實際頁面的餘量限制和眨眼另做播放測試。
- 兩個可選顯示參數見[描線](look.md#描線)。`"overFade": [30, 55, 8, 22]` 表示正向 +Z、上方 +Y 的模型水平轉角 30 至 55 度、俯仰 8 至 22 度逐步撤銷透眉。每對角度由 0 到 90 遞增，按原畫實測。只在已開 `over` 時生效。`"silhouetteOnly": "^(Head|Eye|Lash|Iris|Brow)"` 按物件名選擇共用描線遮罩。兩項預設均關閉。
- `--expr moods`、`--expr all` 或 `--expr 閉眼,微笑` 令每個 `--free` 鏡位先拍一張平靜，再逐個表情各拍一張，檔名是「鏡位_表情」。`moods` 不包括單項。同一批拍攝若鏡位和鍵名組合有撞名（包括 `calm` 或大小寫），第二張起加 `__2`、`__3` 等後綴。跨批使用新資料夾。
- `--mode` 可寫 `toon`（成品，預設）、`clay`（白模）、`wire`（線框）、`normal`（法線）和 `mask`（剪影）。`--do` 可隱藏頭髮或設定表情，例如 `--do "setExpr({'微笑':1})"`。
- `normal` 照片紅向右、綠向上、藍向鏡頭，可直接給 `compare.py normal`，加 `--test-key 201 203 208 4 --test-green up`，即預覽頁的底色。
請人評審時，用以下四條指令拍齊整套圖，鏡位和版面每次相同。`1.47` 換成瞳孔離地的高度，單位是米：

```text
node S/shoot.mjs out/preview.html review --review 1.47
node S/shoot.mjs out/preview.html shots --views views.json
node S/shoot.mjs out/preview.html shots_clay --views views.json --mode clay
python S/views.py pair views.json shots review --also shots_clay
```

- 第一條約 20 秒，拍全身八個方向、頭部十六個方向、衣物、手、鞋、眼部近鏡、每個表情（不包括單項）和頭部白模，拼成 `sheet_*.png`。每格上方寫有編號、轉角和俯仰。單張放在 `review/cells`。
- 最後一條把設定圖、成品和白模三格並排，檔名跟鏡位名稱。`--also` 可以重複，每次多加一格。
- 鏡位按連頭髮的身高和瞳孔高度縮放，數值在 `shoot.mjs` 的 `reviewSet`。很長的頭髮或大道具可能超出頭部的格，由全身圖補看。不要為了某個模型改鏡位，改了就不能和上次比較。

- 陰影程式改寫自 three.js r172 的一段着色碼。版本不同時主控台會提示，畫面仍可看，但陰影邊緣較粗糙。

## 7　減面和重開盤點

```text
blender -b --factory-startup out/actor.blend --python-exit-code 1 --python S/thin.py -- out/actor_light.glb plan.json
blender -b --factory-startup --python-exit-code 1 --python S/survey.py -- check.json out/actor.blend out/actor.glb out/actor_light.glb
```

```json
{"HairCap": 0.4, "Boot_*": 0.4, "Hand_*": 0.5, "_join": {"Boots": ["Boot_*", "Sole_*"], "Cuffs": ["Cuff*"]}}
```

- `plan.json` 的數字是保留多少三角面，以最長的吻合名稱為準。有形態鍵的物件不減面也不合併。源檔不會被儲存。修改器不會套用也不會匯出，要先在 Blender 套用。
- `_join` 把同組、同材質而且描線設定相同的零件合併，並改名為組名，組內有多種材質時改為「組名_材質名」。預覽頁的規則只認新名稱，所以頭髮的組名用 `Hair` 開頭，有專用規則的零件例如 `Collar`、`Skirt`、`Jacket` 不要編入任何一組，否則要為輕量版另寫一份 `look.json`。
- 減面前先合併同一位置的頂點，開口的邊界鎖定不動，因為旁邊的零件可能共用它。整件的點都在邊界上的窄條會維持原狀。明暗由原網格取回。每件印出減面前後的開口邊數，變多就以錯誤結束，不寫出檔案。臉、手指和薄片先保守。每個面只取色板一格顏色的零件不要減，顏色會滲到旁邊的面。減完用同鏡位照片比較，也要由下方看裙底。
- `survey.py` 在空場景重開每個檔案，列出件數、三角面、尺寸、地面、開口邊、多面共邊、零面積面、孤立點、缺少的貼圖座標、形態鍵及其最大位移（毫米）、未打包的貼圖。開口邊要和原本的設計比較，不是越少越好。

## 8　限制電腦負載

```text
python S/quiet.py run --threads 3 --slots 2 --free-gb 8 -- python make/head.py
python S/quiet.py watch work/load.csv --minutes 60
```

- `run` 以低優先度啟動指令，同時最多兩個。輪不到或可用記憶體不足就等候，超過 25 分鐘（`--wait-min`）便放棄，以結束碼 1 離開，這時指令並沒有執行。其餘情況傳回原程式的結束碼。
- `--threads` 只設定 OpenMP、MKL、OpenBLAS 和 NumExpr 的環境變數。Blender 要在指令另加 `-t 3`，並用 `--slots 1`。它不限制顯示卡，要在自己的程式另設上限。
- `watch` 定時記錄處理器、記憶體和顯示卡，只在緊張或回復時輸出一行。它會一直佔用命令列，放在背景執行。記錄檔所在的資料夾要先存在。
- 使用者已有排隊工具時用他們的。不要結束不是自己啟動的程式。

## 9　臉部精修和表情驗收

先看未重設的原檔。用 `python S/weights.py out/actor.glb` 檢查 GLB 或 glTF 預設是否中性。節點權重優先於網格權重，兩者都省略才作全零。檢查所有含網格的節點，包含未在當前場景顯示的部分。無形態鍵會列出 0，仍須由 `faces.py` 按委託確認要求的鍵齊全。這是載入值檢查，不含動畫軌跡及其他 glTF 規格。

若交付時刻意擺好表情，在 `faces.json` 加如 `"initial_weights": {"微笑": 0.35}`。未列的表情預設是 0。`faces.py` 在第一次寫值前，將原始檔、控制物件及重開的鍵值記在每個檔案的 `initial`，不符會失敗。這項檢查以同名控制同步驅動同名形態鍵為前提，非線性控制或不同的對應表要另外量度。獨立執行 `weights.py` 時預設全零，程式介面 `inspect_weights(document(path), expected)` 可傳入自訂值。

次序和判斷見 [表情精修與驗收](expression.md)。

```text
node S/shoot.mjs before.html before --views views.json
node S/shoot.mjs after.html after --views views.json
python S/ink.py views.json parts.json before after --sheets work/ink --out work/ink.json
python S/same.py before.glb after.glb --may "^(Head|Brow|Lash|Eye|Iris|Mouth)"
blender -b --factory-startup --python-exit-code 1 --python S/faces.py -- faces.json work/faces.json out/actor.blend out/actor.glb
```

- 第 4 版報告同時輸出未平移的 `fixed_parts`、`fixed_mean` 及搜尋後的 `parts`、`mean`、`shift`。主要判斷看固定位置。控制台和疊圖仍顯示搜尋結果，要固定疊圖就把 shift 設為 0。不同報告先核對 `protocol` 的鏡位表、區框和原圖 SHA-256、照片尺寸、暗度及截斷距離，再另核對燈光、材質、可見物件和相機。條件不一就以同一套輸入重拍重算。一次比較的各版須用相同尺寸。
- `ink.py` 量兩邊墨線的平均距離，單位是設定圖的像素，數字越小越接近。`parts.json` 每個鏡位列出部位和框 `[左, 上, 右, 下]`，用設定圖檔案的像素。`shift` 是容許左右找最佳位置的像素，給中線不準的斜面圖和側面圖用，每個版本都用同一範圍。正面不要加。

```json
{"head_front": {"眉": [100, 200, 400, 240], "眼": [100, 250, 400, 340]}, "head_slant": {"shift": 16, "眉": [700, 200, 900, 240]}}
```

- 比 `--dark`（預設 75）暗的像素都當作墨線，黑髮和黑衣也會算進去。黑髮角色要把框避開頭髮，或者用沒有頭髮的照片並只比較沒有被頭髮遮住的部位。先看 `--sheets` 的圖：紅是設定圖，藍是模型，黑是重疊。分數只說明線的位置，不說明神情。
- `same.py` 逐件比較頂點、法線、貼圖座標、形態鍵、面、位置、材質和圖片。加了 `--may`，範圍以外有任何部件改變、增加或消失就以錯誤結束。
- `faces.py` 需要一份 `faces.json`，分三部分。`marks` 在平靜的臉上找點，`measures` 把點變成數字，`rules` 是每個表情最少要改變多少毫米。座標用米，`x` 左、`y` 上、`z` 前：

```json
{"control": "表情控制", "match_mm": 0.05,
 "marks": {
  "corner": {"object": "Mouth", "material": "^ink_lip$", "box": [[0, 1], null, null], "end": ["x", "max", 0.0008]},
  "lip": {"object": "Mouth", "material": "^ink_lip$", "box": [[-0.0012, 0.0012], null, null]},
  "upper": {"object": "UpperEdge", "box": [[0.01, 0.02], null, null]},
  "lower": {"object": "LowerEdge", "box": [[0.01, 0.02], null, null]}},
 "measures": {"corner": {"y": "corner"}, "width": {"x": "corner"}, "mouth": {"tall": "lip"}, "eye": {"gap": ["upper", "lower"]}},
 "rules": {"微笑": {"corner": 1, "width": 2}, "閉眼": {"eye": -7}, "張嘴": {"mouth": [6, 12]}}}
```

- 以上數字只示範語法，要由當次模型讀出。`box` 依次是三個軸的範圍，`null` 是不限。`end` 只留最外側的點。量法有 `x`、`y`、`z`（平均位置）、`wide`、`tall`、`deep`（範圍大小）和 `gap`（第一組的最低點減第二組的最高點）。門檻寫正數即最少增加，寫負數即最少減少，寫兩個數即介乎其間。上例的 `width` 是由中軸到一邊口角。
- 每個形態鍵都要有門檻，漏了會報錯。它同時檢查一半強度是否在正中間，以及還原後有沒有頂點移動。`control` 是 `.blend` 內的控制物件名，直接用形態鍵時整行刪去。每次先看輸出的 `points`，確認每個標記真的找到想要的點。
- 兩檔核對時在計劃最外層加 `match_mm`，數值用預先訂明的非負毫米容差。以首檔為準，比較中性量測及每個表情相對位移，精度為報告的 0.01 毫米。即使兩檔各自過門檻，超差也會在 problems 報錯並以非零狀態結束。若未填，只分別核對規則。這項檢查不能證明所有頂點一致，UV 接縫拆點可能改變平均位置，先核對所取標記。
- `faces.py` 會暫時關掉修改器才量，所以量的是形態鍵本身。

```text
node S/shoot.mjs before.html before_faces --free "a=0,0,1.5,0.6" --free "b=-35,1,1.5,0.6" --size 520x520 --expr moods
node S/shoot.mjs after.html after_faces --free "a=0,0,1.5,0.6" --free "b=-35,1,1.5,0.6" --size 520x520 --expr moods
python S/blind.py views.json before after work/review --faces before_faces after_faces
```

- `blind.py` 輸出 `r1`、`r2` 兩份資料夾，每名評審只給一份。X 和 Y 在兩份中對調，表情打亂後只寫字母。答案在資料夾外的 `review_key.json`，兩人寫完才打開。兩版的鏡位和照片大小要相同，否則會停止。`1.5` 換成臉中央的高度，鏡位名不可有底線。
- `facerig.py` 在組裝程式內呼叫，先匯出 GLB，再加控制物件，最後儲存 `.blend`：

```python
import runpy
rig = runpy.run_path(scripts_dir + "/facerig.py")
rig["controls"]("表情控制", place=(0.3, 0, 1.5))   # Blender 座標，放在臉旁
rig["in_front"](bpy.data.objects["Brow_L"], 0.04)     # 眉透過瀏海，跟隨場景的鏡頭
rig["ink"](bpy.data.objects["Head"], 0.0016)          # 臉的描線
```

- 控制物件的自訂屬性由 0 至 1，同名形態鍵全部跟隨，不需要允許執行程式碼。`in_front` 以場景目前的鏡頭計算，沒有鏡頭就不要加。


## 10　從當次設定圖製作臉部

依 [中性臉](neutral.md) 的次序使用。每個工具均有獨立說明和合成示例或函式。製作程式保留在該次工作區。

1. [截面和眼面](sections.md)　`python S/sections.py plan.json fit.json`，匯入 `surface` 和 `plane` 給網格取深度。
2. [眼口開孔](aperture.md)　`patch` 接回預留的邊界，`lips` 控制上下唇，`on_skin` 在變形後的三角面取深度。`morph_minimum` 查單段投影反摺，`morph_transitions` 可批量檢查所有姿勢配對或指定路徑。
3. [筆帶](strokes.md)　`band` 或 `ribbon` 做每個姿勢，`poses` 輸出共用索引的 Blender 座標。只轉一次座標。
4. [虹膜](iris.md)　`python S/iris.py iris-plan.json iris.png`，按圖層、裁框及光向設定眼碟 UV。只有採色才加 `--reference`。
