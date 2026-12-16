-- Essai des droits de la table analyst_verdicts (v0.92) sur un PostgreSQL local (voir doc/TESTS.md) :
--   psql -d angor_test -f tools/supabase_stub.sql -f supabase/schema.sql -f supabase/coordination.sql -f tools/test_analyste.sql
-- Attendu : l administrateur écrit et lit ; un compte non administrateur ne voit rien et ne peut pas écrire ; anon non plus.
\set ON_ERROR_STOP 1
insert into auth.users (id, email) values ('11111111-1111-1111-1111-111111111111', 'a@x.fr'), ('22222222-2222-2222-2222-222222222222', 'b@x.fr') on conflict do nothing;
insert into public.profiles (id, email, status, role) values ('11111111-1111-1111-1111-111111111111', 'a@x.fr', 'approved', 'admin'), ('22222222-2222-2222-2222-222222222222', 'b@x.fr', 'approved', 'user')
  on conflict (id) do update set status = excluded.status, role = excluded.role;
set role authenticated; select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', false);
insert into public.analyst_verdicts (event_id, status, note) values ('ev-1', 'verified', 'ok') on conflict (event_id) do update set status = excluded.status;
insert into public.analyst_verdicts (event_id, status, severity, category) values ('ev-1', 'corrected', 3, 'unrest') on conflict (event_id) do update set status = excluded.status, severity = excluded.severity;
select count(*) as admin_voit from public.analyst_verdicts;
select set_config('request.jwt.claim.sub', '22222222-2222-2222-2222-222222222222', false);
select count(*) as non_admin_voit from public.analyst_verdicts;
do $$ begin insert into public.analyst_verdicts (event_id, status) values ('ev-2', 'false'); raise exception 'un non-admin a écrit'; exception when insufficient_privilege then null; end $$;
reset role; set role anon;
do $$ begin perform * from public.analyst_verdicts; raise exception 'anon lit'; exception when insufficient_privilege then null; end $$;
reset role; select event_id, status, severity from public.analyst_verdicts;
