-- A product is public only while it is switched on, marked available and has counted stock above zero.
-- Every storefront query reads from this view; admin screens read the products table.
-- (A later migration that adds a column to products must drop and recreate the view.)
CREATE VIEW shop_products AS
  SELECT p.* FROM products p JOIN inventory i ON i.product_id = p.id
  WHERE p.is_active AND p.availability = 'available' AND i.verified AND i.quantity > 0;

DELETE FROM settings WHERE key = 'allow_unverified_orders';
INSERT INTO settings (key, value) VALUES ('max_order_qty', '20') ON CONFLICT (key) DO NOTHING;
