
## v2.8 單字分包格式

程式會依序載入 `data/words_basic.json`、`data/words_exam.json`、`data/words_adv.json`、`data/idioms.json`、`data/grammar.json`；每個檔案都是獨立 JSON，重複英文單字只保留第一次出現的資料。測試版會優先讀取 `data/staging/` 同名檔案。現有 336 字已合併進三個分包（總計 6183 字：basic 2099、exam 2042、adv 2042），舊的 `words.json` 已移除，`index.html` 內建字庫仍是最後備援。

標準欄位範例：

```json
{
  "v": 1,
  "category": "exam",
  "count": 1,
  "words": [
    {
      "w": "ability",
      "pos": "n.",
      "zh": "能力",
      "ex": "She has the ability to learn quickly.",
      "exz": "她有快速學習的能力。",
      "tags": ["日常高頻", "統測", "全民英檢初級"],
      "lv": 0,
      "lvRange": "Lv1–2"
    }
  ]
}
```

匯入新字表注意事項：英文欄位 `w` 必須唯一、去除前後空白，建議保留原始大小寫以外全部使用小寫；`pos`、`zh`、`ex`、`exz` 為字串；`tags` 必須是可重複的字串陣列，不要把多個標籤塞在一個字串裡。可使用的預設標籤是：`統測`、`學測`、`全民英檢初級`、`全民英檢中級`、`多益`、`雅思`、`托福`、`日常高頻`、`片語`、`文法`，也可保留其他自訂標籤。不要自行刪除既有 `ex` 與 `exz`；沒有資料時用空字串。`count` 應等於 `words.length`，匯入後執行 `node tools/sync-data.mjs check`，再用 `python3 tools/smoke-test.py` 檢查手機版頁面。

玩家可在背單字、測驗關卡、單字本勾選多個標籤；預設是聯集（符合任一標籤），也可切換交集（同時符合所有已勾選標籤）。未勾選任何標籤時顯示全部資料。這個篩選只改變出題與顯示範圍，不會刪除玩家已存在的學習進度。

### 難度標示與 lv 欄位

`lv` 是程式用的 0～4 整數，顯示名稱依序是：0 簡單（Gemini Lv1）、1 普通（Lv2–3）、2 困難（Lv4）、3 極難（Lv5）、4 地獄（Lv6）。`lvRange` 只是給人看的檔案分級說明。每個字可以個別填 `lv` 微調；既有 336 字由 `index.html` 內建 `DIFF_BASE` 決定難度，優先於檔案值。

### 外部字表合併

`python3 tools/merge-words.py <舊字表.json> <新basic> <新exam> <新adv> data`：既有字只要例句／中文／詞性非空就保留，空欄位才用新字表補；新字表沒收錄的舊字會補進 `words_basic.json`。Gemini 轉檔後執行一次即可。
