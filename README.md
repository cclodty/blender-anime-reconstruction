# blender-anime-reconstruction

由動漫角色設定圖，從零建立可編輯的 Blender 角色和 GLB 的 AI 技能，**Claude Code 和 Codex 都可以安裝**。

方法的前身和第一版由 **ChatGPT** 摸索和整理出來，之後由 **Claude** 換角色實測並擴充。詳見 [製作與鳴謝](#製作與鳴謝)。

*English: a skill for Claude Code and Codex (written in Traditional Chinese) that builds an editable Blender character and a GLB from anime character sheets. ChatGPT worked out the method and wrote the first version; Claude tested it on new characters and extended it. One measured run in Claude Code: 6 drawings, about 2 hours, about 3% of a weekly Max 5x limit (estimate), judged "usable after small repairs" by AI reviewers. Version 3 adds a chapter and tools for refining and accepting facial expressions, tried on one more character. No rig, physics or animation.*

![八個方向](docs/body.jpg)

## 實測成果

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

## 需要多少時間和額度

以下是上面第一名角色由零建模的數字。

| 項目 | 數字 |
|---|---|
| 總時間 | 2 小時 3 分鐘，其中約 32 分鐘在等助手和評審 |
| 額度 | **Claude Max 5x 一週額度的約 3%**（推算，範圍 2.9–3.3%） |
| 模型 | Claude Opus 5.6，主對話加最多三名同時工作的助手 |
| 思考強度 | 馬尾用 `max`，其他助手和評審用 `high` |
| token | 輸出約 111 萬，寫入快取約 561 萬，讀取快取約 9,536 萬 |
| 電腦 | RTX 4090、Ryzen 9800X3D、Windows 11、Blender 5.2.2 |
| 付費服務 | 沒有 |

**額度是推算，不是官方讀數。** 開工前沒有記下讀數，所以用本機紀錄算出這次佔該週總用量的比例，再乘以 App 顯示的已用百分比。這些數字只來自 Claude Code。Codex 的時間和額度，以及 Claude 的其他方案，都未有紀錄。角色越複雜、修補輪數越多，用量越高。想知道自己的數字，開工前和完工後各看一次用量頁。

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
/blender-anime-reconstruction 用 D:\my-character 裏的設定圖從零建模，完成後記錄所需時間
```

在 Codex 說：

```text
$blender-anime-reconstruction 用 D:\my-character 裏的設定圖從零建模，完成後記錄所需時間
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

- 頭髮最弱。後斜面和正側面不及正面。這次馬尾根部偏闊，辮子比原圖鬆，側面裙褶偏直。
- 表情精修只在一名角色試過。幾個表情同時開到最大，口或眼可能穿出皮膚。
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
| `docs/` | 上面的示範圖 |

示範角色的模型檔和製作程式不在這個倉庫。

## 製作與鳴謝

| 誰 | 做了甚麼 |
|---|---|
| **ChatGPT**（Codex） | 先摸索出這套建模方法，並由自己的建模紀錄整理成第一版：多視圖配準與面形、髮束衣裝與手、重測規則，以及封存、比較、深度修正和髮束四個工具。上面示範用的設定圖，以及表情精修所用的角色底模和設定圖，也是它生成的 |
| **Claude**（Claude Code） | 用第一版換角色實測，再擴充成第二版：分工、畫面、毛病對照表，以及預覽、拍照、鏡位、減面和檢查工具。上面的示範角色也由它建模。第三版的表情精修一章和驗收工具，以 ChatGPT 做好的另一名角色作底試出 |
| **cclodty** | 發起、提供素材和方向、安排兩邊測試、最後評分 |

## 授權

[MIT](LICENSE)。可以自由使用、修改和商用，保留版權聲明就可以。預覽工具會把 three.js（MIT）嵌入你產生的網頁，three.js 本身不隨附。
