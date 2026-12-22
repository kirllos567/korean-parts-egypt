-- 12 (Site B): price-on-request items, customer order page, cancel-to-edit, and "the shop edited your order".
-- Run once in Supabase > SQL Editor after 01-11. Safe to run again. Nothing is deleted.
begin;
alter table orders add column if not exists before_edit jsonb;
alter table orders add column if not exists edited_at timestamptz;

create or replace function order_snapshot(p_order int) returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('total', o.total, 'shipping_fee', o.shipping_fee, 'discount', o.discount,
    'items', (select coalesce(jsonb_agg(jsonb_build_object('product_id', product_id, 'sku', sku, 'name_ar', name_ar, 'quantity', quantity, 'unit_price', unit_price) order by id), '[]') from order_items where order_id = o.id))
  from orders o where o.id = p_order
$$;

-- Same as before, plus: an item without a price cannot be ordered.
create or replace function place_order(p jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  it record; prod products%rowtype; sub numeric := 0; fee numeric := 0; oid int; num text; cid int; tot numeric;
  ph text := normalize_phone(p->>'phone'); wa text := nullif(normalize_phone(p->>'whatsapp'), '');
  nm text := btrim(coalesce(p->>'full_name', '')); idem text := nullif(btrim(coalesce(p->>'idempotency_key', '')), '');
  gov text := nullif(p->>'governorate_code', ''); cm text := coalesce(nullif(p->>'contact_method', ''), 'phone');
  max_qty int := coalesce((select value::int from settings where key = 'max_order_qty'), 20);
begin
  if idem is not null then
    select number, total into num, tot from orders where idempotency_key = idem;
    if found then return jsonb_build_object('number', num, 'total', tot, 'duplicate', true); end if;
  end if;
  if coalesce((select value from settings where key = 'prices_published'), '') <> '1' then raise exception 'prices_not_published'; end if;
  if length(nm) < 2 or length(nm) > 120 then raise exception 'bad_name'; end if;
  if ph !~ '^01[0125][0-9]{8}$' then raise exception 'bad_phone'; end if;
  if wa is not null and wa !~ '^01[0125][0-9]{8}$' then raise exception 'bad_phone'; end if;
  if cm not in ('phone', 'whatsapp', 'either') then cm := 'phone'; end if;
  perform throttle('order:' || ph, 5, 3600);
  if jsonb_typeof(p->'items') <> 'array' or jsonb_array_length(p->'items') not between 1 and 40 then raise exception 'empty_cart'; end if;
  if gov is not null then
    if not exists (select 1 from governorates where code = gov and enabled) then raise exception 'bad_governorate'; end if;
    select shipping_fee into fee from governorates where code = gov;
  end if;
  fee := coalesce(fee, (select nullif(value, '')::numeric from settings where key = 'default_shipping_fee'), 0);

  perform pg_advisory_xact_lock(hashtext('customer:' || ph));
  insert into customers (phone, full_name, whatsapp, email, address, city, governorate_code)
    values (ph, nm, wa, nullif(btrim(p->>'email'), ''), nullif(btrim(p->>'address'), ''), nullif(btrim(p->>'city'), ''), gov)
    on conflict (phone) do update set
      whatsapp = coalesce(customers.whatsapp, excluded.whatsapp), email = coalesce(customers.email, excluded.email),
      address = coalesce(customers.address, excluded.address), city = coalesce(customers.city, excluded.city),
      governorate_code = coalesce(customers.governorate_code, excluded.governorate_code)
    returning id into cid;

  num := nextval('order_number_seq')::text;  -- order numbers run 1, 2, 3, ...
  insert into orders (number, customer_id, payment_method, full_name, phone, whatsapp, contact_method, email, governorate_code, city, address, notes, subtotal, shipping_fee, total, idempotency_key)
    values (num, cid, coalesce(nullif(p->>'payment_method', ''), 'cod'), nm, ph, wa, cm, nullif(btrim(p->>'email'), ''), gov,
            coalesce(btrim(p->>'city'), ''), coalesce(btrim(p->>'address'), ''), nullif(btrim(p->>'notes'), ''), 0, fee, 0, idem) returning id into oid;

  for it in select (i->>'product_id')::int as pid, sum((i->>'qty')::int) as qty from jsonb_array_elements(p->'items') i group by 1 loop
    if it.pid is null or it.qty < 1 or it.qty > max_qty then raise exception 'bad_quantity'; end if;
    select * into prod from products where id = it.pid;
    if not found or not prod.is_active or not prod.in_stock then raise exception 'out_of_stock:%', it.pid; end if;
    if coalesce(prod.sale_price, prod.price, 0) <= 0 then raise exception 'price_on_request:%', it.pid; end if;  -- no price yet: the customer asks on WhatsApp
    insert into order_items (order_id, product_id, sku, name_ar, name_en, unit_price, quantity)
      values (oid, prod.id, prod.sku, prod.name_ar, prod.name_en, coalesce(prod.sale_price, prod.price), it.qty);
    sub := sub + coalesce(prod.sale_price, prod.price) * it.qty;
  end loop;
  update orders set subtotal = sub, total = sub + fee where id = oid;
  insert into order_events (order_id, status, note) values (oid, 'pending', 'placed');
  return jsonb_build_object('number', num, 'total', sub + fee);
exception when unique_violation then
  if idem is not null and exists (select 1 from orders where idempotency_key = idem) then
    select number, total into num, tot from orders where idempotency_key = idem;
    return jsonb_build_object('number', num, 'total', tot, 'duplicate', true);
  end if;
  raise;
end $$;

-- Same as before, plus: remembers the order as the customer sent it, so the customer can see what changed.
create or replace function update_order_full(p_order int, p jsonb) returns void language plpgsql security definer set search_path = public as $$
declare
  o orders%rowtype; it jsonb; oi order_items%rowtype; prod products%rowtype;
  ids int[] := '{}'; newid int; qty int; price numeric; sub numeric; newtotal numeric; track boolean;
  nm text; ph text; wa text; gov text; fee numeric; disc numeric; snap jsonb;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'not_found'; end if;
  if o.status in ('cancelled', 'returned') then raise exception 'order_closed'; end if;
  if jsonb_typeof(p->'items') <> 'array' or jsonb_array_length(p->'items') not between 1 and 60 then raise exception 'empty_cart'; end if;
  track := o.stock_deducted and not o.stock_released;
  snap := coalesce(o.before_edit, order_snapshot(o.id));  -- what the customer originally sent, kept once

  nm := btrim(coalesce(p->>'full_name', o.full_name));
  if length(nm) not between 2 and 120 then raise exception 'bad_name'; end if;
  ph := normalize_phone(coalesce(p->>'phone', o.phone));
  if ph !~ '^01[0125][0-9]{8}$' then raise exception 'bad_phone'; end if;
  wa := nullif(normalize_phone(p->>'whatsapp'), '');
  if wa is not null and wa !~ '^01[0125][0-9]{8}$' then raise exception 'bad_phone'; end if;
  gov := coalesce(nullif(p->>'governorate_code', ''), o.governorate_code);
  if not exists (select 1 from governorates where code = gov) then raise exception 'bad_governorate'; end if;
  fee := coalesce(nullif(p->>'shipping_fee', '')::numeric, o.shipping_fee);
  disc := coalesce(nullif(p->>'discount', '')::numeric, o.discount);
  if fee < 0 or disc < 0 then raise exception 'bad_amount'; end if;

  for it in select * from jsonb_array_elements(p->'items') loop
    qty := (it->>'quantity')::int; price := (it->>'unit_price')::numeric;
    if qty is null or qty < 1 or qty > 9999 then raise exception 'bad_quantity'; end if;
    if price is null or price < 0 then raise exception 'bad_amount'; end if;
    if nullif(it->>'id', '') is not null then
      select * into oi from order_items where id = (it->>'id')::int and order_id = o.id;
      if not found then raise exception 'bad_item'; end if;
      ids := ids || oi.id;
      if track and oi.product_id is not null then perform order_stock_adjust(o.id, o.number, oi.product_id, oi.quantity - qty); end if;
      update order_items set quantity = qty, unit_price = price where id = oi.id;
    else
      select * into prod from products where id = (it->>'product_id')::int;
      if not found then raise exception 'bad_item'; end if;
      insert into order_items (order_id, product_id, sku, name_ar, name_en, unit_price, quantity)
        values (o.id, prod.id, prod.sku, prod.name_ar, prod.name_en, price, qty) returning id into newid;
      ids := ids || newid;
      if track then perform order_stock_adjust(o.id, o.number, prod.id, -qty); end if;
    end if;
  end loop;

  for oi in select * from order_items where order_id = o.id and not (id = any(ids)) loop
    if track and oi.product_id is not null then perform order_stock_adjust(o.id, o.number, oi.product_id, oi.quantity); end if;
    delete from order_items where id = oi.id;
  end loop;

  select coalesce(sum(unit_price * quantity), 0) into sub from order_items where order_id = o.id;
  newtotal := sub + fee - disc;
  if newtotal < 0 then raise exception 'bad_amount'; end if;
  update orders set full_name = nm, phone = ph, whatsapp = wa, governorate_code = gov,
    city = btrim(coalesce(p->>'city', o.city)), address = btrim(coalesce(p->>'address', o.address)),
    admin_notes = nullif(btrim(p->>'admin_notes'), ''), subtotal = sub, shipping_fee = fee, discount = disc, total = newtotal, before_edit = snap, edited_at = now() where id = o.id;
  perform recompute_order_payment(o.id);
  insert into order_events (order_id, status, note, user_id) values (o.id, o.status, 'edited', auth.uid());
  perform audit('order.edit_full', 'order', o.number, jsonb_build_object('subtotal', jsonb_build_array(o.subtotal, sub), 'total', jsonb_build_array(o.total, newtotal), 'items', jsonb_array_length(p->'items')));
end $$;

-- The customer's own order. p_key is the long random key made in the customer's browser when ordering: whoever has it (or the link with it) sees this one order.
-- No name, phone or address is returned.
create or replace function my_order(p_key text) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare o orders%rowtype;
begin
  if length(coalesce(p_key, '')) < 16 then return null; end if;
  select * into o from orders where idempotency_key = p_key;
  if not found then return null; end if;
  return order_snapshot(o.id) || jsonb_build_object('number', o.number, 'status', o.status, 'created_at', o.created_at, 'edited_at', o.edited_at, 'before', o.before_edit,
    'can_cancel', o.status = 'pending' and not o.stock_deducted and o.amount_paid = 0,
    'cancelled_by_customer', exists (select 1 from order_events where order_id = o.id and status = 'cancelled' and note = 'cancelled by customer'));
end $$;

-- The customer cancels his own order, only while it is still waiting for confirmation.
create or replace function cancel_my_order(p_key text) returns jsonb language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  if length(coalesce(p_key, '')) < 16 then raise exception 'not_found'; end if;
  select * into o from orders where idempotency_key = p_key for update;
  if not found then raise exception 'not_found'; end if;
  if o.status <> 'pending' or o.stock_deducted or o.amount_paid <> 0 then raise exception 'already_confirmed'; end if;
  update orders set status = 'cancelled' where id = o.id;
  insert into order_events (order_id, status, note) values (o.id, 'cancelled', 'cancelled by customer');
  return my_order(p_key);
end $$;

revoke all on function order_snapshot(int) from public, anon, authenticated;
revoke all on function my_order(text), cancel_my_order(text) from public;
grant execute on function my_order(text), cancel_my_order(text) to anon, authenticated;

-- The 7 Mobis bumpers with no price in the list become visible as "ask for the price".
update products set is_active = true where sku in ('L2','L3','L4','L5','L6','L7','L8') and price = 0;
-- Orders and price questions go to this WhatsApp number (can be changed in Admin > Settings).
insert into settings (key, value) values ('whatsapp_number', '201270641975') on conflict (key) do update set value = excluded.value;
commit;
