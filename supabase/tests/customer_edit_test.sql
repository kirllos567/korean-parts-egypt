-- 15: the customer edits his own order; the shop is told exactly what changed; confirmed orders must be cancelled first
reset role; delete from net.calls; delete from rate_limit;
update products set stock = 50, price = 100 where sku = 'F1'; update products set stock = 50, price = 200 where sku = 'F2';
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock) select 'F3', category_id, 'M', 'قطعة F3', 'F3', 300, 50 from products where sku='F1';
update products set is_active = true, in_stock = true where sku in ('F1','F2','F3');
create or replace function pg_temp.pay(a int, b int, c int, extra jsonb default '{}') returns jsonb language sql as $$ select '{"full_name":"Ed","phone":"01155570001","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"edit-1111111111111111"}'::jsonb || extra || jsonb_build_object('items',
  (select jsonb_agg(jsonb_build_object('product_id', p.id, 'qty', v.q)) from (values ('F1', a), ('F2', b), ('F3', c)) v(s, q) join products p on p.sku = v.s where v.q > 0)) $$;
create or replace function pg_temp.last() returns jsonb language sql as $$ select body from net.calls order by id desc limit 1 $$;
create or replace function pg_temp.said(x text) returns boolean language sql as $$ select exists (select 1 from jsonb_array_elements(pg_temp.last()->'changes') c where c->>'s' = x) $$;
\set K '''edit-1111111111111111'''
select pg_temp.pay(2, 1, 0) as p0, pg_temp.pay(5, 0, 1) as p1, pg_temp.pay(1, 0, 1, '{"address":"new"}') as p2, pg_temp.pay(4, 0, 0) as p3 \gset
set request.jwt.claim.sub = ''; set role anon;
select place_order(:'p0'::jsonb)->>'number' as num \gset
select edit_my_order(:K, :'p1'::jsonb);
reset role;
select assert_true((select count(*) from net.calls) = 2 and pg_temp.last()->>'kind' = 'edited' and pg_temp.last()->>'number' = :'num' and jsonb_array_length(pg_temp.last()->'changes') = 3);
select assert_true(pg_temp.said('زوّد كمية: قطعة F1 - كانت 2 وبقت 5 (زيادة 3)') and pg_temp.said('شال صنف: قطعة F2 - كانت الكمية 1') and pg_temp.said('زوّد صنف جديد: قطعة F3 - الكمية 1'));
select assert_true((pg_temp.last()->>'total')::numeric - (pg_temp.last()->>'shipping_fee')::numeric = 800 and (pg_temp.last()->>'old_total')::numeric - (pg_temp.last()->>'shipping_fee')::numeric = 400);
select assert_true((select count(*) from orders where idempotency_key = :K) = 1);
set role anon; select edit_my_order(:K, :'p1'::jsonb);                          -- same again: no second email
reset role; select assert_true((select count(*) from net.calls) = 2);
-- a bad edit changes nothing
update products set in_stock = false, stock = 0 where sku = 'F2'; set role anon;
do $$ begin perform edit_my_order('edit-1111111111111111', pg_temp.pay(1, 1, 0)); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm not like 'out_of_stock%' then raise; end if; end $$;
do $$ begin perform edit_my_order('edit-1111111111111111', pg_temp.pay(0, 0, 0)); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm = 'SHOULD_FAIL' then raise; end if; end $$;
do $$ begin perform edit_my_order('edit-9999999999999999', pg_temp.pay(1, 0, 0)); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm <> 'not_found' then raise; end if; end $$;
reset role; select assert_true((select sum(quantity) from order_items i join orders o on o.id=i.order_id where idempotency_key = :K) = 6 and (select count(*) from net.calls) = 2);
-- the shop confirms: no edit, no plain cancel; stock taken
select id as oid from orders where idempotency_key = :K \gset
set role authenticated; set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; select set_order_status(:oid, 'confirmed'); set request.jwt.claim.sub='';
set role anon;
do $$ begin perform edit_my_order('edit-1111111111111111', pg_temp.pay(1, 0, 0)); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm <> 'already_confirmed' then raise; end if; end $$;
do $$ begin perform cancel_my_order('edit-1111111111111111'); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm <> 'already_confirmed' then raise; end if; end $$;
select assert_true((my_order(:K)->>'can_reopen')::boolean and not (my_order(:K)->>'can_cancel')::boolean);
reset role; select assert_true((select stock from products where sku='F1') = 45 and (select stock from products where sku='F3') = 49);
-- cancel it knowingly: stock back, email says it was confirmed; then edit and send again: same number, waiting again
set role anon; select assert_true((cancel_my_order(:K, true)->>'cancelled_by_customer')::boolean);
reset role; select assert_true(pg_temp.last()->>'kind' = 'cancelled' and (pg_temp.last()->>'was_confirmed')::boolean and (select stock from products where sku='F1') = 50 and (select stock from products where sku='F3') = 50);
set role anon; select assert_true(edit_my_order(:K, :'p2'::jsonb)->>'status' = 'pending');
reset role; select assert_true(pg_temp.last()->>'kind' = 'edited' and (pg_temp.last()->>'reopened')::boolean and pg_temp.last()->>'number' = :'num' and pg_temp.said('قلّل كمية: قطعة F1 - كانت 5 وبقت 1 (نقص 4)') and pg_temp.said('العنوان بقى: القاهرة - x - new'));
set role authenticated; set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; select set_order_status(:oid, 'confirmed'); set request.jwt.claim.sub='';
reset role; select assert_true((select stock from products where sku='F1') = 49 and (select stock from products where sku='F3') = 49);     -- confirmed again: taken once
-- and again; then the shop starts preparing: closed for good
set role anon; select cancel_my_order(:K, true); select edit_my_order(:K, :'p3'::jsonb);
set role authenticated; set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; select set_order_status(:oid, 'confirmed'); select set_order_status(:oid, 'processing'); set request.jwt.claim.sub='';
set role anon;
do $$ begin perform cancel_my_order('edit-1111111111111111', true); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm <> 'already_confirmed' then raise; end if; end $$;
-- cancelled by the SHOP: the customer cannot bring it back
set role authenticated; set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; select set_order_status(:oid, 'cancelled'); set request.jwt.claim.sub='';
set role anon;
do $$ begin perform edit_my_order('edit-1111111111111111', pg_temp.pay(1, 0, 0)); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm <> 'already_confirmed' then raise; end if; end $$;
do $$ begin perform send_order_email(1); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
do $$ begin perform order_item_changes('[]','[]'); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
reset role; select assert_true((select stock from products where sku='F1') = 50);
\echo CUSTOMER EDIT TESTS PASSED
