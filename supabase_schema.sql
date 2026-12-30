-- Rotom Dex (+ Rotom TV) Supabase Schema
-- Einmalig im Supabase Dashboard unter "SQL Editor" -> "New query" ausführen.
--
-- Dieselbe Tabelle funktioniert für Rotom TV (`app_key = 'rotom_tv'`)
-- und Rotom Dex (`app_key = 'rotom_dex'`).

create table if not exists public.rotom_app_state (
    app_key text primary key,
    payload jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now()
);

create index if not exists idx_rotom_app_state_updated_at
    on public.rotom_app_state (updated_at desc);

-- RLS aktiv lassen und den geheimen "sb_secret_..." / "service_role"-Key
-- ausschließlich serverseitig in Streamlit Secrets / data/cloud_sync.json nutzen.
alter table public.rotom_app_state enable row level security;
