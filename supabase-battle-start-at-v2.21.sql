-- 詞窮必敗 v2.21 增量 SQL：真人對戰用「伺服器時間」同步開始（start_at）
-- 用法：整份貼到 Supabase → SQL Editor → Run。可重複執行；不改 battle_room_enter，舊版前端照常可用。
--   1. battle_rooms 新增 start_at 欄位
--   2. 觸發器：加入者一進房（guest_id 由空變有值），伺服器自動填 start_at = 伺服器時間 + 4 秒
--   3. battle_room_clock(p_room_id)：只限房間雙方呼叫，回傳 start_at 與伺服器現在時間（毫秒）。
--      前端用「伺服器現在時間」估算手機時鐘誤差，再換算成本機的開始時間 → 兩台手機時鐘不準也能同時開始。

alter table public.battle_rooms add column if not exists start_at timestamptz;

create or replace function public.battle_rooms_set_start_at()
returns trigger language plpgsql set search_path = ''
as $function$
begin
  if new.guest_id is not null and old.guest_id is null and new.start_at is null then
    new.start_at := clock_timestamp() + interval '4 seconds';
  end if;
  return new;
end;
$function$;

drop trigger if exists battle_rooms_start_at on public.battle_rooms;
create trigger battle_rooms_start_at
  before update of guest_id on public.battle_rooms
  for each row execute function public.battle_rooms_set_start_at();

create or replace function public.battle_room_clock(p_room_id uuid)
returns table(start_at_ms bigint, server_now_ms bigint)
language plpgsql security definer set search_path = ''
as $function$
declare
  v_uid uuid := auth.uid();
  v_start timestamptz;
begin
  if v_uid is null then raise exception '需要登入才能進行真人對戰'; end if;
  -- 觸發器上線前就已經開始的房間：補一個開始時間
  update public.battle_rooms as r set start_at = clock_timestamp() + interval '4 seconds'
   where r.room_id = p_room_id and (r.host_id = v_uid or r.guest_id = v_uid)
     and r.guest_id is not null and r.start_at is null and r.status = 'playing';
  select r.start_at into v_start from public.battle_rooms r
   where r.room_id = p_room_id and (r.host_id = v_uid or r.guest_id = v_uid);
  if not found then raise exception '你不是這個房間的玩家'; end if;
  return query select
    case when v_start is null then null else floor(extract(epoch from v_start) * 1000)::bigint end,
    floor(extract(epoch from clock_timestamp()) * 1000)::bigint;
end;
$function$;
revoke all on function public.battle_room_clock(uuid) from public, anon;
grant execute on function public.battle_room_clock(uuid) to authenticated;
