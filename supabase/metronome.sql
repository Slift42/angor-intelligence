-- Métronome de la collecte (v0.33) : la base Supabase relance elle-même le robot GitHub toutes les 30 minutes.
--
-- Pourquoi : la planification de GitHub (« schedule » dans collecte.yml) n'est pas garantie. Elle a sauté plus de 7 heures
-- dans la nuit du 30 novembre au 1er décembre 2026 (aucune collecte entre 0 h et 8 h). La planification GitHub reste en
-- place ; ce métronome la double. Deux demandes rapprochées ne lancent pas deux collectes en parallèle : collecte.yml a
-- un groupe de concurrence (une collecte à la fois, la suivante attend).
--
-- Prérequis (Supabase → Database → Extensions) : pg_cron et pg_net activés.
-- Jeton : le même que pour le bouton « Actualiser » (GUIDE_MISE_EN_LIGNE.md, partie J1 : jeton GitHub à grain fin,
-- dépôt angor-intelligence seulement, permission Actions : Read and write). Il est rangé dans le coffre de Supabase
-- (Vault), jamais dans ce fichier. Dans SQL Editor, une seule fois (remplacer les points par le jeton) :
--     select vault.create_secret('…', 'github_dispatch_token', 'Jeton GitHub du métronome de collecte');
-- Puis exécuter ce fichier. Relançable. Arrêt : select cron.unschedule('angor-metronome');
-- Contrôle : select * from cron.job_run_details order by start_time desc limit 5;
--            select status_code, created from net._http_response order by created desc limit 5;   (204 = collecte lancée)

create or replace function private.dispatch_collect() returns bigint
language plpgsql security definer set search_path = '' as $$
declare v_token text; v_id bigint;
begin
  select btrim(decrypted_secret, E' \t\r\n') into v_token from vault.decrypted_secrets where name = 'github_dispatch_token' limit 1;
  if v_token is null or length(v_token) < 20 then
    raise notice 'Métronome : jeton github_dispatch_token absent du coffre (Vault)';
    return null;
  end if;
  select net.http_post(
    url := 'https://api.github.com/repos/Slift42/angor-intelligence/actions/workflows/collecte.yml/dispatches',
    body := jsonb_build_object('ref', 'main'),
    headers := jsonb_build_object('Authorization', 'Bearer ' || v_token, 'Accept', 'application/vnd.github+json',
                                  'X-GitHub-Api-Version', '2022-11-28', 'User-Agent', 'angor-metronome',
                                  'Content-Type', 'application/json'),
    timeout_milliseconds := 10000) into v_id;
  return v_id;
end $$;
revoke execute on function private.dispatch_collect() from public, anon, authenticated;

do $$ begin
  if not exists (select 1 from pg_extension where extname = 'pg_cron') or not exists (select 1 from pg_extension where extname = 'pg_net') then
    raise notice 'Métronome non planifié : activez pg_cron et pg_net (Database → Extensions), puis relancez ce fichier';
    return;
  end if;
  perform cron.schedule('angor-metronome', '7,37 * * * *', 'select private.dispatch_collect()');   -- hh:07 et hh:37
  raise notice 'Métronome planifié : collecte demandée à chaque heure 07 et 37';
end $$;
