-- Korean Parts Egypt: Supabase schema. Run once in Supabase > SQL Editor (safe to read top to bottom).
-- Customers are guests (no customer accounts). Only staff rows in `staff` can use the admin area.

create table settings (key text primary key, value text not null default '');
create table brands (id serial primary key, slug text unique not null, name_en text not null, name_ar text not null, sort int not null default 0);
create table categories (id serial primary key, slug text unique not null, name_en text not null, name_ar text not null, sort int not null default 0, is_active boolean not null default true);
create table governorates (id serial primary key, code text unique not null, name_en text not null, name_ar text not null, shipping_fee numeric(10,2) check (shipping_fee >= 0), enabled boolean not null default true);
create table pages (id serial primary key, slug text unique not null, title_ar text not null, title_en text not null, body_ar text not null, body_en text not null);
create table staff (user_id uuid primary key references auth.users on delete cascade, role text not null default 'staff' check (role in ('owner','staff')), full_name text);

create table products (
  id serial primary key, sku text unique not null, category_id int not null references categories,
  brand_id int references brands, manufacturer text not null default '',
  name_ar text not null check (length(name_ar) between 1 and 300), name_en text not null default '' check (length(name_en) <= 300),
  description_ar text not null default '' check (length(description_ar) <= 4000), description_en text not null default '' check (length(description_en) <= 4000),
  search_ar text generated always as (lower(translate(regexp_replace(name_ar, '[\u064B-\u065F\u0670\u0640]', '', 'g'), 'أإآٱىةؤئ', 'ااااي' || 'هوي'))) stored,
  oem_number text, oem_norm text generated always as (upper(regexp_replace(coalesce(oem_number, ''), '[^A-Za-z0-9]', '', 'g'))) stored,
  condition text not null default 'unverified' check (condition in ('unverified','new','used','refurbished')),
  authenticity text not null default 'unverified' check (authenticity in ('unverified','genuine_oem','aftermarket')),
  price numeric(12,2) not null check (price >= 0), sale_price numeric(12,2) check (sale_price is null or (sale_price >= 0 and sale_price < price)),
  stock int check (stock is null or stock >= 0),
  is_active boolean not null default true, is_featured boolean not null default false,
  images text[] not null default '{}', needs_review boolean not null default false,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now());
create index products_list_idx on products (is_active, category_id);
create index products_oem_idx on products (oem_norm text_pattern_ops);

create table stock_movements (id bigserial primary key, product_id int not null references products on delete cascade, delta int not null, reason text not null, order_id int, quantity_after int, user_id uuid, created_at timestamptz not null default now());
create index movements_product_idx on stock_movements (product_id, id desc);

create table orders (
  id serial primary key, number text unique not null,
  status text not null default 'pending' check (status in ('pending','confirmed','processing','shipped','delivered','cancelled','returned')),
  payment_status text not null default 'unpaid' check (payment_status in ('unpaid','paid','refunded')),
  payment_method text not null default 'cod' check (payment_method in ('cod','bank_transfer')),
  full_name text not null check (length(full_name) between 2 and 120), phone text not null check (phone ~ '^(\+?20|0)?1[0125][0-9]{8}$'),
  email text check (email is null or length(email) <= 200), governorate_code text not null references governorates(code),
  city text not null check (length(city) between 1 and 120), address text not null check (length(address) between 3 and 400), notes text check (length(notes) <= 1000),
  subtotal numeric(12,2) not null, shipping_fee numeric(10,2) not null default 0, total numeric(12,2) not null,
  stock_released boolean not null default false, admin_notes text, created_at timestamptz not null default now());
create index orders_status_idx on orders (status, created_at desc);
create table order_items (id serial primary key, order_id int not null references orders on delete cascade, product_id int references products on delete set null,
  sku text not null, name_ar text not null, name_en text not null, unit_price numeric(12,2) not null, quantity int not null check (quantity > 0));
create table order_events (id bigserial primary key, order_id int not null references orders on delete cascade, status text not null, note text, user_id uuid, created_at timestamptz not null default now());

create table inquiries (
  id serial primary key, number text unique not null,
  kind text not null check (kind in ('vin','part','wholesale','contact')),
  status text not null default 'new' check (status in ('new','checking','quoted','closed')),
  full_name text check (length(full_name) <= 120), phone text not null check (length(phone) between 6 and 30), email text check (length(email) <= 200),
  vin text check (length(vin) <= 30), car text check (length(car) <= 200), message text not null check (length(message) between 2 and 3000),
  admin_notes text, created_at timestamptz not null default now());
create index inquiries_status_idx on inquiries (status, created_at desc);

create table rate_limit (bucket text not null, at timestamptz not null default now());
create index rate_limit_idx on rate_limit (bucket, at);

-- ---------------------------------------------------------------- helpers
create function is_staff() returns boolean language sql stable security definer set search_path = public as
$$ select exists (select 1 from staff where user_id = auth.uid()) $$;
create function is_owner() returns boolean language sql stable security definer set search_path = public as
$$ select exists (select 1 from staff where user_id = auth.uid() and role = 'owner') $$;

create function touch() returns trigger language plpgsql as $$ begin new.updated_at = now(); return new; end $$;
create trigger products_touch before update on products for each row execute function touch();

-- Blocks a bucket (e.g. one phone number) from submitting too often. Raises 'rate_limited'.
create function throttle(b text, max_hits int, window_s int) returns void language plpgsql security definer set search_path = public as $$
begin
  delete from rate_limit where at < now() - interval '1 day';
  if (select count(*) from rate_limit where bucket = b and at > now() - make_interval(secs => window_s)) >= max_hits then
    raise exception 'rate_limited' using errcode = 'P0001';
  end if;
  insert into rate_limit (bucket) values (b);
end $$;

-- ---------------------------------------------------------------- customer functions (guests)
create function place_order(p jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  it jsonb; prod products%rowtype; qty int; sub numeric := 0; fee numeric; oid int; num text; n int := 0;
  phone text := regexp_replace(coalesce(p->>'phone', ''), '\s', '', 'g');
  max_qty int := coalesce((select value::int from settings where key = 'max_order_qty'), 20);
begin
  if coalesce((select value from settings where key = 'prices_published'), '') <> '1' then raise exception 'prices_not_published'; end if;
  perform throttle('order:' || phone, 5, 3600);
  if jsonb_typeof(p->'items') <> 'array' or jsonb_array_length(p->'items') not between 1 and 40 then raise exception 'empty_cart'; end if;
  if not exists (select 1 from governorates where code = p->>'governorate_code' and enabled) then raise exception 'bad_governorate'; end if;
  select shipping_fee into fee from governorates where code = p->>'governorate_code';
  fee := coalesce(fee, (select nullif(value, '')::numeric from settings where key = 'default_shipping_fee'), 0);
  loop
    num := 'KP-' || lpad((floor(random() * 100000000))::int::text, 8, '0');
    exit when not exists (select 1 from orders where orders.number = num);
  end loop;
  insert into orders (number, payment_method, full_name, phone, email, governorate_code, city, address, notes, subtotal, shipping_fee, total)
    values (num, coalesce(nullif(p->>'payment_method', ''), 'cod'), btrim(p->>'full_name'), phone, nullif(btrim(p->>'email'), ''), p->>'governorate_code',
            btrim(p->>'city'), btrim(p->>'address'), nullif(btrim(p->>'notes'), ''), 0, fee, 0) returning id into oid;
  for it in select * from jsonb_array_elements(p->'items') loop
    qty := (it->>'qty')::int;
    if qty is null or qty < 1 or qty > max_qty then raise exception 'bad_quantity'; end if;
    select * into prod from products where id = (it->>'product_id')::int for update;
    if not found or not prod.is_active or coalesce(prod.stock, 0) < qty then
      raise exception 'out_of_stock:%', coalesce(it->>'product_id', '?');
    end if;
    update products set stock = stock - qty where id = prod.id;
    insert into stock_movements (product_id, delta, reason, order_id, quantity_after) values (prod.id, -qty, 'order ' || num, oid, prod.stock - qty);
    insert into order_items (order_id, product_id, sku, name_ar, name_en, unit_price, quantity)
      values (oid, prod.id, prod.sku, prod.name_ar, prod.name_en, coalesce(prod.sale_price, prod.price), qty);
    sub := sub + coalesce(prod.sale_price, prod.price) * qty; n := n + 1;
  end loop;
  update orders set subtotal = sub, total = sub + fee where id = oid;
  insert into order_events (order_id, status, note) values (oid, 'pending', 'placed');
  return jsonb_build_object('number', num, 'total', sub + fee);
end $$;

create function track_order(p_number text, p_phone text) returns jsonb language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; ph text := regexp_replace(coalesce(p_phone, ''), '\s', '', 'g');
begin
  perform throttle('track:' || ph, 20, 3600);
  select * into o from orders where number = upper(btrim(p_number)) and right(phone, 8) = right(ph, 8) and length(ph) >= 8;
  if not found then return null; end if;
  return jsonb_build_object('number', o.number, 'status', o.status, 'payment_status', o.payment_status, 'total', o.total, 'shipping_fee', o.shipping_fee,
    'created_at', o.created_at,
    'items', (select coalesce(jsonb_agg(jsonb_build_object('name_ar', name_ar, 'name_en', name_en, 'quantity', quantity, 'unit_price', unit_price)), '[]') from order_items where order_id = o.id),
    'events', (select coalesce(jsonb_agg(jsonb_build_object('status', status, 'at', created_at) order by id), '[]') from order_events where order_id = o.id));
end $$;

create function submit_inquiry(p jsonb) returns text language plpgsql security definer set search_path = public as $$
declare num text; ph text := regexp_replace(coalesce(p->>'phone', ''), '\s', '', 'g');
begin
  perform throttle('inq:' || ph, 5, 3600);
  if (p->>'kind') not in ('vin','part','wholesale','contact') then raise exception 'bad_kind'; end if;
  loop
    num := 'Q-' || lpad((floor(random() * 1000000))::int::text, 6, '0');
    exit when not exists (select 1 from inquiries where number = num);
  end loop;
  insert into inquiries (number, kind, full_name, phone, email, vin, car, message)
    values (num, p->>'kind', nullif(btrim(p->>'full_name'), ''), ph, nullif(btrim(p->>'email'), ''), nullif(btrim(p->>'vin'), ''), nullif(btrim(p->>'car'), ''), btrim(p->>'message'));
  return num;
end $$;

-- ---------------------------------------------------------------- staff functions
create function set_order_status(p_order int, p_status text, p_note text default null) returns void language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; it record; after int;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_status not in ('pending','confirmed','processing','shipped','delivered','cancelled','returned') then raise exception 'bad_status'; end if;
  select * into o from orders where id = p_order for update;
  if not found then raise exception 'not_found'; end if;
  if p_status in ('cancelled','returned') and not o.stock_released then
    for it in select * from order_items where order_id = o.id and product_id is not null loop
      update products set stock = coalesce(stock, 0) + it.quantity where id = it.product_id returning stock into after;
      insert into stock_movements (product_id, delta, reason, order_id, quantity_after, user_id) values (it.product_id, it.quantity, p_status || ' ' || o.number, o.id, after, auth.uid());
    end loop;
    update orders set stock_released = true where id = o.id;
  elsif p_status not in ('cancelled','returned') and o.stock_released then
    raise exception 'order_already_released';  -- stock went back to the shelf; place a new order instead
  end if;
  update orders set status = p_status where id = o.id;
  insert into order_events (order_id, status, note, user_id) values (o.id, p_status, p_note, auth.uid());
end $$;

create function set_stock(p_product int, p_qty int, p_reason text default 'manual count') returns void language plpgsql security definer set search_path = public as $$
declare old int;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_qty < 0 then raise exception 'bad_quantity'; end if;
  select coalesce(stock, 0) into old from products where id = p_product for update;
  update products set stock = p_qty where id = p_product;
  insert into stock_movements (product_id, delta, reason, quantity_after, user_id) values (p_product, p_qty - old, p_reason, p_qty, auth.uid());
end $$;

-- Bulk import / update from the supplier sheet. rows: [{sku,name_ar,name_en,manufacturer,price,category?,needs_review?}]. Never touches stock.
create function import_products(rows jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare r jsonb; cat int; created int := 0; updated int := 0; pid int;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if jsonb_array_length(rows) > 2000 then raise exception 'too_many_rows'; end if;
  for r in select * from jsonb_array_elements(rows) loop
    select id into cat from categories where slug = coalesce(nullif(r->>'category', ''), 'uncategorized');
    select id into pid from products where sku = r->>'sku';
    if pid is null then
      insert into products (sku, category_id, manufacturer, name_ar, name_en, price, needs_review, stock)
        values (r->>'sku', coalesce(cat, (select id from categories where slug = 'uncategorized')), coalesce(r->>'manufacturer', ''), r->>'name_ar',
                coalesce(r->>'name_en', ''), (r->>'price')::numeric, coalesce((r->>'needs_review')::boolean, false), null);
      created := created + 1;
    else
      update products set manufacturer = coalesce(r->>'manufacturer', manufacturer), price = (r->>'price')::numeric,
        sale_price = case when sale_price >= (r->>'price')::numeric then null else sale_price end,
        name_ar = coalesce(r->>'name_ar', name_ar) where id = pid;
      updated := updated + 1;
    end if;
  end loop;
  return jsonb_build_object('created', created, 'updated', updated);
end $$;

-- ---------------------------------------------------------------- Row Level Security
alter table settings enable row level security; alter table brands enable row level security; alter table categories enable row level security;
alter table governorates enable row level security; alter table pages enable row level security; alter table staff enable row level security;
alter table products enable row level security; alter table stock_movements enable row level security;
alter table orders enable row level security; alter table order_items enable row level security; alter table order_events enable row level security;
alter table inquiries enable row level security; alter table rate_limit enable row level security;

-- public reads
create policy pub_settings on settings for select using (true);
create policy pub_brands on brands for select using (true);
create policy pub_categories on categories for select using (is_active or is_staff());
create policy pub_gov on governorates for select using (enabled or is_staff());
create policy pub_pages on pages for select using (true);
create policy pub_products on products for select using ((is_active and coalesce(stock, 0) > 0) or is_staff());
-- staff full access (writes are checked again here on the server, not only by hidden buttons)
create policy staff_settings on settings for all using (is_owner()) with check (is_owner());
create policy staff_brands on brands for all using (is_staff()) with check (is_staff());
create policy staff_categories on categories for all using (is_staff()) with check (is_staff());
create policy staff_gov on governorates for all using (is_staff()) with check (is_staff());
create policy staff_pages on pages for all using (is_staff()) with check (is_staff());
create policy staff_products on products for all using (is_staff()) with check (is_staff());
create policy staff_self on staff for select using (user_id = auth.uid() or is_owner());
create policy owner_staff on staff for all using (is_owner()) with check (is_owner());
create policy staff_movements on stock_movements for select using (is_staff());
create policy staff_orders_r on orders for select using (is_staff());
create policy staff_orders_u on orders for update using (is_staff()) with check (is_staff());
create policy staff_items on order_items for select using (is_staff());
create policy staff_events on order_events for select using (is_staff());
create policy staff_inq_r on inquiries for select using (is_staff());
create policy staff_inq_u on inquiries for update using (is_staff()) with check (is_staff());
create policy owner_inq_d on inquiries for delete using (is_owner());
-- rate_limit: no policy = nobody (only the security-definer functions touch it)

-- table privileges: anon can only read public tables; everything else goes through the functions above
revoke all on all tables in schema public from anon, authenticated;
revoke all on all functions in schema public from public, anon, authenticated;
grant select on settings, brands, categories, governorates, pages, products to anon, authenticated;
grant select, insert, update, delete on settings, brands, categories, governorates, pages, products, staff to authenticated;
grant select on stock_movements, order_items, order_events to authenticated;
grant select on orders, inquiries to authenticated;
grant update (payment_status, admin_notes) on orders to authenticated;  -- status changes go through set_order_status (stock rules)
grant update (status, admin_notes) on inquiries to authenticated;
grant delete on inquiries to authenticated;
grant usage, select on all sequences in schema public to authenticated;
grant execute on function place_order(jsonb), track_order(text, text), submit_inquiry(jsonb) to anon, authenticated;
grant execute on function is_staff(), is_owner() to anon, authenticated;
grant execute on function set_order_status(int, text, text), set_stock(int, int, text), import_products(jsonb) to authenticated;
