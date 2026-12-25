# 眼口開孔及表情貼面

`scripts/aperture.py` 只需 NumPy。輸入輸出為 (x,v,d)，向右、向下、向前。進 Blender 才轉為 (x,−d,−v)，[筆觸工具](strokes.md) 的 mesh 及 poses 已做轉換。單位跟 [sections](sections.md) 一致。

## 接回頭部

1. 在頭部前半圈替每眼和嘴各留一塊不相交的區域。移除區內面及不用的點，沿現有邊界收集一圈索引。由外圈到內圈須有空間容納最闊和最高的表情。已有綁定或形態鍵須先規劃索引映射及權重轉移。無權改拓撲時只沿原環修形。
2. 每圈起點、方向和點數相同，末端不要重複首點。先對齊兩角、上下弧頂，逐段按弧長重採樣。星形開口也可把外圈及內圈各除以自己的半寬和半高，按同一極角取對應點。轉角凹進或同一射線多交點就分段配對。唇角只用一點，上下唇其餘點即使閉合重疊也保留兩套索引。
3. 每個姿勢傳入一對外圈和開口邊。口周用線性位移，外圈只跟顎部，內圈只跟唇，避免下巴重複位移。下顎向下及略向後，由下唇下方到下巴漸強，按前後深度衰減，頸和後腦保持。眼周另傳正數 lid_power，讓瞼的位移向外漸弱，按新 x,v 求皮膚深度。眼裂上緣、下緣各自移向合眼弧，兩角共用。壁跟開口等量移動。
4. 回傳頂點首 n 點對應外圈，**重用頭部索引**。其後按圈新增。faces 是局部索引，從 wall_start 起每 n 面為一層內壁。口壁四周連續深色。眼內壁分材質，按眼白、上瞼陰影和內眼角實際顏色分區。內壁要接至眼面或口腔遮蔽範圍，別在背面露出。工具只建過渡和內壁，沒有封底、縫合或指定材質。
5. 檢查開孔前後法線、外圈共邊、孤點、翻面及內壁穿出。工具拒絕局部反摺和投影退化的皮膚格，不能檢出所有自交。中間值和混合鍵也要測。遇錯先改外圈範圍、弧段對應或環距，勿靠雙面材質遮掩。

## 可跑的合成口形

把 scripts 加入 Python 搜尋路徑後執行。試件用平面和橢圓外圈，尺寸只供測試。

```python
import numpy as np, aperture
a = np.arange(32)*2*np.pi/32
skin = lambda x,v: np.zeros_like(x)
outer = np.column_stack((3*np.cos(a), 2*np.sin(a), np.zeros_like(a)))
def rim(opening):
    return aperture.lips(np.cos(a), np.where(np.sin(a)<0,-1,1), skin,
        cx=0, cv=0, half=1, lift=0, bend=2, upper=0,
        lower=opening, power=2, retreat=0.2)
verts, faces, wall_start = aperture.patch(outer,rim(0),skin,
    steps=[0.4,0.75,1], walls=[0.15,0.4], poses={"open":(outer,rim(0.5))})
tri = aperture.triangles(faces[:wall_start])
check = aperture.morph_minimum(verts["Basis"], verts["open"], tri)
if not check["ok"]:
    raise ValueError(check)
depths = {key:aperture.on_skin(points,tri) for key,points in verts.items()}
```

`lips` 的 t 由 −1 至 1，side 為上 −1、下 +1。半寬 half、中心 cv 和口角上提 lift 獨立。基線為 `cv−lift×|t|^bend`，張口形狀用 `(1−|t|^power)^(1/power)`，上下幅度分開，retreat 控制下唇隨下降後退多少。原畫有不對稱唇形就直接傳描出的三維邊界給 patch。口角三點共線時工具選用各姿勢都有效的對角線，局部輸出三角面。若匯出器合點，保留最小受墨線遮蓋的縫，再重開測開口及漏光。

## 檢查兩個姿勢之間的反摺

`patch` 只檢查傳入的姿勢。另用 `morph_minimum(start, end, triangles)`，傳入兩組逐點對應的 N×3 頂點和 M×3 局部三角索引，排除內壁。頂點沿直線移動時，(x,v) 投影的有向面積是 t 的二次式。工具比較兩端與區間內的極小值，各面除以自身起點的有向面積，兩種繞序均可。

結果的 `triangle` 是最差一面的列號（由 0 起），`indices` 是該面的三個頂點索引，`t` 是最低比例 `min_ratio` 出現的進度。負值代表反轉，零代表退化，比例 ≤ 1e−12 時 `ok` 為 False。起點投影退化、非有限座標或索引無效會拋出 `ValueError`。只涵蓋這一段線性插值，不能排除不同面互穿、非線性骨骼變形或其他混合鍵組合的問題。

### 按播放器實際走的路徑檢查

由中性逐個推到全量都通過，仍可能在兩個預設直接切換時反轉。先用 `morph_transitions` 驗所有可互換的姿勢，或把實際路徑傳給 `pairs`。每個姿勢用**絕對位置**，GLB 的位移要先加回基形。同時開多個鍵時，按播放器的真實權重算出每個端點，分段查實際路徑。

```python
# verts includes Basis and absolute posed vertices. Exclude the interior walls.
rows = aperture.morph_transitions(verts, tri)
for r in rows:
    if not r["ok"]:
        print(r["start"], r["end"], r["triangle"], r["t"], r["min_ratio"])
# For a restricted player, provide only the routes it actually takes.
via_base = [("Basis", k) for k in verts if k != "Basis"]
base_rows = aperture.morph_transitions(verts, tri, pairs=via_base)
```

預設按字典順序每對測一次，反向走同一線段時位置相同，進度改為 `1−t`，面積比例的分母則會改變。分列中性出發、預設互換和單項混合。按報告的 t 及前後幀用成品重拍正斜面，記下是否看見破口、破線或漏光。投影翻面不等於成品一定可見。先修正環的配對及對角線。若操作設計容許經過中性，須實際重測兩段，並交代仍有問題的直達路徑。

## 線條及口腔

- 先算各姿勢皮膚，取嘴附近的**前表面**三角面，排除內壁、牙舌和後腦。用同一條對角線三角化及匯出。傳給 `on_skin` 後會用重心座標取變形後的深度，多重覆蓋取最前。把 depths 給 `strokes.poses` 做唇下陰影、酒窩或臉紅。超出範圍會報錯，跨過洞口的線應分段或由唇緣直接決定。
- 合嘴時上下兩筆視覺上合成一筆。按實際圖量中央和末端粗幼，開口後改用張口筆寬，末端的小點移到嘴角並按需要縮小。查重疊閃爍及側面飄線。
- 每一橫向位置用**當前口寬**求 t，取相同 t 的上下唇。以縱向比例在兩唇深度之間插值，往後退成深色口腔，口角再收深。上牙從上緣起，露出量受當地開口高度限制。舌面由下唇起，寬度、上緣和深度受口腔限制。全閉先處理零高度，內件收回遮蔽處。查圓口、側面露牙、舌尖截斷和嘴角漏光。
