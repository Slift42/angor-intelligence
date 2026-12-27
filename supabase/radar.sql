-- Rapport hebdomadaire (Radar santé et sûreté) demandé depuis l'onglet « Analyste IA » – v0.211.
-- À exécuter APRÈS supabase/schema.sql. Relançable sans perte de données.
--
-- La page (administrateurs) écrit une demande dans radar_editions ; le robot « Radar » (.github/workflows/radar.yml, clé
-- secrète SUPABASE_SERVICE_KEY) la prend, écrit l'édition, dépose les fichiers dans le compartiment privé « angor-radar »,
-- l'envoie si des destinataires sont indiqués, puis note le résultat. radar_settings : une seule ligne, l'envoi automatique.
-- RGPD : les adresses ne vivent que dans ces deux tables, lisibles des seuls administrateurs ; le robot efface celles d'une
-- édition dès qu'elle est partie et ne garde que leur nombre.

create table if not exists public.radar_settings (
  id          int primary key default 1 check (id = 1),
  auto        boolean not null default false,                       -- envoi automatique : non par défaut
  recipients  text not null default '' check (length(recipients) <= 8000),
  options     jsonb not null default '{}'::jsonb check (pg_column_size(options) <= 8000),
  monthly_usd numeric not null default 10 check (monthly_usd between 0 and 500),   -- plafond de dépense par mois
  updated_at  timestamptz not null default now(),
  updated_by  uuid default auth.uid()
);

create table if not exists public.radar_editions (
  id          uuid primary key default gen_random_uuid(),
  created_at  timestamptz not null default now(),
  created_by  uuid default auth.uid(),
  origin      text not null default 'manual' check (origin in ('manual', 'auto')),
  auto_key    text unique,                                          -- une seule édition automatique par période
  status      text not null default 'queued' check (status in ('queued', 'writing', 'ready', 'to_send', 'sent', 'failed')),
  options     jsonb not null check (pg_column_size(options) <= 8000),
  series      text,                                                 -- mêmes réglages : suivi d'une édition à l'autre
  recipients  text check (length(recipients) <= 8000),              -- effacées dès l'envoi
  period_from date,
  period_to   date,
  started_at  timestamptz,
  done_at     timestamptz,
  sent_at     timestamptz,
  sent_count  int,
  cost_usd    numeric not null default 0,
  counts      jsonb,                                                -- fiches par couleur, régions, lacunes
  files       jsonb,                                                -- {pdf, docx, journal} : chemins dans « angor-radar »
  note        text check (length(note) <= 500)                      -- motif d'un échec ou d'un envoi retenu
);
create index if not exists radar_editions_recent on public.radar_editions (created_at desc);

alter table public.radar_settings enable row level security;
alter table public.radar_editions enable row level security;
revoke all on public.radar_settings, public.radar_editions from anon;
grant select, insert, update, delete on public.radar_settings, public.radar_editions to authenticated;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'service_role') then      -- le robot
    grant select, insert, update, delete on public.radar_settings, public.radar_editions to service_role;
  end if;
end $$;
drop policy if exists radar_settings_admin on public.radar_settings;
create policy radar_settings_admin on public.radar_settings for all to authenticated
  using (private.is_admin()) with check (private.is_admin());
drop policy if exists radar_editions_admin on public.radar_editions;
create policy radar_editions_admin on public.radar_editions for all to authenticated
  using (private.is_admin()) with check (private.is_admin());

-- fichiers des éditions : lecture par les administrateurs (l'écriture reste au robot seul)
do $do$
begin
  if to_regclass('storage.objects') is null then
    raise notice 'Stockage Supabase absent (base de test) : règle de lecture non créée';
    return;
  end if;
  insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types) values
    ('angor-radar', 'angor-radar', false, 52428800, null) on conflict (id) do update set public = false;
  execute 'drop policy if exists angor_radar_read on storage.objects';
  execute $p$create policy angor_radar_read on storage.objects for select to authenticated
    using (bucket_id = 'angor-radar' and private.is_admin())$p$;
end $do$;
