-- Manual visibility (is_active) and availability (in_stock); quantity (stock) is only an optional internal count.
reset role;
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock, in_stock, is_active)
  select s.sku, c.id, 'M', 'قطعة ' || s.sku, 'Part ' || s.sku, 100, s.stock, s.ins, s.act from categories c,
  (values ('V1', null::int, true, true), ('V2', 0, false, true), ('V3', 10, true, false), ('V4', 5, true, true), ('V5', null::int, false, false)) s(sku, stock, ins, act)
  where c.slug = 'filters';
select id as v1 from products where sku = 'V1' \gset
select id as v2 from products where sku = 'V2' \gset
select id as v3 from products where sku = 'V3' \gset
select id as v4 from products where sku = 'V4' \gset
select id as v5 from products where sku = 'V5' \gset

-- customers: visible products show even with no or zero quantity; hidden ones never show; availability is the manual flag
set request.jwt.claim.sub = ''; set role anon;
select assert_true((select count(*) from products where id in (:v1, :v2, :v4)) = 3);
select assert_true((select count(*) from products where id in (:v3, :v5)) = 0);
select assert_true((select in_stock from products where id = :v1) and not (select in_stock from products where id = :v2));
-- the quantity itself stays private
select expect_error($$ select stock from products $$, 'permission denied');
select expect_error($$ update products set in_stock = true $$, 'permission denied');

-- ordering follows availability, and the quantity only when one is recorded
select assert_true((select (x->>'ok')::boolean from jsonb_array_elements(check_cart(format('[{"product_id":%s,"qty":500}]', :v1)::jsonb)) x));   -- not counted: any quantity
select assert_true(not (select (x->>'ok')::boolean from jsonb_array_elements(check_cart(format('[{"product_id":%s,"qty":1}]', :v2)::jsonb)) x));  -- out of stock
select assert_true(not (select (x->>'ok')::boolean from jsonb_array_elements(check_cart(format('[{"product_id":%s,"qty":1}]', :v3)::jsonb)) x));  -- hidden
select assert_true(not (select (x->>'ok')::boolean from jsonb_array_elements(check_cart(format('[{"product_id":%s,"qty":6}]', :v4)::jsonb)) x));  -- more than recorded
select assert_true((select (x->>'ok')::boolean from jsonb_array_elements(check_cart(format('[{"product_id":%s,"qty":5}]', :v4)::jsonb)) x));
select expect_error(format($$ select place_order('{"full_name":"Out Buyer","phone":"01155558001","items":[{"product_id":%s,"qty":1}]}') $$, :v2), 'out_of_stock');
select expect_error(format($$ select place_order('{"full_name":"Out Buyer","phone":"01155558001","items":[{"product_id":%s,"qty":1}]}') $$, :v3), 'out_of_stock');
select place_order(format('{"full_name":"Free Buyer","phone":"01155558002","governorate_code":"CAI","city":"c","address":"addr1","items":[{"product_id":%s,"qty":2},{"product_id":%s,"qty":3}]}', :v1, :v4)::jsonb) ->> 'number' as om \gset
reset role;
select id as oidm from orders where number = :'om' \gset

-- confirming takes quantity only from counted products; not-counted stays not counted
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_order_status(:oidm, 'confirmed', 'ok');
reset role;
select assert_true((select stock is null from products where id = :v1) and (select stock = 2 from products where id = :v4));
select assert_true((select count(*) from stock_movements where order_id = :oidm) = 1);

-- editing the order does not invent a quantity for a not-counted product
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select id as lm1 from order_items where order_id = :oidm and product_id = :v1 \gset
select id as lm4 from order_items where order_id = :oidm and product_id = :v4 \gset
select update_order_full(:oidm, format('{"items":[{"id":%s,"quantity":9,"unit_price":100},{"id":%s,"quantity":3,"unit_price":100}]}', :lm1, :lm4)::jsonb);
reset role;
select assert_true((select stock is null from products where id = :v1) and (select stock = 2 from products where id = :v4));

-- cancelling gives back only what was taken
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_order_status(:oidm, 'cancelled', 'x');
reset role;
select assert_true((select stock is null from products where id = :v1) and (select stock = 5 from products where id = :v4));

-- staff: hide and show, out of stock and back; nothing is deleted
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
update products set is_active = false where id = :v1;
update products set in_stock = true where id = :v2;
reset role;
set request.jwt.claim.sub = ''; set role anon;
select assert_true((select count(*) from products where id = :v1) = 0 and (select in_stock from products where id = :v2));
reset role;
select assert_true((select count(*) from products where id in (:v1, :v2, :v3, :v4, :v5)) = 5);
