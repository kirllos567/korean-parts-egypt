-- 08: customer account (tab). Every order total already adds to the customer's balance (customer_summary.outstanding).
-- This adds ONE payment that comes off the whole tab: it is spread over the customer's oldest unpaid orders first.
-- Safe to run more than once. Nothing is deleted or changed in existing rows.
create or replace function record_customer_payment(p_customer int, p_amount numeric, p_method text, p_paid_at date default current_date,
    p_reference text default null, p_notes text default null, p_key text default null, p_overpay text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
declare o record; due numeric; left_amt numeric; pay numeric; n int := 0; total_open int; applied numeric := 0; excess numeric := 0; parts jsonb := '[]'::jsonb; i int := 0;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_key is not null and exists (select 1 from payments where idempotency_key like p_key || ':%') then
    return jsonb_build_object('duplicate', true);
  end if;
  if p_amount is null or p_amount <= 0 then raise exception 'bad_amount'; end if;
  if p_method not in ('cash', 'bank_transfer', 'mobile_wallet', 'other') then raise exception 'bad_method'; end if;
  if p_paid_at > current_date + 1 then raise exception 'bad_date'; end if;
  perform 1 from customers where id = p_customer for update;
  if not found then raise exception 'not_found'; end if;
  select coalesce(sum(total - amount_paid), 0), count(*) into due, total_open from orders
    where customer_id = p_customer and status not in ('cancelled', 'returned') and total - amount_paid > 0;
  if total_open = 0 then raise exception 'nothing_due'; end if;
  if p_amount > due then
    excess := p_amount - due;
    if p_overpay is null then raise exception 'overpayment:%', excess; end if;
    if p_overpay not in ('credit', 'cap') then raise exception 'bad_overpay'; end if;
  end if;
  left_amt := case when p_overpay = 'cap' then least(p_amount, due) else p_amount end;
  for o in select id, number, total - amount_paid as rem from orders
      where customer_id = p_customer and status not in ('cancelled', 'returned') and total - amount_paid > 0 order by created_at, id for update loop
    i := i + 1; exit when left_amt <= 0;
    -- the last open order receives any excess so it is recorded as customer credit exactly as a single-order payment would be
    if i = total_open and left_amt > o.rem and p_overpay = 'credit' then pay := left_amt; else pay := least(left_amt, o.rem); end if;
    perform record_payment(o.id, pay, p_method, p_paid_at, p_reference, p_notes, case when p_key is null then null else p_key || ':' || o.id end,
                           case when pay > o.rem then 'credit' end);
    parts := parts || jsonb_build_object('order', o.number, 'amount', least(pay, o.rem));
    applied := applied + least(pay, o.rem); left_amt := left_amt - pay;
  end loop;
  return jsonb_build_object('applied', applied, 'excess', excess, 'orders', parts);
end $$;
revoke all on function record_customer_payment(int, numeric, text, date, text, text, text, text) from public;
grant execute on function record_customer_payment(int, numeric, text, date, text, text, text, text) to authenticated;
