-- Hero English: cloud leaderboard + authenticated private Realtime Presence
-- Apply once in Supabase SQL Editor for project rhlgufsaeymadzdczmns.
-- Frontend deliberately contains no service-role key.

begin;

-- Public leaderboard storage. No email, uploaded photo, or game-save state is stored here.
create table if not exists public.hero_leaderboard (
  user_id uuid primary key references auth.users(id) on delete cascade,
  nickname text not null check (char_length(nickname) between 1 and 12),
  avatar_key text not null default 'a0'
    check (avatar_key ~ '^(a0|av[0-9]{1,2}|ahh[0-9]{1,2})$'),
  score bigint not null default 0 check (score >= 0),
  updated_at timestamptz not null default now()
);

alter table public.hero_leaderboard enable row level security;
revoke all on public.hero_leaderboard from anon, authenticated;
grant insert, update, delete on public.hero_leaderboard to authenticated;
grant select on public.hero_leaderboard to authenticated;

drop policy if exists "leaderboard owner reads own row" on public.hero_leaderboard;
create policy "leaderboard owner reads own row"
  on public.hero_leaderboard for select to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists "leaderboard owner inserts own row" on public.hero_leaderboard;
create policy "leaderboard owner inserts own row"
  on public.hero_leaderboard for insert to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists "leaderboard owner updates own row" on public.hero_leaderboard;
create policy "leaderboard owner updates own row"
  on public.hero_leaderboard for update to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "leaderboard owner deletes own row" on public.hero_leaderboard;
create policy "leaderboard owner deletes own row"
  on public.hero_leaderboard for delete to authenticated
  using (user_id = (select auth.uid()));

create index if not exists hero_leaderboard_score_idx
  on public.hero_leaderboard (score desc, updated_at asc);

-- A deliberately narrow public view: UUID/user_id and updated_at are not returned.
-- The view is read-only to clients; writes must go through owner-scoped RLS on the table.
create or replace view public.hero_leaderboard_public
  with (security_barrier = true) as
  select nickname, avatar_key, score
  from public.hero_leaderboard;

revoke all on public.hero_leaderboard_public from public, anon, authenticated;
grant select on public.hero_leaderboard_public to anon, authenticated;

-- Keep the existing user's own-save Realtime notification working. This does not
-- alter game_saves data, grants, or RLS; it only adds the existing table to publication.
do $$
begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime')
     and to_regclass('public.game_saves') is not null
     and not exists (
       select 1 from pg_publication_tables
       where pubname = 'supabase_realtime'
         and schemaname = 'public' and tablename = 'game_saves'
     ) then
    execute 'alter publication supabase_realtime add table public.game_saves';
  end if;
end $$;

-- Private Realtime Presence authorization. Topics are not shared publicly; clients must
-- use config.private=true and authenticate with a Supabase Auth session.
-- The broad topic prefix permits authenticated users to join a known match room; this is
-- sufficient for casual play, but is not a server-authoritative anti-cheat boundary.
drop policy if exists "hero english authenticated battle topic read" on realtime.messages;
create policy "hero english authenticated battle topic read"
  on realtime.messages for select to authenticated
  using (
    (select auth.uid()) is not null
    and (
      realtime.topic() = 'hero-english:matchmaking'
      or realtime.topic() like 'hero-english:battle:%'
    )
  );

drop policy if exists "hero english authenticated battle topic write" on realtime.messages;
create policy "hero english authenticated battle topic write"
  on realtime.messages for insert to authenticated
  with check (
    (select auth.uid()) is not null
    and (
      realtime.topic() = 'hero-english:matchmaking'
      or realtime.topic() like 'hero-english:battle:%'
    )
  );

commit;

-- Dashboard follow-up (required): Database > Replication / Realtime settings:
-- turn OFF "Allow public access" / require private channels. The game uses private channels.
-- Existing game_saves RLS and permissions are intentionally not changed by this script.
