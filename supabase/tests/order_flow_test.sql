-- 12: price on request, my_order, cancel_my_order, before_edit
reset role;
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock)
  select s.sku, c.id, 'M', 'قطعة ' || s.sku, 'Part ' || s.sku, s.price, 50 from categories c, (values ('F1', 100), ('F2', 200), ('F0', 0)) s(sku, price) where c.slug = 'filters';
update products set is_active = true, in_stock = true where sku in ('F1','F2','F0');
select id as f1 from products where sku='F1' \gset
select id as f2 from products where sku='F2' \gset
select id as f0 from products where sku='F0' \gset
set request.jwt.claim.sub = ''; set role anon;
do $$ begin perform place_order(jsonb_build_object('full_name','Flow','phone','01155550001','items',jsonb_build_array(jsonb_build_object('product_id',(select id from products where sku='F0'),'qty',1)))); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm not like 'price_on_request%' then raise; end if; end $$;
select place_order(format('{"full_name":"Flow","phone":"01155550001","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"key-aaaaaaaaaaaaaaaa","items":[{"product_id":%s,"qty":2},{"product_id":%s,"qty":1}]}', :f1, :f2)::jsonb)->>'number' as n1 \gset
select assert_true((my_order('key-aaaaaaaaaaaaaaaa')->>'can_cancel')::boolean and my_order('key-aaaaaaaaaaaaaaaa')->>'status'='pending' and my_order('key-aaaaaaaaaaaaaaaa')->'before'='null'::jsonb);
select assert_true(my_order('wrong-key-aaaaaaaaaaaa') is null and my_order('') is null and my_order(null) is null);
select assert_true(not (my_order('key-aaaaaaaaaaaaaaaa') ?| array['phone','full_name','address']));
do $$ begin perform order_snapshot(1); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
-- the shop edits it twice: "before" stays what the customer sent
reset role; select id as o1 from orders where number=:'n1' \gset
select id as l1 from order_items where order_id=:o1 and product_id=:f1 \gset
set role authenticated; set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111';
select update_order_full(:o1, format('{"items":[{"id":%s,"quantity":1,"unit_price":100}]}', :l1)::jsonb);
select update_order_full(:o1, format('{"items":[{"id":%s,"quantity":3,"unit_price":90}]}', :l1)::jsonb);
set request.jwt.claim.sub=''; set role anon;
select assert_true((my_order('key-aaaaaaaaaaaaaaaa')->'before'->>'total')::numeric - (my_order('key-aaaaaaaaaaaaaaaa')->'before'->>'shipping_fee')::numeric=400 and jsonb_array_length(my_order('key-aaaaaaaaaaaaaaaa')->'before'->'items')=2 and (my_order('key-aaaaaaaaaaaaaaaa')->>'total')::numeric - (my_order('key-aaaaaaaaaaaaaaaa')->>'shipping_fee')::numeric=270);
-- customer cancels while pending; twice is refused
select assert_true(cancel_my_order('key-aaaaaaaaaaaaaaaa')->>'status'='cancelled');
select assert_true((my_order('key-aaaaaaaaaaaaaaaa')->>'cancelled_by_customer')::boolean);
do $$ begin perform cancel_my_order('key-aaaaaaaaaaaaaaaa'); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm<>'already_confirmed' then raise; end if; end $$;
-- a confirmed order cannot be cancelled by the customer
select place_order(format('{"full_name":"Flow","phone":"01155550001","governorate_code":"CAI","city":"x","address":"abc","idempotency_key":"key-bbbbbbbbbbbbbbbb","items":[{"product_id":%s,"qty":1}]}', :f1)::jsonb)->>'number' as n2 \gset
reset role; select id as o2 from orders where number=:'n2' \gset
set role authenticated; set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; select set_order_status(:o2,'confirmed');
set request.jwt.claim.sub=''; set role anon;
do $$ begin perform cancel_my_order('key-bbbbbbbbbbbbbbbb'); raise exception 'SHOULD_FAIL'; exception when others then if sqlerrm<>'already_confirmed' then raise; end if; end $$;
reset role; select assert_true((select stock from products where sku='F1')=49);
