# Supabase Realtime design notes

Reviewed on 2026-12-16.

- Authorization for Broadcast and Presence is controlled with RLS policies on `realtime.messages`; private channels require `config: { private: true }` and private access requires disabling public access in Realtime settings.
- `realtime.messages` already has RLS enabled; do not issue `ALTER TABLE realtime.messages ENABLE ROW LEVEL SECURITY` in migration SQL.
- Postgres Changes on RLS-protected tables sends rows only to clients allowed to read them. DELETE events are not RLS-filtered, so avoid exposing sensitive data through DELETE subscriptions.
- Broadcast can send low-latency messages to connected clients; private channel setting and database broadcast privacy must match.

Sources:
- https://supabase.com/docs/guides/realtime/authorization
- https://supabase.com/docs/guides/realtime/broadcast
- https://supabase.com/docs/guides/realtime/postgres-changes
