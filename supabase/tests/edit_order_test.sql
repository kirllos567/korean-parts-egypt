-- Editing an order (update_order_full): customer data, quantities, prices, add/remove items, stock follows once the order took stock.
reset role;
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock)
  select s.sku, c.id, 'M', 'قطعة ' || s.sku, 'Part ' || s.sku, s.price, s.stock from categories c,
  (values ('E1', 100, 50), ('E2', 200, 50), ('E3', 300, 3)) s(sku, price, stock) where c.slug = 'filters';
select id as e1 from products where sku = 'E1' \gset
select id as e2 from products where sku = 'E2' \gset
select id as e3 from products where sku = 'E3' \gset
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Edit Buyer","phone":"01155559001","items":[{"product_id":%s,"qty":2},{"product_id":%s,"qty":1}]}', :e1, :e2)::jsonb) ->> 'number' as oe \gset
reset role;
select id as oide from orders where number = :'oe' \gset
select id as linee1 from order_items where order_id = :oide and product_id = :e1 \gset
select id as linee2 from order_items where order_id = :oide and product_id = :e2 \gset

-- pending order: edit everything; stock is not touched
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select update_order_full(:oide, format('{"full_name":"Edited Name","phone":"01155559002","whatsapp":"01155559003","governorate_code":"CAI","city":"Giza","address":"9 New St","discount":50,"shipping_fee":30,
  "items":[{"id":%s,"quantity":5,"unit_price":90},{"id":%s,"quantity":1,"unit_price":200},{"product_id":%s,"quantity":2,"unit_price":250}]}', :linee1, :linee2, :e3)::jsonb);
reset role;
select assert_true((select full_name = 'Edited Name' and phone = '01155559002' and whatsapp = '01155559003' and city = 'Giza' and address = '9 New St' from orders where id = :oide));
select assert_true((select subtotal = 450 + 200 + 500 and total = 1150 + 30 - 50 and discount = 50 and shipping_fee = 30 from orders where id = :oide));
select assert_true((select count(*) from order_items where order_id = :oide) = 3);
select assert_true((select stock from products where id = :e1) = 50 and (select stock from products where id = :e3) = 3);

-- confirm (takes stock), then edit: stock follows
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_order_status(:oide, 'confirmed', 'ok');
reset role;
select assert_true((select stock from products where id = :e1) = 45 and (select stock from products where id = :e2) = 49 and (select stock from products where id = :e3) = 1);
select id as linee3 from order_items where order_id = :oide and product_id = :e3 \gset
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
-- E1 5 -> 8 (takes 3 more), E2 removed (returns 1), E3 2 -> 1 (returns 1)
select update_order_full(:oide, format('{"items":[{"id":%s,"quantity":8,"unit_price":90},{"id":%s,"quantity":1,"unit_price":250}]}', :linee1, :linee3)::jsonb);
reset role;
select assert_true((select stock from products where id = :e1) = 42 and (select stock from products where id = :e2) = 50 and (select stock from products where id = :e3) = 2);
select assert_true((select subtotal = 720 + 250 and total = 970 + 30 - 50 from orders where id = :oide));
select assert_true((select count(*) from stock_movements where order_id = :oide and reason like '%edited') = 3);

-- more than the recorded quantity is accepted; the quantity stops at zero
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select update_order_full(:oide, format('{"items":[{"id":%s,"quantity":500,"unit_price":90}]}', :linee1)::jsonb);
reset role;
select assert_true((select stock from products where id = :e1) = 0 and (select quantity from order_items where id = :linee1) = 500);
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select update_order_full(:oide, format('{"items":[{"id":%s,"quantity":8,"unit_price":90}]}', :linee1)::jsonb);
reset role;

-- bad input
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select expect_error(format($$ select update_order_full(%s, '{"phone":"123","items":[{"id":%s,"quantity":1,"unit_price":1}]}'::jsonb) $$, :oide, :linee1), 'bad_phone');
select expect_error(format($$ select update_order_full(%s, '{"items":[]}'::jsonb) $$, :oide), 'empty_cart');
select expect_error(format($$ select update_order_full(%s, '{"items":[{"id":%s,"quantity":0,"unit_price":1}]}'::jsonb) $$, :oide, :linee1), 'bad_quantity');
select expect_error(format($$ select update_order_full(%s, '{"discount":99999,"items":[{"id":%s,"quantity":1,"unit_price":1}]}'::jsonb) $$, :oide, :linee1), 'bad_amount');

-- payments stay; balance recalculated
reset role; set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select record_payment(:oide, 500, 'cash');
select update_order_full(:oide, format('{"items":[{"id":%s,"quantity":1,"unit_price":100}]}', :linee1)::jsonb);
reset role;
select assert_true((select amount_paid = 500 and total = 100 + 30 - 50 and payment_status = 'paid' from orders where id = :oide));

-- non-staff and guests cannot
set role authenticated; set request.jwt.claim.sub = '44444444-4444-4444-4444-444444444444';
select expect_error(format($$ select update_order_full(%s, '{"items":[{"id":1,"quantity":1,"unit_price":1}]}'::jsonb) $$, :oide), 'forbidden');
set role anon; set request.jwt.claim.sub = '';
select expect_error(format($$ select update_order_full(%s, '{}'::jsonb) $$, :oide), 'permission denied');

-- cancelled orders are closed
reset role; set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_order_status(:oide, 'cancelled', 'x');
select expect_error(format($$ select update_order_full(%s, '{"items":[{"id":%s,"quantity":1,"unit_price":1}]}'::jsonb) $$, :oide, :linee1), 'order_closed');
reset role;
