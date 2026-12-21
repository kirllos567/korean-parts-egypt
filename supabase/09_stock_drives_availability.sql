-- 09: the counted quantity drives availability again.
-- Setting a quantity (list box, product form, stock count, import) marks the product Available when qty > 0 and Out of stock when qty = 0.
-- The Available / Out buttons still work: they override it until the next quantity change. Nothing is deleted; visibility (is_active) is not touched.
create or replace function set_stock(p_product int, p_qty int, p_reason text default 'manual count') returns void language plpgsql security definer set search_path = public as $$
declare old int;
begin
  if not is_staff() then raise exception 'forbidden' using errcode = '42501'; end if;
  if p_qty < 0 then raise exception 'bad_quantity'; end if;
  select coalesce(stock, 0) into old from products where id = p_product for update;
  update products set stock = p_qty, in_stock = (p_qty > 0) where id = p_product;
  insert into stock_movements (product_id, delta, reason, quantity_after, user_id) values (p_product, p_qty - old, p_reason, p_qty, auth.uid());
  perform audit('stock.set', 'product', p_product::text, jsonb_build_object('from', old, 'to', p_qty, 'reason', p_reason));
end $$;
