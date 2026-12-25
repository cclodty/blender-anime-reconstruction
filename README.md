# blender-anime-reconstruction

由動漫角色設定圖，從零建立可編輯的 Blender 角色和 GLB 的 AI 技能，**Claude Code 和 Codex 都可以安裝**。

[安裝](#安裝)　·　[使用方法](#使用)　·　[時間與額度](#需要多少時間和額度)　·　[製作與鳴謝](#製作與鳴謝)

## [羽澄・紙鶴郵便局](examples/hazumi/)

[![羽澄的 3D 定稿，包含全身、正面、斜面、側面和五個表情](examples/hazumi/Hazumi.png)](examples/hazumi/)

**[離線 3D 試看 ZIP](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi-viewer.zip)**　·　**[Blender 工程](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi.blend)**　·　**[GLB 模型](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi.glb)**

下載試看 ZIP，解壓後雙擊 `Hazumi.html`，就能轉動模型、調校表情及比對原畫。身體保持站姿，臉部有八個預設和十九個單項控制。[查看六張設定圖、八個表情和同鏡位對照](examples/hazumi/)

*English · Build an editable Blender character and a GLB from anime character sheets with Claude Code or Codex. [Download the offline 3D viewer](https://github.com/cclodty/blender-anime-reconstruction/raw/refs/heads/main/examples/hazumi/Hazumi-viewer.zip), extract the ZIP and open `Hazumi.html` in your browser. [Model files, reference sheets and comparisons](examples/hazumi/). The skill is written in Traditional Chinese.*

方法及第一版由 ChatGPT（Codex）摸索和整理，之後由 Claude Code 換角色實測及擴充。今次由 [Codex](https://github.com/codex) 以六張全新設定圖製作羽澄，並把結果用於第 5 版驗收工具。首次試看用時 1 小時 47 分 31 秒。[查看換角實測](#hazumi-trial)

## 實測成果

![馬尾角色的八個方向](docs/body.jpg)

2026-12-25 在 Claude Code 用六張 ChatGPT 生成的設定圖（全身、頭部、頭髮、衣裝、飾物、細節）由零做出一名角色。沒有用舊模型或現成人體底模。

每張圖由左至右：設定圖、模型、設定圖線稿疊在模型上。

![全身對照](docs/compare_body.jpg)
![頭部對照](docs/compare_head.jpg)

| 項目 | 結果 |
|---|---|
| 交出的東西 | `.blend`、`.glb`、單檔網頁預覽 |
| 模型 | 高 1.70 米，106 件，258,534 個三角面，五個可調表情 |
| 重開檢查 | 兩個格式的名稱、數目、尺寸一致，表情可以還原 |
| AI 評審 | 兩輪共四位，全部判「小修後可用」 |
| 委託人的看法 | 整體約 8 至 9 分（10 分滿分），表情還原度稍欠 |

評審是同一個模型的獨立對話，不是真人。第二輪之後再修了一次，定版沒有重評。

<details>
<summary>更多圖：頭部、表情、白模</summary>

![頭部](docs/head.jpg)
![表情](docs/expressions.jpg)
![白模](docs/clay.jpg)

</details>

## 表情精修實測

版本 3 新增一章做法和一組驗收工具，專門處理「身體和衣服已經可以，神情還差一點」的角色。

2026-12-25 用 ChatGPT（Codex）做好的一名角色作底試了一次。委託人認為服飾已經很好，欠的是神情。這次只改臉、眉、眼、口、耳、耳環、頸和臉旁的髮束。

<details>
<summary>打開看結果（打算用同一份材料獨立重測的人，請先做完才看）</summary>

| 項目 | 修改前 | 修改後 |
|---|---|---|
| 五官和臉形的墨線與設定圖的平均距離 | 5.2 像素 | 2.2 像素 |
| 正面相似度，兩名 AI 評審（10 分滿分） | 5／5 | 8.5／8 |
| 斜面相似度 | 4.5／4.5 | 6.5／6.5 |
| 側面相似度 | 3.5／3.5 | 7／6 |
| 五個共同表情的清楚程度，平均 | 6.4 | 8.5 |
| 能否使用（以臉部特寫計） | 不可用 | 小修後可用 |
| 表情數目 | 5 個 | 8 個預設，另加 19 條單項 |

- **時間**：約 45 分鐘，不包括之後把做法整理成技能。這次沒有記錄額度。
- **沒有動的部分**：116 件，包括全部衣服，與原版逐位元相同。
- **表情門檻**：27 個表情在 `.blend` 和 `.glb` 重開後全部達標。這只證明動作夠大，不證明好看。
- **評審看的是定版之前的一版。** 之後再修了幾處，沒有重評。評審是同一個模型的獨立對話，不知道哪一版較新，不是真人。
- **仍然較弱**：斜面。鼻和口偏向遠側，臉頰較圓，耳環被髮束遮住。側面的眼白偏少。
- 三個鏡位互相有矛盾，沒有一個立體形狀可以同時完全吻合。

</details>

<a name="hazumi-trial"></a>

## 第 4、5 版及 Codex 換角實測

第 4 版將截面、眼窩、口眼開孔、線條及虹膜貼圖整理成可以重用的工具。2026-12-25 再用 Codex 製作[羽澄](examples/hazumi/)，由六張新生成的設定圖和空場景開始。沒有套用之前的角色網格或量尺。製作對話已有同類角色的經驗，這次屬換角測試。

- **試看結果**　委託人看過互動版後評為 9／10。這是單一作品的主觀評價。兩輪共四名 AI 評審看過修訂前的靜態圖，都認為小修後可用。定稿沒有再交同一批評審評分。
- **定稿**　高約 1.644 米，158 件網格，477,731 個三角面。八個表情預設及十九個單項控制。身體維持站姿。純側面無髮飾一側的髮尖較設定短。不同視圖的領巾畫法有差異，背面按全身圖處理。
- **檔案驗證**　Blender 重開工程及在空場景匯入 GLB，兩檔的 27 項表情通過預定變形、半量及復位檢查。Godot 4.7.2 無畫面匯入讀回全部網格及控制。由封存的程式與素材重建後，GLB 及離線 HTML 各自與定稿逐位元相同。工程檔以重開及量度結果核對。
- **互換限制**　補測眼口外圈的 5,152 個三角面。由中性到 27 個控制的線性過渡全部通過。27 個控制兩兩直接互換共 351 組，其中 11 組途中有局部投影反轉。按最差進度重拍正斜面及相鄰進度的正面，未看到明顯破口。要用於動畫，仍須修正或改走已驗過的過渡，並在目標播放器重測。
- **第 5 版**　這次曾有試作檔打開時已啟動所有表情。舊測試先歸零才量度，會漏掉這個錯誤。新版先檢查載入權重，亦可檢查兩個姿勢之間的局部摺疊、按指定強度拍照、隨轉角收起透眉及抑制臉部多餘描線。見[工具用法](blender-anime-reconstruction/references/tools.md)。

## 需要多少時間和額度

### Codex 換角建模

由改用新角色的指示起計，包括製作設定圖、建模、兩輪 AI 看圖及修訂。以下兩列都是由同一起點計算。

| 截止點 | 經過時間 | 未快取輸入 token | 快取輸入 token | 輸出 token |
|---|---:|---:|---:|---:|
| 首次提供可直接開啟的 3D 預覽 | 1 小時 47 分 31 秒 | 2,661,770 | 147,342,145 | 471,923 |
| 委託人確認版本 | 1 小時 51 分 04 秒 | 2,678,097 | 150,891,604 | 478,672 |

- **同期帳戶讀數**　兩個截止點相對開工均增加 **9 個百分點**，來自同一個 7 日視窗的整數顯示。讀數涵蓋整個帳戶，可能有其他工作及更新延遲，無法單獨歸因或據此換算費用。
- **任務統計**　Codex 持續模式，主對話加 17 名分批參與的助手及評審，同時最多三名助手。四個髮型分支使用 `max`，其餘助手使用 `high`。逐回應去重，未快取輸入按輸入總數扣除快取計算。重複讀取上下文也會累計。輸出已含推理。不同工具的快取及額度計法各異。
- **邊界**　確認前仍在試另一個髮束方案，選用首次交出的版本。先前角色的工作、確認後的重建驗證、技能整理及發布另計。這些數字無法預測其他角色的用量。下次可按[工時及用量](blender-anime-reconstruction/references/retest.md#工時及用量)記錄。

### Claude Code 首次換角建模

以下是 Claude Code 製作馬尾角色時記錄的數字。

| 項目 | 數字 |
|---|---|
| 總時間 | 2 小時 3 分鐘，其中約 32 分鐘在等助手和評審 |
| 額度 | **Claude Max 5x 一週額度的約 3%**（推算，範圍 2.9–3.3%） |
| 模型 | Claude Opus 5.6，主對話加最多三名同時工作的助手 |
| 思考強度 | 馬尾用 `max`，其他助手和評審用 `high` |
| token | 輸出約 111 萬，寫入快取約 561 萬，讀取快取約 9,536 萬 |
| 電腦 | RTX 4090、Ryzen 9800X3D、Windows 11、Blender 5.2.2 |
| 付費服務 | 沒有 |

**Claude Code 的額度數字來自推算。** 開工前沒有記下讀數，所以用本機紀錄算出這次佔該週總用量的比例，再乘以 App 顯示的已用百分比。這個推算只涵蓋該次 Claude Code 測試。角色越複雜、修補輪數越多，用量越高。想知道自己的數字，開工前和完工後各看一次用量頁。

## 安裝

需要 Claude Code 或 Codex，另加 Blender（5.2 試過）、Python 3.10 以上和 Node 18 以上。

1. 下載這個倉庫。
2. 把裏面的 `blender-anime-reconstruction` 資料夾（有 `SKILL.md` 那個）複製到技能資料夾：

   | 工具 | macOS／Linux | Windows |
   |---|---|---|
   | Claude Code | `~/.claude/skills/` | `C:\Users\你的名稱\.claude\skills\` |
   | Codex | `~/.codex/skills/` | `C:\Users\你的名稱\.codex\skills\` |

3. 安裝工具用到的套件：

```text
pip install pillow numpy scipy
npm install three@0.172 playwright-core
```

`npm` 那一行在你的工作資料夾執行。拍照工具會用電腦已有的 Edge 或 Chrome。

`agents/openai.yaml` 是給 Codex 顯示名稱和預設提示用的。文中提到的 `$studio-3d-qa`、`$blender-core`、`$blender-asset-qa` 是選用的配套，不在這個倉庫，沒有也能做。

## 使用

把設定圖放進一個資料夾，然後在 Claude Code 說：

```text
/blender-anime-reconstruction 用 D:\my-character 裏的設定圖從零建模，分別記錄到首次預覽、定稿和交件的時間及可取得的用量
```

在 Codex 說：

```text
$blender-anime-reconstruction 用 D:\my-character 裏的設定圖從零建模，分別記錄到首次預覽、定稿和交件的時間及可取得的用量
```

設定圖越齊、越一致，結果越好。建議有：

- 全身正面、側面、背面，加一張斜面
- 頭部放大圖，同樣幾個角度
- 頭髮、衣裝和飾物的分件圖
- 一段文字，寫明身高、用途、要哪些表情，以及圖與圖矛盾時以哪張為準

想要還原度高的表情，請一併畫出來。沒有畫的表情由 AI 推斷。

只想修現有角色的臉，可以這樣說：

```text
/blender-anime-reconstruction 用 D:\my-character 的模型和設定圖，只精修臉和表情，其他部件不要動
```

在 Codex 把開頭的 `/` 改成 `$`。

## 已知限制

- 不同角度的頭髮還原度有差異。Claude Code 全身實測的馬尾根部偏闊，辮子比原圖鬆，側面裙褶偏直。
- 單獨精修既有角色表情只在一名角色試過。幾個表情同時開到最大，口或眼可能穿出皮膚。
- 沒有做過骨架、物理和動作。
- `.glb` 只帶形狀、貼圖和表情。兩段明暗、描線和眉毛透過瀏海要在引擎內另寫着色器，可參考 `assets/preview.mjs`。
- 只在一部 Windows 電腦試過。每個角色的結果會不同。
- 製作的對話之前做過其他頭部模型，不是完全隔離的測試。

## 內容

| 位置 | 內容 |
|---|---|
| `blender-anime-reconstruction/SKILL.md` | 製作次序、停手準則、實測依據 |
| `…/references/` | 分工、配準與面形、表情精修、頭髮衣裝與手、畫面、毛病對照表、驗收、工具用法 |
| `…/scripts/`、`…/assets/` | 對照、拍照、髮束、減面、表情驗收、匿名評審、檢查和預覽工具 |
| [`examples/hazumi/`](examples/hazumi/) | 羽澄的設定圖、試模圖、表情、同鏡位對照、Blender 工程、GLB 和離線試看 ZIP |
| `docs/` | Claude Code 全身實測的示範圖 |

公開的模型是羽澄。馬尾角色的模型及個別角色的製作程式沒有收錄。

## 製作與鳴謝

| 誰 | 做了甚麼 |
|---|---|
| **ChatGPT**（OpenAI [Codex](https://github.com/codex)） | 先摸索出這套建模方法，並由自己的建模紀錄整理成第一版：多視圖配準與面形、髮束衣裝與手、重測規則，以及封存、比較、深度修正和髮束四個工具。上面示範用的設定圖，以及表情精修所用的角色底模和設定圖，也是它生成的。其後整理第 4 版臉部工具，製作羽澄的設定圖、模型及互動預覽，再加入第 5 版驗收及用量記錄方法 |
| **Claude**（Claude Code） | 用第一版換角色實測，再擴充成第二版：分工、畫面、毛病對照表，以及預覽、拍照、鏡位、減面和檢查工具。馬尾示範角色亦由它建模。第三版的表情精修一章和驗收工具，以 ChatGPT 做好的另一名角色作底試出 |
| **cclodty** | 發起、提供素材和方向、安排兩邊測試、最後評分 |

## 授權

[MIT](LICENSE)。可以自由使用、修改和商用，保留版權聲明就可以。羽澄的離線預覽已嵌入 three.js（MIT）及其授權聲明。用技能製作其他角色的預覽時，請依安裝步驟另備 three.js。
