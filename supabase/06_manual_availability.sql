-- Manual product control: visibility and availability are set by hand, stock quantity is only an optional internal count.
-- Run once in Supabase > SQL Editor (after 01, 04 and 05). Safe to run again. Nothing is deleted.
--
--   Visible on website  = products.is_active   (Hidden products stay in the database and in the admin)
--   In stock / Out      = products.in_stock    (was calculated from the quantity; now you set it, one click)
--   Quantity            = products.stock       (internal; empty = not counted, never hides a product)
--
-- Rules for orders:
--   * a product that is OUT OF STOCK cannot be ordered, but stays visible with a label;
--   * if a quantity is recorded, an order can never exceed it and confirmed orders take it down;
--   * if no quantity is recorded (empty), orders are accepted and no quantity is touched.
-- Products that are in stock today stay in stock; products that had no stock become visible and marked OUT OF STOCK.

-- 1. in_stock stops being calculated from the quantity: it keeps today's values and becomes a normal switch.
do $$ begin
  if exists (select 1 from information_schema.columns where table_name = 'products' and column_name = 'in_stock' and is_generated = 'ALWAYS') then
    alter table products alter column in_stock drop expression;
  end if;
end $$;
alter table products alter column in_stock set default true;
alter table products alter column in_stock set not null;

-- 2. Customers see every visible product, whether or not it has stock.
drop policy if exists pub_products on products;
create policy pub_products on products for select using (is_active or is_staff());

-- 3. Ordering rules
create or replace function check_cart(p_items jsonb) returns jsonb language plpgsql stable security definer set search_path = public as $$
begin
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) > 40 then raise exception 'empty_cart'; end if;
  return (select coalesce(jsonb_agg(jsonb_build_object('product_id', pid, 'ok', ok)), '[]') from (
    select (i->>'product_id')::int as pid,
      exists (select 1 from products p where p.id = (i->>'product_id')::int and p.is_active and p.in_stock and (p.stock is null or p.stock >= (i->>'qty')::int) and (i->>'qty')::int >= 1) as ok
    from jsonb_array_elements(p_items) i) s);
end $$;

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
    if not found or not prod.is_active or not prod.in_stock or (prod.stock is not null and prod.stock < it.qty) then raise exception 'out_of_stock:%', it.pid; end if;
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

create or replace function set_order_status(p_order int, p_status text, p_note text default null) returns void language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; it record; cur int;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_status not in ('pending','confirmed','processing','ready_for_delivery','shipped','delivered','cancelled','returned') then raise exception 'bad_status'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'not_found'; end if;
  if o.status = p_status then raise exception 'no_change'; end if;
  if o.status in ('cancelled', 'returned') then raise exception 'order_already_released'; end if;  -- final: place a new order instead
  if p_status in ('cancelled', 'returned') then
    if o.stock_deducted and not o.stock_released then
      for it in select * from order_items where order_id = o.id and product_id is not null loop
        update products set stock = stock + it.quantity where id = it.product_id and stock is not null returning stock into cur;
        if found then  -- products whose quantity is not counted have nothing to give back
          insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id) values (it.product_id, it.quantity, p_status || ' ' || o.number, o.id, cur, auth.uid());
        end if;
      end loop;
      update orders set stock_released = true where id = o.id;
    end if;
  elsif p_status <> 'pending' and not o.stock_deducted then
    for it in select product_id, sku, sum(quantity) as quantity from order_items where order_id = o.id and product_id is not null group by 1, 2 order by 1 loop
      select stock into cur from products where id = it.product_id for update;
      if cur is not null then  -- quantity not counted: nothing to deduct
        if cur < it.quantity then raise exception 'insufficient_stock:%', it.sku; end if;
        update products set stock = stock - it.quantity where id = it.product_id;
        insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id) values (it.product_id, -it.quantity, 'order ' || o.number || ' confirmed', o.id, cur - it.quantity, auth.uid());
      end if;
    end loop;
    update orders set stock_deducted = true where id = o.id;
  end if;
  update orders set status = p_status where id = o.id;
  insert into order_events (order_id, status, note, user_id) values (o.id, p_status, p_note, auth.uid());
  perform audit('order.status', 'order', o.number, jsonb_build_object('from', o.status, 'to', p_status, 'note', p_note));
end $$;

create or replace function order_stock_adjust(p_order int, p_number text, p_product int, p_delta int) returns void language plpgsql security definer set search_path = public as $$
declare cur int; s text;
begin
  if p_delta = 0 then return; end if;
  select stock, sku into cur, s from products where id = p_product for update;
  if cur is null then return; end if;  -- quantity not counted: nothing to move
  if cur + p_delta < 0 then raise exception 'insufficient_stock:%', s; end if;
  update products set stock = cur + p_delta where id = p_product;
  insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id)
    values (p_product, p_delta, 'order ' || p_number || ' edited', p_order, cur + p_delta, auth.uid());
end $$;

revoke all on function order_stock_adjust(int, text, int, int) from public, anon;
grant execute on function check_cart(jsonb) to anon, authenticated;
grant execute on function place_order(jsonb) to anon, authenticated;
grant execute on function set_order_status(int, text, text) to authenticated;
