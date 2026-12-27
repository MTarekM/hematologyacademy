-- Hematology Academy admin additions (Dec 27): access renewal + auto-renew, email all members, app statistics.
-- Everything is admin-only on the server (is_owner()), or mailer-secret-only for the two Gmail senders.
-- Nothing here sends mail or renews anyone by itself: auto-renew starts OFF, broadcasts start empty.

-- ---------- settings ----------
create table if not exists public.admin_access_settings (
  id int primary key default 1 check (id = 1),
  auto_renew_all boolean not null default false,
  renew_days int not null default 30 check (renew_days between 1 and 365),
  updated_at timestamptz not null default now(),
  updated_by uuid);
insert into public.admin_access_settings (id) values (1) on conflict (id) do nothing;
alter table public.admin_access_settings enable row level security;
revoke all on public.admin_access_settings from anon, authenticated;

-- per member: null = follow the global switch, true = always renew, false = never renew
alter table public.members add column if not exists auto_renew boolean;

-- ---------- one access end per user ----------
create or replace function private.access_end(p_uid uuid) returns timestamptz
language sql stable security definer set search_path = '' as $$
  select max(e.ends_at) from public.entitlements e where e.user_id = p_uid and e.status = 'active'
$$;

create or replace function public.owner_access_settings()
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare s public.admin_access_settings;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  select * into s from public.admin_access_settings where id = 1;
  return jsonb_build_object('auto_renew_all', s.auto_renew_all, 'renew_days', s.renew_days, 'updated_at', s.updated_at);
end $$;

create or replace function public.owner_set_access_settings(p_auto_renew_all boolean, p_renew_days int)
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if not is_owner() then raise exception 'admin only'; end if;
  if p_renew_days is null or p_renew_days < 1 or p_renew_days > 365 then raise exception 'days must be 1 to 365'; end if;
  update public.admin_access_settings set auto_renew_all = coalesce(p_auto_renew_all, false), renew_days = p_renew_days,
    updated_at = now(), updated_by = auth.uid() where id = 1;
  insert into audit_log(actor, action, subject) values (auth.uid(), 'access.settings',
    'auto-renew all ' || case when p_auto_renew_all then 'on' else 'off' end || ', ' || p_renew_days || ' days');
  return public.owner_access_settings();
end $$;

-- members with their access end, last day seen and auto-renew choice (about 500 rows; loaded when the panel opens)
create or replace function public.owner_access_list()
returns table(email text, signed_in boolean, access_end timestamptz, last_seen date, auto_renew boolean, removed boolean, is_admin boolean, approved_at timestamptz)
language plpgsql stable security definer set search_path = public as $$
begin
  if not is_owner() then raise exception 'admin only'; end if;
  return query
  select m.email, u.id is not null,
    (select max(e.ends_at) from entitlements e where e.user_id = u.id and e.status = 'active'),
    (select max(la.day) from learner_activity la where la.user_id = u.id),
    m.auto_renew, m.removed_at is not null, coalesce(m.is_admin_flag, false), m.approved_at
  from members m left join auth.users u on lower(u.email) = m.email
  order by m.approved_at desc nulls last;
end $$;

create or replace function public.owner_set_auto_renew(p_email text, p_value boolean)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not is_owner() then raise exception 'admin only'; end if;
  update members set auto_renew = p_value where email = lower(trim(p_email));
  if not found then raise exception 'not on the members list'; end if;
  insert into audit_log(actor, action, subject) values (auth.uid(), 'access.auto_renew',
    lower(trim(p_email)) || ' ' || coalesce(p_value::text, 'follow global'));
end $$;

-- add days to one member (from their current end if still active, else from now)
create or replace function public.owner_renew(p_email text, p_days int default null)
returns timestamptz language plpgsql security definer set search_path = public as $$
declare v_days int; v_uid uuid; v_cur timestamptz; v_end timestamptz;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  v_days := coalesce(p_days, (select renew_days from admin_access_settings where id = 1), 30);
  if v_days < 1 or v_days > 365 then raise exception 'days must be 1 to 365'; end if;
  if not exists (select 1 from members where email = lower(trim(p_email)) and removed_at is null) then
    raise exception 'not on the members list'; end if;
  select id into v_uid from auth.users where lower(email) = lower(trim(p_email));
  if v_uid is null then raise exception 'user has not signed in yet'; end if;
  select max(ends_at) into v_cur from entitlements where user_id = v_uid and status = 'active' and ends_at > now();
  v_end := least(coalesce(v_cur, now()) + make_interval(days => v_days), now() + interval '3650 days');
  insert into entitlements(user_id, source, plan, amount, ends_at) values (v_uid, 'owner_renew', 'all', 0, v_end);
  insert into audit_log(actor, action, subject) values (auth.uid(), 'access.renew', lower(trim(p_email)) || ' +' || v_days || 'd');
  return v_end;
end $$;

-- who a bulk renewal reaches. scope: active | expiring7 | expired30 | expired | all_signed_in
create or replace function private.renew_targets(p_scope text)
returns table(uid uuid, email text, cur_end timestamptz)
language sql stable security definer set search_path = '' as $$
  select u.id, m.email, a.e
  from public.members m join auth.users u on lower(u.email) = m.email
  left join lateral (select max(e.ends_at) e from public.entitlements e where e.user_id = u.id and e.status = 'active') a on true
  where m.removed_at is null and case p_scope
    when 'active' then a.e > now()
    when 'expiring7' then a.e > now() and a.e <= now() + interval '7 days'
    when 'expired30' then a.e <= now() and a.e > now() - interval '30 days'
    when 'expired' then a.e <= now()
    when 'all_signed_in' then true
    else false end
$$;

create or replace function public.owner_renew_all(p_scope text, p_days int default null, p_dry_run boolean default true)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v_days int; n int;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  if p_scope not in ('active','expiring7','expired30','expired','all_signed_in') then raise exception 'unknown group'; end if;
  v_days := coalesce(p_days, (select renew_days from admin_access_settings where id = 1), 30);
  if v_days < 1 or v_days > 365 then raise exception 'days must be 1 to 365'; end if;
  if p_dry_run then
    select count(*) into n from private.renew_targets(p_scope);
    return jsonb_build_object('count', n, 'days', v_days, 'done', false);
  end if;
  insert into entitlements(user_id, source, plan, amount, ends_at)
  select t.uid, 'owner_renew_all', 'all', 0,
         least(greatest(coalesce(t.cur_end, now()), now()) + make_interval(days => v_days), now() + interval '3650 days')
  from private.renew_targets(p_scope) t;
  get diagnostics n = row_count;
  insert into audit_log(actor, action, subject) values (auth.uid(), 'access.renew_all', p_scope || ' +' || v_days || 'd, ' || n || ' members');
  return jsonb_build_object('count', n, 'days', v_days, 'done', true);
end $$;

-- auto-renew, once a day: members whose access ends within the next day (or ended in the last 3 days)
-- get the set number of days, when their own switch is on, or it follows the global switch and that is on.
create or replace function private.auto_renew_tick()
returns int language plpgsql security definer set search_path = '' as $$
declare s public.admin_access_settings; n int;
begin
  select * into s from public.admin_access_settings where id = 1;
  insert into public.entitlements(user_id, source, plan, amount, ends_at)
  select t.uid, 'auto_renew', 'all', 0, greatest(t.cur_end, now()) + make_interval(days => s.renew_days)
  from private.renew_targets('all_signed_in') t join public.members m on m.email = t.email
  where (m.auto_renew is true or (m.auto_renew is null and s.auto_renew_all))
    and t.cur_end is not null and t.cur_end < now() + interval '1 day' and t.cur_end > now() - interval '3 days';
  get diagnostics n = row_count;
  if n > 0 then insert into public.audit_log(action, subject) values ('access.auto_renew_run', n || ' members +' || s.renew_days || 'd'); end if;
  return n;
end $$;

do $$ begin
  if exists (select 1 from cron.job where jobname = 'auto-renew-access') then perform cron.unschedule('auto-renew-access'); end if;
  perform cron.schedule('auto-renew-access', '15 0 * * *', 'select private.auto_renew_tick();');
end $$;

-- ---------- email all members ----------
create table if not exists public.broadcasts (
  id bigserial primary key, subject text not null, body text not null, audience text not null,
  created_at timestamptz not null default now(), created_by uuid, total int not null default 0,
  status text not null default 'sending', cancelled_at timestamptz, done_at timestamptz);
create table if not exists public.broadcast_queue (
  id bigserial primary key, broadcast_id bigint not null references public.broadcasts(id) on delete cascade,
  email text not null, claimed_at timestamptz, sent_at timestamptz, sent_by text, attempts int not null default 0,
  last_error text, unique (broadcast_id, email));
create index if not exists broadcast_queue_waiting on public.broadcast_queue (broadcast_id, id) where sent_at is null;
alter table public.broadcasts enable row level security;
alter table public.broadcast_queue enable row level security;
revoke all on public.broadcasts, public.broadcast_queue from anon, authenticated;

-- audience: members | active | expiring7 | expired | no_access
create or replace function private.audience_emails(p_aud text)
returns table(email text) language sql stable security definer set search_path = '' as $$
  select m.email from public.members m
  left join auth.users u on lower(u.email) = m.email
  left join lateral (select max(e.ends_at) e from public.entitlements e where e.user_id = u.id and e.status = 'active') a on true
  where m.removed_at is null and m.email like '%@%.%' and case p_aud
    when 'members' then true
    when 'active' then a.e > now()
    when 'expiring7' then a.e > now() and a.e <= now() + interval '7 days'
    when 'expired' then a.e <= now()
    when 'no_access' then a.e is null or a.e <= now()
    else false end
$$;

-- the two Gmail senders send about 100 each a day; code emails share the same daily limit
create or replace function private.mail_load() returns jsonb language sql stable security definer set search_path = '' as $$
  select jsonb_build_object(
    'codes_waiting', (select count(*) from public.code_mail_queue where sent_at is null and attempts < 5),
    'broadcast_waiting', (select count(*) from public.broadcast_queue q join public.broadcasts b on b.id = q.broadcast_id
                           where q.sent_at is null and q.attempts < 5 and b.status = 'sending'),
    'sent_24h', (select count(*) from public.code_mail_queue where sent_at > now() - interval '1 day')
              + (select count(*) from public.broadcast_queue where sent_at > now() - interval '1 day'),
    'senders', (select count(*) from private.mailer_secrets))
$$;

create or replace function public.owner_broadcast_preview(p_audience text)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare n int; load jsonb;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  select count(*) into n from private.audience_emails(p_audience);
  load := private.mail_load();
  return jsonb_build_object('count', n) || load;
end $$;

create or replace function public.owner_broadcast_send(p_subject text, p_body text, p_audience text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v_id bigint; n int;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  if length(trim(coalesce(p_subject, ''))) < 3 or length(p_subject) > 150 then raise exception 'subject must be 3 to 150 characters'; end if;
  if length(trim(coalesce(p_body, ''))) < 10 or length(p_body) > 10000 then raise exception 'message must be 10 to 10000 characters'; end if;
  if p_audience not in ('members','active','expiring7','expired','no_access') then raise exception 'unknown group'; end if;
  if exists (select 1 from broadcasts where subject = trim(p_subject) and created_at > now() - interval '10 minutes') then
    raise exception 'this message was already sent a few minutes ago'; end if;
  insert into broadcasts(subject, body, audience, created_by) values (trim(p_subject), p_body, p_audience, auth.uid()) returning id into v_id;
  insert into broadcast_queue(broadcast_id, email) select distinct v_id, lower(a.email) from private.audience_emails(p_audience) a;
  get diagnostics n = row_count;
  update broadcasts set total = n, status = case when n = 0 then 'done' else 'sending' end where id = v_id;
  insert into audit_log(actor, action, subject) values (auth.uid(), 'broadcast.send', '#' || v_id || ' to ' || n || ' (' || p_audience || ')');
  return jsonb_build_object('id', v_id, 'total', n);
end $$;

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
  group by b.id order by b.id desc limit 20;
end $$;

create or replace function public.owner_broadcast_cancel(p_id bigint)
returns void language plpgsql security definer set search_path = public as $$
begin
  if not is_owner() then raise exception 'admin only'; end if;
  update broadcasts set status = 'cancelled', cancelled_at = now() where id = p_id and status = 'sending';
  insert into audit_log(actor, action, subject) values (auth.uid(), 'broadcast.cancel', '#' || p_id);
end $$;

create or replace function private.mailer_label(p_secret text) returns text language sql stable security definer set search_path = '' as $$
  select coalesce(nullif(m.label, ''), left(m.hash, 6)) from private.mailer_secrets m
  where m.hash = encode(extensions.digest(p_secret, 'sha256'), 'hex')
$$;

-- for the Gmail senders: hand out broadcast rows once each (claim), then mark them sent or failed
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
    order by q.broadcast_id, q.id limit greatest(1, least(coalesce(p_limit, 5), 25))
    for update of q skip locked),
  upd as (update public.broadcast_queue q set claimed_at = now() from picked p where q.id = p.id returning q.id, q.email, q.broadcast_id)
  select u.id, u.email, b.subject, b.body from upd u join public.broadcasts b on b.id = u.broadcast_id;
end $$;

create or replace function public.mailer_broadcast_mark(p_secret text, p_id bigint, p_error text default null)
returns void language plpgsql security definer set search_path = '' as $$
declare v_b bigint;
begin
  if not private.mailer_ok(p_secret) then raise exception 'not allowed'; end if;
  if p_error is null then
    update public.broadcast_queue set sent_at = coalesce(sent_at, now()), sent_by = private.mailer_label(p_secret),
      attempts = attempts + 1, last_error = null where id = p_id returning broadcast_id into v_b;
  else
    update public.broadcast_queue set claimed_at = null, attempts = attempts + 1, last_error = left(p_error, 300)
      where id = p_id and sent_at is null returning broadcast_id into v_b;
  end if;
  if v_b is not null and not exists (select 1 from public.broadcast_queue where broadcast_id = v_b and sent_at is null and attempts < 5) then
    update public.broadcasts set status = 'done', done_at = now() where id = v_b and status = 'sending';
  end if;
end $$;

-- code emails: remember which sender sent each (for the per-sender statistic). Same as before plus sent_by.
alter table public.code_mail_queue add column if not exists sent_by text;
create or replace function public.mailer_mark_sent(p_secret text, p_id bigint, p_error text default null)
returns void language plpgsql security definer set search_path to '' as $$
begin
  if not private.mailer_ok(p_secret) then raise exception 'not allowed'; end if;
  if p_error is null then
    update public.code_mail_queue set sent_at = coalesce(sent_at, now()), sent_by = coalesce(sent_by, private.mailer_label(p_secret)),
      attempts = attempts + 1, last_error = null where request_id = p_id;
    insert into public.audit_log(action, subject) values ('request.code_emailed', p_id::text);
  else
    update public.code_mail_queue set claimed_at = null, attempts = attempts + 1, last_error = left(p_error, 300)
      where request_id = p_id and sent_at is null;
  end if;
end $$;

-- ---------- statistics (cached, recomputed at most every 10 minutes, or on Refresh at most once a minute) ----------
create table if not exists private.admin_stats_cache (id int primary key, data jsonb not null, computed_at timestamptz not null);

create or replace function private.compute_admin_stats() returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare r jsonb; tz text := 'Africa/Cairo'; d0 date := (now() at time zone 'Africa/Cairo')::date;
begin
  with
  mem as (select m.*, u.id uid, u.created_at u_created from public.members m left join auth.users u on lower(u.email) = m.email),
  acc as (select mem.*, (select max(e.ends_at) from public.entitlements e where e.user_id = mem.uid and e.status = 'active') aend from mem),
  days as (select generate_series(d0 - 13, d0, interval '1 day')::date d)
  select jsonb_build_object(
    'computed_at', now(),
    'members', jsonb_build_object(
      'total', (select count(*) from mem where removed_at is null),
      'removed', (select count(*) from mem where removed_at is not null),
      'admins', (select count(*) from mem where removed_at is null and is_admin_flag),
      'signed_in', (select count(*) from mem where removed_at is null and uid is not null),
      'never_signed_in', (select count(*) from mem where removed_at is null and uid is null),
      'registered', (select count(*) from auth.users)),
    'access', jsonb_build_object(
      'active', (select count(*) from acc where removed_at is null and aend > now()),
      'expiring_3d', (select count(*) from acc where removed_at is null and aend > now() and aend <= now() + interval '3 days'),
      'expiring_7d', (select count(*) from acc where removed_at is null and aend > now() and aend <= now() + interval '7 days'),
      'expired', (select count(*) from acc where removed_at is null and aend <= now()),
      'never_redeemed', (select count(*) from acc where removed_at is null and aend is null),
      'auto_renew_on', (select count(*) from acc a, public.admin_access_settings s where s.id = 1 and a.removed_at is null
                          and (a.auto_renew is true or (a.auto_renew is null and s.auto_renew_all))),
      'auto_renew_all', (select auto_renew_all from public.admin_access_settings where id = 1),
      'paid_orders', (select count(*) from public.xpay_orders where paid_at is not null),
      'paid_egp', (select coalesce(sum(amount_egp), 0) from public.xpay_orders where paid_at is not null),
      'paid_orders_30d', (select count(*) from public.xpay_orders where paid_at > now() - interval '30 days')),
    'requests', jsonb_build_object(
      'total', (select count(*) from public.access_requests),
      'open', (select count(*) from public.access_requests where status = 'open'),
      'approved', (select count(*) from public.access_requests where status = 'approved'),
      'declined', (select count(*) from public.access_requests where status in ('declined','rejected','denied')),
      'last_24h', (select count(*) from public.access_requests where created_at > now() - interval '1 day')),
    'codes', jsonb_build_object(
      'total', (select count(*) from public.promo_codes),
      'redeemed_total', (select count(*) from public.redemptions),
      'redeemed_24h', (select count(*) from public.redemptions where at > now() - interval '1 day')),
    'mail', private.mail_load() || jsonb_build_object(
      'codes_failed', (select count(*) from public.code_mail_queue where sent_at is null and attempts >= 5),
      'codes_sent_total', (select count(*) from public.code_mail_queue where sent_at is not null),
      'by_sender_24h', (select coalesce(jsonb_object_agg(s, n), '{}'::jsonb) from (
          select coalesce(sent_by, 'before tracking') s, count(*) n from (
            select sent_by from public.code_mail_queue where sent_at > now() - interval '1 day'
            union all select sent_by from public.broadcast_queue where sent_at > now() - interval '1 day') x group by 1) y)),
    'activity', jsonb_build_object(
      'today', (select count(distinct user_id) from public.learner_activity where day = current_date),
      'last_7d', (select count(distinct user_id) from public.learner_activity where day >= current_date - 6),
      'last_30d', (select count(distinct user_id) from public.learner_activity where day >= current_date - 29)),
    'devices', jsonb_build_object(
      'active', (select count(*) from public.devices where revoked_at is null),
      'users_with_devices', (select count(distinct user_id) from public.devices where revoked_at is null),
      'seen_24h', (select count(*) from public.devices where revoked_at is null and last_seen > now() - interval '1 day'),
      'removals_7d', (select count(*) from public.device_removals where at > now() - interval '7 days')),
    'content', jsonb_build_object(
      'downloads_24h', (select count(*) from public.download_log where at > now() - interval '1 day'),
      'downloads_7d', (select count(*) from public.download_log where at > now() - interval '7 days'),
      'downloaders_7d', (select count(distinct email) from public.download_log where at > now() - interval '7 days'),
      'flags_open', (select count(*) from public.question_flags where resolved_at is null),
      'shared_tabs', (select count(*) from public.shared_tabs),
      'ai_questions_7d', (select coalesce(sum(used), 0) from public.ai_abstract_usage where day >= current_date - 6),
      'ai_users_7d', (select count(distinct user_id) from public.ai_abstract_usage where day >= current_date - 6),
      'morph_uploads_7d', (select count(*) from public.morph_upload_log where at > now() - interval '7 days')),
    'messages', jsonb_build_object(
      'total', (select count(*) from public.contact_messages),
      'unread', (select count(*) from public.contact_messages where read_at is null and done_at is null),
      'not_done', (select count(*) from public.contact_messages where done_at is null)),
    'daily', (select jsonb_agg(jsonb_build_object(
        'day', d,
        'signups', (select count(*) from auth.users where (created_at at time zone tz)::date = d),
        'requests', (select count(*) from public.access_requests where (created_at at time zone tz)::date = d),
        'redeemed', (select count(*) from public.redemptions where (at at time zone tz)::date = d),
        'emails', (select count(*) from public.code_mail_queue where (sent_at at time zone tz)::date = d)
                + (select count(*) from public.broadcast_queue where (sent_at at time zone tz)::date = d),
        'active', (select count(distinct user_id) from public.learner_activity where day = d),
        'downloads', (select count(*) from public.download_log where (at at time zone tz)::date = d)) order by d) from days)
  ) into r;
  return r;
end $$;

create or replace function public.owner_stats(p_refresh boolean default false)
returns jsonb language plpgsql security definer set search_path = public as $$
declare c record; v jsonb;
begin
  if not is_owner() then raise exception 'admin only'; end if;
  select * into c from private.admin_stats_cache where id = 1;
  if c.data is not null and (c.computed_at > now() - interval '10 minutes')
     and not (coalesce(p_refresh, false) and c.computed_at < now() - interval '1 minute') then
    return c.data;
  end if;
  v := private.compute_admin_stats();
  insert into private.admin_stats_cache(id, data, computed_at) values (1, v, now())
    on conflict (id) do update set data = excluded.data, computed_at = excluded.computed_at;
  return v;
end $$;

revoke all on function private.compute_admin_stats(), private.auto_renew_tick(), private.renew_targets(text),
  private.audience_emails(text), private.mail_load(), private.mailer_label(text), private.access_end(uuid) from public, anon, authenticated;
