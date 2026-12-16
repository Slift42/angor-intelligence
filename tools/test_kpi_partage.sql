-- Essai du partage des « KPI alertes » (v0.91) sur un PostgreSQL local, après la base de test de doc/TESTS.md :
--   psql -d angor_test -f tools/supabase_stub.sql -f supabase/schema.sql -f supabase/coordination.sql -f tools/test_kpi_partage.sql
-- Attendu : le lecteur ne peut pas créer de lien ; la page publique ne voit ni titre, ni commentaire, ni preuve, ni essai ;
-- un jeton court est refusé ; anon ne lit pas la table ; après révocation, plus rien.
\set ON_ERROR_STOP 1
insert into auth.users (id, email) values ('11111111-1111-1111-1111-111111111111', 'a@x.fr'), ('22222222-2222-2222-2222-222222222222', 'b@x.fr') on conflict do nothing;
update public.profiles set status = 'approved' where id in ('11111111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222');
insert into public.profiles (id, email, status) select '11111111-1111-1111-1111-111111111111', 'a@x.fr', 'approved' where not exists (select 1 from public.profiles where id = '11111111-1111-1111-1111-111111111111');
insert into public.profiles (id, email, status) select '22222222-2222-2222-2222-222222222222', 'b@x.fr', 'approved' where not exists (select 1 from public.profiles where id = '22222222-2222-2222-2222-222222222222');
insert into public.ops_orgs (id, name) values ('aaaaaaaa-0000-0000-0000-000000000001', 'Centre test');
insert into public.ops_members (org_id, user_id, ops_role) values ('aaaaaaaa-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', 'ops_admin'),
  ('aaaaaaaa-0000-0000-0000-000000000001', '22222222-2222-2222-2222-222222222222', 'viewer');
insert into public.ops_desks (id, org_id, code, name) values ('dddddddd-0000-0000-0000-000000000001', 'aaaaaaaa-0000-0000-0000-000000000001', 'HAB', 'Habitation');
insert into public.ops_patterns (org_id, code, name) values ('aaaaaaaa-0000-0000-0000-000000000001', 'TEMPETE', 'Tempête');
insert into public.ops_signals (id, org_id, source, title, nature, status, evidence) values
 ('55555555-0000-0000-0000-000000000001', 'aaaaaaaa-0000-0000-0000-000000000001', 'Anticipation · TEMPETE', 'Pic attendu secret', 'prevision', 'qualified',
  '{"pattern": "TEMPETE", "impacts": [{"desk": "HAB", "uplift": 40, "desk_name": "Habitation"}], "outcome": {"verdict": "confirme", "lead_h": 12, "facts": {"status": "confirme", "proofs": [{"title": "x"}]}}}'),
 ('55555555-0000-0000-0000-000000000002', 'aaaaaaaa-0000-0000-0000-000000000001', 'Essai Angor', 'ESSAI', 'fait', 'ignored', null);
insert into public.ops_signal_feedback (org_id, signal_id, desk_id, token_hash, verdict, impact, comment) values
 ('aaaaaaaa-0000-0000-0000-000000000001', '55555555-0000-0000-0000-000000000001', null, 'h1', 'acted', 'high', 'commentaire privé'),
 ('aaaaaaaa-0000-0000-0000-000000000001', '55555555-0000-0000-0000-000000000002', null, 'h2', 'known', null, null);
-- lecteur : refusé
set role authenticated; select set_config('request.jwt.claim.sub', '22222222-2222-2222-2222-222222222222', false);
do $$ begin perform public.ops_kpi_share_create('aaaaaaaa-0000-0000-0000-000000000001', 'Direction'); raise exception 'le lecteur a pu créer'; exception when others then if sqlerrm <> 'droits insuffisants' then raise; end if; end $$;
-- administrateur des opérations : créé
select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', false);
select public.ops_kpi_share_create('aaaaaaaa-0000-0000-0000-000000000001', 'Direction') as tok \gset
select count(*) as visibles from public.ops_kpi_shares;
reset role;
set role anon; select set_config('request.jwt.claim.sub', '', false);
select public.ops_kpi_public(:'tok', 90) as pub \gset
select :'pub'::jsonb ->> 'org' as org, jsonb_array_length(:'pub'::jsonb -> 'sigs') as sigs, jsonb_array_length(:'pub'::jsonb -> 'fb') as fb,
       position('secret' in :'pub') = 0 and position('privé' in :'pub') = 0 and position('proofs' in :'pub') = 0 as rien_de_prive;
select public.ops_kpi_public('court', 90) is null as jeton_court_refuse;
do $$ begin perform * from public.ops_kpi_shares; raise exception 'anon lit la table'; exception when insufficient_privilege then null; end $$;
reset role;
set role authenticated; select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', false);
select public.ops_kpi_share_revoke((select id from public.ops_kpi_shares limit 1)) as revoque;
reset role; set role anon;
select public.ops_kpi_public(:'tok', 90) is null as apres_revocation_null;
reset role;
select views from public.ops_kpi_shares;
