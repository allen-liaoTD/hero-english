-- =====================================================================
-- 勇士學英文 v2.9：作者管理權限（admins 白名單 + 公告 + 回報 + 單字覆寫 + 發鑽石）
-- 在 Supabase Dashboard → SQL Editor 貼上「整份」後按 Run。可重複執行（idempotent）。
-- 專案：rhlgufsaeymadzdczmns.supabase.co
-- 前端沒有管理員密碼；所有權限都在這裡用 auth.uid() 查 public.admins 判斷。
-- =====================================================================
begin;

-- ---------- 0. 管理員白名單 ----------
create table if not exists public.admins (
  user_id    uuid primary key references auth.users(id) on delete cascade,
  note       text,
  created_at timestamptz not null default now()
);
alter table public.admins enable row level security;
revoke all on public.admins from anon, authenticated;
-- 只給「已登入」的人查「自己的那一列」：遊戲用它判斷是否顯示後台入口，看不到別人的名單
grant select on public.admins to authenticated;
drop policy if exists "admins read own row" on public.admins;
create policy "admins read own row" on public.admins for select to authenticated
  using (user_id = (select auth.uid()));
-- 沒有 insert/update/delete policy：只有 SQL Editor（service role）能新增或刪除管理員

-- 判斷呼叫者是否為管理員（SECURITY DEFINER，避免 RLS 遞迴）
create or replace function public.is_admin()
returns boolean language sql stable security definer set search_path = public, pg_temp
as $$ select exists (select 1 from public.admins where user_id = auth.uid()) $$;
revoke all on function public.is_admin() from public, anon;
grant execute on function public.is_admin() to authenticated;
grant execute on function public.is_admin() to anon;  -- 訪客讀公告／單字覆寫需要

-- ---------- 1. 公告 ----------
create table if not exists public.announcements (
  id         bigint generated always as identity primary key,
  title      text not null check (char_length(title) between 1 and 80),
  body       text not null default '' check (char_length(body) <= 2000),
  active     boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.announcements enable row level security;
revoke all on public.announcements from anon, authenticated;
grant select on public.announcements to anon, authenticated;
grant insert, update, delete on public.announcements to authenticated;
drop policy if exists "announcements read" on public.announcements;
create policy "announcements read" on public.announcements for select to anon, authenticated
  using (active = true or public.is_admin());
drop policy if exists "announcements admin insert" on public.announcements;
create policy "announcements admin insert" on public.announcements for insert to authenticated
  with check (public.is_admin());
drop policy if exists "announcements admin update" on public.announcements;
create policy "announcements admin update" on public.announcements for update to authenticated
  using (public.is_admin()) with check (public.is_admin());
drop policy if exists "announcements admin delete" on public.announcements;
create policy "announcements admin delete" on public.announcements for delete to authenticated
  using (public.is_admin());

-- ---------- 2. 玩家回報／投訴（目前專案沒有資料表，回報是走 Google 表單，所以新建） ----------
create table if not exists public.feedback (
  id         bigint generated always as identity primary key,
  user_id    uuid references auth.users(id) on delete set null,
  player_uid text,
  nickname   text,
  type       text,
  word       text,
  body       text not null check (char_length(body) between 1 and 4000),
  email      text,
  stats      text,
  status     text not null default 'new' check (status in ('new','replied','done')),
  reply      text,
  replied_at timestamptz,
  created_at timestamptz not null default now()
);
alter table public.feedback enable row level security;
revoke all on public.feedback from anon, authenticated;
grant insert on public.feedback to anon, authenticated;
grant select, update, delete on public.feedback to authenticated;
drop policy if exists "feedback anyone inserts" on public.feedback;
create policy "feedback anyone inserts" on public.feedback for insert to anon, authenticated
  with check (status = 'new' and reply is null);
drop policy if exists "feedback own read" on public.feedback;
create policy "feedback own read" on public.feedback for select to authenticated
  using (public.is_admin() or (user_id is not null and user_id = (select auth.uid())));
drop policy if exists "feedback admin update" on public.feedback;
create policy "feedback admin update" on public.feedback for update to authenticated
  using (public.is_admin()) with check (public.is_admin());
drop policy if exists "feedback admin delete" on public.feedback;
create policy "feedback admin delete" on public.feedback for delete to authenticated
  using (public.is_admin());
create index if not exists feedback_created_idx on public.feedback (created_at desc);

-- ---------- 3. 單字屬性覆寫（遊戲載入時讀取；停用的字不會出現在出題與單字本） ----------
create table if not exists public.word_overrides (
  w          text primary key,
  pos        text,
  zh         text,
  ex         text,
  exz        text,
  tags       text[],
  disabled   boolean not null default false,
  updated_at timestamptz not null default now()
);
alter table public.word_overrides enable row level security;
revoke all on public.word_overrides from anon, authenticated;
grant select on public.word_overrides to anon, authenticated;
grant insert, update, delete on public.word_overrides to authenticated;
drop policy if exists "word_overrides read" on public.word_overrides;
create policy "word_overrides read" on public.word_overrides for select to anon, authenticated using (true);
drop policy if exists "word_overrides admin insert" on public.word_overrides;
create policy "word_overrides admin insert" on public.word_overrides for insert to authenticated with check (public.is_admin());
drop policy if exists "word_overrides admin update" on public.word_overrides;
create policy "word_overrides admin update" on public.word_overrides for update to authenticated
  using (public.is_admin()) with check (public.is_admin());
drop policy if exists "word_overrides admin delete" on public.word_overrides;
create policy "word_overrides admin delete" on public.word_overrides for delete to authenticated
  using (public.is_admin());

-- ---------- 4. 操作紀錄（只有管理員能看；只由 RPC 寫入） ----------
create table if not exists public.admin_actions (
  id         bigint generated always as identity primary key,
  admin_id   uuid,
  action     text not null,
  target     uuid,
  target_nick text,
  amount     integer,
  detail     jsonb,
  created_at timestamptz not null default now()
);
alter table public.admin_actions enable row level security;
revoke all on public.admin_actions from anon, authenticated;
grant select on public.admin_actions to authenticated;
drop policy if exists "admin_actions admin read" on public.admin_actions;
create policy "admin_actions admin read" on public.admin_actions for select to authenticated using (public.is_admin());

-- ---------- 5. 發鑽石 RPC ----------
-- 呼叫方式（admin.html 使用）：
--   select public.admin_grant_diamonds(100, '<玩家 user_id>'::uuid, null);
--   select public.admin_grant_diamonds(100, null, '小明');   ← 用暱稱（遊戲存檔裡的暱稱，必須唯一）
create or replace function public.admin_grant_diamonds(
  p_amount   integer,
  p_user_id  uuid default null,
  p_nickname text default null
) returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare
  v_admin   uuid := auth.uid();
  v_target  uuid;
  v_count   int;
  v_nick    text;
  v_old     int;
  v_new     int;
begin
  if v_admin is null or not public.is_admin() then
    raise exception '沒有管理員權限' using errcode = '42501';
  end if;
  if p_amount is null or p_amount = 0 or p_amount > 100000 or p_amount < -100000 then
    raise exception '鑽石數量必須是 1～100000（或 -100000～-1）';
  end if;
  if to_regclass('public.game_saves') is null then
    raise exception '找不到 public.game_saves 資料表';
  end if;

  if p_user_id is not null then
    v_target := p_user_id;
  else
    select count(*) into v_count from public.game_saves
      where lower(trim(state->>'nick')) = lower(trim(p_nickname));
    if v_count = 0 then raise exception '找不到暱稱「%」的玩家', p_nickname; end if;
    if v_count > 1 then raise exception '暱稱「%」有 % 位玩家，請改用 user_id', p_nickname, v_count; end if;
    select user_id into v_target from public.game_saves
      where lower(trim(state->>'nick')) = lower(trim(p_nickname)) limit 1;
  end if;

  select coalesce((state->>'dia')::int, 0), state->>'nick'
    into v_old, v_nick
    from public.game_saves where user_id = v_target for update;
  if not found then raise exception '找不到這位玩家的雲端存檔（可能從未登入同步）'; end if;

  v_new := greatest(0, v_old + p_amount);
  update public.game_saves
     set state = jsonb_set(state, '{dia}', to_jsonb(v_new), true),
         revision = revision + 1,
         updated_at = now()
   where user_id = v_target;

  insert into public.admin_actions (admin_id, action, target, target_nick, amount, detail)
  values (v_admin, 'grant_diamonds', v_target, v_nick, p_amount, jsonb_build_object('old', v_old, 'new', v_new));

  return jsonb_build_object('user_id', v_target, 'nickname', v_nick, 'old_dia', v_old, 'new_dia', v_new);
end $$;
revoke all on function public.admin_grant_diamonds(integer, uuid, text) from public, anon;
grant execute on function public.admin_grant_diamonds(integer, uuid, text) to authenticated;

commit;

-- =====================================================================
-- 【如何查自己的 user_id，再把自己加進白名單】
-- 方法 A（最簡單）：Supabase Dashboard → Authentication → Users，找到你的 Email，複製 UUID。
-- 方法 B：用 SQL 查：
--     select id, email, last_sign_in_at from auth.users where email = '你的Email';
-- 方法 C：登入遊戲後，在瀏覽器 Console 執行：
--     (await supabase.auth.getSession()).data.session.user.id
-- 查到後，在 SQL Editor 執行（請換成你的 UUID）：
--     insert into public.admins (user_id, note) values ('00000000-0000-0000-0000-000000000000', '作者')
--     on conflict (user_id) do update set note = excluded.note;
-- 移除管理員：delete from public.admins where user_id = '...';
-- 確認：select * from public.admins;
-- =====================================================================
