# 由遠側輪廓反求臉面和眼面

適用於水平轉頭、正交或已校正的視圖。先讀 [配準與面形](shape.md)。有透視、俯仰或明顯左右不對稱，就改用對應相機及獨立左右面重投影。不要硬套對稱解。

## 由圖取得輸入

1. 先用 `views.py turn` 配準。取 `views.json` 中相關斜面和側面的鍵，保留 `yaw,scale,u0`。這裏以米示範，正面向右為 x，向下為 v，朝前為 d。glTF 為 (x,−v,d)，Blender 為 (x,−d,−v)。原圖某一列換成 v 用 (列−v0)/scale。在各圖以 v0+scale×v 找**同一高度**，列數、裁框偏移和倍率不能混用。側面中軸深度 d=(u0−欄)/(scale×sin(yaw))，只用真側面。
2. 分行描額、眼眶、顴、鼻底、唇峰、下顎轉角及下巴。每行填半寬 half、最寬處深度 center、面部基底 front、後腦 back。center 可由側面耳根和顱骨估算，記信心。側面中線若高出基底，把差額填 ridge，另由正斜圖定擴散半徑 radius。鼻尖不應拉起整個面頰。v 遞增，half 正值，頂底極點另封。
3. 遠側指轉頭方向那一邊的臉皮外緣。負 yaw 取最大欄，正 yaw 取最小欄。逐行填原圖絕對欄 far_px，排除耳、髮、睫尖和描線半厚。被遮住就用可靠鄰行推定 p，標作固定，或整行略去後再插值。不要把眼角當作臉頰輪廓。
4. fields 可選，按左右相同的局部位置 x>0、v 和橫縱寬 rx,rv 加入有正負的高斯位移 amp。眼窩、嘴角可凹，顴頰可凸。先跑空表，再以局部截面和近眼誤差選少數候選，每次重解 p。只量到一條輪廓不能唯一分辨凹陷、相機和飽滿度。若眼心深度也被用作配準，先估深度，重投影後用多個獨立錨點覆核一次，鎖定相機再重跑所有候選。

## 可以直接測試的合成截面

以下為幾何試件。另存為 plan.json，執行 `python S/sections.py plan.json fit.json`，S 為技能的 scripts 路徑。只需 NumPy。輸出用新檔名，工具拒絕覆寫。換圖時重新量度所有欄位。

```json
{
  "views":{"a":{"yaw":-30,"scale":100,"u0":200},"b":{"yaw":90,"scale":100,"u0":200}},
  "grid":[1.2,4,141],"smooth":0,"fields":[],
  "rows":[
    {"v":-1,"half":1,"center":0,"front":1,"back":-1,"p":2},
    {"v":0,"half":1,"center":0,"front":1,"back":-1,"far_px":{"a":300},"check_px":{"b":100}},
    {"v":1,"half":1,"center":0,"front":1,"back":-1,"p":2}
  ],
  "eyes":{"test":{"cx":0.4,"cv":0,"diameter":0.2,"gap":0.01,"tilt":0,
    "opening":[[0.2,0,0],[0.4,-0.1,0.1],[0.6,0,0]],
    "slopes":[0.1,0.2,0.3],"width_px":{"b":4},"check_px":{"a":15.32}}}
}
```

- 基底為 center+(front−center)×(1−|x/half|ᵖ)¹⁄ᵖ。中央凸度和局部位移到兩側淡出。把每行所有取樣點投到 u=u0+scale×(x cos yaw−d sin yaw)，用輪廓極值選 p。grid 給最小、最大和點數。smooth 是相鄰行 p 差平方的權重，單位為像素平方。行距相近時才用。先看零權重解，才逐步消除無依據的波浪。固定行用 p，不能兼填 far_px。
- 中行應解得 p=2。columns 中 error_px 為預測減標記，span_px 是候選預測全距，低於標記誤差即難以辨識。edge 表示撞到搜尋範圍邊界。profile_excess 大於容差表示別處比中央側影更凸。回查角度、遮擋、局部凸度及側影。check_px 不參與求解，看過結果來改版就不能再當最終留出資料。
- eyes 可省。每眼獨立給中心 cx,cv、完整碟水平直徑 diameter、間隙 gap、垂直斜度 tilt、按 x 遞增的 [x,上緣v,下緣v]。以密集眼裂標記覆蓋開眼和睜大時的範圍。給遞增 slopes 和可辨認的**完整水平直徑**投影 width_px。解的是同高橫徑，眼瞼遮去部分、透視或傾斜橢圓的外框不能直接用。資料不足就給單一假設斜度，另做幾個版本實拍。試件解得 slope=0.2。
- 每眼 d=intercept−slope×(|x|−|cx|)+tilt×(v−cv)。在整個開口取樣，以皮膚深度減斜面項的最小值再扣 gap 作截距。max_gap 太大會令眼皮像隧道。檢查 edge、tied、assumed，並另看**實際可見**虹膜闊度、內眼角、兩邊眼白及極端視線。採樣只約束給定區域，碟厚、變形、面片插值和遮擋要在網格再查。

## 接回製作程式

```python
import json, sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path("S").resolve()))  # 換成技能 scripts 資料夾
import sections
fit = json.loads(Path("fit.json").read_text("utf-8"))
skin = lambda x,v: sections.surface(fit,x,v)
eye = lambda x,v: sections.plane(fit["eyes"]["test"],x,v)
r = fit["rows"][1]
angle = np.linspace(-np.pi/2, np.pi/2, 65)
x = r["half"]*np.sin(angle)
v = np.full_like(x,r["v"])
front = np.column_stack((x, -skin(x,v), -v))
```

每行用相同角序。後半圈用 `surface(fit,x,v,rear=True)` 逆序且共用兩端。工具逐行線性插值，沒有自動磨皮。轉折區先加標記或保形加密，再用同一表面生成[開口](aperture.md)和[筆觸](strokes.md)。表面範圍外會報錯。後腦是橢圓初值，須以背面、側面和頸根再核對。
