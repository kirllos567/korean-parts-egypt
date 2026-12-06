-- Stock that was never entered is NULL; discontinued/archived products; automatic publishing; order-linked history.
DROP VIEW shop_products;

ALTER TABLE inventory ALTER COLUMN quantity DROP NOT NULL, ALTER COLUMN quantity DROP DEFAULT;
UPDATE inventory SET quantity = NULL WHERE NOT verified;
ALTER TABLE inventory DROP COLUMN verified;
-- Derived, so the two can never disagree.
ALTER TABLE inventory ADD COLUMN verified boolean GENERATED ALWAYS AS (quantity IS NOT NULL) STORED;

ALTER TABLE products
  ADD COLUMN archived_at timestamptz,
  ADD COLUMN auto_publish boolean NOT NULL DEFAULT true,
  DROP CONSTRAINT products_availability_check,
  ADD CONSTRAINT products_availability_check CHECK (availability IN ('available','temporarily_out','unavailable','discontinued'));

CREATE VIEW shop_products AS
  SELECT p.* FROM products p JOIN inventory i ON i.product_id = p.id
  WHERE p.is_active AND p.archived_at IS NULL AND p.availability = 'available' AND i.quantity > 0;

ALTER TABLE inventory_movements
  ADD COLUMN order_id int REFERENCES orders ON DELETE SET NULL,
  ADD COLUMN quantity_after int;
UPDATE inventory_movements m SET order_id = o.id FROM orders o WHERE m.reason ~ ('order ' || o.id || '$');
CREATE INDEX movements_product_idx ON inventory_movements (product_id, id DESC);
CREATE INDEX movements_order_idx ON inventory_movements (order_id) WHERE order_id IS NOT NULL;

ALTER TABLE vin_requests ADD COLUMN notes text;

INSERT INTO homepage_sections (key, sort) VALUES ('featured', 2) ON CONFLICT (key) DO NOTHING;

INSERT INTO pages (slug, title_ar, title_en, body_ar, body_en) VALUES ('payment', 'طرق الدفع', 'Payment information',
 E'طرق الدفع المتاحة بتظهر لك في صفحة إتمام الطلب. الطلب مش بيتسجل إنه مدفوع غير لما الدفع يتأكد.\n\nمش بنخزن بيانات الكروت البنكية.',
 E'The payment methods available to you are shown at checkout. An order is marked as paid only after the payment is confirmed.\n\nWe do not store card details.')
ON CONFLICT (slug) DO NOTHING;

-- The first draft claimed every product states its type and condition; imported items do not.
UPDATE pages SET
  body_ar = replace(body_ar, 'بنكتب على كل منتج نوعه (أصلي OEM أو تجاري) وحالته (جديد أو مستعمل أو مجدد) والشركة المصنّعة.', 'بنكتب على المنتج الشركة المصنّعة، ونوعه (أصلي OEM أو تجاري) وحالته لما نكون متأكدين منهم.'),
  body_en = replace(body_en, 'Every product states whether it is genuine OEM or aftermarket, its condition (new, used or refurbished) and its manufacturer.', 'Products show their manufacturer, and whether they are genuine OEM or aftermarket and their condition where we have confirmed it.')
WHERE slug = 'about';
