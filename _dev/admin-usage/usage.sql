-- Hematology Academy: member usage for the Admin list "Most active members" (Jan 2027).
-- Counts opens (app in use after a 30-minute gap), active minutes (app on screen and in use),
-- questions solved/correct on the member's current profile, and the device/app version/build.
-- Only admin-only functions read it (row-level security on, no policies). Safe to run twice.
create table if not exists public.member_usage_day (
  user_id uuid not null references auth.users(id) on delete cascade,
  day date not null,
  opens integer not null default 0,
  seconds integer not null default 0,
  primary key (user_id, day));
alter table public.member_usage_day enable row level security;

create table if not exists public.member_usage (
  user_id uuid primary key references auth.users(id) on delete cascade,
  answered integer, correct integer,
  device text, app_version integer, build text,
  first_seen timestamptz not null default now(),
  last_seen timestamptz not null default now());
alter table public.member_usage enable row level security;
revoke all on public.member_usage, public.member_usage_day from anon, authenticated;

create or replace function public.note_usage(p_opens integer, p_seconds integer,
  p_answered integer default null, p_correct integer default null,
  p_device text default null, p_app integer default null, p_build text default null)
returns void language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then return; end if;
  p_opens := least(greatest(coalesce(p_opens, 0), 0), 50);
  p_seconds := least(greatest(coalesce(p_seconds, 0), 0), 7200);
  if p_answered is not null then p_answered := least(greatest(p_answered, 0), 500000); end if;
  if p_correct is not null then p_correct := least(greatest(p_correct, 0), coalesce(p_answered, 500000)); end if;
  if p_opens > 0 or p_seconds > 0 then
    insert into member_usage_day as d (user_id, day, opens, seconds) values (u, current_date, p_opens, p_seconds)
    on conflict (user_id, day) do update
      set opens = d.opens + excluded.opens, seconds = least(d.seconds + excluded.seconds, 86400);
  end if;
  insert into member_usage as m (user_id, answered, correct, device, app_version, build)
  values (u, p_answered, p_correct, left(p_device, 40), p_app, left(p_build, 12))
  on conflict (user_id) do update set
    answered = case when excluded.answered is null then m.answered
                    when m.answered is null or excluded.answered >= m.answered then excluded.answered else m.answered end,
    correct  = case when excluded.answered is null then m.correct
                    when m.answered is null or excluded.answered >= m.answered then excluded.correct else m.correct end,
    device = coalesce(excluded.device, m.device),
    app_version = case when excluded.device is null then m.app_version else excluded.app_version end,
    build = coalesce(excluded.build, m.build),
    last_seen = now();
end $$;
revoke all on function public.note_usage(integer, integer, integer, integer, text, integer, text) from public, anon;
grant execute on function public.note_usage(integer, integer, integer, integer, text, integer, text) to authenticated;

-- p_days: 0 = all time, else the last N days (visits, time and days active in that window).
create or replace function public.owner_usage(p_days integer default 0)
returns table(email text, opens bigint, seconds bigint, days_active bigint, last_seen timestamptz,
  answered integer, correct integer, device text, app_version integer, build text, first_seen timestamptz)
language plpgsql stable security definer set search_path = public as $$
declare since date := case when coalesce(p_days, 0) > 0 then current_date - (p_days - 1) else null end;
begin
  if not public.is_owner() then raise exception 'not owner'; end if;
  return query
  with d as (select x.user_id, sum(x.opens)::bigint o, sum(x.seconds)::bigint s
             from member_usage_day x where since is null or x.day >= since group by x.user_id),
       a as (select la.user_id, count(*)::bigint n, max(la.last_seen_at) ls
             from learner_activity la where since is null or la.day >= since group by la.user_id)
  select u.email::text, coalesce(d.o, 0), coalesce(d.s, 0), coalesce(a.n, 0),
         greatest(m.last_seen, a.ls, u.last_sign_in_at), m.answered, m.correct, m.device, m.app_version, m.build, m.first_seen
  from auth.users u
  left join d on d.user_id = u.id left join a on a.user_id = u.id left join member_usage m on m.user_id = u.id
  where u.email is not null
  order by 3 desc, 2 desc, 5 desc nulls last, 1;
end $$;
revoke all on function public.owner_usage(integer) from public, anon;
grant execute on function public.owner_usage(integer) to authenticated;
