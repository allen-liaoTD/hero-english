-- ============================================================
-- 勇士學英文 v2.19 增量 SQL：角色即時上／下架（hero_overrides）＋ 單字英文顯示（word_overrides.w_display）
-- 操作：Supabase → SQL Editor → 貼上本檔全部內容 → Run（可重複執行，不會清掉資料）。
-- 前提：已執行過 supabase-admin.sql（public.admins / public.is_admin()）與 supabase-hero-studio.sql。
-- 權限：所有人（含訪客）可讀；只有 public.admins 管理員可寫。
-- 寫入一律走 SECURITY DEFINER 函式，函式內用 is_admin() 檢查並回傳真正寫入的資料列；
--      沒有權限時直接報錯（不會再出現「提示成功但其實沒寫入」）。
-- ============================================================
begin;

grant execute on function public.is_admin() to anon, authenticated;

-- ---------- 1. 角色正式版覆寫（即時上／下架 + 技能覆寫） ----------
create table if not exists public.hero_overrides (
  id         text primary key check (id ~ '^h[0-9]{1,2}$'),
  enabled    boolean not null default true,
  stage_only boolean not null default false,
  data       jsonb   not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id) on delete set null
);
comment on table public.hero_overrides is '勇士學英文 角色即時上／下架與 skill 覆寫；遊戲載入時讀取，所有人可讀、僅 admin 可寫';

alter table public.hero_overrides enable row level security;
revoke all on public.hero_overrides from anon, authenticated;
grant select on public.hero_overrides to anon, authenticated;
grant insert, update, delete on public.hero_overrides to authenticated;

drop policy if exists "hero_overrides read" on public.hero_overrides;
create policy "hero_overrides read" on public.hero_overrides for select to anon, authenticated using (true);
drop policy if exists "hero_overrides admin insert" on public.hero_overrides;
create policy "hero_overrides admin insert" on public.hero_overrides for insert to authenticated with check (public.is_admin());
drop policy if exists "hero_overrides admin update" on public.hero_overrides;
create policy "hero_overrides admin update" on public.hero_overrides for update to authenticated using (public.is_admin()) with check (public.is_admin());
drop policy if exists "hero_overrides admin delete" on public.hero_overrides;
create policy "hero_overrides admin delete" on public.hero_overrides for delete to authenticated using (public.is_admin());

-- 一鍵上架／下架：p_data 可含 name／desc／price／style／skill（skill 會取代正式版預設技能；skill = null 表示移除）
create or replace function public.admin_set_hero_override(
  p_id         text,
  p_enabled    boolean default true,
  p_stage_only boolean default false,
  p_data       jsonb   default '{}'::jsonb
) returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare
  v_row public.hero_overrides;
begin
  if auth.uid() is null or not public.is_admin() then
    raise exception '沒有管理員權限' using errcode = '42501';
  end if;
  if p_id is null or p_id !~ '^h[0-9]{1,2}$' then
    raise exception '角色 ID 必須是 h 加數字，例如 h12';
  end if;
  if p_data is not null and jsonb_typeof(p_data) <> 'object' then
    raise exception 'p_data 必須是 JSON 物件';
  end if;

  insert into public.hero_overrides as o (id, enabled, stage_only, data, updated_at, updated_by)
  values (p_id, coalesce(p_enabled, true), coalesce(p_stage_only, false), coalesce(p_data, '{}'::jsonb), now(), auth.uid())
  on conflict (id) do update set
    enabled    = coalesce(p_enabled, o.enabled),
    stage_only = coalesce(p_stage_only, o.stage_only),
    data       = case when p_data is null then o.data else coalesce(p_data, '{}'::jsonb) end,
    updated_at = now(),
    updated_by = auth.uid()
  returning * into v_row;

  if v_row.id is null then
    raise exception '沒有寫入任何資料（權限不足）';
  end if;

  insert into public.admin_actions (admin_id, action, target, detail)
  values (auth.uid(), case when v_row.enabled then 'hero_publish' else 'hero_unpublish' end, null,
          jsonb_build_object('id', v_row.id, 'enabled', v_row.enabled, 'stage_only', v_row.stage_only));

  return to_jsonb(v_row);
end $$;
revoke all on function public.admin_set_hero_override(text, boolean, boolean, jsonb) from public, anon;
grant execute on function public.admin_set_hero_override(text, boolean, boolean, jsonb) to authenticated;

-- 移除覆寫：回到程式碼內建的正式版設定
create or replace function public.admin_remove_hero_override(p_id text)
returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare v_n int;
begin
  if auth.uid() is null or not public.is_admin() then
    raise exception '沒有管理員權限' using errcode = '42501';
  end if;
  delete from public.hero_overrides where id = p_id;
  get diagnostics v_n = row_count;
  insert into public.admin_actions (admin_id, action, target, detail)
  values (auth.uid(), 'hero_override_remove', null, jsonb_build_object('id', p_id, 'rows', v_n));
  return jsonb_build_object('id', p_id, 'removed', v_n);
end $$;
revoke all on function public.admin_remove_hero_override(text) from public, anon;
grant execute on function public.admin_remove_hero_override(text) to authenticated;

-- ---------- 2. 單字英文顯示（可改拼字或大小寫，例如 internet → Internet） ----------
alter table public.word_overrides add column if not exists w_display text
  check (w_display is null or char_length(w_display) between 1 and 60);
comment on column public.word_overrides.w_display is '英文顯示文字（改大小寫／拼字）；比對、出題答案仍以 w 為準';

-- 單字覆寫寫入：以 w（小寫）為主鍵 upsert，回傳真正寫入的資料列；沒有權限直接報錯
create or replace function public.admin_save_word_override(p jsonb)
returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare
  v_w   text := lower(trim(coalesce(p->>'w', '')));
  v_row public.word_overrides;
begin
  if auth.uid() is null or not public.is_admin() then
    raise exception '沒有管理員權限' using errcode = '42501';
  end if;
  if v_w = '' or char_length(v_w) > 60 then
    raise exception '單字長度必須是 1～60';
  end if;

  insert into public.word_overrides as o (w, pos, zh, ex, exz, tags, disabled, w_display, updated_at)
  values (
    v_w,
    nullif(trim(p->>'pos'), ''), nullif(trim(p->>'zh'), ''), nullif(trim(p->>'ex'), ''), nullif(trim(p->>'exz'), ''),
    case when jsonb_typeof(p->'tags') = 'array' then array(select jsonb_array_elements_text(p->'tags')) else null end,
    coalesce((p->>'disabled')::boolean, false),
    nullif(trim(p->>'w_display'), ''),
    now()
  )
  on conflict (w) do update set
    pos        = excluded.pos,
    zh         = excluded.zh,
    ex         = excluded.ex,
    exz        = excluded.exz,
    tags       = excluded.tags,
    disabled   = excluded.disabled,
    w_display  = excluded.w_display,
    updated_at = now()
  returning * into v_row;

  if v_row.w is null then
    raise exception '沒有寫入任何資料（權限不足）';
  end if;

  insert into public.admin_actions (admin_id, action, target, detail)
  values (auth.uid(), 'word_override_save', null,
          jsonb_build_object('w', v_row.w, 'w_display', v_row.w_display, 'zh', v_row.zh, 'disabled', v_row.disabled));

  return to_jsonb(v_row);
end $$;
revoke all on function public.admin_save_word_override(jsonb) from public, anon;
grant execute on function public.admin_save_word_override(jsonb) to authenticated;

commit;

-- ============================================================
-- 驗收（登入管理員帳號後）：
--   select * from public.hero_overrides;
--   select w, w_display, zh, updated_at from public.word_overrides order by updated_at desc limit 10;
-- 一鍵下架 h12：select public.admin_set_hero_override('h12', false, true, '{}'::jsonb);
-- 一鍵上架 h12：select public.admin_set_hero_override('h12', true, false, '{}'::jsonb);
-- 改大小寫：   select public.admin_save_word_override('{"w":"internet","w_display":"Internet","zh":"網路"}'::jsonb);
-- ============================================================
