-- 15 (Site B): the customer changes his own order (same order number) and the shop gets an email with exactly what he changed.
--   waiting for confirmation: he can edit or cancel.   confirmed by the shop: he must cancel first, then he can change it and send it again,
--   and it waits for confirmation again.   Being prepared or later, or partly paid: closed.
-- Run once in Supabase > SQL Editor after 01-14. Safe to run again. Nothing is deleted.
begin;
alter table order_events add column if not exists details jsonb;

-- Emails: a new order, a customer edit, a customer cancellation. (The Google script reads "kind" and "changes".)
drop function if exists send_order_email(int);
create or replace function send_order_email(p_order int, p_kind text default 'placed', p_details jsonb default null) returns text language plpgsql security definer set search_path = public as $$
declare c order_email%rowtype; o orders%rowtype;
begin
  select * into c from order_email where id = 1;
  if not found then return 'email is not set up yet'; end if;
  select * into o from orders where id = p_order;
  if not found then return 'no such order'; end if;
  perform net.http_post(url := c.url, timeout_milliseconds := 20000, body := jsonb_build_object(
    'secret', c.secret, 'kind', p_kind, 'id', o.id, 'number', o.number, 'full_name', o.full_name, 'phone', o.phone,
    'governorate', coalesce((select name_ar from governorates where code = o.governorate_code), ''), 'city', o.city, 'address', o.address, 'notes', o.notes)
    || order_snapshot(o.id) || coalesce(p_details, '{}'));
  return 'sent';
end $$;
revoke all on function send_order_email(int, text, jsonb) from public, anon, authenticated;

create or replace function order_placed_email() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin
    perform send_order_email(new.order_id, case new.note when 'placed' then 'placed' when 'edited by customer' then 'edited' else 'cancelled' end, new.details);
  exception when others then raise warning 'order email: %', sqlerrm; end;
  return new;
end $$;
revoke all on function order_placed_email() from public, anon, authenticated;
drop trigger if exists order_placed_email on order_events;
create trigger order_placed_email after insert on order_events for each row
  when (new.note in ('placed', 'edited by customer', 'cancelled by customer')) execute function order_placed_email();

-- What changed between two item lists, in words: [{t: added|removed|more|less|price, s: "..."}]
create or replace function order_item_changes(a jsonb, b jsonb) returns jsonb language sql stable set search_path = public as $$
  with x as (select coalesce(i->>'product_id', i->>'sku') k, max(i->>'name_ar') n, sum((i->>'quantity')::int) q, max((i->>'unit_price')::numeric) p from jsonb_array_elements(a) i group by 1),
       y as (select coalesce(i->>'product_id', i->>'sku') k, max(i->>'name_ar') n, sum((i->>'quantity')::int) q, max((i->>'unit_price')::numeric) p from jsonb_array_elements(b) i group by 1),
       d as (select coalesce(x.n, y.n) n, x.q oq, y.q nq, x.p op, y.p np from x full join y on x.k = y.k),
       l as (
         select 1 o, n, 'added' t, 'زوّد صنف جديد: ' || n || ' - الكمية ' || nq s from d where oq is null
         union all select 2, n, 'removed', 'شال صنف: ' || n || ' - كانت الكمية ' || oq from d where nq is null
         union all select 3, n, 'more', 'زوّد كمية: ' || n || ' - كانت ' || oq || ' وبقت ' || nq || ' (زيادة ' || (nq - oq) || ')' from d where nq > oq
         union all select 4, n, 'less', 'قلّل كمية: ' || n || ' - كانت ' || oq || ' وبقت ' || nq || ' (نقص ' || (oq - nq) || ')' from d where nq < oq
         union all select 5, n, 'price', 'السعر اتحدّث: ' || n || ' - كان ' || trim_scale(op) || ' وبقى ' || trim_scale(np) from d where op <> np)
  select coalesce(jsonb_agg(jsonb_build_object('t', t, 's', s) order by o, n), '[]') from l
$$;
revoke all on function order_item_changes(jsonb, jsonb) from public, anon, authenticated;

create or replace function my_order(p_key text) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare o orders%rowtype; last_note text;
begin
  if length(coalesce(p_key, '')) < 16 then return null; end if;
  select * into o from orders where idempotency_key = p_key;
  if not found then return null; end if;
  select note into last_note from order_events where order_id = o.id order by id desc limit 1;
  return order_snapshot(o.id) || jsonb_build_object('number', o.number, 'status', o.status, 'created_at', o.created_at, 'edited_at', o.edited_at, 'before', o.before_edit,
    'can_cancel', o.status = 'pending' and not o.stock_deducted and o.amount_paid = 0,
    'can_reopen', o.status = 'confirmed' and o.amount_paid = 0,      -- confirmed: cancel first, then edit
    'cancelled_by_customer', o.status = 'cancelled' and coalesce(last_note, '') = 'cancelled by customer');
end $$;

-- p_confirmed = true: the customer knows the order was confirmed and cancels it anyway. Without it a confirmed order is refused.
drop function if exists cancel_my_order(text);
create or replace function cancel_my_order(p_key text, p_confirmed boolean default false) returns jsonb language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; it record; cur int;
begin
  if length(coalesce(p_key, '')) < 16 then raise exception 'not_found'; end if;
  select * into o from orders where idempotency_key = p_key for update;
  if not found then raise exception 'not_found'; end if;
  if o.amount_paid <> 0 or not (o.status = 'pending' or (o.status = 'confirmed' and p_confirmed)) or (o.status = 'pending' and o.stock_deducted) then raise exception 'already_confirmed'; end if;
  if o.stock_deducted and not o.stock_released then              -- give the quantities back, as when the shop cancels
    for it in select product_id, sum(quantity) as quantity from order_items where order_id = o.id and product_id is not null group by 1 order by 1 loop
      update products set stock = stock + it.quantity where id = it.product_id and stock is not null returning stock into cur;
      if found then
        insert into stock_movements (product_id, delta, reason, order_id, quantity_after) values (it.product_id, it.quantity, 'cancelled ' || o.number, o.id, cur);
      end if;
    end loop;
  end if;
  update orders set status = 'cancelled', stock_released = stock_deducted where id = o.id;
  insert into order_events (order_id, status, note, details) values (o.id, 'cancelled', 'cancelled by customer', jsonb_build_object('was_confirmed', o.status = 'confirmed'));
  return my_order(p_key);
end $$;

-- Replaces the items and the delivery details of the customer's own order in one step, or changes nothing.
create or replace function edit_my_order(p_key text, p jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  o orders%rowtype; it record; prod products%rowtype; sub numeric := 0; fee numeric := 0; cid int; old jsonb; ch jsonb; reopened boolean; note_last text;
  ph text := normalize_phone(p->>'phone'); nm text := btrim(coalesce(p->>'full_name', '')); gov text := nullif(p->>'governorate_code', '');
  ct text := btrim(coalesce(p->>'city', '')); ad text := btrim(coalesce(p->>'address', '')); nt text := nullif(btrim(p->>'notes'), '');
  max_qty int := coalesce((select value::int from settings where key = 'max_order_qty'), 20);
begin
  if length(coalesce(p_key, '')) < 16 then raise exception 'not_found'; end if;
  select * into o from orders where idempotency_key = p_key for update;
  if not found then raise exception 'not_found'; end if;
  select note into note_last from order_events where order_id = o.id order by id desc limit 1;
  reopened := o.status = 'cancelled' and coalesce(note_last, '') = 'cancelled by customer';
  if o.amount_paid <> 0 or not (reopened or (o.status = 'pending' and not o.stock_deducted)) then raise exception 'already_confirmed'; end if;
  if length(nm) < 2 or length(nm) > 120 then raise exception 'bad_name'; end if;
  if ph !~ '^01[0125][0-9]{8}$' then raise exception 'bad_phone'; end if;
  if length(ct) > 120 or length(ad) > 400 or length(coalesce(nt, '')) > 1000 then raise exception 'bad_text'; end if;
  if jsonb_typeof(p->'items') <> 'array' or jsonb_array_length(p->'items') not between 1 and 40 then raise exception 'empty_cart'; end if;
  if gov is not null then
    if not exists (select 1 from governorates where code = gov and enabled) then raise exception 'bad_governorate'; end if;
    select shipping_fee into fee from governorates where code = gov;
  end if;
  fee := coalesce(fee, (select nullif(value, '')::numeric from settings where key = 'default_shipping_fee'), 0);
  perform throttle('edit:' || o.id, 20, 3600);

  old := order_snapshot(o.id);
  delete from order_items where order_id = o.id;
  for it in select (i->>'product_id')::int as pid, sum((i->>'qty')::int) as qty from jsonb_array_elements(p->'items') i group by 1 order by 1 loop
    if it.pid is null or it.qty < 1 or it.qty > max_qty then raise exception 'bad_quantity'; end if;
    select * into prod from products where id = it.pid;
    if not found or not prod.is_active or not prod.in_stock then raise exception 'out_of_stock:%', it.pid; end if;
    if coalesce(prod.sale_price, prod.price, 0) <= 0 then raise exception 'price_on_request:%', it.pid; end if;
    insert into order_items (order_id, product_id, sku, name_ar, name_en, unit_price, quantity)
      values (o.id, prod.id, prod.sku, prod.name_ar, prod.name_en, coalesce(prod.sale_price, prod.price), it.qty);
    sub := sub + coalesce(prod.sale_price, prod.price) * it.qty;
  end loop;

  ch := order_item_changes(old->'items', order_snapshot(o.id)->'items');
  if nm <> o.full_name then ch := ch || jsonb_build_object('t', 'info', 's', 'الاسم: كان ' || o.full_name || ' وبقى ' || nm); end if;
  if ph <> o.phone then ch := ch || jsonb_build_object('t', 'info', 's', 'الموبايل: كان ' || o.phone || ' وبقى ' || ph); end if;
  if gov is distinct from o.governorate_code or ct <> coalesce(o.city, '') or ad <> coalesce(o.address, '') then
    ch := ch || jsonb_build_object('t', 'info', 's', 'العنوان بقى: ' || concat_ws(' - ', (select name_ar from governorates where code = gov), nullif(ct, ''), nullif(ad, '')));
  end if;
  if nt is distinct from o.notes then ch := ch || jsonb_build_object('t', 'info', 's', case when nt is null then 'مسح الملاحظات' else 'الملاحظات بقت: ' || nt end); end if;
  if ch = '[]' and not reopened then return my_order(p_key); end if;       -- nothing changed (or the same edit sent twice): no email

  cid := o.customer_id;
  if ph <> o.phone then
    perform pg_advisory_xact_lock(hashtext('customer:' || ph));
    insert into customers (phone, full_name, address, city, governorate_code) values (ph, nm, nullif(ad, ''), nullif(ct, ''), gov)
      on conflict (phone) do update set phone = excluded.phone returning id into cid;
  end if;
  update orders set customer_id = cid, full_name = nm, phone = ph, governorate_code = gov, city = ct, address = ad, notes = nt, subtotal = sub, shipping_fee = fee,
    discount = least(discount, sub + fee), total = sub + fee - least(discount, sub + fee),
    status = 'pending', stock_deducted = false, stock_released = false, before_edit = null, edited_at = now() where id = o.id;
  perform recompute_order_payment(o.id);
  insert into order_events (order_id, status, note, details) values (o.id, 'pending', 'edited by customer',
    jsonb_build_object('changes', ch, 'old_total', o.total, 'reopened', reopened));
  return my_order(p_key);
end $$;

revoke all on function my_order(text), cancel_my_order(text, boolean), edit_my_order(text, jsonb) from public;
grant execute on function my_order(text), cancel_my_order(text, boolean), edit_my_order(text, jsonb) to anon, authenticated;
commit;
notify pgrst, 'reload schema';
