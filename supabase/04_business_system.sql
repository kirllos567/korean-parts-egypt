-- Korean Parts Egypt: business system upgrade (customers, payments, stock policy, audit log, dashboard, reports).
-- Run ONCE in Supabase > SQL Editor, AFTER 01_schema.sql, 02_seed.sql, 03_storage.sql. It extends the existing tables; it deletes no data.
-- Policy summary:
--   * Stock is checked when the customer orders, and deducted ONCE when staff move the order past "pending" (confirm). Cancel/return restores it ONCE.
--   * Every payment is a permanent row. Mistakes are fixed with a recorded reversal (owner only), never by editing or deleting.
--   * Customers (guests) can never read customers, payments, audit log, or stock quantities.

-- ---------------------------------------------------------------- phone normalisation
create function normalize_phone(p text) returns text language plpgsql immutable as $$
declare d text := regexp_replace(coalesce(p, ''), '\D', '', 'g');
begin
  if d like '0020%' then d := substr(d, 5);
  elsif length(d) = 12 and d like '20%' then d := substr(d, 3);
  end if;
  if length(d) = 10 and d like '1%' then d := '0' || d; end if;
  return d;
end $$;

-- ---------------------------------------------------------------- customers
create table customers (
  id serial primary key,
  code text generated always as ('C-' || lpad(id::text, 6, '0')) stored,
  phone text unique not null check (phone ~ '^01[0125][0-9]{8}$'),
  full_name text not null check (length(full_name) between 2 and 120),
  whatsapp text check (whatsapp is null or length(whatsapp) <= 30),
  email text check (email is null or length(email) <= 200),
  address text check (address is null or length(address) <= 400),
  city text check (city is null or length(city) <= 120),
  governorate_code text references governorates(code),
  admin_notes text check (admin_notes is null or length(admin_notes) <= 2000),
  created_at timestamptz not null default now());
create unique index customers_code_idx on customers (code);
create index customers_name_idx on customers (lower(full_name));

-- ---------------------------------------------------------------- orders: new columns and wider status lists
alter table orders add column customer_id int references customers;
alter table orders add column whatsapp text;
alter table orders add column contact_method text not null default 'phone' check (contact_method in ('phone','whatsapp','either'));
alter table orders add column discount numeric(12,2) not null default 0 check (discount >= 0);
alter table orders add column amount_paid numeric(12,2) not null default 0;
alter table orders add column balance numeric(12,2) generated always as (total - amount_paid) stored;
alter table orders add column idempotency_key text unique;
alter table orders add column stock_deducted boolean not null default false;
alter table orders drop constraint if exists orders_status_check;
alter table orders add constraint orders_status_check check (status in ('pending','confirmed','processing','ready_for_delivery','shipped','delivered','cancelled','returned'));
alter table orders drop constraint if exists orders_payment_status_check;
alter table orders add constraint orders_payment_status_check check (payment_status in ('unpaid','partially_paid','paid','refunded'));
-- address, city and governorate are optional now (only name and phone are required)
alter table orders alter column governorate_code drop not null;
alter table orders alter column city set default '', alter column address set default '';
alter table orders drop constraint if exists orders_city_check; alter table orders drop constraint if exists orders_address_check;
alter table orders add constraint orders_city_len check (length(city) <= 120), add constraint orders_address_len check (length(address) <= 400);
create index orders_customer_idx on orders (customer_id, created_at desc);
create index orders_created_idx on orders (created_at);

-- Existing orders: the old system took stock when the order was placed, so mark them as already deducted.
update orders set stock_deducted = true;
-- Existing customers become customer profiles (matched by phone only, never by name).
insert into customers (phone, full_name, address, city, governorate_code, created_at)
select distinct on (np) np, full_name, nullif(address, ''), nullif(city, ''), governorate_code, created_at
from (select normalize_phone(phone) as np, full_name, address, city, governorate_code, created_at from orders) x
where np ~ '^01[0125][0-9]{8}$' order by np, created_at;
update orders set customer_id = (select id from customers where phone = normalize_phone(orders.phone));
alter table orders alter column customer_id set not null;

-- ---------------------------------------------------------------- payments (permanent, append-only)
create table payments (
  id bigserial primary key,
  order_id int not null references orders,
  customer_id int not null references customers,
  kind text not null default 'payment' check (kind in ('payment','reversal')),
  amount numeric(12,2) not null,
  method text not null check (method in ('cash','bank_transfer','mobile_wallet','other')),
  paid_at date not null default current_date,
  reference text check (reference is null or length(reference) <= 100),
  notes text check (notes is null or length(notes) <= 1000),
  reverses_id bigint unique references payments(id),
  idempotency_key text unique,
  created_by uuid,
  created_at timestamptz not null default now(),
  check ((kind = 'payment' and amount > 0 and reverses_id is null) or (kind = 'reversal' and amount < 0 and reverses_id is not null)));
create index payments_order_idx on payments (order_id);
create index payments_customer_idx on payments (customer_id, paid_at);
create index payments_date_idx on payments (paid_at);

create function forbid_change() returns trigger language plpgsql as $$ begin raise exception 'records_are_permanent' using errcode = '42501'; end $$;
create trigger payments_permanent before update or delete on payments for each row execute function forbid_change();

-- Excess money the admin chose to keep as customer credit (ledger, permanent)
create table customer_credits (
  id bigserial primary key, customer_id int not null references customers, order_id int references orders,
  amount numeric(12,2) not null check (amount > 0), reason text, created_by uuid, created_at timestamptz not null default now());
create trigger credits_permanent before update or delete on customer_credits for each row execute function forbid_change();

-- Audit log of important admin actions (permanent)
create table audit_log (
  id bigserial primary key, user_id uuid, action text not null, entity text not null, entity_id text,
  details jsonb not null default '{}', created_at timestamptz not null default now());
create index audit_idx on audit_log (created_at desc);
create trigger audit_permanent before update or delete on audit_log for each row execute function forbid_change();

create function audit(p_action text, p_entity text, p_id text, p_details jsonb default '{}') returns void language sql security definer set search_path = public as
$$ insert into audit_log (user_id, action, entity, entity_id, details) values (auth.uid(), p_action, p_entity, p_id, coalesce(p_details, '{}')) $$;

-- Keeps orders.amount_paid and orders.payment_status in step with the payments table (same transaction as the payment).
create function recompute_order_payment(p_order int) returns void language plpgsql security definer set search_path = public as $$
declare paid numeric; o orders%rowtype;
begin
  select * into o from orders where id = p_order;
  select coalesce(sum(amount), 0) into paid from payments where order_id = p_order;
  update orders set amount_paid = paid,
    payment_status = case when paid <= 0 then 'unpaid' when paid < o.total then 'partially_paid' else 'paid' end where id = p_order;
end $$;
create function payments_after() returns trigger language plpgsql security definer set search_path = public as $$
begin perform recompute_order_payment(new.order_id); return new; end $$;
create trigger payments_recompute after insert on payments for each row execute function payments_after();

-- Existing orders already marked paid get one migrated payment row so balances stay consistent.
insert into payments (order_id, customer_id, kind, amount, method, paid_at, notes)
select id, customer_id, 'payment', total, 'other', created_at::date, 'migrated from previous paid status' from orders where payment_status = 'paid' and total > 0;

-- Log every catalogue price change (invoices keep their own price snapshots, so history is never rewritten).
create function products_price_audit() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.price is distinct from old.price or new.sale_price is distinct from old.sale_price then
    insert into audit_log (user_id, action, entity, entity_id, details)
    values (auth.uid(), 'product.price', 'product', new.id::text, jsonb_build_object('sku', new.sku, 'price', jsonb_build_array(old.price, new.price), 'sale_price', jsonb_build_array(old.sale_price, new.sale_price)));
  end if;
  return new;
end $$;
create trigger products_price_log after update on products for each row execute function products_price_audit();

-- ---------------------------------------------------------------- customers cannot read stock quantities
alter table products add column in_stock boolean generated always as (coalesce(stock, 0) > 0) stored;
revoke select on products from anon;
grant select (id, sku, category_id, brand_id, manufacturer, name_ar, name_en, description_ar, description_en, search_ar, oem_number, oem_norm, condition, authenticity,
  price, sale_price, is_active, is_featured, images, needs_review, created_at, updated_at, in_stock) on products to anon;

-- ---------------------------------------------------------------- customer functions (guests)
-- Checks a cart without revealing quantities: returns [{product_id, ok}].
create function check_cart(p_items jsonb) returns jsonb language plpgsql stable security definer set search_path = public as $$
begin
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) > 40 then raise exception 'empty_cart'; end if;
  return (select coalesce(jsonb_agg(jsonb_build_object('product_id', pid, 'ok', ok)), '[]') from (
    select (i->>'product_id')::int as pid,
      exists (select 1 from products p where p.id = (i->>'product_id')::int and p.is_active and coalesce(p.stock, 0) >= (i->>'qty')::int and (i->>'qty')::int >= 1) as ok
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

  loop
    num := 'KP-' || lpad((floor(random() * 100000000))::int::text, 8, '0');
    exit when not exists (select 1 from orders where orders.number = num);
  end loop;
  insert into orders (number, customer_id, payment_method, full_name, phone, whatsapp, contact_method, email, governorate_code, city, address, notes, subtotal, shipping_fee, total, idempotency_key)
    values (num, cid, coalesce(nullif(p->>'payment_method', ''), 'cod'), nm, ph, wa, cm, nullif(btrim(p->>'email'), ''), gov,
            coalesce(btrim(p->>'city'), ''), coalesce(btrim(p->>'address'), ''), nullif(btrim(p->>'notes'), ''), 0, fee, 0, idem) returning id into oid;

  for it in select (i->>'product_id')::int as pid, sum((i->>'qty')::int) as qty from jsonb_array_elements(p->'items') i group by 1 loop
    if it.pid is null or it.qty < 1 or it.qty > max_qty then raise exception 'bad_quantity'; end if;
    select * into prod from products where id = it.pid;
    if not found or not prod.is_active or coalesce(prod.stock, 0) < it.qty then raise exception 'out_of_stock:%', it.pid; end if;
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

create or replace function track_order(p_number text, p_phone text) returns jsonb language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; ph text := normalize_phone(p_phone);
begin
  perform throttle('track:' || ph, 20, 3600);
  select * into o from orders where number = upper(btrim(p_number)) and right(phone, 8) = right(ph, 8) and length(ph) >= 8;
  if not found then return null; end if;
  return jsonb_build_object('number', o.number, 'status', o.status, 'payment_status', o.payment_status, 'total', o.total, 'shipping_fee', o.shipping_fee,
    'discount', o.discount, 'amount_paid', o.amount_paid, 'balance', o.balance, 'created_at', o.created_at,
    'items', (select coalesce(jsonb_agg(jsonb_build_object('name_ar', name_ar, 'name_en', name_en, 'quantity', quantity, 'unit_price', unit_price)), '[]') from order_items where order_id = o.id),
    'events', (select coalesce(jsonb_agg(jsonb_build_object('status', status, 'at', created_at) order by id), '[]') from order_events where order_id = o.id));
end $$;

-- ---------------------------------------------------------------- staff functions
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
        update products set stock = coalesce(stock, 0) + it.quantity where id = it.product_id returning stock into cur;
        insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id) values (it.product_id, it.quantity, p_status || ' ' || o.number, o.id, cur, auth.uid());
      end loop;
      update orders set stock_released = true where id = o.id;
    end if;
  elsif p_status <> 'pending' and not o.stock_deducted then
    for it in select product_id, sku, sum(quantity) as quantity from order_items where order_id = o.id and product_id is not null group by 1, 2 order by 1 loop
      select coalesce(stock, 0) into cur from products where id = it.product_id for update;
      if cur < it.quantity then raise exception 'insufficient_stock:%', it.sku; end if;
      update products set stock = stock - it.quantity where id = it.product_id;
      insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id) values (it.product_id, -it.quantity, 'order ' || o.number || ' confirmed', o.id, cur - it.quantity, auth.uid());
    end loop;
    update orders set stock_deducted = true where id = o.id;
  end if;
  update orders set status = p_status where id = o.id;
  insert into order_events (order_id, status, note, user_id) values (o.id, p_status, p_note, auth.uid());
  perform audit('order.status', 'order', o.number, jsonb_build_object('from', o.status, 'to', p_status, 'note', p_note));
end $$;

create or replace function set_stock(p_product int, p_qty int, p_reason text default 'manual count') returns void language plpgsql security definer set search_path = public as $$
declare old int;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_qty < 0 then raise exception 'bad_quantity'; end if;
  select coalesce(stock, 0) into old from products where id = p_product for update;
  update products set stock = p_qty where id = p_product;
  insert into stock_movements (product_id, delta, reason, quantity_after, user_id) values (p_product, p_qty - old, p_reason, p_qty, auth.uid());
  perform audit('stock.set', 'product', p_product::text, jsonb_build_object('from', old, 'to', p_qty, 'reason', p_reason));
end $$;

-- Admin edits to an order's money fields (discount, delivery fee) and notes. Items and past payments are never rewritten.
create function update_order(p_order int, p_discount numeric, p_shipping_fee numeric, p_notes text) returns void language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; newtotal numeric;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'not_found'; end if;
  if p_discount < 0 or p_shipping_fee < 0 then raise exception 'bad_amount'; end if;
  if o.status in ('cancelled', 'returned') then raise exception 'order_closed'; end if;
  newtotal := o.subtotal + p_shipping_fee - p_discount;
  if newtotal < 0 then raise exception 'bad_amount'; end if;
  update orders set discount = p_discount, shipping_fee = p_shipping_fee, total = newtotal, admin_notes = nullif(btrim(p_notes), '') where id = o.id;
  perform recompute_order_payment(o.id);
  perform audit('order.edit', 'order', o.number, jsonb_build_object('discount', jsonb_build_array(o.discount, p_discount), 'shipping_fee', jsonb_build_array(o.shipping_fee, p_shipping_fee), 'total', jsonb_build_array(o.total, newtotal)));
end $$;

create function update_customer(p_id int, p jsonb) returns void language plpgsql security definer set search_path = public as $$
declare c customers%rowtype; ph text;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  select * into c from customers where id = p_id for update;
  if not found then raise exception 'not_found'; end if;
  ph := normalize_phone(coalesce(p->>'phone', c.phone));
  if ph !~ '^01[0125][0-9]{8}$' then raise exception 'bad_phone'; end if;
  begin
    update customers set phone = ph, full_name = btrim(coalesce(p->>'full_name', c.full_name)), whatsapp = nullif(normalize_phone(p->>'whatsapp'), ''),
      email = nullif(btrim(p->>'email'), ''), address = nullif(btrim(p->>'address'), ''), city = nullif(btrim(p->>'city'), ''),
      governorate_code = nullif(p->>'governorate_code', ''), admin_notes = nullif(btrim(p->>'admin_notes'), '') where id = p_id;
  exception when unique_violation then raise exception 'phone_in_use'; end;
  perform audit('customer.edit', 'customer', c.code, jsonb_build_object('before', to_jsonb(c) - 'id', 'phone_after', ph));
end $$;

create function record_payment(p_order int, p_amount numeric, p_method text, p_paid_at date default current_date, p_reference text default null,
                               p_notes text default null, p_key text default null, p_overpay text default null) returns jsonb language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; remaining numeric; pay numeric; excess numeric := 0; pid bigint; ex payments%rowtype;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_key is not null then
    select * into ex from payments where idempotency_key = p_key;
    if found then return jsonb_build_object('payment_id', ex.id, 'duplicate', true); end if;
  end if;
  if p_amount is null or p_amount <= 0 then raise exception 'bad_amount'; end if;
  if p_method not in ('cash', 'bank_transfer', 'mobile_wallet', 'other') then raise exception 'bad_method'; end if;
  if p_paid_at > current_date + 1 then raise exception 'bad_date'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'not_found'; end if;
  if o.status in ('cancelled', 'returned') then raise exception 'order_closed'; end if;
  remaining := o.total - o.amount_paid;
  if remaining <= 0 then raise exception 'already_paid'; end if;
  pay := p_amount;
  if p_amount > remaining then
    excess := p_amount - remaining;
    if p_overpay is null then raise exception 'overpayment:%', excess; end if;
    if p_overpay not in ('credit', 'cap') then raise exception 'bad_overpay'; end if;
    pay := remaining;
  end if;
  insert into payments (order_id, customer_id, kind, amount, method, paid_at, reference, notes, idempotency_key, created_by)
    values (o.id, o.customer_id, 'payment', pay, p_method, p_paid_at, nullif(btrim(p_reference), ''), nullif(btrim(p_notes), ''), p_key, auth.uid()) returning id into pid;
  if excess > 0 and p_overpay = 'credit' then
    insert into customer_credits (customer_id, order_id, amount, reason, created_by) values (o.customer_id, o.id, excess, 'overpayment on ' || o.number, auth.uid());
  end if;
  perform audit('payment.record', 'order', o.number, jsonb_build_object('payment_id', pid, 'amount', pay, 'method', p_method, 'excess', excess, 'excess_handling', case when excess > 0 then p_overpay end));
  return jsonb_build_object('payment_id', pid, 'amount', pay, 'excess', excess);
end $$;

-- Correction by reversal (owner only): adds a negative row linked to the original; the original stays untouched.
create function reverse_payment(p_payment bigint, p_reason text, p_key text default null) returns jsonb language plpgsql security definer set search_path = public as $$
declare pay payments%rowtype; o orders%rowtype; rid bigint; ex payments%rowtype;
begin
  if not is_owner() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_key is not null then
    select * into ex from payments where idempotency_key = p_key;
    if found then return jsonb_build_object('payment_id', ex.id, 'duplicate', true); end if;
  end if;
  if p_reason is null or length(btrim(p_reason)) < 3 then raise exception 'reason_required'; end if;
  select * into pay from payments where id = p_payment;
  if not found or pay.kind <> 'payment' then raise exception 'not_found'; end if;
  select * into o from orders where id = pay.order_id for update;
  if exists (select 1 from payments where reverses_id = pay.id) then raise exception 'already_reversed'; end if;
  insert into payments (order_id, customer_id, kind, amount, method, paid_at, reference, notes, reverses_id, idempotency_key, created_by)
    values (pay.order_id, pay.customer_id, 'reversal', -pay.amount, pay.method, current_date, pay.reference, btrim(p_reason), pay.id, p_key, auth.uid()) returning id into rid;
  perform audit('payment.reverse', 'order', o.number, jsonb_build_object('payment_id', pay.id, 'reversal_id', rid, 'amount', pay.amount, 'reason', p_reason));
  return jsonb_build_object('payment_id', rid);
end $$;

-- ---------------------------------------------------------------- dashboard and reports (staff only; figures come from real rows)
create function dashboard_stats(p_from date, p_to date) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare r jsonb;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  with oo as (select o.*, (o.created_at at time zone 'Africa/Cairo')::date as d from orders o),
       elig as (select * from oo where status not in ('cancelled', 'returned') and d between p_from and p_to)
  select jsonb_build_object(
    'total_sales', (select coalesce(sum(total), 0) from elig),
    'payments_collected', (select coalesce(sum(amount), 0) from payments where paid_at between p_from and p_to),
    'outstanding_balances', (select coalesce(sum(greatest(total - amount_paid, 0)), 0) from orders where status not in ('cancelled', 'returned')),
    'unpaid_value', (select coalesce(sum(total), 0) from elig where payment_status = 'unpaid'),
    'partial_value', (select coalesce(sum(total), 0) from elig where payment_status = 'partially_paid'),
    'partial_remaining', (select coalesce(sum(total - amount_paid), 0) from elig where payment_status = 'partially_paid'),
    'orders_total', (select count(*) from oo where d between p_from and p_to),
    'orders_by_status', (select coalesce(jsonb_object_agg(status, n), '{}') from (select status, count(*) n from oo where d between p_from and p_to group by 1) s),
    'active_products', (select count(*) from products where is_active),
    'low_stock', (select count(*) from products where is_active and stock between 1 and 2),
    'out_of_stock', (select count(*) from products where is_active and stock = 0),
    'stock_not_counted', (select count(*) from products where is_active and stock is null),
    'best_sellers', (select coalesce(jsonb_agg(b), '[]') from (select i.sku, max(i.name_ar) as name_ar, max(i.name_en) as name_en, sum(i.quantity) as qty, sum(i.quantity * i.unit_price) as revenue
        from order_items i join elig e on e.id = i.order_id group by i.sku order by sum(i.quantity) desc, i.sku limit 5) b),
    'customers_total', (select count(*) from customers),
    'customers_new', (select count(*) from customers where (created_at at time zone 'Africa/Cairo')::date between p_from and p_to),
    'customers_returning', (select count(*) from (select customer_id from oo where status not in ('cancelled', 'returned') group by 1 having count(*) > 1 and bool_or(d between p_from and p_to)) x),
    'customers_with_balance', (select count(*) from (select customer_id from orders where status not in ('cancelled', 'returned') group by 1 having sum(greatest(total - amount_paid, 0)) > 0) x)
  ) into r;
  return r;
end $$;

create function report_data(p_kind text, p_from date, p_to date) returns jsonb language plpgsql stable security definer set search_path = public as $$
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_kind = 'sales_by_date' then
    return (select coalesce(jsonb_agg(x order by x.date), '[]') from (select (created_at at time zone 'Africa/Cairo')::date as date, count(*) as orders, sum(total) as sales
      from orders where status not in ('cancelled', 'returned') and (created_at at time zone 'Africa/Cairo')::date between p_from and p_to group by 1) x);
  elsif p_kind = 'payments_by_date' then
    return (select coalesce(jsonb_agg(x order by x.date), '[]') from (select paid_at as date, count(*) as payments, sum(amount) as amount from payments where paid_at between p_from and p_to group by 1) x);
  elsif p_kind = 'orders_by_status' then
    return (select coalesce(jsonb_agg(x order by x.status), '[]') from (select status, count(*) as orders, sum(total) as total from orders
      where (created_at at time zone 'Africa/Cairo')::date between p_from and p_to group by 1) x);
  elsif p_kind = 'best_sellers' then
    return (select coalesce(jsonb_agg(x order by x.qty desc, x.sku), '[]') from (select i.sku, max(i.name_ar) as name_ar, max(i.name_en) as name_en, sum(i.quantity) as qty, sum(i.quantity * i.unit_price) as revenue
      from order_items i join orders o on o.id = i.order_id where o.status not in ('cancelled', 'returned') and (o.created_at at time zone 'Africa/Cairo')::date between p_from and p_to group by i.sku limit 100) x);
  elsif p_kind = 'outstanding_by_customer' then
    return (select coalesce(jsonb_agg(x order by x.outstanding desc), '[]') from (select c.code, c.full_name, c.phone, count(*) as orders, sum(o.total) as total, sum(o.amount_paid) as paid, sum(o.total - o.amount_paid) as outstanding
      from orders o join customers c on c.id = o.customer_id where o.status not in ('cancelled', 'returned') group by c.id having sum(o.total - o.amount_paid) > 0) x);
  end if;
  raise exception 'bad_report';
end $$;

-- ---------------------------------------------------------------- summary view for the Customers section
create view customer_summary with (security_invoker = true) as
select c.*,
  (select count(*) from orders o where o.customer_id = c.id and o.status not in ('cancelled', 'returned')) as orders_count,
  (select coalesce(sum(o.total), 0) from orders o where o.customer_id = c.id and o.status not in ('cancelled', 'returned')) as total_sales,
  (select coalesce(sum(p.amount), 0) from payments p where p.customer_id = c.id) as total_paid,
  (select coalesce(sum(greatest(o.total - o.amount_paid, 0)), 0) from orders o where o.customer_id = c.id and o.status not in ('cancelled', 'returned')) as outstanding,
  (select coalesce(sum(cr.amount), 0) from customer_credits cr where cr.customer_id = c.id) as credit
from customers c;

-- ---------------------------------------------------------------- Row Level Security and privileges for the new objects
alter table customers enable row level security; alter table payments enable row level security;
alter table customer_credits enable row level security; alter table audit_log enable row level security;
create policy staff_customers on customers for select using (is_staff());
create policy staff_payments on payments for select using (is_staff());
create policy staff_credits on customer_credits for select using (is_staff());
create policy staff_audit on audit_log for select using (is_staff());

revoke all on customers, payments, customer_credits, audit_log, customer_summary from anon, authenticated;
revoke all on all sequences in schema public from anon;
grant select on customers, payments, customer_credits, audit_log, customer_summary to authenticated;
grant usage, select on all sequences in schema public to authenticated;
-- orders: staff may no longer write money or status columns directly; everything goes through the functions above
revoke update on orders from authenticated;
grant update (admin_notes) on orders to authenticated;

revoke all on function normalize_phone(text), audit(text, text, text, jsonb), recompute_order_payment(int), payments_after(), products_price_audit(), forbid_change() from public, anon, authenticated;
revoke all on function check_cart(jsonb), update_order(int, numeric, numeric, text), update_customer(int, jsonb), record_payment(int, numeric, text, date, text, text, text, text),
  reverse_payment(bigint, text, text), dashboard_stats(date, date), report_data(text, date, date) from public;
grant execute on function normalize_phone(text) to anon, authenticated;
grant execute on function check_cart(jsonb) to anon, authenticated;
grant execute on function update_order(int, numeric, numeric, text), update_customer(int, jsonb), record_payment(int, numeric, text, date, text, text, text, text),
  reverse_payment(bigint, text, text), dashboard_stats(date, date), report_data(text, date, date) to authenticated;
grant execute on function place_order(jsonb), track_order(text, text) to anon, authenticated;
grant execute on function set_order_status(int, text, text), set_stock(int, int, text) to authenticated;
