-- 13: one email per customer order, never blocks an order, link and secret stay private
reset role;
set request.jwt.claim.sub = ''; set role anon;
select place_order(format('{"full_name":"Mail0","phone":"01155560001","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"mail-000000000000000","items":[{"product_id":%s,"qty":2}]}', (select id from products where sku='F1'))::jsonb);
reset role; select assert_true((select count(*) from net.calls) = 0);          -- not set up yet: order saved, no call
select connect_order_email('https://script.google.com/macros/s/test/exec');
select assert_true((select count(*) = 1 and bool_and((body->>'pair')::boolean and length(body->>'secret') = 72) from net.calls)); create table pair as select body from net.calls; delete from net.calls;
set role anon;
select place_order(format('{"full_name":"<b>Mail</b>","phone":"01155560002","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"mail-111111111111111","items":[{"product_id":%s,"qty":2},{"product_id":%s,"qty":1}]}', (select id from products where sku='F1'), (select id from products where sku='F2'))::jsonb);
select place_order(format('{"full_name":"<b>Mail</b>","phone":"01155560002","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"mail-111111111111111","items":[{"product_id":%s,"qty":2}]}', (select id from products where sku='F1'))::jsonb);
do $$ begin perform secret from order_email; raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
do $$ begin perform connect_order_email('https://script.google.com/x'); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
do $$ begin perform send_order_email(1); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
set role authenticated; do $$ begin perform secret from order_email; raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
reset role;
select assert_true((select count(*) = 1 and bool_and(jsonb_array_length(body->'items') = 2 and (body->>'total')::numeric - (body->>'shipping_fee')::numeric = 400 and body->>'phone' = '01155560002' and body->>'governorate' <> '') from net.calls));
create or replace function net.http_post(url text, body jsonb, params jsonb default '{}', headers jsonb default '{}', timeout_milliseconds int default 5000) returns bigint language plpgsql as $$ begin raise exception 'net down'; end $$;
set role anon;
select assert_true(place_order(format('{"full_name":"Mail3","phone":"01155560003","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"mail-333333333333333","items":[{"product_id":%s,"qty":1}]}', (select id from products where sku='F1'))::jsonb)->>'number' is not null);
reset role;
\echo EMAIL TESTS PASSED
