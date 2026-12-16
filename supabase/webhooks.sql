-- =====================================================================================================
-- Angor Intelligence – Teams, Slack, webhook (v0.83) : où le robot poste les alertes et la synthèse d'un compte
-- À exécuter APRÈS schema.sql : Supabase → SQL Editor → New query → coller tout ce fichier → Run.
-- Relançable sans risque : ne supprime aucune donnée.
--
-- L'adresse d'un webhook est un secret : qui la connaît peut écrire dans le canal. Donc :
--   * l'utilisateur l'écrit, la remplace ou la supprime, mais ne peut pas la relire (colonne « url » non lisible par
--     l'API ; la page n'affiche que le domaine, colonne « host ») ;
--   * l'administrateur ne voit pas les canaux des autres comptes ;
--   * seul le robot (clé de service) lit l'adresse ; il écrit l'état du dernier envoi (last_ok_at, last_error).
-- Un canal par compte, réservé aux comptes validés ; supprimé avec le compte.
-- =====================================================================================================
create table if not exists public.webhooks (
  user_id    uuid primary key default auth.uid() references public.profiles (id) on delete cascade,
  kind       text not null,
  url        text not null,
  host       text generated always as (lower(substring(url from '^https://([^/:?]+)'))) stored,
  alerts     boolean not null default true,        -- événements graves près des sites du compte
  brief      text not null default 'off',          -- « Mon briefing » dans le canal
  last_ok_at timestamptz,                          -- écrit par le robot
  last_error text,                                 -- écrit par le robot : code court, jamais l'adresse
  created_at timestamptz not null default now()
);
alter table public.webhooks drop constraint if exists webhooks_brief_check;
alter table public.webhooks add constraint webhooks_brief_check check (brief in ('off', 'daily', 'weekly'));
-- même contrôle que docs/compte.js et veille/webhooks.py (qui vérifie en plus que la machine est publique)
alter table public.webhooks drop constraint if exists webhooks_url_check;
alter table public.webhooks add constraint webhooks_url_check check (length(url) <= 1000 and case kind
  when 'slack'   then url ~* '^https://hooks\.slack(-gov)?\.com/[^[:space:]]+$'
  when 'teams'   then url ~* '^https://([a-z0-9-]+\.)+(api\.powerplatform|logic\.azure)\.com(:443)?/[^[:space:]]+$'
  when 'generic' then url ~* '^https://[a-z0-9-]+(\.[a-z0-9-]+)+(:443)?([/?][^[:space:]]*)?$'
  else false end);

-- nouvelle adresse : l'état de l'ancienne ne s'affiche plus
create or replace function private.webhooks_reset() returns trigger language plpgsql set search_path = '' as $$
begin
  if new.url is distinct from old.url then new.last_ok_at := null; new.last_error := null; end if;
  return new;
end $$;
revoke execute on function private.webhooks_reset() from public, anon, authenticated;
drop trigger if exists webhooks_reset on public.webhooks;
create trigger webhooks_reset before update on public.webhooks for each row execute function private.webhooks_reset();

alter table public.webhooks enable row level security;
revoke all on public.webhooks from anon, authenticated;
grant select (user_id, kind, host, alerts, brief, last_ok_at, last_error, created_at) on public.webhooks to authenticated;
grant insert (kind, url, alerts, brief), update (kind, url, alerts, brief), delete on public.webhooks to authenticated;
grant select, update on public.webhooks to service_role;
drop policy if exists webhooks_select on public.webhooks;
create policy webhooks_select on public.webhooks for select to authenticated using (user_id = auth.uid());
drop policy if exists webhooks_insert on public.webhooks;
create policy webhooks_insert on public.webhooks for insert to authenticated
  with check (user_id = auth.uid() and private.is_approved());
drop policy if exists webhooks_update on public.webhooks;
create policy webhooks_update on public.webhooks for update to authenticated using (user_id = auth.uid())
  with check (user_id = auth.uid() and private.is_approved());
drop policy if exists webhooks_delete on public.webhooks;
create policy webhooks_delete on public.webhooks for delete to authenticated using (user_id = auth.uid());
