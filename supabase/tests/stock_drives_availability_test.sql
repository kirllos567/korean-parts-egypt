-- Quantity drives availability: qty > 0 = available, 0 = out; buttons still override; visibility untouched.
reset role;
insert into products (sku, category_id, manufacturer, name_ar, name_en, price, stock, in_stock, is_active)
  select 'SD1', c.id, 'M', 'قطعة SD1', 'Part SD1', 100, null, true, false from categories c where c.slug = 'filters';
select id as sd1 from products where sku = 'SD1' \gset
set role authenticated; set request.jwt.claim.sub = '33333333-3333-3333-3333-333333333333';
select set_stock(:sd1, 0, 'test');
select assert_true((select not in_stock and stock = 0 and not is_active from products where id = :sd1));   -- out, still hidden
select set_stock(:sd1, 7, 'test');
select assert_true((select in_stock and stock = 7 and not is_active from products where id = :sd1));      -- available, still hidden
update products set in_stock = false where id = :sd1;                                                      -- manual button override
select assert_true((select not in_stock and stock = 7 from products where id = :sd1));
select set_stock(:sd1, 3, 'test');
select assert_true((select in_stock from products where id = :sd1));                                       -- next count re-links it
reset role;
select 'STOCK DRIVES AVAILABILITY OK';
