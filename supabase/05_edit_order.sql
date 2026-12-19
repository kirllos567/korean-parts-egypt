-- Edit any order from the admin panel: customer details, item quantities, item prices, add or remove items, discount, delivery fee, notes.
-- Run once in Supabase > SQL Editor (after 01 and 04). Safe to run again.
-- If the order already took stock (confirmed or later), every quantity change moves the stock too (and is logged in stock movements).
-- Closed orders (cancelled, returned) cannot be edited. Payments already recorded are never changed; the balance is recalculated.

create or replace function order_stock_adjust(p_order int, p_number text, p_product int, p_delta int) returns void language plpgsql security definer set search_path = public as $$
declare cur int; s text;
begin
  if p_delta = 0 then return; end if;
  select coalesce(stock, 0), sku into cur, s from products where id = p_product for update;
  if cur + p_delta < 0 then raise exception 'insufficient_stock:%', s; end if;
  update products set stock = cur + p_delta where id = p_product;
  insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id)
    values (p_product, p_delta, 'order ' || p_number || ' edited', p_order, cur + p_delta, auth.uid());
end $$;

create or replace function update_order_full(p_order int, p jsonb) returns void language plpgsql security definer set search_path = public as $$
declare
  o orders%rowtype; it jsonb; oi order_items%rowtype; prod products%rowtype;
  ids int[] := '{}'; newid int; qty int; price numeric; sub numeric; newtotal numeric; track boolean;
  nm text; ph text; wa text; gov text; fee numeric; disc numeric;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'not_found'; end if;
  if o.status in ('cancelled', 'returned') then raise exception 'order_closed'; end if;
  if jsonb_typeof(p->'items') <> 'array' or jsonb_array_length(p->'items') not between 1 and 60 then raise exception 'empty_cart'; end if;
  track := o.stock_deducted and not o.stock_released;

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
    admin_notes = nullif(btrim(p->>'admin_notes'), ''), subtotal = sub, shipping_fee = fee, discount = disc, total = newtotal where id = o.id;
  perform recompute_order_payment(o.id);
  insert into order_events (order_id, status, note, user_id) values (o.id, o.status, 'edited', auth.uid());
  perform audit('order.edit_full', 'order', o.number, jsonb_build_object('subtotal', jsonb_build_array(o.subtotal, sub), 'total', jsonb_build_array(o.total, newtotal), 'items', jsonb_array_length(p->'items')));
end $$;

revoke all on function order_stock_adjust(int, text, int, int), update_order_full(int, jsonb) from public, anon;
grant execute on function update_order_full(int, jsonb) to authenticated;
