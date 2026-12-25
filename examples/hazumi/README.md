# 羽澄・紙鶴郵便局　Hazumi

[返回技能首頁](../../README.md)　·　[六張設定圖](#六張設定圖)　·　[八個表情](#八個表情)　·　[同鏡位對照](#同鏡位對照)

![羽澄的全身、頭像與表情，全部取自同一個 3D 模型](Hazumi.png)

## 下載與試看

| 想做甚麼 | 下載 | 打開後 |
|---|---|---|
| 轉動模型、調表情和對照原畫 | [離線 3D 試看](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi-viewer.zip) · 23.1 MB | 解壓 ZIP，雙擊 `Hazumi.html`。可用 Edge 或 Chrome，毋須安裝 Blender |
| 編輯角色 | [Hazumi.blend](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi.blend) · 11.2 MB | 用 Blender 開啟，選取「表情控制」，展開「物件屬性」內的「自訂屬性」。測試版本為 5.2.2 |
| 匯入其他 3D 軟件 | [Hazumi.glb](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi.glb) · 26.9 MB | 開啟 glTF 2.0 模型，調整形態鍵。15 張貼圖已內嵌 |

**第一次試看**　先按「斜面」，按「開心笑」，將強度推到一半，再試「驚訝」和自動眨眼。按「重設表情」後，可切到原畫對照，逐個角度查看頭髮和眼形。

*English · [Download the offline viewer](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi-viewer.zip), extract it and open `Hazumi.html` in a WebGL-capable browser. The [Blender project](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi.blend) and [GLB](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi.glb) include facial controls and a static body. The viewer adds the illustrated shading and outlines shown above.*

## 六張設定圖

這六張 AI 生成的原創設定圖分別用來確定身形、五官、髮量、服裝配件和表情。點圖可查看原尺寸。

| [全身三視圖](reference/body.png) | [頭像三視圖](reference/head.png) |
|:---:|:---:|
| [![制服、郵袋與靴的全身三視圖](reference/body.png)](reference/body.png) | [![正面、斜面和側面頭像](reference/head.png)](reference/head.png) |
| **[無髮頭型](reference/base.png)** | **[髮型與紙鶴](reference/hair.png)** |
| [![無髮頭像](reference/base.png)](reference/base.png) | [![髮型與紙鶴的背面、側面及俯仰角度](reference/hair.png)](reference/hair.png) |
| **[制服、郵袋與靴](reference/parts.png)** | **[表情設計](reference/emotions.png)** |
| [![制服、郵袋與靴的分件設計](reference/parts.png)](reference/parts.png) | [![八個表情的原畫](reference/emotions.png)](reference/emotions.png) |

## 八個表情

以下由定稿網頁以相同鏡位拍攝，排列與表情設定圖相同。

| 閉眼 | 微笑 | 張嘴 | 皺眉 |
|:---:|:---:|:---:|:---:|
| ![閉眼](gallery/blink.png) | ![微笑](gallery/smile.png) | ![張嘴](gallery/open.png) | ![皺眉](gallery/frown.png) |
| **驚訝** | **開心笑** | **難過** | **害羞** |
| ![驚訝](gallery/surprise.png) | ![開心笑](gallery/laugh.png) | ![難過](gallery/sad.png) | ![害羞](gallery/shy.png) |

## 同鏡位對照

左邊是設定圖，右邊是離線預覽實拍。比較側面時，可留意沒有髮飾那邊的髮尖及耳旁空間，這個角度與原畫的差距較大。

![正面頭像對照](gallery/compare-face.png)
![無髮飾一側的頭像對照](gallery/compare-side.png)
![全身正面對照](gallery/compare-body.png)

## 檔案規格與限制

- 模型高約 1.644 米，有 158 件網格、477,731 個三角面。身體和手保持站姿，沒有身體骨架。部分 UV 共用顏色和紋理，烘焙光照前要重新展開。
- 八個表情預設和十九個單項控制，兩個格式重開後均由中性開始。Blender 內先以 0 至 1 試一個表情，轉換前把用過的數值歸零，同一部位避免疊加全量。
- 27 個控制由中性開始均通過測試。兩個控制直接互換時，有 11／351 組在眼口一帶出現局部投影反轉。抽看該段正斜面未見明顯破口，動畫使用前仍要重測。Godot 4.7.2 只驗過無畫面匯入和控制讀回。
- 圖中的描線、透眉和分區陰影由網頁處理。GLB 及 Blender 的顯示會因材質及燈光而異。網頁已包含 three.js 和授權聲明，試看不需連線。

**製作**　[cclodty](https://github.com/cclodty) 提出方向和驗收。OpenAI [Codex](https://github.com/codex) 製作這次的角色、3D 模型和預覽，沿用 ChatGPT 與 Claude Code 共同發展的建模方法。[查看實測記錄及製作分工](../../README.md#製作與鳴謝)
