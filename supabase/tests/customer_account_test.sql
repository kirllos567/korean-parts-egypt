-- Customer account: one payment comes off the whole tab, oldest order first.
reset role;
delete from rate_limit;
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock)
  select 'T1', c.id, 'M', 'قطعة T1', 'Part T1', 1000, 10 from categories c where c.slug = 'filters';
select id as t1 from products where sku = 'T1' \gset
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Tab Customer","phone":"01177770123","governorate_code":"CAI","city":"c","address":"addr1","idempotency_key":"tab-idem-0001","items":[{"product_id":%s,"qty":1}]}', :t1)::jsonb) ->> 'number' as ta \gset
select place_order(format('{"full_name":"Tab Customer","phone":"01177770123","governorate_code":"CAI","city":"c","address":"addr1","idempotency_key":"tab-idem-0002","items":[{"product_id":%s,"qty":2}]}', :t1)::jsonb) ->> 'number' as tb \gset
reset role;
select id as ida from orders where number = :'ta' \gset
select id as idb from orders where number = :'tb' \gset
select customer_id as tcust from orders where id = :ida \gset
update orders set created_at = now() - interval '2 days' where id = :ida;   -- A is older than B (test data only; run as the table owner)
-- the tab = both order totals
select assert_true((select outstanding = 3000 and total_sales = 3000 and total_paid = 0 from customer_summary where id = :tcust));

set role authenticated; set request.jwt.claim.sub = '44444444-4444-4444-4444-444444444444';   -- not staff
select expect_error(format($$ select record_customer_payment(%s, 100, 'cash') $$, :tcust), 'forbidden');
set request.jwt.claim.sub = '33333333-3333-3333-3333-333333333333';   -- staff
select expect_error(format($$ select record_customer_payment(%s, 0, 'cash') $$, :tcust), 'bad_amount');
select expect_error(format($$ select record_customer_payment(%s, 5, 'bitcoin') $$, :tcust), 'bad_method');
select expect_error($$ select record_customer_payment(999999, 5, 'cash') $$, 'not_found');
-- 1500 pays the older order (1000) completely and 500 of the newer one
select assert_true((record_customer_payment(:tcust, 1500, 'cash', current_date, 'R-77', 'part', 'acct-key-0001') ->> 'applied')::numeric = 1500);
select assert_true((select amount_paid = 1000 and payment_status = 'paid' from orders where id = :ida));
select assert_true((select amount_paid = 500 and balance = 1500 and payment_status = 'partially_paid' from orders where id = :idb));
select assert_true((select outstanding = 1500 and total_paid = 1500 from customer_summary where id = :tcust));
-- same key again records nothing new
select assert_true((record_customer_payment(:tcust, 1500, 'cash', current_date, 'R-77', 'part', 'acct-key-0001') ->> 'duplicate') = 'true');
select assert_true((select count(*) from payments where customer_id = :tcust) = 2);
-- paying more than the tab is never silent
select expect_error(format($$ select record_customer_payment(%s, 2000, 'cash') $$, :tcust), 'overpayment:500');
select assert_true((select count(*) from payments where customer_id = :tcust) = 2);
-- 'cap' records only what is owed
select assert_true((record_customer_payment(:tcust, 2000, 'bank_transfer', current_date, null, null, 'acct-key-0002', 'cap') ->> 'applied')::numeric = 1500);
select assert_true((select outstanding = 0 from customer_summary where id = :tcust));
select expect_error(format($$ select record_customer_payment(%s, 10, 'cash') $$, :tcust), 'nothing_due');
reset role;
select assert_true((select credit = 0 from customer_summary where id = :tcust));

-- 'credit' keeps the excess as customer credit
reset role; delete from rate_limit;
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Tab Customer","phone":"01177770123","governorate_code":"CAI","city":"c","address":"addr1","idempotency_key":"tab-idem-0003","items":[{"product_id":%s,"qty":1}]}', :t1)::jsonb) ->> 'number' as tc \gset
set role authenticated; set request.jwt.claim.sub = '33333333-3333-3333-3333-333333333333';
select assert_true((record_customer_payment(:tcust, 1300, 'cash', current_date, null, null, 'acct-key-0003', 'credit') ->> 'excess')::numeric = 300);
select assert_true((select outstanding = 0 and credit = 300 from customer_summary where id = :tcust));
reset role;
