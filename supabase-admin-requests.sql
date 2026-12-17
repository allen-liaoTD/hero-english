-- ============================================================
-- 勇士學英文 v2.10 增量 SQL：一般玩家的「單字修改」送審核
-- 貼到 Supabase → SQL Editor → Run（可重複執行，不會清資料）
-- 前提：已先執行過 supabase-admin.sql（admins / word_overrides / is_admin）
-- ============================================================

-- ---------- 0. 修正：讓訪客也能執行 is_admin()（只回傳 true/false，不含個資）----------
-- 沒有這行，遊戲端（未登入）讀公告／單字覆寫會被 Supabase 擋成 401
grant execute on function public.is_admin() to anon;

-- ---------- 1. 待審核單字修改 ----------
create table if not exists public.word_override_requests (
  id          bigint generated always as identity primary key,
  w           text not null check (char_length(w) between 1 and 60),
  pos         text check (pos is null or char_length(pos) <= 20),
  zh          text check (zh  is null or char_length(zh)  <= 60),
  ex          text check (ex  is null or char_length(ex)  <= 300),
  exz         text check (exz is null or char_length(exz) <= 200),
  tags        text[],
  disabled    boolean,
  lv          integer check (lv is null or lv between 0 and 4),
  user_id     uuid default auth.uid(),
  status      text not null default 'pending' check (status in ('pending','approved','rejected')),
  created_at  timestamptz not null default now(),
  reviewed_at timestamptz,
  reviewed_by uuid
);
create index if not exists wor_status_idx on public.word_override_requests (status, created_at desc);

alter table public.word_override_requests enable row level security;
revoke all on public.word_override_requests from anon, authenticated;
grant select, insert, update, delete on public.word_override_requests to authenticated;
grant insert on public.word_override_requests to anon;

-- 任何人（含訪客）都可以送一筆「待審核」，但只能送 pending，不能自己核准
drop policy if exists "wor insert" on public.word_override_requests;
create policy "wor insert" on public.word_override_requests for insert to anon, authenticated
  with check (status = 'pending' and reviewed_at is null and reviewed_by is null);
-- 自己看自己的申請；管理員看全部
drop policy if exists "wor read" on public.word_override_requests;
create policy "wor read" on public.word_override_requests for select to authenticated
  using (user_id = auth.uid() or public.is_admin());
-- 只有管理員能改狀態／刪除（核准請用下方 RPC，會同時寫入正式覆寫）
drop policy if exists "wor admin update" on public.word_override_requests;
create policy "wor admin update" on public.word_override_requests for update to authenticated
  using (public.is_admin()) with check (public.is_admin());
drop policy if exists "wor admin delete" on public.word_override_requests;
create policy "wor admin delete" on public.word_override_requests for delete to authenticated
  using (public.is_admin());

-- ---------- 2. 審核 RPC：核准＝寫入正式 word_overrides 並標記 approved；退回＝只標記 rejected ----------
create or replace function public.admin_review_word_request(p_id bigint, p_approve boolean)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  r public.word_override_requests;
begin
  if not public.is_admin() then
    raise exception '沒有管理員權限';
  end if;

  select * into r from public.word_override_requests where id = p_id for update;
  if not found then
    raise exception '找不到這筆申請';
  end if;
  if r.status <> 'pending' then
    return jsonb_build_object('status', r.status, 'msg', '這筆已經處理過了');
  end if;

  if p_approve then
    insert into public.word_overrides as o (w, pos, zh, ex, exz, tags, disabled, updated_at)
    values (
      lower(r.w),
      r.pos, r.zh, r.ex, r.exz, r.tags,
      coalesce(r.disabled, false),
      now()
    )
    -- 只蓋有提供的欄位，沒提供的保留原本覆寫
    on conflict (w) do update set
      pos        = coalesce(r.pos, o.pos),
      zh         = coalesce(r.zh, o.zh),
      ex         = coalesce(r.ex, o.ex),
      exz        = coalesce(r.exz, o.exz),
      tags       = coalesce(r.tags, o.tags),
      disabled   = coalesce(r.disabled, o.disabled),
      updated_at = now();
  end if;

  update public.word_override_requests
     set status = case when p_approve then 'approved' else 'rejected' end,
         reviewed_at = now(),
         reviewed_by = auth.uid()
   where id = p_id;

  insert into public.admin_actions (admin_id, action, target, detail)
  values (auth.uid(), case when p_approve then 'word_override_approve' else 'word_override_reject' end,
          r.user_id, jsonb_build_object('w', r.w, 'zh', r.zh, 'request_id', r.id));

  return jsonb_build_object('status', case when p_approve then 'approved' else 'rejected' end, 'w', r.w);
end;
$$;

revoke all on function public.admin_review_word_request(bigint, boolean) from public, anon;
grant execute on function public.admin_review_word_request(bigint, boolean) to authenticated;

-- 檢查：select status, count(*) from public.word_override_requests group by 1;
