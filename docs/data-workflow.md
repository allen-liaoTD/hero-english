# 資料檔工作流程（Claude → JSON → Manus/你）

所有「內容」只放在 `data/*.json`，程式只維護一份 `index.html`。Claude 只產出差異 JSON，貼給 Manus（或自己貼）整合，不需要讀整份 `index.html`。

## 檔案位置

| 檔案 | 內容 | 誰負責 |
|---|---|---|
| `data/heroes.json` | 角色名稱、價格、說明、造型（h0–h11，可新增 h12…） | Claude 產出 |
| `data/words.json` | 單字庫（w / pos / zh / ex / exz） | Claude 產出 |
| `data/shop.json` | 商店價格、背景、外框、稱號、頭像 | Claude 產出 |
| `data/staging/*.json` | 測試版正在測試的同一格式檔案 | Claude 產出 |
| `index.html` | 程式邏輯（技能效果、UI） | 只由 Manus 維護 |

載入順序：測試版讀 `data/staging/` → 沒有才退回 `data/` → 都沒有才用 `index.html` 內建資料。

## 每日流程

1. Claude 修改 `data/staging/heroes.json`（或 words/shop），只貼有改動的片段。
2. 在 repo 根目錄執行 `node tools/sync-data.mjs check`（檢查 JSON 格式、重複單字、必填欄位）。
3. commit + push → 打開 `https://allen-liaoTD.github.io/hero-english/staging/` 測試。
4. 確認沒問題後執行 `node tools/sync-data.mjs promote`（把 `data/staging/*.json` 複製到 `data/*.json`），再 commit + push 一次即上線。

其他指令：`node tools/sync-data.mjs export` 由 index.html 內建資料匯出公開版 JSON；`export staging` 匯出測試版資料。

## 新增角色的注意事項

JSON 可以定義「名稱／價格／說明／造型」，但**技能效果仍是程式碼**。新角色若要有新被動，請在需求中描述效果（例如「喝藥水時 XX 秒內 YY」），由 Manus 在 `potPass` / `fxTo` 內加入對應鍵（如 h12），JSON 只負責顯示。

## 測試版與公開版隔離

| 項目 | 測試版（/staging/） | 公開版（/） |
|---|---|---|
| 進度存檔 key | `eng1` | `engpub1` |
| 資料來源 | `data/staging/` | `data/` |
| 世界排行榜 | 只讀，成績不上榜 | 正常寫入 |
| 雲端存檔 | 不寫 | 自動同步 |
| 對戰房間 | `env='stg'`，房號加 `STG` 前綴 | `env='pub'` |
| 標題 | 勇士學英文（測試版）＋頂端橫幅 | 勇士學英文 |
