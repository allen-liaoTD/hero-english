# 勇士學英文 v2.19 交接說明

## 部署前必做（Supabase）

請在 Supabase → SQL Editor 貼上 `supabase-hero-overrides-v2.19.sql` 全部內容後按 Run（可重複執行，不會清資料）。這份 SQL 會建立角色即時上／下架的 `public.hero_overrides` 表（所有人可讀、僅 `public.admins` 可寫），以及 `admin_set_hero_override`、`admin_remove_hero_override`、`admin_save_word_override` 三個函式，並為 `word_overrides` 加上 `w_display`（英文顯示文字）欄位。

還沒執行 SQL 時，遊戲端不會壞掉：角色覆寫讀取失敗就沿用程式內建設定，單字修改會跳出「請先執行 supabase-hero-overrides-v2.19.sql」的真實錯誤。

## 修正內容

**攻擊動畫消失**：v2.12 把角色 SVG 搬到 `hero-art.js` 時，連帶刪掉了 `btFx` 使用的 `RANGED` 常數。`btFx` 每次都在 `setTimeout` 裡拋出 ReferenceError，揮擊、衝刺、受擊震動、遠程彈道全部沒有出現。v2.19 補回 `RANGED`，並把整段特效包在 try/catch，另外補上傷害飄字（`-N`，`.ft .fig .dnum`）。

**單字修改提示成功但沒變**：舊版作者修改單字時先跳「已同步」再送 upsert，且沒有檢查寫入結果；PostgREST 在 RLS 擋下 UPDATE 時是靜默 0 列（不報錯）。另外 `admin.html` 只有「已覆寫」的字才能打開編輯表單。v2.19 改為呼叫 `admin_save_word_override`（SECURITY DEFINER，函式內檢查 `is_admin()` 並回傳真正寫入的資料列），寫完再讀回比對，失敗會顯示真正原因；並新增英文單字欄位（可改拼字或大小寫，例如 `internet` → `Internet`，存在 `w_display`，比對與答案仍以 `w` 為準）。

**h12 劍術士正式上架**：`HERO_SKILL_DEF` 讓 `combo_awaken`（2→4→8→16、覺醒免控、答錯暫停、喝水覺醒）與 `.fig.awk` 覺醒特效在正式版直接生效，不再需要測試草稿。管理員可在角色編輯器按「🚀 同步到正式版／下架」，或在管理後台「📦 角色上／下架」分頁，即時控制任何角色的上架、下架與技能覆寫，所有玩家重整即套用。
