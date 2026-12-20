grant execute on function assert_true(boolean), update_count(text) to anon, authenticated;
-- Each block asserts behaviour as a specific database role, exactly as Supabase's API would run it.
create function expect_error(q text, pattern text) returns void language plpgsql as $$
begin
  begin execute q; exception when others then
    if sqlerrm ~* pattern then return; end if;
    raise exception 'FAIL: % raised unexpected error: %', q, sqlerrm;
  end;
  raise exception 'FAIL: expected error /%/ but succeeded: %', pattern, q;
end $$;
grant execute on function expect_error(text, text) to anon, authenticated;

update settings set value = '1' where key = 'prices_published';
insert into auth.users (id, email) values ('11111111-1111-1111-1111-111111111111','owner@test'), ('22222222-2222-2222-2222-222222222222','customer@test');
insert into staff (user_id, role) values ('11111111-1111-1111-1111-111111111111','owner');
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock) select 'A1', id, 'MOBIS', 'فلتر زيت', 'Oil filter', 100, 3 from categories where slug='filters';
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock) select 'A2', id, 'MOBIS', 'بوجيه', 'Spark plug', 50, null from categories where slug='engine';
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock, is_active) select 'A3', id, 'MOBIS', 'مخفي', 'Hidden', 50, 5, false from categories where slug='engine';

-- ===== anonymous visitor
set role anon;
select assert_true((select count(*) from products) = 2);           -- visible products only (A1, A2); the hidden one (A3) never shows; quantity does not matter
select expect_error($$ select * from orders $$, 'permission denied');
select expect_error($$ select * from order_items $$, 'permission denied');
select expect_error($$ select * from inquiries $$, 'permission denied');
select expect_error($$ select * from staff $$, 'permission denied');
select expect_error($$ select * from stock_movements $$, 'permission denied');
select expect_error($$ insert into orders (number,full_name,phone,governorate_code,city,address,subtotal,total) values ('X','a b','01012345678','CAI','c','addr',1,1) $$, 'permission denied');
select expect_error($$ update products set price = 1 $$, 'permission denied');
select expect_error($$ delete from products $$, 'permission denied');
select expect_error($$ update settings set value = 'x' $$, 'permission denied');
select expect_error($$ select set_stock(1, 99) $$, 'permission denied');
select expect_error($$ select set_order_status(1, 'delivered') $$, 'permission denied');
select expect_error($$ select import_products('[]') $$, 'permission denied');
select expect_error($$ select * from rate_limit $$, 'permission denied');

-- place an order as a guest; prices come from the database, not the client
select place_order('{"full_name":"Ahmed Ali","phone":"01012345678","governorate_code":"CAI","city":"Nasr City","address":"1 Test Street","items":[{"product_id":1,"qty":2,"price":0.01}]}') ->> 'number' as order_number \gset
select assert_true((select total from (select (track_order(:'order_number','01012345678') ->> 'total')::numeric total) t) = 200);
select expect_error($$ select place_order('{"full_name":"Ahmed Ali","phone":"01012345678","governorate_code":"CAI","city":"c","address":"addr1","items":[{"product_id":1,"qty":4}]}') $$, 'out_of_stock');   -- only 3 in stock
select expect_error($$ select place_order('{"full_name":"Ahmed Ali","phone":"01012345678","governorate_code":"CAI","city":"c","address":"addr1","items":[{"product_id":3,"qty":1}]}') $$, 'out_of_stock');   -- stock never counted
select expect_error($$ select place_order('{"full_name":"Ahmed Ali","phone":"01012345678","governorate_code":"CAI","city":"c","address":"addr1","items":[{"product_id":3,"qty":1}]}') $$, 'out_of_stock');   -- inactive
select expect_error($$ select place_order('{"full_name":"Ahmed Ali","phone":"01012345678","governorate_code":"CAI","city":"c","address":"addr1","items":[{"product_id":1,"qty":-5}]}') $$, 'bad_quantity');
select expect_error($$ select place_order('{"full_name":"A B","phone":"123","governorate_code":"CAI","city":"c","address":"addr1","items":[{"product_id":1,"qty":1}]}') $$, 'phone');
select assert_true(track_order(:'order_number', '01099999999') is null);   -- wrong phone sees nothing
select assert_true((select count(*) from products) = 2);  -- still listed (stock is taken when staff confirm, not when ordered)
select submit_inquiry('{"kind":"vin","phone":"01012345678","message":"Need part for my car","vin":"KMH1234"}');
select expect_error($$ select submit_inquiry('{"kind":"admin","phone":"01012345678","message":"hello there"}') $$, 'bad_kind');
-- rate limit: 5 inquiries per hour per phone
select submit_inquiry('{"kind":"contact","phone":"01055555555","message":"hello 1"}'), submit_inquiry('{"kind":"contact","phone":"01055555555","message":"hello 2"}'),
       submit_inquiry('{"kind":"contact","phone":"01055555555","message":"hello 3"}'), submit_inquiry('{"kind":"contact","phone":"01055555555","message":"hello 4"}'),
       submit_inquiry('{"kind":"contact","phone":"01055555555","message":"hello 5"}');
select expect_error($$ select submit_inquiry('{"kind":"contact","phone":"01055555555","message":"hello 6"}') $$, 'rate_limited');

-- ===== logged-in non-staff user (someone who somehow signed up)
reset role; set role authenticated; set request.jwt.claim.sub = '22222222-2222-2222-2222-222222222222';
select assert_true(is_staff() = false);
select assert_true((select count(*) from orders) = 0);
select assert_true((update_count('products')) = 0);
select expect_error($$ select set_stock(1, 99) $$, 'forbidden');
select expect_error($$ select set_order_status(1, 'delivered') $$, 'forbidden');
select expect_error($$ select import_products('[]') $$, 'forbidden');
select expect_error($$ insert into staff (user_id, role) values ('22222222-2222-2222-2222-222222222222','owner') $$, 'row-level');
select assert_true((select count(*) from stock_movements) = 0 and (select count(*) from order_items) = 0 and (select count(*) from inquiries) = 0);

-- ===== owner
reset role; set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select assert_true(is_owner());
select assert_true((select count(*) from orders) = 1);
select assert_true((select count(*) from products) = 3);            -- sees hidden and unstocked too
select expect_error($$ update orders set status = 'cancelled' where id = 1 $$, 'permission denied');   -- must use set_order_status
select expect_error($$ update orders set payment_status = 'paid' where id = 1 $$, 'permission denied');
select set_order_status(1, 'cancelled', 'test');
select assert_true((select stock from products where id = 1) = 3);                  -- never deducted (order was not confirmed), so nothing to return
select expect_error($$ select set_order_status(1, 'cancelled', 'again') $$, 'no_change');
select assert_true((select stock from products where id = 1) = 3);                  -- returned only once
select expect_error($$ select set_order_status(1, 'shipped') $$, 'order_already_released');
select set_stock(2, 7, 'count');
select assert_true((select stock from products where id = 2) = 7);
select assert_true((import_products('[{"sku":"A1","name_ar":"فلتر زيت","manufacturer":"MOBIS","price":120},{"sku":"N1","name_ar":"جديد","price":10}]') ->> 'created') = '1');
select assert_true((select price from products where sku='A1') = 120 and (select stock from products where sku='N1') is null);
update settings set value = 'Test Store' where key = 'max_order_qty';

-- ===== regular staff (not owner)
reset role; insert into auth.users (id, email) values ('33333333-3333-3333-3333-333333333333','staff@test'); insert into staff (user_id, role) values ('33333333-3333-3333-3333-333333333333','staff');
set role authenticated; set request.jwt.claim.sub = '33333333-3333-3333-3333-333333333333';
select assert_true(is_staff() and not is_owner());
select set_stock(2, 8, 'count');
select assert_true((update_count('settings')) = 0);                  -- staff cannot change settings
select expect_error($$ insert into staff (user_id, role) values ('33333333-3333-3333-3333-333333333333','owner') $$, 'row-level');
reset role;
