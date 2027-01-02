-- Hematology Academy: where you stand (private, everyone) and the leaderboard (opt-in, nicknames) (Jan 2027).
-- Needs game.sql first. Safe to run twice.
-- game_standing: the member's own rank and percentile among all members with a score, for points and for
--   questions solved this week. Returns counts only, never anyone else's name or email.
-- game_board_set: join (with a nickname) or leave the leaderboard. Off by default.
-- game_board: the top members who joined, by points (all time) or questions this week; nickname, level
--   and figures only. Admins can take a nickname off the board with game_board_hide.
alter table public.member_game add column if not exists board boolean not null default false;
alter table public.member_game add column if not exists nick text;
alter table public.member_game add column if not exists nick_at timestamptz;
create unique index if not exists member_game_nick_uq on public.member_game (lower(nick)) where nick is not null;
create index if not exists member_game_score on public.member_game (score desc);
create index if not exists member_game_day_day on public.member_game_day (day);

create or replace function public.game_standing()
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare
  u uuid := auth.uid(); my integer; tot integer; above integer; wk integer; wtot integer; wabove integer;
  since date := current_date - 6;
begin
  if u is null then raise exception 'not signed in'; end if;
  select score into my from member_game where user_id = u;
  select count(*) into tot from member_game where answered > 0;
  if my is null then
    return jsonb_build_object('members', tot, 'rank', null);
  end if;
  select count(*) into above from member_game where answered > 0 and score > my;
  select coalesce(sum(n), 0) into wk from member_game_day where user_id = u and day >= since;
  with w as (select user_id, sum(n) s from member_game_day where day >= since group by user_id having sum(n) > 0)
  select count(*), count(*) filter (where s > wk) into wtot, wabove from w;
  return jsonb_build_object('members', tot, 'rank', above + 1,
    'ahead', case when tot > 1 then round(100.0 * (tot - above - 1) / (tot - 1)) else 100 end,
    'week', wk, 'week_members', wtot, 'week_rank', case when wk > 0 then wabove + 1 else null end,
    'week_ahead', case when wk > 0 and wtot > 1 then round(100.0 * (wtot - wabove - 1) / (wtot - 1)) else null end);
end $$;
revoke all on function public.game_standing() from public, anon;
grant execute on function public.game_standing() to authenticated;

create or replace function public.game_board_set(p_on boolean, p_nick text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); nk text; lw text; cur record;
begin
  if u is null then raise exception 'not signed in'; end if;
  insert into member_game (user_id) values (u) on conflict (user_id) do nothing;
  select board, nick, nick_at into cur from member_game where user_id = u;
  if not coalesce(p_on, false) then
    update member_game set board = false where user_id = u;
    return jsonb_build_object('ok', true, 'board', false, 'nick', cur.nick);
  end if;
  nk := regexp_replace(btrim(coalesce(p_nick, cur.nick, '')), '\s+', ' ', 'g');
  if char_length(nk) < 3 or char_length(nk) > 20 then return jsonb_build_object('ok', false, 'why', 'length'); end if;
  if nk !~ '^[[:alnum:]][[:alnum:] ._-]*$' then return jsonb_build_object('ok', false, 'why', 'chars'); end if;
  if nk ~ '[0-9]{6,}' then return jsonb_build_object('ok', false, 'why', 'chars'); end if;
  lw := lower(regexp_replace(nk, '[ ._-]', '', 'g'));
  -- words a nickname can't contain anywhere, then whole words it can't use
  if lw ~ '(fuck|shit|bitch|cunt|nigg|whore|porn|hitler|sharmoot|khawal|admin|moderator|hematologyacademy)'
     or lower(nk) ~ '\m(rape|sex|dick|pussy|fag|slut|nazi|kos|ars|a7a|zeb|kalb|manyak|owner|support|official|staff)\M' then
    return jsonb_build_object('ok', false, 'why', 'word');
  end if;
  if exists (select 1 from member_game where lower(nick) = lower(nk) and user_id <> u) then
    return jsonb_build_object('ok', false, 'why', 'taken');
  end if;
  if cur.nick is not null and cur.nick <> nk and cur.nick_at > now() - interval '1 hour' then
    return jsonb_build_object('ok', false, 'why', 'soon');
  end if;
  update member_game set board = true, nick = nk, nick_at = case when cur.nick is distinct from nk then now() else nick_at end
  where user_id = u;
  return jsonb_build_object('ok', true, 'board', true, 'nick', nk);
end $$;
revoke all on function public.game_board_set(boolean, text) from public, anon;
grant execute on function public.game_board_set(boolean, text) to authenticated;

-- p_kind: 'all' (points) or 'week' (questions solved in the last 7 days). Top 50, plus the caller's own row.
create or replace function public.game_board(p_kind text default 'all')
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare u uuid := auth.uid(); rows jsonb; me jsonb; since date := current_date - 6; own boolean := false;
begin
  if u is null then raise exception 'not signed in'; end if;
  begin own := coalesce(public.is_owner(), false); exception when others then own := false; end;
  with t as (
    select g.user_id, g.nick, g.level, g.score, g.answered,
           coalesce((select sum(n) from member_game_day d where d.user_id = g.user_id and d.day >= since), 0)::integer wk
    from member_game g where g.board and g.nick is not null and g.answered > 0),
  r as (
    select t.*, rank() over (order by case when p_kind = 'week' then t.wk else t.score end desc) rk
    from t where p_kind <> 'week' or t.wk > 0)
  select coalesce((select jsonb_agg(jsonb_build_object('r', rk, 'n', nick, 'l', level, 's', score, 'a', answered, 'w', wk,
           'me', user_id = u) order by rk, nick) from (select * from r order by rk, nick limit 50) x), '[]'::jsonb),
         (select jsonb_build_object('r', rk, 'n', nick, 'l', level, 's', score, 'a', answered, 'w', wk, 'me', true) from r where user_id = u)
  into rows, me;
  return jsonb_build_object('rows', rows, 'me', me, 'kind', case when p_kind = 'week' then 'week' else 'all' end,
    'joined', (select jsonb_build_object('board', board, 'nick', nick) from member_game where user_id = u), 'owner', own);
end $$;
revoke all on function public.game_board(text) from public, anon;
grant execute on function public.game_board(text) to authenticated;

create or replace function public.game_board_hide(p_nick text)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not public.is_owner() then raise exception 'not owner'; end if;
  update member_game set board = false, nick = null, nick_at = now() where lower(nick) = lower(p_nick);
end $$;
revoke all on function public.game_board_hide(text) from public, anon;
grant execute on function public.game_board_hide(text) to authenticated;
