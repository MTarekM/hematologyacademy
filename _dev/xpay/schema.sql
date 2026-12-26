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

-- Gives the paid days through the app's own owner steps (the same ones the Admin screen uses),
-- acting as the owner for this one call. Only the Edge Function (service role) may run it.
create or replace function public.xpay_apply_grant(p_order uuid, p_owner_email text)
returns text
language plpgsql
security definer
set search_path = public, auth
as $$
declare
  o public.xpay_orders;
  owner_id uuid;
  claims text;
  msg text := '';
begin
  select * into o from public.xpay_orders where id = p_order for update;
  if not found then raise exception 'no such order'; end if;
  if o.status = 'granted' then return 'already'; end if;
  if o.status <> 'paid' then raise exception 'order is not paid'; end if;

  select id into owner_id from auth.users where lower(email) = lower(p_owner_email) limit 1;
  if owner_id is null then raise exception 'owner account not found'; end if;

  claims := json_build_object('sub', owner_id, 'email', lower(p_owner_email), 'role', 'authenticated')::text;
  perform set_config('request.jwt.claims', claims, true);
  perform set_config('request.jwt.claim.sub', owner_id::text, true);
  perform set_config('request.jwt.claim.email', lower(p_owner_email), true);
  perform set_config('request.jwt.claim.role', 'authenticated', true);

  begin
    perform public.owner_approve_member(o.email);
  exception when others then
    msg := 'approve: ' || sqlerrm || '; ';   -- already approved is fine
  end;

  perform public.owner_grant(o.email, o.days, 'all');   -- an error here rolls back and is reported

  update public.xpay_orders set status = 'granted', granted_at = now(), error = nullif(msg, '') where id = o.id;
  return 'granted';
end $$;

revoke all on function public.xpay_apply_grant(uuid, text) from public, anon, authenticated;
grant execute on function public.xpay_apply_grant(uuid, text) to service_role;
