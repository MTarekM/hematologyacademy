-- Admin additions z1104 (Mo, Dec 27): full lists, reply by email to Contact us messages, members by country from the internet address.
-- Safe to run more than once. Sends nothing by itself.

-- 1. Lists without a row cap (the app pages through them 1,000 rows at a time)
create or replace function public.owner_list_contact_messages(p_limit integer default 100)
returns table(id uuid, created_at timestamptz, name text, email text, topic text, message text, device_id text, read_at timestamptz, done_at timestamptz)
language plpgsql security definer set search_path to 'public' as $function$
begin
  if not public.is_owner() then raise exception 'not owner'; end if;
  return query select m.id, m.created_at, m.name, m.email, m.topic, m.message, m.device_id, m.read_at, m.done_at
  from public.contact_messages m
  order by (m.done_at is not null), (m.read_at is not null), m.created_at desc, m.id
  limit greatest(1, coalesce(p_limit, 100));
end $function$;

create or replace function public.owner_protect_list()
returns table(email text, blocked boolean, watermark boolean, last_sign_in timestamptz)
language plpgsql stable security definer set search_path to 'public' as $function$
begin
  if not public.is_owner() then raise exception 'not owner'; end if;
  return query select u.email::text, coalesce(p.blocked, true), coalesce(p.watermark, true), u.last_sign_in_at
  from auth.users u left join public.learner_protect p on p.email = lower(u.email)
  where u.email is not null order by u.last_sign_in_at desc nulls last, u.email;
end; $function$;

create or replace function public.owner_download_stats()
returns table(email text, last_hour bigint, last_24h bigint, last_7d bigint, last_seen timestamptz)
language plpgsql stable security definer set search_path to 'public' as $function$
begin
  if not public.is_owner() then raise exception 'not owner'; end if;
  return query select d.email,
    count(*) filter (where d.at > now() - interval '1 hour'),
    count(*) filter (where d.at > now() - interval '24 hours'),
    count(*) filter (where d.at > now() - interval '7 days'), max(d.at)
  from public.download_log d where d.at > now() - interval '7 days'
  group by d.email order by 2 desc, 5 desc, 1;
end; $function$;

-- 2. Reply by email to a Contact us message. It rides the same queue as "email all members",
--    so the two Gmail senders send it; replies go before any group email.
alter table public.broadcasts add column if not exists reply_to uuid;
create index if not exists broadcasts_reply_to on public.broadcasts (reply_to) where reply_to is not null;

create or replace function public.owner_reply_contact(p_id uuid, p_subject text, p_body text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare m record; v_id bigint; v_to text; v_body text;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  select * into m from contact_messages where id = p_id;
  if not found then raise exception 'message not found'; end if;
  v_to := lower(trim(coalesce(m.email, '')));
  if v_to !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then raise exception 'this message has no email to reply to'; end if;
  if length(trim(coalesce(p_subject, ''))) < 3 or length(p_subject) > 150 then raise exception 'subject must be 3 to 150 characters'; end if;
  if length(trim(coalesce(p_body, ''))) < 2 or length(p_body) > 10000 then raise exception 'reply must be 2 to 10000 characters'; end if;
  if exists (select 1 from broadcasts where reply_to = p_id and body like trim(p_body) || '%' and created_at > now() - interval '10 minutes') then
    raise exception 'this reply was already sent a few minutes ago'; end if;
  v_body := trim(p_body) || E'\n\n----\nYour message (' || to_char(m.created_at at time zone 'Africa/Cairo', 'YYYY-MM-DD HH24:MI') || E' Cairo time):\n' || left(coalesce(m.message, ''), 3000);
  insert into broadcasts(subject, body, audience, created_by, total, status, reply_to)
    values (trim(p_subject), v_body, 'reply', auth.uid(), 1, 'sending', p_id) returning id into v_id;
  insert into broadcast_queue(broadcast_id, email) values (v_id, v_to);
  update contact_messages set read_at = coalesce(read_at, now()) where id = p_id;
  insert into audit_log(actor, action, subject) values (auth.uid(), 'contact.reply', v_to);
  return jsonb_build_object('id', v_id, 'email', v_to);
end $$;

create or replace function public.owner_contact_replies()
returns table(message_id uuid, replied_at timestamptz, sent_at timestamptz, failed boolean, status text, replies bigint)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_owner() then raise exception 'admin only'; end if;
  return query
  select distinct on (b.reply_to) b.reply_to, b.created_at, q.sent_at, (q.sent_at is null and q.attempts >= 5), b.status,
    count(*) over (partition by b.reply_to)
  from broadcasts b left join broadcast_queue q on q.broadcast_id = b.id
  where b.reply_to is not null order by b.reply_to, b.id desc;
end $$;

-- group-email history shows group emails only
create or replace function public.owner_broadcast_list()
returns table(id bigint, subject text, audience text, created_at timestamptz, status text, total int, sent bigint, failed bigint, waiting bigint, last_sent timestamptz)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_owner() then raise exception 'admin only'; end if;
  return query
  select b.id, b.subject, b.audience, b.created_at, b.status, b.total,
    count(q.id) filter (where q.sent_at is not null),
    count(q.id) filter (where q.sent_at is null and q.attempts >= 5),
    count(q.id) filter (where q.sent_at is null and q.attempts < 5),
    max(q.sent_at)
  from broadcasts b left join broadcast_queue q on q.broadcast_id = b.id
  where b.reply_to is null
  group by b.id order by b.id desc limit 20;
end $$;

create or replace function public.mailer_broadcast_pending(p_secret text, p_limit int default 5)
returns table(id bigint, email text, subject text, body text)
language plpgsql security definer set search_path = '' as $$
#variable_conflict use_column
begin
  if not private.mailer_ok(p_secret) then raise exception 'not allowed'; end if;
  update public.broadcast_queue q set claimed_at = null
    where q.sent_at is null and q.claimed_at < now() - interval '30 minutes';
  return query
  with picked as (
    select q.id from public.broadcast_queue q join public.broadcasts b on b.id = q.broadcast_id
    where q.sent_at is null and q.claimed_at is null and q.attempts < 5 and b.status = 'sending'
    order by (b.reply_to is null), q.broadcast_id, q.id limit greatest(1, least(coalesce(p_limit, 5), 25))
    for update of q skip locked),
  upd as (update public.broadcast_queue q set claimed_at = now() from picked p where q.id = p.id returning q.id, q.email, q.broadcast_id)
  select u.id, u.email, b.subject, b.body from upd u join public.broadcasts b on b.id = u.broadcast_id;
end $$;

-- 3. Country from the internet address. Supabase's network (Cloudflare) tells the database each visitor's
--    country in the cf-ipcountry header. Only the two-letter country is kept, never the address itself.
create table if not exists private.user_country (
  user_id uuid primary key, country text not null, first_seen timestamptz not null default now(), updated_at timestamptz not null default now());
alter table public.access_requests add column if not exists country text;

create or replace function private.req_country() returns text language sql stable set search_path = '' as $$
  select case when c ~ '^[A-Z]{2}$' and c not in ('XX', 'T1') then c end
  from (select upper(coalesce(nullif(current_setting('request.headers', true), ''), '{}')::jsonb ->> 'cf-ipcountry') c) x
$$;

create or replace function private.note_country(p_uid uuid) returns void language plpgsql security definer set search_path = '' as $$
declare c text;
begin
  if p_uid is null then return; end if;
  c := private.req_country();
  if c is null then return; end if;
  insert into private.user_country as uc (user_id, country) values (p_uid, c)
  on conflict (user_id) do update set country = excluded.country, updated_at = now()
  where uc.country is distinct from excluded.country or uc.updated_at < now() - interval '1 day';
exception when others then null;
end $$;

create or replace function public.note_activity()
returns void language plpgsql security definer set search_path to 'public' as $function$
begin
  if auth.uid() is null then return; end if;
  insert into public.learner_activity (user_id, day, last_seen_at) values (auth.uid(), current_date, now())
  on conflict (user_id, day) do update set last_seen_at = now();
  perform private.note_country(auth.uid());
end $function$;

create or replace function private.request_country() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if new.country is null then new.country := private.req_country(); end if;
  return new;
exception when others then return new;
end $$;
drop trigger if exists request_country on public.access_requests;
create trigger request_country before insert on public.access_requests for each row execute function private.request_country();

create or replace function private.admin_stats_ip() returns jsonb language sql stable security definer set search_path = '' as $$
  with mem as (
    select m.email, uc.country c,
      exists (select 1 from public.entitlements e where e.user_id = u.id and e.status = 'active' and e.ends_at > now()) act
    from public.members m
    left join auth.users u on lower(u.email) = lower(m.email)
    left join private.user_country uc on uc.user_id = u.id
    where m.removed_at is null)
  select jsonb_build_object(
    'ip_countries', (select coalesce(jsonb_agg(jsonb_build_object('code', c, 'members', n, 'active', a) order by n desc, c), '[]'::jsonb)
                     from (select c, count(*) n, count(*) filter (where act) a from mem where c is not null group by c) x),
    'ip_known', (select count(*) from mem where c is not null),
    'ip_members', (select count(*) from mem),
    'ip_requests', (select coalesce(jsonb_agg(jsonb_build_object('code', country, 'requests', n) order by n desc, country), '[]'::jsonb)
                    from (select country, count(*) n from public.access_requests where country is not null group by country) r),
    'ip_since', (select min(first_seen) from private.user_country))
$$;

create or replace function public.owner_stats(p_refresh boolean default false) returns jsonb language plpgsql security definer set search_path = public as $$
declare c record; v jsonb; x jsonb;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  select * into c from private.admin_stats_cache where id = 1;
  if c.data is not null and (c.computed_at > now() - interval '10 minutes') and not (coalesce(p_refresh, false) and c.computed_at < now() - interval '1 minute') then return c.data; end if;
  v := private.compute_admin_stats();
  x := private.admin_stats_extra();
  v := jsonb_set(v || (x - 'admins_n'), '{members,admins}', x -> 'admins_n');
  begin v := v || private.admin_stats_ip(); exception when others then null; end;
  insert into private.admin_stats_cache(id, data, computed_at) values (1, v, now())
  on conflict (id) do update set data = excluded.data, computed_at = excluded.computed_at;
  return v;
end $$;

revoke all on table private.user_country from public, anon, authenticated;
revoke all on function private.req_country(), private.note_country(uuid), private.request_country(), private.admin_stats_ip() from public, anon, authenticated;
revoke all on function public.owner_reply_contact(uuid, text, text), public.owner_contact_replies() from public, anon;
grant execute on function public.owner_reply_contact(uuid, text, text), public.owner_contact_replies() to authenticated;
delete from private.admin_stats_cache;
