# 勇士學英文 v2.7 交接說明

## 版本重點

v2.7 把資料從程式抽成 `data/*.json`，新增 `/staging/` 測試版，補回 `daily/`、`exam/` 題庫，整併測試版的 h10 時間大師、h11 火焰老爺與 h0/h1/h2/h3/h7 平衡、`qzRecH`，並修正隨機配對卡住的問題。

## 檔案結構

```
index.html              主程式（唯一一份，公開版與測試版共用）
staging/index.html      測試版入口：載入 ../index.html 並把標題改成「測試版」
data/heroes.json        角色（公開版）
data/words.json         單字庫 336 字（公開版）
data/shop.json          商店價格與造型（公開版）
data/staging/*.json     測試版資料（優先讀取）
daily/listen.json       每日聽力
daily/read.json         每日閱讀
exam/data.json          歷屆試題（13 卷 559 題）
exam/img/*.jpg          47 張試題圖
supabase-setup-v2.7.sql Supabase 設定（排行榜、對戰房間 env）
tools/sync-data.mjs     資料匯出／檢查／同步到公開版
tools/smoke-test.py     本機煙霧測試（Playwright）
docs/data-workflow.md   Claude × 資料檔協作流程
```

## 角色與技能變更

| 角色 | 變更 |
|---|---|
| h0 橘色勇者 | 藥水 4 瓶（其他角色 3 瓶），每瓶補 20 |
| h1 藍色騎士 | 總血量 120，受到傷害減 20% |
| h2 森林弓手 | 攻擊 20% 機率暴擊 ×1.5；喝藥水後下一擊 ×1.5 |
| h3 星光魔法師 | 喝藥水解所有負面效果，並封印對手 5 秒（不能喝藥水、不能放技能） |
| h7 單字機器人 | 喝藥水後自己換簡單題、對手下一題地獄題 |
| h10 時間大師（新） | 時間錨點：喝藥水鎖血 5 秒，期間照常扣血但最低剩 1 HP，5 秒後回到鎖定值 |
| h11 火焰老爺（新） | 灼燒：喝藥水點燃對手，對手接下來 3 次答題各 −5（星光魔法師淨化可解） |
| qzRecH | 測驗結束後可複習／記錄錯題的處理函式 |

## 隨機配對修正

原本卡在「等對手進來」最可能的原因是：第一則廣播在對手訂閱前送出而遺失，或同一帳號兩台裝置各自當房主、收到對方訊息又因角色相同而忽略。v2.7 的修正如下。

1. `startRoomPoll`：進入等待畫面後每 2.5 秒呼叫 `battle_room_enter` 確認房間狀態；若房間已是 `playing` 卻沒收到對手，就重送廣播。
2. 每台裝置用 `sessionStorage` 產生 `cid`，訊息用 `cid` 判斷「是不是自己送的」，同一帳號兩台裝置也能對戰。
3. 等待超過 45 秒自動轉打 AI 機器人，不會無限卡住。
4. 測試版房號加 `STG` 前綴，`p_env='stg'`，不和公開版混房。

## Supabase 設定（上線前需執行一次）

1. 開啟 Supabase Dashboard → SQL Editor → 貼上 `supabase-setup-v2.7.sql` 全部內容 → Run。腳本可重複執行。
2. 到 Authentication → 或 Realtime 設定，關閉 Realtime「Allow public access」，讓廣播只給房間成員（腳本內已寫入 `battle_topic_member` 與 RLS）。

## 本機測試

`python3 tools/smoke-test.py`：會啟動本機伺服器，檢查公開版與測試版的標題、版號、角色 12 位、單字 336、歷屆題庫 13 卷、每日練習、灼燒／錨點／封印、減傷暴擊、`qzRecH` 與 STAGE 隔離。
