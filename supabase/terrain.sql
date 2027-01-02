-- Angor Intelligence – confirmation de terrain (v0.228). À coller dans Supabase : SQL Editor → New query → Run. Relançable sans risque.
-- Une personne approuvée demande à un prestataire « confirmez-vous ? » sur un incident. Elle reçoit un lien à usage unique à
-- envoyer elle-même ; Angor n'envoie rien. Le jeton n'est montré qu'une fois ; seule son empreinte SHA-256 est gardée. Le lien
-- expire après 72 heures. Aucune donnée personnelle demandée : réponse, impact, commentaire court sur les faits.
create table if not exists public.field_checks (
  id            uuid primary key default gen_random_uuid(),
  event_id      text not null check (length(event_id) between 3 and 120),
  title         text not null check (length(title) between 3 and 300),
  place         text check (length(place) <= 120),
  event_date    timestamptz,
  provider      text not null check (length(provider) between 2 and 120),
  token_hash    text not null unique,
  created_by    uuid default auth.uid() references public.profiles (id) on delete set null,
  created_at    timestamptz not null default now(),
  expires_at    timestamptz not null default now() + interval '72 hours',
  answer        text check (answer in ('oui', 'non', 'nsp')),
  impact        text check (impact in ('aucun', 'limite', 'fort')),
  comment       text check (length(comment) <= 300),
  answered_at   timestamptz
);
create index if not exists field_checks_event on public.field_checks (event_id);
alter table public.field_checks enable row level security;
revoke all on public.field_checks from anon, authenticated;
grant select (id, event_id, title, place, event_date, provider, created_by, created_at, expires_at, answer, impact, comment, answered_at)
  on public.field_checks to authenticated;
drop policy if exists field_checks_read on public.field_checks;
create policy field_checks_read on public.field_checks for select to authenticated using (private.is_admin() or created_by = auth.uid());

create or replace function public.terrain_demande(p_event text, p_title text, p_place text, p_date timestamptz, p_provider text) returns text
language plpgsql security definer set search_path = '' as $$
declare v_token text;
begin
  if not (private.is_admin() or (private.is_approved() and not private.is_provider())) then raise exception 'droits insuffisants'; end if;
  if (select count(*) from public.field_checks where created_by = auth.uid() and created_at > now() - interval '24 hours') >= 40 then
    raise exception 'limite de 40 demandes par jour atteinte'; end if;
  delete from public.field_checks where created_at < now() - interval '12 months';   -- durée de conservation annoncée
  v_token := replace(gen_random_uuid()::text, '-', '') || replace(gen_random_uuid()::text, '-', '');
  insert into public.field_checks (event_id, title, place, event_date, provider, token_hash)
    values (left(trim(p_event), 120), left(trim(p_title), 300), nullif(left(trim(coalesce(p_place, '')), 120), ''), p_date,
            left(trim(p_provider), 120), encode(sha256(convert_to(v_token, 'UTF8')), 'hex'));
  return v_token;
end $$;
revoke execute on function public.terrain_demande(text, text, text, timestamptz, text) from public, anon;
grant execute on function public.terrain_demande(text, text, text, timestamptz, text) to authenticated;

create or replace function public.terrain_voir(p_token text) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare f public.field_checks%rowtype;
begin
  if coalesce(length(p_token), 0) < 20 then return null; end if;
  select * into f from public.field_checks where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex');
  if not found or f.expires_at < now() then return null; end if;
  return jsonb_build_object('title', f.title, 'place', f.place, 'event_date', f.event_date, 'answer', f.answer, 'impact', f.impact,
                            'comment', f.comment, 'answered_at', f.answered_at);
end $$;
create or replace function public.terrain_repondre(p_token text, p_answer text, p_impact text, p_comment text) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(length(p_token), 0) < 20 or p_answer not in ('oui', 'non', 'nsp') or p_answer is null
     or (p_impact is not null and p_impact not in ('aucun', 'limite', 'fort')) then return false; end if;
  update public.field_checks set answer = p_answer, impact = p_impact, comment = nullif(left(trim(coalesce(p_comment, '')), 300), ''), answered_at = now()
   where token_hash = encode(sha256(convert_to(p_token, 'UTF8')), 'hex') and expires_at >= now();
  return found;
end $$;
revoke execute on function public.terrain_voir(text), public.terrain_repondre(text, text, text, text) from public;
grant execute on function public.terrain_voir(text), public.terrain_repondre(text, text, text, text) to anon, authenticated;
