-- 勇士學英文 v2.7 完整 Supabase 設定（一次貼上整份到 SQL Editor 執行即可，可重複執行）
-- 專案：rhlgufsaeymadzdczmns
-- 與 v2.6 的差異：
--   1. battle_rooms 新增 env 欄位（pub = 公開版、stg = 測試版 /staging/），隨機配對只在同一 env 裡配對；
--   2. battle_room_enter 改成 3 個參數（多了 p_env，預設 'pub'）；前端的「房間輪詢」就是靠再次呼叫它來確認同學是否已加入；
--   3. 其餘（排行榜、RLS、Broadcast 權限）與 v2.6 相同，不刪任何資料。
-- 前端不含 service-role key。

begin;

-- ---------- 1. 世界排行榜（只有暱稱、頭像代碼、分數；不存 Email 或帳號 ID 以外的資料） ----------
create table if not exists public.hero_leaderboard (
  user_id uuid primary key references auth.users(id) on delete cascade,
  nickname text not null check (char_length(nickname) between 1 and 12),
  avatar_key text not null default 'a0' check (avatar_key ~ '^(a0|av[0-9]{1,2}|ahh[0-9]{1,2})$'),
  score bigint not null default 0 check (score >= 0),
  updated_at timestamptz not null default now()
);
alter table public.hero_leaderboard enable row level security;
revoke all on public.hero_leaderboard from anon, authenticated;
grant insert, update, delete, select on public.hero_leaderboard to authenticated;
drop policy if exists "leaderboard owner reads own row" on public.hero_leaderboard;
create policy "leaderboard owner reads own row" on public.hero_leaderboard for select to authenticated using (user_id = (select auth.uid()));
drop policy if exists "leaderboard owner inserts own row" on public.hero_leaderboard;
create policy "leaderboard owner inserts own row" on public.hero_leaderboard for insert to authenticated with check (user_id = (select auth.uid()));
drop policy if exists "leaderboard owner updates own row" on public.hero_leaderboard;
create policy "leaderboard owner updates own row" on public.hero_leaderboard for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
drop policy if exists "leaderboard owner deletes own row" on public.hero_leaderboard;
create policy "leaderboard owner deletes own row" on public.hero_leaderboard for delete to authenticated using (user_id = (select auth.uid()));
create index if not exists hero_leaderboard_score_idx on public.hero_leaderboard (score desc, updated_at asc);
create or replace view public.hero_leaderboard_public with (security_barrier = true) as select nickname, avatar_key, score from public.hero_leaderboard;
revoke all on public.hero_leaderboard_public from public, anon, authenticated;
grant select on public.hero_leaderboard_public to anon, authenticated;

-- ---------- 2. 對戰房間（前端沒有 SELECT 權限；RPC 只回傳 room_id / 代碼 / 角色 / 狀態） ----------
create table if not exists public.battle_rooms (
  room_id uuid primary key default gen_random_uuid(),
  room_code text not null unique check (room_code ~ '^[A-Z0-9]{4,8}$'),
  host_id uuid not null references auth.users(id) on delete cascade,
  guest_id uuid references auth.users(id) on delete set null,
  status text not null default 'waiting' check (status in ('waiting','playing','finished','expired')),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default (now() + interval '2 minutes')
);
-- v2.7：環境欄位（pub 公開版 / stg 測試版）
alter table public.battle_rooms add column if not exists env text not null default 'pub';
do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'battle_rooms_env_chk') then
    alter table public.battle_rooms add constraint battle_rooms_env_chk check (env in ('pub','stg'));
  end if;
end $$;
create index if not exists battle_rooms_waiting_idx on public.battle_rooms (env, status, created_at) where status = 'waiting';
alter table public.battle_rooms enable row level security;
revoke all on public.battle_rooms from anon, authenticated;

-- 舊版 2 參數函式移除，避免 PostgREST 兩個多載混淆（新版有預設值，舊前端呼叫也照樣可用）
drop function if exists public.battle_room_enter(text, boolean);

-- 一個 transaction 鎖，讓「同時按隨機配對」的兩個人不會各自開房
create or replace function public.battle_room_enter(p_room_code text default null, p_matchmaking boolean default false, p_env text default 'pub')
returns table(room_id uuid, room_code text, role text, status text)
language plpgsql security definer set search_path = ''
as $function$
declare
  v_uid uuid := auth.uid();
  v_env text := case when p_env = 'stg' then 'stg' else 'pub' end;
  v_room public.battle_rooms%rowtype;
  v_code text;
  v_role text;
begin
  if v_uid is null then raise exception '需要登入才能進行真人對戰'; end if;
  perform pg_advisory_xact_lock(hashtext('hero-english:battle-room-enter'));

  -- 1) 同一個帳號重新整理或短暫斷線：回到自己還沒結束的房間（前端每 2.5 秒會呼叫這支來確認同學是否已加入）
  select * into v_room from public.battle_rooms r
   where (r.host_id = v_uid or r.guest_id = v_uid)
     and r.env = v_env
     and r.status in ('waiting','playing') and r.expires_at > now()
   order by r.created_at desc limit 1 for update;
  if found then
    v_role := case when v_room.host_id = v_uid then 'host' else 'guest' end;
    return query select v_room.room_id, v_room.room_code, v_role, v_room.status;
    return;
  end if;

  if p_matchmaking then
    -- 2) 隨機配對：找同一 env 最早、尚未過期的等待房間加入
    select * into v_room from public.battle_rooms r
     where r.status = 'waiting' and r.guest_id is null and r.host_id <> v_uid and r.env = v_env and r.expires_at > now()
     order by r.created_at asc limit 1 for update;
    if found then
      update public.battle_rooms set guest_id = v_uid, status = 'playing', expires_at = now() + interval '2 hours'
       where public.battle_rooms.room_id = v_room.room_id returning * into v_room;
      return query select v_room.room_id, v_room.room_code, 'guest'::text, v_room.status;
      return;
    end if;
    v_code := upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 8));
    while exists (select 1 from public.battle_rooms r where r.room_code = v_code) loop
      v_code := upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 8));
    end loop;
  else
    v_code := upper(regexp_replace(coalesce(p_room_code,''), '[^A-Z0-9]', '', 'g'));
    if length(v_code) < 4 or length(v_code) > 8 then raise exception '房間代碼格式錯誤'; end if;
    select * into v_room from public.battle_rooms r where r.room_code = v_code and r.env = v_env and r.expires_at > now() for update;
    if found then
      if v_room.status <> 'waiting' or v_room.guest_id is not null then raise exception '房間已滿或已結束'; end if;
      if v_room.host_id = v_uid then raise exception '這是你建立的房間，請等待同學加入'; end if;
      update public.battle_rooms set guest_id = v_uid, status = 'playing', expires_at = now() + interval '2 hours'
       where public.battle_rooms.room_id = v_room.room_id returning * into v_room;
      return query select v_room.room_id, v_room.room_code, 'guest'::text, v_room.status;
      return;
    end if;
    delete from public.battle_rooms r where r.room_code = v_code and r.env = v_env and r.expires_at <= now();
  end if;

  insert into public.battle_rooms(room_code, host_id, status, expires_at, env)
   values (v_code, v_uid, 'waiting', now() + interval '2 minutes', v_env) returning * into v_room;
  return query select v_room.room_id, v_room.room_code, 'host'::text, v_room.status;
end;
$function$;
revoke all on function public.battle_room_enter(text, boolean, text) from public, anon;
grant execute on function public.battle_room_enter(text, boolean, text) to authenticated;

-- 主動離開才關閉房間；單純斷線不會呼叫這支
create or replace function public.battle_room_close(p_room_id uuid)
returns void language plpgsql security definer set search_path = ''
as $function$
begin
  if auth.uid() is null then raise exception '需要登入才能離開真人房間'; end if;
  update public.battle_rooms set status = 'finished', expires_at = now()
   where room_id = p_room_id and (host_id = auth.uid() or guest_id = auth.uid())
     and status in ('waiting','playing');
end;
$function$;
revoke all on function public.battle_room_close(uuid) from public, anon;
grant execute on function public.battle_room_close(uuid) to authenticated;

-- 只回傳 true/false 的成員檢查（Realtime 政策不暴露房間成員 ID）
create or replace function public.battle_topic_member(p_topic text)
returns boolean language sql stable security definer set search_path = ''
as $function$
  select exists (
    select 1 from public.battle_rooms r
     where p_topic = 'hero-english:room:' || r.room_id::text
       and (r.host_id = auth.uid() or r.guest_id = auth.uid())
       and r.status in ('waiting','playing') and r.expires_at > now()
  );
$function$;
revoke all on function public.battle_topic_member(text) from public, anon;
grant execute on function public.battle_topic_member(text) to authenticated;

-- 雲端存檔的 Realtime 通知（只補 publication 成員，不改 game_saves 的 RLS）
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime')
     and to_regclass('public.game_saves') is not null
     and not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'game_saves') then
    execute 'alter publication supabase_realtime add table public.game_saves';
  end if;
end $$;

-- ---------- 3. Private Broadcast：只有目前房間的兩人可以收發 ----------
drop policy if exists "hero english authenticated battle topic read" on realtime.messages;
drop policy if exists "hero english authenticated battle topic write" on realtime.messages;
drop policy if exists "hero english room broadcast read" on realtime.messages;
create policy "hero english room broadcast read" on realtime.messages for select to authenticated
 using (extension = 'broadcast' and public.battle_topic_member(realtime.topic()));
drop policy if exists "hero english room broadcast write" on realtime.messages;
create policy "hero english room broadcast write" on realtime.messages for insert to authenticated
 with check (extension = 'broadcast' and public.battle_topic_member(realtime.topic()));

commit;

-- Supabase 控制台必做一次：Realtime → Settings → 關閉 "Allow public access"（私有頻道才會走上面的 RLS）。
