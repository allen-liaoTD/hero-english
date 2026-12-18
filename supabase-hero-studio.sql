-- 勇士學英文 v2.13：角色編輯器雲端同步
-- 操作：Supabase → SQL Editor → 貼上本檔全部內容 → Run（可重複執行，不會清掉資料）。
-- 只有 public.admins 白名單裡的管理員能讀寫；其他帳號與訪客一律讀不到。
-- 前提：已執行過 supabase-admin.sql（裡面有 public.admins 與 public.is_admin()）。

create table if not exists public.hero_studio (
  id         text primary key,
  data       jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id) on delete set null
);

comment on table public.hero_studio is '勇士學英文 角色編輯器雲端存檔（id=main 為最新一份）';

alter table public.hero_studio enable row level security;

grant select, insert, update, delete on public.hero_studio to authenticated;
revoke all on public.hero_studio from anon;
grant execute on function public.is_admin() to authenticated;

drop policy if exists "hero_studio admin read" on public.hero_studio;
create policy "hero_studio admin read" on public.hero_studio for select to authenticated
  using (public.is_admin());

drop policy if exists "hero_studio admin insert" on public.hero_studio;
create policy "hero_studio admin insert" on public.hero_studio for insert to authenticated
  with check (public.is_admin());

drop policy if exists "hero_studio admin update" on public.hero_studio;
create policy "hero_studio admin update" on public.hero_studio for update to authenticated
  using (public.is_admin()) with check (public.is_admin());

drop policy if exists "hero_studio admin delete" on public.hero_studio;
create policy "hero_studio admin delete" on public.hero_studio for delete to authenticated
  using (public.is_admin());

-- 驗收（登入作者帳號後應能看到 id=main 那一列；一般帳號應為空）：
-- select id, updated_at, updated_by, jsonb_array_length(data->'heroes') as heroes from public.hero_studio;
