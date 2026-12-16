# 勇士學英文 v2.3 維護交接

## 專案狀態

- Repo：`allen-liaoTD/hero-english`
- 工作副本：`/home/ubuntu/hero-english`
- 分支：`main`
- 部署：GitHub Pages，`https://allen-liaotd.github.io/hero-english/`
- 架構：靜態 HTML/JavaScript；Auth、存檔、排行榜與 Presence 使用 Supabase。

## 本次修正

1. 真人房間收不到對手：`battlePresenceList()` 傳入的是攤平後的 Presence payload，但 `pState()` 只讀取 `presence`、`state` 或 `data` 包裝欄位，因而將每位對手都判成空值。`btPeers()` 現在會在包裝欄位不存在時直接讀取 payload。手動房間及隨機配對共用此解析流程，因此都一併修復。
2. 「不用等、打機器人」無作用：`#mmAI` 不在 click delegation 的 `closest()` 選擇器中，事件在到達處理分支前就被忽略。現已納入選擇器，並移除重複的 `#mmGo` 分支。
3. 網頁版號更新為 v2.3。登入後自動進主畫面的修正與 v2.2 房主／題目同步邏輯均保留。

不需修改 Supabase schema、RLS 或 Realtime SQL。

## 檢查與實測

- Node `--check`：內嵌 JavaScript 語法通過。
- `git diff --check`：通過。
- Presence 原始 payload 的遠端玩家解析回歸測試：通過。
- 機器人捷徑 listener、手動房間 handler 與 v2.3 版本標籤檢查：通過。
- 尚需用兩個已登入帳號在手機／另一台裝置進行真實 Realtime 對戰測試，確認同房、出題與交替答題。

## 部署後建議測試

1. 重新載入 GitHub Pages，確認角落顯示 v2.3；若仍顯示舊版，於 Chrome 對此網站執行「清除快取並強制重新載入」，必要時清除網站資料後重新登入。
2. 進入「單字對戰」，按「不用等、打機器人」，確認立即看到題目且可答題。
3. 兩台裝置使用不同帳號，各自按「隨機配對」，確認進入同一房間後出題。
4. 離開後，一台按「隨機產生代碼」並進入；另一台輸入同一代碼並進入，確認真人房開始出題。

## 版本線索

先前已成功部署的版本為 v2.2，提交 `7d64e56`。使用者提供的等待畫面角標顯示 v2.1，應提醒部署完成後以 v2.3 角標確認載入最新頁面。