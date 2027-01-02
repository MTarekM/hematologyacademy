-- Hematology Academy: "Highlight while you read" (Jan 2027).
-- Each member's highlights, kept until the member removes them. Only the member's own rows are
-- read or written, and only through hl_sync (row-level security on, no table policies).
-- Removing a highlight marks the row deleted so the member's other devices drop it too.
-- Safe to run twice.
create table if not exists public.member_highlights (
  user_id uuid not null references auth.users(id) on delete cascade,
  id text not null check (char_length(id) between 6 and 40),
  g text check (char_length(g) <= 40),
  scope text not null check (char_length(scope) between 1 and 24),
  ctx text check (char_length(ctx) <= 24),
  o integer not null default 0 check (o >= 0),
  q text not null check (char_length(q) between 1 and 600),
  c smallint not null default 0 check (c between 0 and 9),
  deleted boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default clock_timestamp(),
  primary key (user_id, id));
create index if not exists member_highlights_user_updated on public.member_highlights (user_id, updated_at);
alter table public.member_highlights enable row level security;
revoke all on public.member_highlights from anon, authenticated;

-- p_up: up to 400 changes from the device: {i,g,s,x,o,q,c} to add or change, {i,z:true} to remove.
-- p_since: the "until" of the device's last sync (null on first sync).
-- Returns {rows:[{i,g,s,x,o,q,c,z}], until, more}: the member's rows changed after p_since.
create or replace function public.hl_sync(p_up jsonb default '[]'::jsonb, p_since timestamptz default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare
  u uuid := auth.uid();
  r jsonb;
  live integer;
  rows jsonb;
  mx timestamptz;
  n integer;
begin
  if u is null then raise exception 'not signed in'; end if;
  if jsonb_typeof(p_up) = 'array' then
    select count(*) into live from member_highlights where user_id = u and not deleted;
    for r in select value from jsonb_array_elements(p_up) limit 400 loop
      if jsonb_typeof(r) <> 'object' or coalesce(r->>'i', '') !~ '^[A-Za-z0-9_-]{6,40}$' then continue; end if;
      if coalesce(r->>'z', '') = 'true' then
        update member_highlights set deleted = true, updated_at = clock_timestamp()
          where user_id = u and id = r->>'i' and not deleted;
        continue;
      end if;
      if coalesce(r->>'s', '') = '' or coalesce(r->>'q', '') = '' then continue; end if;
      if live >= 20000 and not exists (select 1 from member_highlights where user_id = u and id = r->>'i') then continue; end if;
      insert into member_highlights as h (user_id, id, g, scope, ctx, o, q, c, deleted, updated_at)
      values (u, r->>'i', left(r->>'g', 40), left(r->>'s', 24), left(coalesce(r->>'x', ''), 24),
              case when coalesce(r->>'o', '') ~ '^[0-9]{1,8}$' then (r->>'o')::integer else 0 end,
              left(r->>'q', 600),
              case when coalesce(r->>'c', '') ~ '^[0-9]$' then (r->>'c')::smallint else 0 end,
              false, clock_timestamp())
      on conflict (user_id, id) do update set
        g = excluded.g, scope = excluded.scope, ctx = excluded.ctx, o = excluded.o, q = excluded.q,
        c = excluded.c, deleted = false, updated_at = clock_timestamp();
      live := live + 1;
    end loop;
  end if;
  select coalesce(jsonb_agg(jsonb_build_object('i', t.id, 'g', t.g, 's', t.scope, 'x', t.ctx, 'o', t.o,
           'q', t.q, 'c', t.c, 'z', t.deleted) order by t.updated_at), '[]'::jsonb),
         max(t.updated_at), count(*)
    into rows, mx, n
    from (select * from member_highlights
          where user_id = u and (p_since is null and not deleted or p_since is not null and updated_at > p_since)
          order by updated_at limit 1000) t;
  return jsonb_build_object('rows', rows, 'until', coalesce(mx, p_since), 'more', n >= 1000);
end $$;
revoke all on function public.hl_sync(jsonb, timestamptz) from public, anon;
grant execute on function public.hl_sync(jsonb, timestamptz) to authenticated;
