-- Angor Coordination (lot 1) : coordination des perturbations d'un centre d'assistance – v0.33.
-- À exécuter APRÈS supabase/schema.sql (profils, private.is_admin…). Relançable sans perte de données.
--
-- Modèle (présentation « Résilience opérationnelle », générique et paramétrable) :
--   états A Normal · B Surveillance · C Perturbation · D Incident · E Crise ; dimension demande / capacité / combinée ;
--   cycle en 5 étapes (détecter et qualifier, répondre, communiquer, suivre, clore) ; matrice RACI par état.
--
-- Deux espaces :
--   back-office des opérations (rôle d'organisation « ops_admin ») : membres et rôles, plateaux et seuils, familles,
--     catalogue de leviers, RACI, numérotation des dossiers ;
--   front des opérations (coordinator, supervisor, agent, viewer) : signaux, dossiers, leviers, journal, fil, KPI.
-- Droits (fonctions private.ops_*) :
--   viewer : lit tout ce qui concerne son organisation ;
--   agent : + écrit dans le fil de discussion ;
--   supervisor : + crée et qualifie des signaux, ouvre des dossiers jusqu'à D, coche les étapes, propose/active des leviers ;
--   coordinator : + escalade jusqu'à E (crise), clôt un dossier ;
--   ops_admin : + paramétrage et membres (back-office) ;
--   administrateur Angor (private.is_admin) : crée les organisations, intervient partout.
-- Le journal (ops_case_events) est en ajout seul : toute décision passe par une fonction qui l'écrit dans la même
-- transaction (ops_open_case, ops_set_state, ops_set_lever, ops_set_step, ops_close_case).
-- RGPD : aucune donnée de client final ; les messages ne contiennent que des informations opérationnelles (rappel affiché
-- dans l'interface) ; les KPI sont agrégés par plateau et par tranche horaire, jamais par agent.

-- ------------------------------------------------------------------ organisations et membres (back-office)
create table if not exists public.ops_orgs (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  case_prefix text not null default 'PERT' check (case_prefix ~ '^[A-Z]{2,8}$'),
  case_seq    int  not null default 0,
  settings    jsonb not null default '{}'::jsonb,   -- libellés des états, familles, rappel RGPD du fil…
  created_at  timestamptz not null default now()
);
create table if not exists public.ops_members (
  org_id     uuid not null references public.ops_orgs (id) on delete cascade,
  user_id    uuid not null references auth.users (id) on delete cascade,
  ops_role   text not null default 'viewer' check (ops_role in ('ops_admin', 'coordinator', 'supervisor', 'agent', 'viewer')),
  function   text,                                  -- fonction affichée et utilisée par la RACI (« Superviseur Habitation »)
  desk_ids   uuid[] not null default '{}',          -- plateaux suivis (vide = tous)
  created_at timestamptz not null default now(),
  primary key (org_id, user_id)
);
create table if not exists public.ops_desks (          -- plateaux : habitation, dépannage automobile, travel…
  id         uuid primary key default gen_random_uuid(),
  org_id     uuid not null references public.ops_orgs (id) on delete cascade,
  code       text not null,
  name       text not null,
  base_capacity numeric,                             -- appels traités par demi-heure en régime normal
  thresholds jsonb not null default '{"answer_rate_min": 80, "avg_wait_max_s": 120, "abandon_max": 8}'::jsonb,
  active     boolean not null default true,
  unique (org_id, code)
);
create table if not exists public.ops_lever_catalog (
  id            uuid primary key default gen_random_uuid(),
  org_id        uuid not null references public.ops_orgs (id) on delete cascade,
  code          text not null,
  name          text not null,
  capacity_gain numeric,                             -- gain de capacité attendu (appels par demi-heure), indicatif
  owner_function text,                               -- fonction qui active habituellement ce levier
  min_state     text not null default 'C' check (min_state in ('B', 'C', 'D', 'E')),
  unique (org_id, code)
);
create table if not exists public.ops_raci (
  org_id   uuid not null references public.ops_orgs (id) on delete cascade,
  state    text not null check (state in ('B', 'C', 'D', 'E')),
  step     int  not null check (step between 1 and 5),
  r text, a text, c text, i text,                    -- fonctions (texte libre, paramétrable)
  primary key (org_id, state, step)
);

-- ------------------------------------------------------------------ signaux et dossiers (front des opérations)
create table if not exists public.ops_signals (
  id          uuid primary key default gen_random_uuid(),
  org_id      uuid not null references public.ops_orgs (id) on delete cascade,
  created_at  timestamptz not null default now(),
  created_by  uuid default auth.uid(),
  source      text not null,                         -- « Vigicrues », « Angor · presse », « Indicateur interne »…
  angor_event text,                                  -- identifiant de l'événement Angor d'origine, le cas échéant
  title       text not null check (length(title) between 3 and 300),
  place       text,
  lat double precision, lon double precision,
  desk_id     uuid references public.ops_desks (id) on delete set null,
  dimension   text check (dimension in ('demande', 'capacite', 'combinee')),
  family      text,
  status      text not null default 'new' check (status in ('new', 'watch', 'qualified', 'ignored')),
  case_id     uuid
);
create table if not exists public.ops_cases (
  id          uuid primary key default gen_random_uuid(),
  org_id      uuid not null references public.ops_orgs (id) on delete cascade,
  ref         text not null,
  title       text not null,
  state       text not null check (state in ('A', 'B', 'C', 'D', 'E')),
  dimension   text check (dimension in ('demande', 'capacite', 'combinee')),
  family      text,
  desk_ids    uuid[] not null default '{}',
  perimeter   text,
  owner_function text,
  owner_user  uuid,
  steps       jsonb not null default '{}'::jsonb,    -- {"1": [true,true,false], …}
  opened_at   timestamptz not null default now(),
  closed_at   timestamptz,
  unique (org_id, ref)
);
create table if not exists public.ops_case_events (    -- journal des décisions, en ajout seul
  id       bigserial primary key,
  case_id  uuid not null references public.ops_cases (id) on delete cascade,
  at       timestamptz not null default now(),
  actor    uuid default auth.uid(),
  kind     text not null check (kind in ('created', 'state', 'lever', 'step', 'closed', 'note')),
  text     text not null,
  payload  jsonb not null default '{}'::jsonb
);
create table if not exists public.ops_case_levers (
  case_id   uuid not null references public.ops_cases (id) on delete cascade,
  lever_id  uuid not null references public.ops_lever_catalog (id) on delete cascade,
  status    text not null check (status in ('proposed', 'active', 'released')),
  owner_function text,
  updated_at timestamptz not null default now(),
  updated_by uuid default auth.uid(),
  primary key (case_id, lever_id)
);
create table if not exists public.ops_messages (       -- fil de coordination (temps réel)
  id        bigserial primary key,
  case_id   uuid not null references public.ops_cases (id) on delete cascade,
  at        timestamptz not null default now(),
  author    uuid default auth.uid(),
  author_label text,                                  -- fonction au moment du message (posée par le serveur)
  system    boolean not null default false,
  body      text not null check (length(body) between 1 and 2000)
);
create table if not exists public.ops_kpi_points (     -- indicateurs agrégés par plateau et par tranche
  org_id    uuid not null references public.ops_orgs (id) on delete cascade,
  desk_id   uuid not null references public.ops_desks (id) on delete cascade,
  at        timestamptz not null,                     -- début de la tranche (30 min)
  incoming  int, handled int, capacity int,
  answer_rate numeric, avg_wait_s int, abandon_rate numeric, backlog int,
  source    text,                                     -- « import CSV », « ACD », « saisie »
  primary key (desk_id, at)
);
create index if not exists ops_signals_org on public.ops_signals (org_id, created_at desc);
-- anticipation (lot 6) : un signal est un fait (déjà survenu) ou une prévision (pourrait arriver), avec sa date attendue
alter table public.ops_signals add column if not exists nature text not null default 'fait' check (nature in ('fait', 'prevision'));
alter table public.ops_signals add column if not exists expected_at timestamptz;   -- début attendu (prévision)
alter table public.ops_signals add column if not exists evidence jsonb;            -- indices d'un faisceau (signal d'anticipation)
-- faisceaux d'indicateurs faibles : scénarios de pic d'activité (tempête, crue, grève…), paramétrés par le back-office
create table if not exists public.ops_patterns (
  id         uuid primary key default gen_random_uuid(),
  org_id     uuid not null references public.ops_orgs (id) on delete cascade,
  code       text not null,
  name       text not null,
  family     text,                                   -- même libellé que la famille des dossiers : sert à l'apprentissage
  active     boolean not null default true,
  window_h   int not null default 48 check (window_h between 6 and 336),   -- horizon d'anticipation
  threshold  numeric not null default 4 check (threshold > 0),           -- poids cumulé qui déclenche la pré-alerte
  indicators jsonb not null default '[]'::jsonb,     -- [{label, source, kind, categories, words, min_severity, scope, desk, weight}]
  impacts    jsonb not null default '{}'::jsonb,     -- hausse attendue par plateau, en % : {"HAB": 60, "AUTO": 30}
  updated_at timestamptz not null default now(),
  unique (org_id, code)
);
-- effet du scénario : hausse de la demande (impacts = hausse en %) ou baisse de nos moyens (impacts = baisse de capacité en %)
alter table public.ops_patterns add column if not exists effect text not null default 'demande' check (effect in ('demande', 'capacite'));
-- un événement Angor ne devient qu'une fois un signal dans une organisation (lot 2)
create unique index if not exists ops_signals_angor on public.ops_signals (org_id, angor_event) where angor_event is not null;
create index if not exists ops_cases_org on public.ops_cases (org_id, state) where closed_at is null;
create index if not exists ops_events_case on public.ops_case_events (case_id, at);
create index if not exists ops_messages_case on public.ops_messages (case_id, at);
create index if not exists ops_kpi_desk on public.ops_kpi_points (org_id, desk_id, at desc);

-- ------------------------------------------------------------------ droits
create or replace function private.ops_rank(p_org uuid) returns int
language sql stable security definer set search_path = '' as $$
  select case when private.is_admin() then 5 else coalesce((select case m.ops_role
    when 'ops_admin' then 5 when 'coordinator' then 4 when 'supervisor' then 3 when 'agent' then 2 else 1 end
    from public.ops_members m join public.profiles p on p.id = m.user_id
    where m.org_id = p_org and m.user_id = auth.uid() and p.status = 'approved'), 0) end
$$;
create or replace function private.ops_case_org(p_case uuid) returns uuid
language sql stable security definer set search_path = '' as $$ select org_id from public.ops_cases where id = p_case $$;
create or replace function private.ops_label(p_org uuid) returns text
language sql stable security definer set search_path = '' as $$
  select coalesce(nullif(m.function, ''), nullif(p.full_name, ''), p.email)
    from public.profiles p left join public.ops_members m on m.user_id = p.id and m.org_id = p_org where p.id = auth.uid()
$$;
revoke execute on function private.ops_rank(uuid), private.ops_case_org(uuid), private.ops_label(uuid) from public, anon;
grant execute on function private.ops_rank(uuid), private.ops_case_org(uuid), private.ops_label(uuid) to authenticated;

do $$ declare t text; begin
  foreach t in array array['ops_orgs','ops_members','ops_desks','ops_lever_catalog','ops_raci','ops_signals','ops_cases',
                           'ops_case_events','ops_case_levers','ops_messages','ops_kpi_points','ops_patterns'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from anon', t);
    execute format('grant select on public.%I to authenticated', t);
  end loop;
end $$;
grant insert, update, delete on public.ops_orgs, public.ops_members, public.ops_desks, public.ops_lever_catalog,
  public.ops_raci, public.ops_kpi_points, public.ops_patterns to authenticated;
grant insert, update on public.ops_signals to authenticated;
grant insert on public.ops_messages to authenticated;
grant usage on sequence public.ops_messages_id_seq to authenticated;
-- dossiers, journal et leviers : jamais d'écriture directe, uniquement par les fonctions ci-dessous

drop policy if exists ops_orgs_read on public.ops_orgs;
create policy ops_orgs_read on public.ops_orgs for select to authenticated using (private.ops_rank(id) >= 1);
drop policy if exists ops_orgs_admin on public.ops_orgs;
create policy ops_orgs_admin on public.ops_orgs for all to authenticated using (private.is_admin()) with check (private.is_admin());
drop policy if exists ops_orgs_update on public.ops_orgs;
create policy ops_orgs_update on public.ops_orgs for update to authenticated using (private.ops_rank(id) >= 5)
  with check (private.ops_rank(id) >= 5);

do $$ declare t text; begin   -- paramétrage : lu par tous les membres, écrit par le back-office
  foreach t in array array['ops_members','ops_desks','ops_lever_catalog','ops_raci','ops_patterns'] loop
    execute format('drop policy if exists %I on public.%I', t || '_read', t);
    execute format('create policy %I on public.%I for select to authenticated using (private.ops_rank(org_id) >= 1)', t || '_read', t);
    execute format('drop policy if exists %I on public.%I', t || '_write', t);
    execute format('create policy %I on public.%I for all to authenticated using (private.ops_rank(org_id) >= 5) '
                   'with check (private.ops_rank(org_id) >= 5)', t || '_write', t);
  end loop;
end $$;
-- un membre voit sa propre ligne même s'il n'est pas encore approuvé
drop policy if exists ops_members_self on public.ops_members;
create policy ops_members_self on public.ops_members for select to authenticated using (user_id = auth.uid());

drop policy if exists ops_signals_read on public.ops_signals;
create policy ops_signals_read on public.ops_signals for select to authenticated using (private.ops_rank(org_id) >= 1);
drop policy if exists ops_signals_insert on public.ops_signals;
create policy ops_signals_insert on public.ops_signals for insert to authenticated
  with check (private.ops_rank(org_id) >= 3 and status in ('new', 'watch') and case_id is null);
drop policy if exists ops_signals_update on public.ops_signals;
create policy ops_signals_update on public.ops_signals for update to authenticated
  using (private.ops_rank(org_id) >= 3 and status <> 'qualified') with check (private.ops_rank(org_id) >= 3 and status in ('new', 'watch', 'ignored') and case_id is null);

drop policy if exists ops_cases_read on public.ops_cases;
create policy ops_cases_read on public.ops_cases for select to authenticated using (private.ops_rank(org_id) >= 1);
drop policy if exists ops_events_read on public.ops_case_events;
create policy ops_events_read on public.ops_case_events for select to authenticated using (private.ops_rank(private.ops_case_org(case_id)) >= 1);
drop policy if exists ops_levers_read on public.ops_case_levers;
create policy ops_levers_read on public.ops_case_levers for select to authenticated using (private.ops_rank(private.ops_case_org(case_id)) >= 1);
drop policy if exists ops_messages_read on public.ops_messages;
create policy ops_messages_read on public.ops_messages for select to authenticated using (private.ops_rank(private.ops_case_org(case_id)) >= 1);
drop policy if exists ops_messages_insert on public.ops_messages;
create policy ops_messages_insert on public.ops_messages for insert to authenticated
  with check (private.ops_rank(private.ops_case_org(case_id)) >= 2 and system = false and author = auth.uid());
drop policy if exists ops_kpi_read on public.ops_kpi_points;
create policy ops_kpi_read on public.ops_kpi_points for select to authenticated using (private.ops_rank(org_id) >= 1);
drop policy if exists ops_kpi_write on public.ops_kpi_points;
create policy ops_kpi_write on public.ops_kpi_points for all to authenticated using (private.ops_rank(org_id) >= 5)
  with check (private.ops_rank(org_id) >= 5);   -- import par le back-office ; un connecteur passera par la clé de service

-- le serveur pose l'auteur et sa fonction : impossible d'écrire au nom d'un autre
create or replace function private.ops_message_guard() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if not new.system then
    new.author := auth.uid();
    new.author_label := private.ops_label(private.ops_case_org(new.case_id));
  end if;
  new.at := now();
  return new;
end $$;
drop trigger if exists ops_message_guard on public.ops_messages;
create trigger ops_message_guard before insert on public.ops_messages for each row execute function private.ops_message_guard();

-- ------------------------------------------------------------------ décisions (une fonction = une décision tracée)
create or replace function private.ops_trace(p_case uuid, p_kind text, p_text text, p_payload jsonb default '{}')
returns void language plpgsql security definer set search_path = '' as $$
begin
  insert into public.ops_case_events (case_id, kind, text, payload) values (p_case, p_kind, p_text, p_payload);
  insert into public.ops_messages (case_id, system, author_label, body) values (p_case, true, 'Système', p_text);
end $$;
revoke execute on function private.ops_trace(uuid, text, text, jsonb) from public, anon, authenticated;

create or replace function public.ops_open_case(p_signal uuid, p_state text, p_dimension text, p_family text,
  p_desk uuid, p_perimeter text, p_owner_function text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare s public.ops_signals; o public.ops_orgs; v_id uuid; v_ref text;
begin
  select * into s from public.ops_signals where id = p_signal for update;
  if s.id is null then raise exception 'signal inconnu'; end if;
  if s.status = 'qualified' then raise exception 'signal déjà rattaché à un dossier'; end if;
  if p_state not in ('C', 'D', 'E') then raise exception 'un dossier s''ouvre à partir de l''état C'; end if;
  if private.ops_rank(s.org_id) < (case when p_state = 'E' then 4 else 3 end) then raise exception 'droits insuffisants'; end if;
  update public.ops_orgs set case_seq = case_seq + 1 where id = s.org_id returning * into o;
  v_ref := o.case_prefix || '-' || to_char(now(), 'YYYY') || '-' || lpad(o.case_seq::text, 3, '0');
  insert into public.ops_cases (org_id, ref, title, state, dimension, family, desk_ids, perimeter, owner_function, owner_user, steps)
    values (s.org_id, v_ref, s.title, p_state, p_dimension, p_family, case when p_desk is null then '{}'::uuid[] else array[p_desk] end,
            coalesce(nullif(p_perimeter, ''), s.place), p_owner_function, auth.uid(), '{"1": [true, true, true]}')
    returning id into v_id;
  update public.ops_signals set status = 'qualified', case_id = v_id, dimension = p_dimension, family = p_family,
    desk_id = coalesce(p_desk, desk_id) where id = s.id;
  perform private.ops_trace(v_id, 'created', format('Dossier %s ouvert depuis le signal « %s » (%s), état %s.', v_ref, s.title, s.source, p_state),
                            jsonb_build_object('signal', s.id, 'state', p_state));
  return v_id;
end $$;

create or replace function public.ops_set_state(p_case uuid, p_state text, p_reason text) returns void
language plpgsql security definer set search_path = '' as $$
declare c public.ops_cases;
begin
  select * into c from public.ops_cases where id = p_case for update;
  if c.id is null or c.closed_at is not null then raise exception 'dossier inconnu ou clos'; end if;
  if p_state not in ('A', 'B', 'C', 'D', 'E') or p_state = c.state then raise exception 'état invalide'; end if;
  if coalesce(length(trim(p_reason)), 0) < 5 then raise exception 'motif obligatoire'; end if;
  if private.ops_rank(c.org_id) < (case when p_state = 'E' or c.state = 'E' then 4 else 3 end) then raise exception 'droits insuffisants'; end if;
  update public.ops_cases set state = p_state where id = p_case;
  perform private.ops_trace(p_case, 'state', format('%s %s → %s : « %s » (%s).', case when p_state > c.state then 'Escalade' else 'Désescalade' end,
                            c.state, p_state, trim(p_reason), private.ops_label(c.org_id)), jsonb_build_object('from', c.state, 'to', p_state));
end $$;

create or replace function public.ops_set_lever(p_case uuid, p_lever uuid, p_status text, p_owner_function text default null) returns void
language plpgsql security definer set search_path = '' as $$
declare c public.ops_cases; l public.ops_lever_catalog;
begin
  select * into c from public.ops_cases where id = p_case;
  select * into l from public.ops_lever_catalog where id = p_lever and org_id = c.org_id;
  if c.id is null or l.id is null or c.closed_at is not null then raise exception 'dossier ou levier inconnu'; end if;
  if p_status not in ('proposed', 'active', 'released') then raise exception 'statut invalide'; end if;
  if private.ops_rank(c.org_id) < 3 then raise exception 'droits insuffisants'; end if;
  insert into public.ops_case_levers (case_id, lever_id, status, owner_function)
    values (p_case, p_lever, p_status, coalesce(p_owner_function, l.owner_function))
    on conflict (case_id, lever_id) do update set status = excluded.status, owner_function = excluded.owner_function,
      updated_at = now(), updated_by = auth.uid();
  perform private.ops_trace(p_case, 'lever', format('Levier %s : %s (%s).',
    case p_status when 'active' then 'activé' when 'released' then 'levé' else 'proposé' end, l.name,
    coalesce(p_owner_function, l.owner_function, private.ops_label(c.org_id))), jsonb_build_object('lever', l.code, 'status', p_status));
end $$;

create or replace function public.ops_set_step(p_case uuid, p_step int, p_item int, p_done boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare c public.ops_cases; arr jsonb;
begin
  select * into c from public.ops_cases where id = p_case for update;
  if c.id is null or c.closed_at is not null then raise exception 'dossier inconnu ou clos'; end if;
  if p_step not between 1 and 5 or p_item not between 0 and 2 then raise exception 'étape invalide'; end if;
  if private.ops_rank(c.org_id) < 3 then raise exception 'droits insuffisants'; end if;
  arr := coalesce(c.steps -> p_step::text, '[false, false, false]');
  arr := jsonb_set(arr, array[p_item::text], to_jsonb(p_done));
  update public.ops_cases set steps = jsonb_set(steps, array[p_step::text], arr) where id = p_case;
  insert into public.ops_case_events (case_id, kind, text, payload)
    values (p_case, 'step', format('Étape %s, action %s : %s', p_step, p_item + 1, case when p_done then 'faite' else 'rouverte' end),
            jsonb_build_object('step', p_step, 'item', p_item, 'done', p_done));
end $$;

create or replace function public.ops_close_case(p_case uuid, p_summary text) returns void
language plpgsql security definer set search_path = '' as $$
declare c public.ops_cases;
begin
  select * into c from public.ops_cases where id = p_case for update;
  if c.id is null or c.closed_at is not null then raise exception 'dossier inconnu ou déjà clos'; end if;
  if private.ops_rank(c.org_id) < 4 then raise exception 'seul un coordinateur peut clore'; end if;
  if coalesce(length(trim(p_summary)), 0) < 10 then raise exception 'résumé de clôture obligatoire'; end if;
  update public.ops_cases set closed_at = now(), state = 'A' where id = p_case;
  perform private.ops_trace(p_case, 'closed', format('Clôture validée : %s', trim(p_summary)), '{}');
end $$;

revoke execute on function public.ops_open_case(uuid, text, text, text, uuid, text, text), public.ops_set_state(uuid, text, text),
  public.ops_set_lever(uuid, uuid, text, text), public.ops_set_step(uuid, int, int, boolean), public.ops_close_case(uuid, text) from public, anon;
grant execute on function public.ops_open_case(uuid, text, text, text, uuid, text, text), public.ops_set_state(uuid, text, text),
  public.ops_set_lever(uuid, uuid, text, text), public.ops_set_step(uuid, int, int, boolean), public.ops_close_case(uuid, text) to authenticated;

-- ------------------------------------------------------------------ temps réel (fil, journal, KPI)
do $$ declare t text; begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    foreach t in array array['ops_messages', 'ops_case_events', 'ops_case_levers', 'ops_kpi_points', 'ops_cases', 'ops_signals'] loop
      if not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and tablename = t) then
        execute format('alter publication supabase_realtime add table public.%I', t);
      end if;
    end loop;
  end if;
end $$;

-- ------------------------------------------------------------------ back-office des opérations (v0.33)
-- Utilisé par docs/coordination-admin.html. L'administrateur des opérations (ops_admin) ne lit pas la table des comptes
-- (profiles) : les trois fonctions ci-dessous lui donnent juste ce qu'il faut, et seulement pour son organisation.

-- membres d'une organisation, avec nom et e-mail (back-office seulement)
create or replace function public.ops_member_list(p_org uuid)
returns table (user_id uuid, email text, full_name text, account_status text, ops_role text, function text, desk_ids uuid[])
language plpgsql stable security definer set search_path = '' as $$
begin
  if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'; end if;
  return query select m.user_id, p.email, p.full_name, p.status, m.ops_role, m.function, m.desk_ids
    from public.ops_members m join public.profiles p on p.id = m.user_id where m.org_id = p_org order by m.ops_role, p.full_name;
end $$;

-- ajouter (ou modifier) un membre par son adresse e-mail : le compte Angor doit exister
create or replace function public.ops_add_member(p_org uuid, p_email text, p_role text, p_function text)
returns uuid language plpgsql security definer set search_path = '' as $$
declare v_user uuid;
begin
  if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'; end if;
  if p_role not in ('ops_admin', 'coordinator', 'supervisor', 'agent', 'viewer') then raise exception 'rôle inconnu'; end if;
  select id into v_user from public.profiles where lower(email) = lower(trim(p_email)) limit 1;
  if v_user is null then raise exception 'aucun compte Angor avec cette adresse : la personne doit d''abord créer son compte'; end if;
  insert into public.ops_members (org_id, user_id, ops_role, function) values (p_org, v_user, p_role, nullif(trim(p_function), ''))
    on conflict (org_id, user_id) do update set ops_role = excluded.ops_role, function = excluded.function;
  return v_user;
end $$;

-- paramétrage type (maquette validée) : plateaux, leviers et RACI, seulement là où rien n'est encore saisi
create or replace function public.ops_seed_org(p_org uuid) returns text
language plpgsql security definer set search_path = '' as $$
declare n_d int := 0; n_l int := 0; n_r int := 0; s text; st int;
begin
  if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'; end if;
  if not exists (select 1 from public.ops_desks where org_id = p_org) then
    insert into public.ops_desks (org_id, code, name, base_capacity) values
      (p_org, 'HAB', 'Habitation', 60), (p_org, 'AUTO', 'Dépannage automobile', 80), (p_org, 'TRAV', 'Travel management', 40);
    n_d := 3;
  end if;
  if not exists (select 1 from public.ops_lever_catalog where org_id = p_org) then
    insert into public.ops_lever_catalog (org_id, code, name, capacity_gain, owner_function, min_state) values
      (p_org, 'RENFORT', 'Renfort d''agents d''autres plateaux', 14, 'Planification', 'C'),
      (p_org, 'DEBORD', 'Débordement vers un prestataire partenaire', 18, 'Achats prestataires', 'D'),
      (p_org, 'SVI', 'Message d''attente SVI et rappel automatique', 8, 'Superviseur du plateau', 'C'),
      (p_org, 'PRIO', 'Priorisation des dossiers urgents (personnes vulnérables)', 5, 'Superviseur du plateau', 'C'),
      (p_org, 'HSUP', 'Heures supplémentaires et rappel de congés', 10, 'Responsable du plateau', 'D'),
      (p_org, 'RESEAU2', 'Activation du réseau de dépanneurs secondaire', 6, 'Achats prestataires', 'D');
    n_l := 6;
  end if;
  if not exists (select 1 from public.ops_raci where org_id = p_org) then
    foreach s in array array['C', 'D', 'E'] loop
      for st in 1..5 loop
        insert into public.ops_raci (org_id, state, step, r, a, c, i) values (p_org, s, st,
          case s when 'C' then 'Superviseur du plateau' when 'D' then 'Coordinateur central' else 'Cellule de crise' end,
          case s when 'C' then 'Responsable du plateau' when 'D' then 'Directeur des opérations' else 'Direction générale' end,
          case s when 'C' then 'Planification' when 'D' then 'Responsables des plateaux, Achats prestataires'
                 else 'Juridique, Communication, Prestataires clés' end,
          case s when 'C' then 'Coordination centrale' when 'D' then 'Direction, Communication' else 'Ensemble des équipes' end);
        n_r := n_r + 1;
      end loop;
    end loop;
  end if;
  return format('%s plateaux, %s leviers, %s lignes RACI ajoutés', n_d, n_l, n_r);
end $$;

revoke execute on function public.ops_member_list(uuid), public.ops_add_member(uuid, text, text, text), public.ops_seed_org(uuid)
  from public, anon;
grant execute on function public.ops_member_list(uuid), public.ops_add_member(uuid, text, text, text), public.ops_seed_org(uuid)
  to authenticated;

-- une organisation garde toujours au moins un administrateur des opérations (sauf action d'un administrateur Angor)
create or replace function private.ops_keep_admin() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if old.ops_role = 'ops_admin' and (tg_op = 'DELETE' or new.ops_role <> 'ops_admin') and not private.is_admin()
     and exists (select 1 from auth.users where id = old.user_id)            -- compte supprimé : la cascade passe
     and exists (select 1 from public.ops_orgs where id = old.org_id)        -- organisation supprimée : idem
     and not exists (select 1 from public.ops_members where org_id = old.org_id and ops_role = 'ops_admin' and user_id <> old.user_id) then
    raise exception 'dernier administrateur des opérations : nommez-en un autre avant';
  end if;
  return case when tg_op = 'DELETE' then old else new end;
end $$;
drop trigger if exists ops_keep_admin on public.ops_members;
create trigger ops_keep_admin before update or delete on public.ops_members for each row execute function private.ops_keep_admin();

-- ------------------------------------------------------------------ anticipation : apprentissage des impacts (lot 6)
-- Pour chaque dossier d'une famille donnée, hausse réellement observée sur chaque plateau du dossier :
--   pic = appels reçus maximum de 6 h avant l'ouverture à la clôture (48 h au plus) ;
--   référence = 3e quartile des appels reçus sur les 7 jours précédents (une demi-heure chargée « normale »).
-- La médiane par famille et par plateau remplace l'estimation paramétrée du faisceau dès 3 dossiers.
create or replace function public.ops_learned_impacts(p_org uuid)
returns table (family text, desk_id uuid, n int, median_uplift numeric, last_case timestamptz)
language plpgsql stable security definer set search_path = '' as $$
begin
  -- membres de l'organisation, ou robot de collecte (clé de service : anticipation automatique, veille/coordination.py)
  if private.ops_rank(p_org) < 1 and coalesce(nullif(current_setting('request.jwt.claim.role', true), ''),
       nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role', '') <> 'service_role' then
    raise exception 'droits insuffisants';
  end if;
  return query
  with cd as (
    select c.family, c.opened_at, coalesce(c.closed_at, least(now(), c.opened_at + interval '48 hours')) as until, d.desk_id
      from public.ops_cases c cross join lateral unnest(c.desk_ids) as d(desk_id)
     where c.org_id = p_org and c.family is not null and c.opened_at < now() - interval '2 hours'),
  m as (
    select cd.family, cd.desk_id, cd.opened_at,
      (select percentile_cont(0.75) within group (order by k.incoming) from public.ops_kpi_points k
        where k.desk_id = cd.desk_id and k.incoming is not null
          and k.at >= cd.opened_at - interval '7 days 6 hours' and k.at < cd.opened_at - interval '6 hours') as base,
      (select max(k.incoming) from public.ops_kpi_points k
        where k.desk_id = cd.desk_id and k.at >= cd.opened_at - interval '6 hours' and k.at <= cd.until) as peak
    from cd)
  select m.family, m.desk_id, count(*)::int,
         round((percentile_cont(0.5) within group (order by (m.peak / m.base - 1) * 100))::numeric, 0), max(m.opened_at)
    from m where m.base > 0 and m.peak is not null
   group by m.family, m.desk_id;
end $$;
revoke execute on function public.ops_learned_impacts(uuid) from public, anon;
grant execute on function public.ops_learned_impacts(uuid) to authenticated;

-- ------------------------------------------------------------------ calibrage sur l'historique (lot 6)
-- Un épisode passé (tempête de janvier, grève de mars…) importé par le back-office devient un dossier historique clos :
-- avec l'historique des KPI importé pour la même période, ops_learned_impacts mesure la vraie hausse dès le premier jour.
-- Les dossiers historiques n'écrivent rien dans le fil (pas d'annonce système), seulement deux lignes de journal.
create or replace function public.ops_import_episode(p_org uuid, p_title text, p_family text, p_desks text[],
  p_start timestamptz, p_end timestamptz) returns uuid
language plpgsql security definer set search_path = '' as $$
declare v_id uuid; v_desks uuid[];
begin
  if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'; end if;
  if coalesce(length(trim(p_title)), 0) < 3 or coalesce(length(trim(p_family)), 0) < 3 then raise exception 'titre et famille obligatoires'; end if;
  if p_start is null or p_end is null or p_end <= p_start or p_end > now() then raise exception 'dates invalides (fin après début, dans le passé)'; end if;
  if p_end - p_start > interval '30 days' then raise exception 'épisode de plus de 30 jours'; end if;
  select coalesce(array_agg(d.id), '{}') into v_desks from public.ops_desks d where d.org_id = p_org and upper(d.code) = any (
    select upper(trim(x)) from unnest(p_desks) x);
  if cardinality(v_desks) = 0 then raise exception 'aucun plateau reconnu'; end if;
  select id into v_id from public.ops_cases where org_id = p_org and opened_at = p_start and family = trim(p_family)
    and ref like 'HIST-%' limit 1;
  if v_id is not null then return v_id; end if;   -- réimport : déjà présent
  insert into public.ops_cases (org_id, ref, title, state, family, desk_ids, perimeter, opened_at, closed_at, steps)
    values (p_org, 'HIST-' || to_char(p_start at time zone 'Europe/Paris', 'YYYYMMDD') || '-' || substr(md5(random()::text), 1, 4),
            trim(p_title), 'A', trim(p_family), v_desks, 'épisode historique (calibrage)', p_start, p_end, '{}')
    returning id into v_id;
  insert into public.ops_case_events (case_id, at, kind, text, payload) values
    (v_id, p_start, 'created', format('Épisode historique importé : « %s » (%s).', trim(p_title), trim(p_family)), '{"historical": true}'),
    (v_id, p_end, 'closed', 'Fin de l''épisode historique.', '{"historical": true}');
  return v_id;
end $$;
revoke execute on function public.ops_import_episode(uuid, text, text, text[], timestamptz, timestamptz) from public, anon;
grant execute on function public.ops_import_episode(uuid, text, text, text[], timestamptz, timestamptz) to authenticated;

-- ------------------------------------------------------------------ v0.66 : retours des plateaux sur les pré-alertes
-- Les pré-alertes de l'anticipation automatique partent par e-mail (listes de diffusion de l'organisation : une liste
-- générale et une par plateau, réglages settings.alert_emails et settings.desk_emails). Chaque e-mail porte un lien de
-- retour à usage simple, sans connexion : « utile, on a agi », « déjà su », « pas pertinent », et l'impact constaté.
-- Le jeton du lien n'est jamais stocké : seulement son empreinte SHA-256. Une ligne par signal et par liste (le retour
-- vaut pour le plateau, pas pour une personne : aucune adresse e-mail n'est enregistrée ici). Ces retours alimentent le
-- bilan des anticipations (ce qui a été anticipé, ce qui est arrivé, avec quel impact).
create table if not exists public.ops_signal_feedback (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references public.ops_orgs(id) on delete cascade,
  signal_id uuid not null references public.ops_signals(id) on delete cascade,
  desk_id uuid references public.ops_desks(id) on delete set null,   -- vide = liste générale
  token_hash text not null unique,
  verdict text check (verdict in ('acted', 'known', 'irrelevant')),
  impact text check (impact in ('none', 'low', 'medium', 'high')),
  comment text check (char_length(comment) <= 500),
  sent_at timestamptz not null default now(),
  answered_at timestamptz,
  expires_at timestamptz not null default now() + interval '30 days'
);
create index if not exists ops_signal_feedback_signal on public.ops_signal_feedback (signal_id);
alter table public.ops_signal_feedback enable row level security;
revoke all on public.ops_signal_feedback from anon;
grant select on public.ops_signal_feedback to authenticated;   -- écriture : robot (clé de service) et fonctions ci-dessous
drop policy if exists ops_feedback_read on public.ops_signal_feedback;
create policy ops_feedback_read on public.ops_signal_feedback for select to authenticated using (private.ops_rank(org_id) >= 1);

-- Lecture du signal par le lien de retour (page retour.html, sans compte) : seulement ce que l'e-mail montrait déjà.
create or replace function public.ops_feedback_view(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare f public.ops_signal_feedback%rowtype; s public.ops_signals%rowtype;
begin
  if coalesce(length(p_token), 0) < 20 then return null; end if;
  select * into f from public.ops_signal_feedback where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex');
  if not found or f.expires_at < now() then return null; end if;
  select * into s from public.ops_signals where id = f.signal_id;
  return jsonb_build_object('org', (select name from public.ops_orgs where id = f.org_id),
    'desk', (select name from public.ops_desks where id = f.desk_id), 'title', s.title, 'expected_at', s.expected_at,
    'family', s.family, 'verdict', f.verdict, 'impact', f.impact, 'comment', f.comment, 'answered_at', f.answered_at);
end $$;

-- Enregistrement (ou correction, jusqu'à l'expiration du lien) du retour d'un plateau.
create or replace function public.ops_feedback_answer(p_token text, p_verdict text, p_impact text, p_comment text default null)
returns boolean language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(length(p_token), 0) < 20 or p_verdict not in ('acted', 'known', 'irrelevant')
     or (p_impact is not null and p_impact not in ('none', 'low', 'medium', 'high')) then return false; end if;
  update public.ops_signal_feedback set verdict = p_verdict, impact = p_impact,
         comment = nullif(left(trim(coalesce(p_comment, '')), 500), ''), answered_at = now()
   where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and expires_at >= now();
  return found;
end $$;
revoke execute on function public.ops_feedback_view(text), public.ops_feedback_answer(text, text, text, text) from public;
grant execute on function public.ops_feedback_view(text), public.ops_feedback_answer(text, text, text, text) to anon, authenticated;

-- v0.155 : note de pertinence de 1 (inexistante) à 10 (absolue) et commentaire, depuis l'e-mail (chaque chiffre est un
-- lien) ou la page de retour. Une réponse peut ne porter que la note. Relancer ce fichier : tout est idempotent.
alter table public.ops_signal_feedback add column if not exists relevance smallint check (relevance between 1 and 10);
create or replace function public.ops_feedback_view(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare f public.ops_signal_feedback%rowtype; s public.ops_signals%rowtype;
begin
  if coalesce(length(p_token), 0) < 20 then return null; end if;
  select * into f from public.ops_signal_feedback where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex');
  if not found or f.expires_at < now() then return null; end if;
  select * into s from public.ops_signals where id = f.signal_id;
  return jsonb_build_object('org', (select name from public.ops_orgs where id = f.org_id),
    'desk', (select name from public.ops_desks where id = f.desk_id), 'title', s.title, 'expected_at', s.expected_at,
    'family', s.family, 'verdict', f.verdict, 'impact', f.impact, 'comment', f.comment, 'relevance', f.relevance,
    'answered_at', f.answered_at);
end $$;
create or replace function public.ops_feedback_answer2(p_token text, p_verdict text, p_impact text, p_comment text, p_relevance int)
returns boolean language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(length(p_token), 0) < 20
     or (p_verdict is not null and p_verdict not in ('acted', 'known', 'irrelevant'))
     or (p_impact is not null and p_impact not in ('none', 'low', 'medium', 'high'))
     or (p_relevance is not null and (p_relevance < 1 or p_relevance > 10))
     or (p_verdict is null and p_relevance is null) then return false; end if;
  update public.ops_signal_feedback set verdict = coalesce(p_verdict, verdict), impact = p_impact, relevance = coalesce(p_relevance, relevance),
         comment = nullif(left(trim(coalesce(p_comment, '')), 500), ''), answered_at = now()
   where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and expires_at >= now();
  return found;
end $$;
revoke execute on function public.ops_feedback_answer2(text, text, text, text, int) from public;
grant execute on function public.ops_feedback_answer2(text, text, text, text, int) to anon, authenticated;

-- ------------------------------------------------------------------ v0.91 : partage des « KPI alertes » hors Angor
-- L'administrateur des opérations crée un lien de lecture seule (kpi.html?t=…) pour une personne sans compte Angor
-- (direction, client, partenaire). Le jeton n'est montré qu'une fois, à la création ; seule son empreinte SHA-256 est
-- stockée. Le lien se révoque d'un clic. La page ne reçoit que les compteurs du tableau de bord : date, faisceau, statut
-- et bilan de chaque pré-alerte, verdicts des plateaux ; jamais de titre libre, de commentaire, d'adresse ni de nom.
create table if not exists public.ops_kpi_shares (
  id uuid primary key default gen_random_uuid(),
  org_id uuid not null references public.ops_orgs(id) on delete cascade,
  label text not null check (length(label) between 1 and 80),   -- « Direction », « Client X »… pour s'y retrouver
  token_hash text not null unique,
  created_at timestamptz not null default now(),
  created_by uuid default auth.uid(),
  revoked_at timestamptz,
  last_seen_at timestamptz,
  views int not null default 0
);
alter table public.ops_kpi_shares enable row level security;
revoke all on public.ops_kpi_shares from anon, authenticated;
grant select (id, org_id, label, created_at, revoked_at, last_seen_at, views) on public.ops_kpi_shares to authenticated;
drop policy if exists ops_kpi_shares_read on public.ops_kpi_shares;
create policy ops_kpi_shares_read on public.ops_kpi_shares for select to authenticated using (private.ops_rank(org_id) >= 5);

create or replace function public.ops_kpi_share_create(p_org uuid, p_label text) returns text
language plpgsql security definer set search_path = '' as $$
declare v_token text;
begin
  if private.ops_rank(p_org) < 5 then raise exception 'droits insuffisants'; end if;
  if coalesce(length(trim(p_label)), 0) = 0 then raise exception 'nom du lien manquant'; end if;
  v_token := replace(gen_random_uuid()::text, '-', '') || replace(gen_random_uuid()::text, '-', '');
  insert into public.ops_kpi_shares (org_id, label, token_hash)
    values (p_org, left(trim(p_label), 80), encode(sha256(convert_to(v_token, 'UTF8')), 'hex'));
  return v_token;
end $$;

create or replace function public.ops_kpi_share_revoke(p_id uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  update public.ops_kpi_shares set revoked_at = now()
   where id = p_id and revoked_at is null and private.ops_rank(org_id) >= 5;
  return found;
end $$;

-- Lecture par le lien (page kpi.html, sans compte) : null si le jeton est inconnu ou révoqué.
create or replace function public.ops_kpi_public(p_token text, p_days int default 90) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare sh public.ops_kpi_shares%rowtype; v_days int := least(greatest(coalesce(p_days, 90), 7), 365); v_since timestamptz;
        v_sigs jsonb; v_fb jsonb;
begin
  if coalesce(length(p_token), 0) < 40 then return null; end if;
  select * into sh from public.ops_kpi_shares where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex');
  if not found or sh.revoked_at is not null then return null; end if;
  v_since := now() - make_interval(days => v_days);
  select coalesce(jsonb_agg(jsonb_build_object('id', s.id, 'created_at', s.created_at, 'status', s.status, 'family', s.family,
           'evidence', jsonb_build_object('pattern', s.evidence -> 'pattern',
             'impacts', (select coalesce(jsonb_agg(jsonb_build_object('desk', i -> 'desk')), '[]'::jsonb)
                           from jsonb_array_elements(case when jsonb_typeof(s.evidence -> 'impacts') = 'array' then s.evidence -> 'impacts' else '[]'::jsonb end) i),
             'outcome', case when s.evidence ? 'outcome' then jsonb_build_object('verdict', s.evidence -> 'outcome' -> 'verdict',
                 'lead_h', s.evidence -> 'outcome' -> 'lead_h', 'facts', jsonb_build_object('status', s.evidence -> 'outcome' -> 'facts' -> 'status')) end))
           order by s.created_at), '[]'::jsonb)
    into v_sigs from public.ops_signals s
   where s.org_id = sh.org_id and s.nature = 'prevision' and s.source like 'Anticipation%' and s.created_at >= v_since
     and s.evidence ? 'pattern';
  select coalesce(jsonb_agg(jsonb_build_object('signal_id', f.signal_id, 'desk_id', f.desk_id, 'verdict', f.verdict, 'impact', f.impact)), '[]'::jsonb)
    into v_fb from public.ops_signal_feedback f join public.ops_signals s on s.id = f.signal_id
   where f.org_id = sh.org_id and s.nature = 'prevision' and s.source like 'Anticipation%' and s.created_at >= v_since;
  update public.ops_kpi_shares set views = views + 1, last_seen_at = now() where id = sh.id;
  return jsonb_build_object('org', (select name from public.ops_orgs where id = sh.org_id), 'label', sh.label, 'days', v_days,
    'generated', now(), 'sigs', v_sigs, 'fb', v_fb,
    'names', (select coalesce(jsonb_object_agg(p.code, p.name), '{}'::jsonb) from public.ops_patterns p where p.org_id = sh.org_id),
    'desks', (select coalesce(jsonb_agg(jsonb_build_object('id', d.id, 'code', d.code, 'name', d.name) order by d.code), '[]'::jsonb)
                from public.ops_desks d where d.org_id = sh.org_id and d.active));
end $$;
revoke execute on function public.ops_kpi_share_create(uuid, text), public.ops_kpi_share_revoke(uuid) from public, anon;
grant execute on function public.ops_kpi_share_create(uuid, text), public.ops_kpi_share_revoke(uuid) to authenticated;
revoke execute on function public.ops_kpi_public(text, int) from public;
grant execute on function public.ops_kpi_public(text, int) to anon, authenticated;

-- ------------------------------------------------------------------ v0.92 : décisions de l'analyste Angor (carte)
-- Hors coordination, placé ici pour n'avoir qu'un script à relancer. La file de validation de la carte (mode analyste)
-- enregistre les décisions d'un administrateur Angor : valider, infirmer, corriger une fiche. Le robot de collecte les lit
-- (clé de service) et les applique comme config/verified.json, puis les publie à la collecte suivante : plus d'export de
-- fichier ni de publier.bat. Aucune donnée personnelle : l'identifiant d'une fiche publique et une note de l'analyste.
create table if not exists public.analyst_verdicts (
  event_id   text primary key check (length(event_id) between 1 and 200),
  status     text not null check (status in ('verified', 'corrected', 'false')),
  severity   int check (severity between 1 and 4),
  category   text check (category is null or length(category) <= 40),
  note       text check (note is null or length(note) <= 300),
  decided_at timestamptz not null default now(),
  decided_by uuid default auth.uid()
);
alter table public.analyst_verdicts enable row level security;
revoke all on public.analyst_verdicts from anon, authenticated;
grant select, insert, update, delete on public.analyst_verdicts to authenticated;
drop policy if exists analyst_verdicts_admin on public.analyst_verdicts;
create policy analyst_verdicts_admin on public.analyst_verdicts for all to authenticated
  using (private.is_admin()) with check (private.is_admin());
