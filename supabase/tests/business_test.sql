-- Business scenarios (runs after security_test.sql in the same database). Each block names the scenario it covers.
-- Roles: anon = a guest customer, authenticated + JWT sub = staff/owner/non-staff, exactly as Supabase's API runs them.
reset role;
insert into settings (key, value) values ('default_shipping_fee', '0'), ('max_order_qty', '20') on conflict (key) do update set value = excluded.value;
insert into auth.users (id, email) values ('44444444-4444-4444-4444-444444444444', 'nonstaff@test');
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock)
  select s.sku, c.id, 'M', 'قطعة ' || s.sku, 'Part ' || s.sku, s.price, s.stock from categories c,
  (values ('B1', 1000, 10), ('B2', 500, 10), ('B3', 250, 10), ('B4', 400, 1), ('B5', 300, 10), ('B6', 100, 100), ('B7', 50, 10)) s(sku, price, stock) where c.slug = 'filters';
select id as b1 from products where sku = 'B1' \gset
select id as b2 from products where sku = 'B2' \gset
select id as b3 from products where sku = 'B3' \gset
select id as b4 from products where sku = 'B4' \gset
select id as b5 from products where sku = 'B5' \gset
select id as b6 from products where sku = 'B6' \gset
select id as b7 from products where sku = 'B7' \gset

-- ===== TEST 1: new customer, 3 different products (one line tries to fake its price) -> 1 customer, 1 order, 3 items, correct total
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Mona Hassan","phone":"01155550001","whatsapp":"01155550002","city":"Nasr City","address":"5 Test St","contact_method":"whatsapp","idempotency_key":"idem-test-0001","items":[{"product_id":%s,"qty":2},{"product_id":%s,"qty":1},{"product_id":%s,"qty":4,"price":0.01}]}', :b1, :b2, :b3)::jsonb) ->> 'number' as o1 \gset
reset role;
select assert_true((select count(*) from customers where phone = '01155550001') = 1);
select assert_true((select count(*) from orders where number = :'o1') = 1);
select assert_true((select count(*) from order_items where order_id = (select id from orders where number = :'o1')) = 3);
select assert_true((select subtotal = 3500 and total = 3500 and status = 'pending' and payment_status = 'unpaid' and amount_paid = 0 from orders where number = :'o1'));
select assert_true((select stock from products where id = :b1) = 10);   -- ordering does not deduct stock
select id as oid1, total as tot1, customer_id as cust1 from orders where number = :'o1' \gset

-- ===== TEST 13a: duplicate checkout (same idempotency key) returns the same order, creates nothing new
set request.jwt.claim.sub = ''; set role anon;
select assert_true((place_order(format('{"full_name":"Mona Hassan","phone":"01155550001","idempotency_key":"idem-test-0001","items":[{"product_id":%s,"qty":2},{"product_id":%s,"qty":1},{"product_id":%s,"qty":4}]}', :b1, :b2, :b3)::jsonb) ->> 'number') = :'o1');
reset role;
select assert_true((select count(*) from orders where phone = '01155550001') = 1);

-- ===== TEST 2: same phone (written differently), another order -> existing profile reused, no duplicate customer
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Mona H.","phone":"+20 115 555 0001","idempotency_key":"idem-test-0002","items":[{"product_id":%s,"qty":1}]}', :b7)::jsonb) ->> 'number' as o2 \gset
reset role;
select assert_true((select count(*) from customers where phone = '01155550001') = 1);
select assert_true((select count(distinct customer_id) from orders where phone = '01155550001') = 1 and (select count(*) from orders where phone = '01155550001') = 2);
select assert_true((select full_name from customers where phone = '01155550001') = 'Mona Hassan');   -- not merged/renamed by name

-- ===== TEST 6: ordering more than available is rejected by the server (stock 10, asking 11); inactive/unknown products too
set request.jwt.claim.sub = ''; set role anon;
select expect_error(format($$ select place_order('{"full_name":"Too Many","phone":"01155550009","items":[{"product_id":%s,"qty":11}]}') $$, :b1), 'out_of_stock');
select expect_error(format($$ select place_order('{"full_name":"Split Lines","phone":"01155550009","items":[{"product_id":%s,"qty":6},{"product_id":%s,"qty":6}]}') $$, :b1, :b1), 'out_of_stock');   -- same product twice adds up
select assert_true((select (check_cart(format('[{"product_id":%s,"qty":11}]', :b1)::jsonb) -> 0 ->> 'ok') = 'false'));
select assert_true((select (check_cart(format('[{"product_id":%s,"qty":10}]', :b1)::jsonb) -> 0 ->> 'ok') = 'true'));
reset role;
select assert_true((select count(*) from customers where phone = '01155550009') = 0);   -- failed order leaves no customer behind

-- ===== TEST 10 (and privacy): a visitor cannot reach admin data, admin functions, or stock quantities
set request.jwt.claim.sub = ''; set role anon;
select expect_error($$ select * from customers $$, 'permission denied');
select expect_error($$ select * from payments $$, 'permission denied');
select expect_error($$ select * from audit_log $$, 'permission denied');
select expect_error($$ select * from customer_summary $$, 'permission denied');
select expect_error($$ select * from customer_credits $$, 'permission denied');
select expect_error($$ select stock from products $$, 'permission denied');
select expect_error($$ select * from products $$, 'permission denied');
select expect_error($$ select dashboard_stats(current_date, current_date) $$, 'permission denied');
select expect_error($$ select report_data('sales_by_date', current_date, current_date) $$, 'permission denied');
select expect_error($$ select record_payment(1, 10, 'cash') $$, 'permission denied');
select expect_error($$ select reverse_payment(1, 'because') $$, 'permission denied');
select expect_error($$ select update_customer(1, '{}') $$, 'permission denied');
select expect_error($$ select update_order(1, 0, 0, '') $$, 'permission denied');
select expect_error($$ insert into payments (order_id, customer_id, amount, method) values (1, 1, 5, 'cash') $$, 'permission denied');
select assert_true((select count(*) from products where in_stock) >= 1);   -- the safe column is readable
reset role; set role authenticated; set request.jwt.claim.sub = '44444444-4444-4444-4444-444444444444';   -- logged in but not staff
select assert_true((select count(*) from customers) = 0 and (select count(*) from payments) = 0 and (select count(*) from audit_log) = 0);
select expect_error($$ select record_payment(1, 10, 'cash') $$, 'forbidden');
select expect_error($$ select dashboard_stats(current_date, current_date) $$, 'forbidden');
select expect_error($$ select update_customer(1, '{}') $$, 'forbidden');
reset role;

-- ===== TEST 3, 4, 5: partial, partial, final payment; earlier payments untouched; PAID at zero balance
set role authenticated; set request.jwt.claim.sub = '33333333-3333-3333-3333-333333333333';   -- regular staff may record payments
select record_payment(:oid1, 1000, 'cash', current_date, 'R-1', 'first', 'pay-key-0001');
select assert_true((select amount_paid = 1000 and balance = :tot1 - 1000 and payment_status = 'partially_paid' from orders where id = :oid1));
select record_payment(:oid1, 500, 'bank_transfer', current_date, 'TRX-9', null, 'pay-key-0002');
select assert_true((select amount_paid = 1500 and balance = :tot1 - 1500 and payment_status = 'partially_paid' from orders where id = :oid1));
select assert_true((select amount = 1000 and method = 'cash' and reference = 'R-1' from payments where idempotency_key = 'pay-key-0001'));   -- first payment unchanged
-- TEST 13b: duplicate payment submission (same key) records nothing new
select assert_true((record_payment(:oid1, 500, 'bank_transfer', current_date, 'TRX-9', null, 'pay-key-0002') ->> 'duplicate') = 'true');
select assert_true((select count(*) from payments where order_id = :oid1) = 2);
-- overpayment must not silently pass
select expect_error(format($$ select record_payment(%s, 5000, 'cash') $$, :oid1), 'overpayment:3000');
select expect_error(format($$ select record_payment(%s, 0, 'cash') $$, :oid1), 'bad_amount');
select expect_error(format($$ select record_payment(%s, -5, 'cash') $$, :oid1), 'bad_amount');
select expect_error(format($$ select record_payment(%s, 5, 'bitcoin') $$, :oid1), 'bad_method');
select assert_true((select count(*) from payments where order_id = :oid1) = 2);
select record_payment(:oid1, 2000, 'mobile_wallet', current_date, null, 'final', 'pay-key-0003');
select assert_true((select amount_paid = 3500 and balance = 0 and payment_status = 'paid' from orders where id = :oid1));
select expect_error(format($$ select record_payment(%s, 1, 'cash') $$, :oid1), 'already_paid');
-- payments are permanent: no direct edit or delete, even by staff
select expect_error($$ update payments set amount = 1 $$, 'permission denied');
select expect_error($$ delete from payments $$, 'permission denied');
-- reversal is owner-only, keeps the original row, and works once
select expect_error(format($$ select reverse_payment(%s, 'typo') $$, (select id from payments where idempotency_key = 'pay-key-0002')), 'forbidden');
reset role; set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select expect_error(format($$ select reverse_payment(%s, '') $$, (select id from payments where idempotency_key = 'pay-key-0002')), 'reason_required');
select reverse_payment((select id from payments where idempotency_key = 'pay-key-0002'), 'entered by mistake', 'rev-key-0001');
select assert_true((select amount_paid = 3000 and balance = 500 and payment_status = 'partially_paid' from orders where id = :oid1));
select assert_true((select amount = 500 and kind = 'payment' from payments where idempotency_key = 'pay-key-0002'));   -- original untouched
select assert_true((select count(*) from payments where order_id = :oid1 and kind = 'reversal' and amount = -500) = 1);
select expect_error(format($$ select reverse_payment(%s, 'again') $$, (select id from payments where idempotency_key = 'pay-key-0002')), 'already_reversed');
select expect_error(format($$ select reverse_payment(%s, 'a reversal of a reversal') $$, (select id from payments where kind = 'reversal' limit 1)), 'not_found');
select assert_true((select count(*) from audit_log where action = 'payment.reverse') = 1 and (select count(*) from audit_log where action = 'payment.record') = 3);
reset role;

-- ===== overpayment decisions: refuse, cap at the balance, or keep the excess as customer credit
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Over Payer","phone":"01155550003","items":[{"product_id":%s,"qty":2}]}', :b7)::jsonb) ->> 'number' as o3 \gset
reset role;
select id as oid3 from orders where number = :'o3' \gset
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select expect_error(format($$ select record_payment(%s, 150, 'cash') $$, :oid3), 'overpayment:50');
select record_payment(:oid3, 150, 'cash', current_date, null, null, 'pay-key-0010', 'credit');
select assert_true((select amount_paid = 100 and balance = 0 and payment_status = 'paid' from orders where id = :oid3));
select assert_true((select coalesce(sum(amount), 0) from customer_credits where order_id = :oid3) = 50);
select assert_true((select credit = 50 and total_paid = 100 from customer_summary where code = (select code from customers where id = (select customer_id from orders where id = :oid3))));
reset role;

-- ===== TEST 7: two customers order the last unit; only one can be confirmed, stock never goes negative; hidden at zero, visible after restock
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"First Buyer","phone":"01155550004","items":[{"product_id":%s,"qty":1}]}', :b4)::jsonb) ->> 'number' as o4a \gset
select place_order(format('{"full_name":"Second Buyer","phone":"01155550005","items":[{"product_id":%s,"qty":1}]}', :b4)::jsonb) ->> 'number' as o4b \gset
reset role;
select id as oid4a from orders where number = :'o4a' \gset
select id as oid4b from orders where number = :'o4b' \gset
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_order_status(:oid4a, 'confirmed', 'ok');
select expect_error(format($$ select set_order_status(%s, 'confirmed') $$, :oid4b), 'insufficient_stock:B4');
select assert_true((select stock from products where id = :b4) = 0 and (select status from orders where id = :oid4b) = 'pending' and not (select stock_deducted from orders where id = :oid4b));
reset role;
set request.jwt.claim.sub = ''; set role anon; select assert_true((select count(*) from products where sku = 'B4') = 1); reset role;   -- zero quantity no longer hides a product (visibility is manual)
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_stock(:b4, 5, 'restock');
reset role;
set request.jwt.claim.sub = ''; set role anon; select assert_true((select count(*) from products where sku = 'B4') = 1); reset role;   -- visible again automatically

-- ===== TEST 9: cancel after stock deduction restores stock exactly once
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Cancel Case","phone":"01155550006","items":[{"product_id":%s,"qty":3}]}', :b5)::jsonb) ->> 'number' as o5 \gset
reset role;
select id as oid5 from orders where number = :'o5' \gset
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select set_order_status(:oid5, 'confirmed');
select set_order_status(:oid5, 'processing');   -- moving on does not deduct twice
select assert_true((select stock from products where id = :b5) = 7);
select set_order_status(:oid5, 'cancelled', 'customer cancelled');
select assert_true((select stock from products where id = :b5) = 10);
select expect_error(format($$ select set_order_status(%s, 'cancelled') $$, :oid5), 'no_change');
select expect_error(format($$ select set_order_status(%s, 'confirmed') $$, :oid5), 'order_already_released');   -- cancelled orders stay cancelled
select assert_true((select stock from products where id = :b5) = 10);
select assert_true((select count(*) from stock_movements where order_id = :oid5) = 2);   -- one deduction, one restore
select expect_error(format($$ select record_payment(%s, 10, 'cash') $$, :oid5), 'order_closed');
reset role;

-- ===== TEST 8: price change does not alter existing orders; the change itself is logged
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
update products set price = 2000 where id = :b1;
select assert_true((select unit_price = 1000 from order_items where order_id = :oid1 and product_id = :b1));
select assert_true((select total = :tot1 and subtotal = 3500 from orders where id = :oid1));
select assert_true((select count(*) from audit_log where action = 'product.price' and entity_id = :'b1') = 1);
reset role;
set request.jwt.claim.sub = ''; set role anon;   -- a new order uses the new price, computed by the server
select place_order(format('{"full_name":"New Price","phone":"01155550007","items":[{"product_id":%s,"qty":1,"price":1}]}', :b1)::jsonb) ->> 'number' as o8 \gset
reset role;
select assert_true((select total = 2000 from orders where number = :'o8'));

-- ===== TEST 14: one customer, several orders: paid, partially paid, unpaid, cancelled
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Multi Order","phone":"01166660001","idempotency_key":"idem-multi-a","items":[{"product_id":%s,"qty":10}]}', :b6)::jsonb) ->> 'number' as ma \gset
select place_order(format('{"full_name":"Multi Order","phone":"01166660001","idempotency_key":"idem-multi-b","items":[{"product_id":%s,"qty":20}]}', :b6)::jsonb) ->> 'number' as mb \gset
select place_order(format('{"full_name":"Multi Order","phone":"01166660001","idempotency_key":"idem-multi-c","items":[{"product_id":%s,"qty":5}]}', :b6)::jsonb) ->> 'number' as mc \gset
select place_order(format('{"full_name":"Multi Order","phone":"01166660001","idempotency_key":"idem-multi-d","items":[{"product_id":%s,"qty":7}]}', :b6)::jsonb) ->> 'number' as md \gset
reset role;
select id as ida from orders where number = :'ma' \gset
select id as idb from orders where number = :'mb' \gset
select id as idc from orders where number = :'mc' \gset
select id as idd from orders where number = :'md' \gset
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
select record_payment(:ida, 1000, 'cash');            -- A: 1000 of 1000
select record_payment(:idb, 700, 'cash');             -- B: 700 of 2000
select set_order_status(:idd, 'cancelled');           -- D: 700, cancelled, not a sale
select assert_true((select payment_status = 'paid' from orders where id = :ida) and (select payment_status = 'partially_paid' from orders where id = :idb)
  and (select payment_status = 'unpaid' from orders where id = :idc));
select assert_true((select orders_count = 3 and total_sales = 3500 and total_paid = 1700 and outstanding = 1800 from customer_summary where phone = '01166660001'));
select assert_true((select balance = 1300 from orders where id = :idb) and (select balance = 500 from orders where id = :idc));
-- dashboard and reports are computed from the real rows
select assert_true((select (dashboard_stats(current_date, current_date) ->> 'total_sales')::numeric
  = (select sum(total) from orders where status not in ('cancelled', 'returned') and (created_at at time zone 'Africa/Cairo')::date = current_date)));
select assert_true((select (dashboard_stats(current_date, current_date) ->> 'payments_collected')::numeric = (select sum(amount) from payments where paid_at = current_date)));
select assert_true((select (dashboard_stats(current_date, current_date) -> 'orders_by_status' ->> 'cancelled')::int >= 2));
select assert_true((select (dashboard_stats(current_date, current_date) ->> 'outstanding_balances')::numeric
  = (select sum(greatest(total - amount_paid, 0)) from orders where status not in ('cancelled', 'returned'))));
select assert_true(jsonb_array_length(report_data('sales_by_date', current_date, current_date)) = 1);
select assert_true((select (x ->> 'outstanding')::numeric from jsonb_array_elements(report_data('outstanding_by_customer', current_date, current_date)) x where x ->> 'phone' = '01166660001') = 1800);
select assert_true(jsonb_array_length(report_data('best_sellers', current_date, current_date)) >= 1);
select expect_error($$ select report_data('nope', current_date, current_date) $$, 'bad_report');
-- order edit: discount lowers the total and the balance recalculates; payment history is kept
select update_order(:idb, 200, 0, 'goodwill');
select assert_true((select total = 1800 and balance = 1100 and payment_status = 'partially_paid' from orders where id = :idb) and (select count(*) from payments where order_id = :idb) = 1);
select update_order(:idb, 800, 0, 'bigger goodwill');   -- total 1200, paid 700 -> still partial
select update_order(:idb, 1300, 0, 'paid up');          -- total 700 = paid
select assert_true((select payment_status = 'paid' and balance = 0 from orders where id = :idb));
select expect_error(format($$ select update_order(%s, 5000, 0, '') $$, :idb), 'bad_amount');
-- customer profile can be corrected by staff; a phone already used by another customer is refused
select update_customer((select id from customers where phone = '01166660001'), '{"full_name":"Multi Order Corrected","phone":"01166660001","address":"New address","admin_notes":"VIP"}');
select assert_true((select full_name = 'Multi Order Corrected' and admin_notes = 'VIP' from customers where phone = '01166660001'));
select expect_error($$ select update_customer((select id from customers where phone = '01166660001'), '{"phone":"01155550001"}') $$, 'phone_in_use');
select assert_true((select count(*) from audit_log where action = 'customer.edit') = 1);
reset role;
-- the audit log is permanent
select expect_error($$ update audit_log set action = 'x' $$, 'records_are_permanent');
select expect_error($$ delete from payments $$, 'records_are_permanent');
