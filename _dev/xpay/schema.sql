-- XPay payments for Hematology Academy memberships.
-- Run once in Supabase: SQL Editor > New query > paste this file > Run. Safe to run again.
-- Nothing here holds a key. Keys live only in Edge Functions > Secrets.

create table if not exists public.xpay_orders (
  id               uuid primary key default gen_random_uuid(),
  token            text not null unique,              -- random, in the callback address
  user_id          uuid not null,
  email            text not null,
  plan             text not null,                     -- monthly | yearly
  amount_egp       numeric(10,2) not null,
  days             int not null check (days between 1 and 3650),
  status           text not null default 'pending',   -- pending | paid | granted | failed
  xpay_payment_id  text,
  transaction_uuid text unique,                       -- one payment opens one order only
  error            text,
  created_at       timestamptz not null default now(),
  paid_at          timestamptz,
  granted_at       timestamptz
);
create index if not exists xpay_orders_user on public.xpay_orders (user_id, created_at desc);

alter table public.xpay_orders enable row level security;
drop policy if exists xpay_orders_own on public.xpay_orders;
create policy xpay_orders_own on public.xpay_orders for select to authenticated using (user_id = auth.uid());
revoke insert, update, delete on public.xpay_orders from anon, authenticated;
grant select, insert, update on public.xpay_orders to service_role;  -- the payment server writes orders (missing at first, so checkout got 403 on Dec 27)

-- Gives the paid days the same way the Admin screen's owner_grant does (members + entitlements,
-- added on top of any access the member still has), recorded with source 'xpay' and the amount.
-- Only the Edge Function (service role) may run it.
create or replace function public.xpay_apply_grant(p_order uuid)
returns timestamptz
language plpgsql
security definer
set search_path = public, extensions
as $$
declare
  o public.xpay_orders;
  v_cur timestamptz;
  v_end timestamptz;
begin
  select * into o from public.xpay_orders where id = p_order for update;
  if not found then raise exception 'no such order'; end if;
  if o.status = 'granted' then return null; end if;
  if o.status <> 'paid' then raise exception 'order is not paid'; end if;

  insert into members(email, removed_at) values (lower(trim(o.email)), null)
    on conflict (email) do update set removed_at = null;
  update access_requests set status = 'approved', decided_at = now()
    where email = lower(trim(o.email)) and status = 'open';

  select max(ends_at) into v_cur from entitlements
    where user_id = o.user_id and status = 'active' and ends_at > now();
  v_end := coalesce(v_cur, now()) + (o.days || ' days')::interval;
  insert into entitlements(user_id, source, plan, amount, currency, ref, ends_at)
    values (o.user_id, 'xpay', 'all', o.amount_egp, 'EGP', o.transaction_uuid, v_end);
  insert into audit_log(actor, action, subject)
    values (o.user_id, 'xpay.grant', lower(o.email) || ' +' || o.days || 'd ' || coalesce(o.transaction_uuid, ''));

  update public.xpay_orders set status = 'granted', granted_at = now() where id = o.id;
  return v_end;
end $$;

drop function if exists public.xpay_apply_grant(uuid, text);
revoke all on function public.xpay_apply_grant(uuid) from public, anon, authenticated;
grant execute on function public.xpay_apply_grant(uuid) to service_role;
