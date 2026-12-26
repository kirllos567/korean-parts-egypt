-- 14 (Site B): prices for the 7 bumpers that had none, from "NEW LIST.xlsx".
-- Only fills a price that is missing (0). Every other product is left as it is. Safe to run again.
update products p set price = v.price
from (values ('4300025',3500),('4300021',3000),('4300008',2500),('3500007',3000),('3300002',1000),('3200022',3000),('2700020',3000)) v(code, price)
where p.oem_number = v.code and p.price = 0 and p.sku in ('L2','L3','L4','L5','L6','L7','L8')
returning p.sku, p.oem_number, p.name_ar, p.price, p.is_active, p.in_stock;
