-- Hematology Academy: learning score, levels and badges (Jan 2027).
-- The member's device sends its counts (lifetime questions solved and correct, questions per day,
-- exam readiness, timed tests); this function checks them, keeps the highest, and works out the
-- score, level and badges itself, so a changed number on the device can't raise them past what
-- the checks allow. Only the member's own row is read or written, and only through game_sync
-- (row-level security on, no table policies). Nobody else sees it. Safe to run twice.
create table if not exists public.member_game (
  user_id uuid primary key references auth.users(id) on delete cascade,
  answered integer not null default 0,
  correct integer not null default 0,
  tests integer not null default 0,
  tests_passed integer not null default 0,
  sections integer not null default 0,
  budget integer not null default 3000,          -- new questions it will still accept (refills 1,500 an hour, up to 3,000)
  ready jsonb not null default '{}'::jsonb,      -- {group: percent 0-100}
  ready_st jsonb not null default '{}'::jsonb,   -- {exam: "track" | "ready"}
  best_streak integer not null default 0,
  best_day integer not null default 0,
  score integer not null default 0,
  level integer not null default 1,
  badges text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now());
create table if not exists public.member_game_day (
  user_id uuid not null references auth.users(id) on delete cascade,
  day date not null,
  n integer not null default 0,
  primary key (user_id, day));
alter table public.member_game enable row level security;
alter table public.member_game_day enable row level security;
revoke all on public.member_game, public.member_game_day from anon, authenticated;

-- p: {a, c, days:{"YYYY-MM-DD": n}, rd:{group: pct}, rs:{exam: st}, t, tp, s}
-- Returns {a, c, t, tp, s, rd, rs, streak, best_streak, best_day, days_active, today, score, level, badges}.
create or replace function public.game_sync(p jsonb default '{}'::jsonb)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  u uuid := auth.uid();
  g member_game%rowtype;
  isnew boolean := false;
  hrs numeric;
  allow integer;
  pa integer; pc integer; v integer; k text; d date;
  rd jsonb := '{}'::jsonb; rs jsonb := '{}'::jsonb;
  rpts integer := 0; streak integer := 0; dact integer; today integer; bday integer;
  sc bigint; lv integer; b text[] := '{}'; x integer;
  ex text;
begin
  if u is null then raise exception 'not signed in'; end if;
  if jsonb_typeof(p) <> 'object' then p := '{}'::jsonb; end if;
  select * into g from member_game where user_id = u for update;
  if not found then
    isnew := true;
    insert into member_game (user_id) values (u) returning * into g;
  end if;
  hrs := greatest(extract(epoch from (now() - g.updated_at)) / 3600.0, 0);
  -- the first save brings in the member's history; after that, new questions come out of a budget
  -- that refills at 1,500 an hour, up to 3,000
  g.budget := least(3000, g.budget + least(3000, (1500 * hrs)::integer));
  allow := case when isnew or g.answered = 0 then 60000 else g.budget end;
  pa := case when coalesce(p->>'a', '') ~ '^[0-9]{1,7}$' then (p->>'a')::integer else 0 end;
  pc := case when coalesce(p->>'c', '') ~ '^[0-9]{1,7}$' then (p->>'c')::integer else 0 end;
  v := g.answered;
  g.answered := greatest(g.answered, least(pa, g.answered + allow, 200000));
  if not (isnew or v = 0) then g.budget := g.budget - (g.answered - v); end if;
  g.correct := least(greatest(g.correct, pc), g.answered);
  v := case when coalesce(p->>'t', '') ~ '^[0-9]{1,5}$' then least((p->>'t')::integer, 2000) else 0 end;
  g.tests := greatest(g.tests, v);
  v := case when coalesce(p->>'tp', '') ~ '^[0-9]{1,5}$' then least((p->>'tp')::integer, g.tests) else 0 end;
  g.tests_passed := greatest(g.tests_passed, v);
  v := case when coalesce(p->>'s', '') ~ '^[0-9]{1,3}$' then least((p->>'s')::integer, 30) else 0 end;
  g.sections := greatest(g.sections, least(v, g.answered));
  -- questions per day: only the last 35 days, at most 3,000 a day, never lowered
  if jsonb_typeof(p->'days') = 'object' then
    for k, v in select key, case when value::text ~ '^[0-9]{1,6}$' then value::text::integer else 0 end
                from jsonb_each(p->'days') limit 60 loop
      continue when k !~ '^\d{4}-\d{2}-\d{2}$' or v <= 0;
      begin d := k::date; exception when others then continue; end;
      continue when d < current_date - 35 or d > current_date + 1;
      insert into member_game_day as gd (user_id, day, n) values (u, d, least(v, 3000))
      on conflict (user_id, day) do update set n = greatest(gd.n, excluded.n);
    end loop;
  end if;
  -- exam readiness (percent per exam group, and on-track / ready per exam); needs real volume behind it
  rd := g.ready; rs := g.ready_st;
  if jsonb_typeof(p->'rd') = 'object' then
    for k, v in select key, case when value::text ~ '^[0-9]{1,3}$' then least(value::text::integer, 100) else 0 end
                from jsonb_each(p->'rd') limit 12 loop
      continue when k !~ '^[a-z0-9-]{2,12}$';
      rd := rd || jsonb_build_object(k, greatest(coalesce((rd->>k)::integer, 0), v));
    end loop;
  end if;
  if jsonb_typeof(p->'rs') = 'object' then
    for k, ex in select key, value #>> '{}' from jsonb_each(p->'rs') limit 12 loop
      continue when k !~ '^[a-z0-9-]{2,12}$';
      if ex = 'ready' and g.answered >= 800 and g.tests_passed >= 1 then rs := rs || jsonb_build_object(k, 'ready');
      elsif ex in ('track', 'ready') and g.answered >= 300 and coalesce(rs->>k, '') <> 'ready' then rs := rs || jsonb_build_object(k, 'track');
      end if;
    end loop;
  end if;
  g.ready := rd; g.ready_st := rs;
  select coalesce(sum((value #>> '{}')::integer), 0) * 10 into rpts from jsonb_each(rd);
  rpts := least(rpts, g.answered * 2);
  -- streak: days in a row with at least one question, ending today or yesterday
  select count(*), coalesce(max(n), 0) into dact, bday from member_game_day where user_id = u and n > 0;
  select coalesce(n, 0) into today from member_game_day where user_id = u and day = current_date;
  today := coalesce(today, 0);
  d := case when today > 0 then current_date else current_date - 1 end;
  while exists (select 1 from member_game_day where user_id = u and day = d and n > 0) loop
    streak := streak + 1; d := d - 1;
  end loop;
  g.best_streak := greatest(g.best_streak, streak);
  g.best_day := greatest(g.best_day, bday);
  -- score: 10 a question, 5 more if right, readiness (up to 1,000 an exam group), 50 per best-streak day, 20 per day studied
  sc := g.answered::bigint * 10 + g.correct::bigint * 5 + rpts + g.best_streak * 50 + dact * 20;
  sc := least(sc, 2000000000);
  g.score := greatest(g.score, sc::integer);
  lv := floor((1 + sqrt(1 + 8 * g.score / 250.0)) / 2)::integer;
  g.level := greatest(1, lv);
  -- badges
  foreach x in array array[1, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 20000] loop
    if g.answered >= x then b := b || ('a' || x); end if;
  end loop;
  if g.answered >= 100 and g.correct >= g.answered * 0.8 then b := b || 'acc80'::text; end if;
  if g.answered >= 250 and g.correct >= g.answered * 0.9 then b := b || 'acc90'::text; end if;
  foreach x in array array[3, 7, 14, 30, 100] loop
    if g.best_streak >= x then b := b || ('st' || x); end if;
  end loop;
  foreach x in array array[30, 50, 100, 200] loop
    if g.best_day >= x then b := b || ('d' || x); end if;
  end loop;
  if g.tests >= 1 then b := b || 't1'::text; end if;
  if g.tests >= 10 then b := b || 't10'::text; end if;
  if g.tests_passed >= 1 then b := b || 'tp1'::text; end if;
  if g.sections >= 3 then b := b || 'sec3'::text; end if;
  if g.sections >= 5 then b := b || 'sec5'::text; end if;
  for k, ex in select key, value #>> '{}' from jsonb_each(rs) loop
    b := b || ('rt_' || k);
    if ex = 'ready' then b := b || ('rr_' || k); end if;
  end loop;
  g.badges := array(select distinct unnest(g.badges || b) order by 1);
  update member_game set answered = g.answered, correct = g.correct, tests = g.tests, tests_passed = g.tests_passed,
    sections = g.sections, budget = g.budget, ready = g.ready, ready_st = g.ready_st, best_streak = g.best_streak, best_day = g.best_day,
    score = g.score, level = g.level, badges = g.badges, updated_at = now()
  where user_id = u;
  return jsonb_build_object('a', g.answered, 'c', g.correct, 't', g.tests, 'tp', g.tests_passed, 's', g.sections,
    'rd', g.ready, 'rs', g.ready_st, 'streak', streak, 'best_streak', g.best_streak, 'best_day', g.best_day,
    'days_active', dact, 'today', today, 'score', g.score, 'level', g.level, 'badges', to_jsonb(g.badges),
    'at', now());
end $$;
revoke all on function public.game_sync(jsonb) from public, anon;
grant execute on function public.game_sync(jsonb) to authenticated;
