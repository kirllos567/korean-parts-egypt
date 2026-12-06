CREATE TABLE roles (id serial PRIMARY KEY, name text UNIQUE NOT NULL, permissions text[] NOT NULL DEFAULT '{}');
CREATE TABLE users (
  id serial PRIMARY KEY, email text NOT NULL, password_hash text NOT NULL, full_name text NOT NULL,
  phone text, role_id int REFERENCES roles(id) ON DELETE SET NULL,
  account_type text NOT NULL DEFAULT 'retail' CHECK (account_type IN ('retail','wholesale')),
  wholesale_discount_pct numeric(5,2) NOT NULL DEFAULT 0 CHECK (wholesale_discount_pct BETWEEN 0 AND 90),
  is_active boolean NOT NULL DEFAULT true, session_version int NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now());
CREATE UNIQUE INDEX users_email_uq ON users (lower(email));
CREATE TABLE password_resets (token_hash text PRIMARY KEY, user_id int NOT NULL REFERENCES users ON DELETE CASCADE, expires_at timestamptz NOT NULL, used boolean NOT NULL DEFAULT false);
CREATE TABLE rate_limits (key text NOT NULL, at timestamptz NOT NULL DEFAULT now());
CREATE INDEX rate_limits_idx ON rate_limits (key, at);
CREATE TABLE audit_logs (id bigserial PRIMARY KEY, user_id int REFERENCES users ON DELETE SET NULL, action text NOT NULL, entity text, entity_id text, details jsonb, ip text, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE settings (key text PRIMARY KEY, value text NOT NULL DEFAULT '');
CREATE TABLE translations (key text PRIMARY KEY, ar text, en text);
CREATE TABLE pages (id serial PRIMARY KEY, slug text UNIQUE NOT NULL, title_ar text NOT NULL, title_en text NOT NULL, body_ar text NOT NULL, body_en text NOT NULL);
CREATE TABLE seo_meta (id serial PRIMARY KEY, page_key text UNIQUE NOT NULL, title_ar text, title_en text, desc_ar text, desc_en text);
CREATE TABLE homepage_sections (id serial PRIMARY KEY, key text UNIQUE NOT NULL, enabled boolean NOT NULL DEFAULT true, sort int NOT NULL DEFAULT 0);
CREATE TABLE currencies (id serial PRIMARY KEY, code text UNIQUE NOT NULL, symbol_ar text NOT NULL, symbol_en text NOT NULL, egp_rate numeric(14,6) NOT NULL CHECK (egp_rate > 0), enabled boolean NOT NULL DEFAULT true);

CREATE TABLE brands (id serial PRIMARY KEY, slug text UNIQUE NOT NULL, name_en text NOT NULL, name_ar text NOT NULL, sort int NOT NULL DEFAULT 0, is_active boolean NOT NULL DEFAULT true);
CREATE TABLE categories (id serial PRIMARY KEY, slug text UNIQUE NOT NULL, name_en text NOT NULL, name_ar text NOT NULL, sort int NOT NULL DEFAULT 0, is_active boolean NOT NULL DEFAULT true);
CREATE TABLE vehicle_models (id serial PRIMARY KEY, brand_id int NOT NULL REFERENCES brands ON DELETE CASCADE, slug text NOT NULL, name_en text NOT NULL, name_ar text NOT NULL, is_popular boolean NOT NULL DEFAULT false, UNIQUE (brand_id, slug));
CREATE TABLE vehicle_generations (id serial PRIMARY KEY, model_id int NOT NULL REFERENCES vehicle_models ON DELETE CASCADE, name text NOT NULL, year_from int NOT NULL, year_to int, CHECK (year_to IS NULL OR year_to >= year_from));
CREATE TABLE vehicles (
  id serial PRIMARY KEY, model_id int NOT NULL REFERENCES vehicle_models ON DELETE CASCADE,
  generation_id int REFERENCES vehicle_generations ON DELETE SET NULL,
  year_from int NOT NULL CHECK (year_from BETWEEN 1980 AND 2100), year_to int CHECK (year_to IS NULL OR year_to >= year_from),
  engine text NOT NULL, fuel text NOT NULL CHECK (fuel IN ('petrol','diesel','lpg','hybrid','electric','cng')),
  transmission text CHECK (transmission IN ('manual','automatic','cvt','dct')), is_sample boolean NOT NULL DEFAULT false);
CREATE INDEX vehicles_model_idx ON vehicles (model_id, year_from);

CREATE TABLE products (
  id serial PRIMARY KEY, sku text UNIQUE NOT NULL, slug text UNIQUE NOT NULL,
  category_id int NOT NULL REFERENCES categories, brand_id int REFERENCES brands,
  manufacturer text NOT NULL, origin_country text,
  condition text NOT NULL CHECK (condition IN ('new','used','refurbished')),
  authenticity text NOT NULL CHECK (authenticity IN ('genuine_oem','aftermarket')),
  product_type text NOT NULL DEFAULT 'part' CHECK (product_type IN ('part','accessory','maintenance')),
  price numeric(12,2) NOT NULL CHECK (price >= 0), sale_price numeric(12,2) CHECK (sale_price IS NULL OR (sale_price >= 0 AND sale_price < price)),
  cost numeric(12,2) CHECK (cost IS NULL OR cost >= 0),
  warranty_ar text, warranty_en text, shipping_ar text, shipping_en text,
  is_featured boolean NOT NULL DEFAULT false, is_active boolean NOT NULL DEFAULT true, is_sample boolean NOT NULL DEFAULT false,
  sales_count int NOT NULL DEFAULT 0, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX products_filter_idx ON products (is_active, category_id, brand_id);
CREATE TABLE product_translations (product_id int REFERENCES products ON DELETE CASCADE, lang text CHECK (lang IN ('ar','en')), name text NOT NULL, description text NOT NULL DEFAULT '', PRIMARY KEY (product_id, lang));
CREATE TABLE product_images (id serial PRIMARY KEY, product_id int NOT NULL REFERENCES products ON DELETE CASCADE, url text NOT NULL, sort int NOT NULL DEFAULT 0);
CREATE TABLE oem_numbers (
  id serial PRIMARY KEY, product_id int NOT NULL REFERENCES products ON DELETE CASCADE, number text NOT NULL,
  normalized text NOT NULL CHECK (normalized ~ '^[A-Z0-9]+$'),
  kind text NOT NULL DEFAULT 'primary' CHECK (kind IN ('primary','alternative','supersedes','superseded_by')),
  verified boolean NOT NULL DEFAULT false, UNIQUE (product_id, normalized));
CREATE INDEX oem_norm_idx ON oem_numbers (normalized text_pattern_ops);
CREATE TABLE product_compatibility (
  id serial PRIMARY KEY, product_id int NOT NULL REFERENCES products ON DELETE CASCADE, vehicle_id int NOT NULL REFERENCES vehicles ON DELETE CASCADE,
  verified boolean NOT NULL DEFAULT false, source text, UNIQUE (product_id, vehicle_id));
CREATE INDEX compat_vehicle_idx ON product_compatibility (vehicle_id) WHERE verified;
CREATE TABLE inventory (product_id int PRIMARY KEY REFERENCES products ON DELETE CASCADE, quantity int NOT NULL DEFAULT 0 CHECK (quantity >= 0), low_stock_at int NOT NULL DEFAULT 2, updated_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE inventory_movements (id bigserial PRIMARY KEY, product_id int NOT NULL REFERENCES products ON DELETE CASCADE, delta int NOT NULL, reason text NOT NULL, user_id int REFERENCES users ON DELETE SET NULL, created_at timestamptz NOT NULL DEFAULT now());

CREATE TABLE governorates (id serial PRIMARY KEY, code text UNIQUE NOT NULL, name_en text NOT NULL, name_ar text NOT NULL, shipping_fee numeric(10,2) CHECK (shipping_fee >= 0), eta_ar text, eta_en text, enabled boolean NOT NULL DEFAULT true);
CREATE TABLE payment_methods (id serial PRIMARY KEY, code text UNIQUE NOT NULL, name_ar text NOT NULL, name_en text NOT NULL, instructions_ar text, instructions_en text, provider text NOT NULL DEFAULT 'manual' CHECK (provider IN ('manual','paymob')), enabled boolean NOT NULL DEFAULT false, sort int NOT NULL DEFAULT 0);
CREATE TABLE coupons (
  id serial PRIMARY KEY, code text UNIQUE NOT NULL, kind text NOT NULL CHECK (kind IN ('percent','fixed')), value numeric(10,2) NOT NULL CHECK (value > 0),
  min_subtotal numeric(12,2) NOT NULL DEFAULT 0, max_uses int, used_count int NOT NULL DEFAULT 0,
  starts_at timestamptz, ends_at timestamptz, enabled boolean NOT NULL DEFAULT true, CHECK (kind <> 'percent' OR value <= 90));
CREATE TABLE addresses (id serial PRIMARY KEY, user_id int NOT NULL REFERENCES users ON DELETE CASCADE, label text, full_name text NOT NULL, phone text NOT NULL, governorate_code text NOT NULL REFERENCES governorates(code), city text NOT NULL, address text NOT NULL);
CREATE TABLE saved_vehicles (user_id int REFERENCES users ON DELETE CASCADE, vehicle_id int REFERENCES vehicles ON DELETE CASCADE, PRIMARY KEY (user_id, vehicle_id));
CREATE TABLE wishlists (user_id int REFERENCES users ON DELETE CASCADE, product_id int REFERENCES products ON DELETE CASCADE, created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (user_id, product_id));

CREATE TABLE orders (
  id serial PRIMARY KEY, number text UNIQUE NOT NULL, user_id int REFERENCES users ON DELETE SET NULL,
  status text NOT NULL CHECK (status IN ('pending','confirmed','awaiting_payment','processing','preparing','shipped','delivered','cancelled','returned')),
  payment_status text NOT NULL DEFAULT 'unpaid' CHECK (payment_status IN ('unpaid','paid','failed','refunded')),
  payment_method text NOT NULL REFERENCES payment_methods(code),
  full_name text NOT NULL, phone text NOT NULL, email text, governorate_code text NOT NULL REFERENCES governorates(code), city text NOT NULL, address text NOT NULL, notes text,
  subtotal numeric(12,2) NOT NULL, discount numeric(12,2) NOT NULL DEFAULT 0, shipping_fee numeric(10,2), total numeric(12,2) NOT NULL,
  coupon_code text, lang text NOT NULL DEFAULT 'ar', stock_released boolean NOT NULL DEFAULT false,
  idempotency_key text UNIQUE, created_at timestamptz NOT NULL DEFAULT now());
CREATE INDEX orders_user_idx ON orders (user_id, created_at DESC);
CREATE INDEX orders_status_idx ON orders (status, created_at DESC);
CREATE TABLE order_items (id serial PRIMARY KEY, order_id int NOT NULL REFERENCES orders ON DELETE CASCADE, product_id int REFERENCES products ON DELETE SET NULL, sku text NOT NULL, name_ar text NOT NULL, name_en text NOT NULL, oem_number text, condition text NOT NULL, authenticity text NOT NULL, unit_price numeric(12,2) NOT NULL, quantity int NOT NULL CHECK (quantity > 0));
CREATE TABLE order_events (id bigserial PRIMARY KEY, order_id int NOT NULL REFERENCES orders ON DELETE CASCADE, status text NOT NULL, note text, user_id int REFERENCES users ON DELETE SET NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE payments (id serial PRIMARY KEY, order_id int NOT NULL REFERENCES orders ON DELETE CASCADE, provider text NOT NULL, provider_txn_id text, amount numeric(12,2) NOT NULL, status text NOT NULL, details jsonb, created_at timestamptz NOT NULL DEFAULT now(), UNIQUE (provider, provider_txn_id));
CREATE TABLE shipments (id serial PRIMARY KEY, order_id int NOT NULL REFERENCES orders ON DELETE CASCADE, carrier text NOT NULL, tracking_number text, tracking_url text, created_at timestamptz NOT NULL DEFAULT now());

CREATE TABLE vin_requests (
  id serial PRIMARY KEY, number text UNIQUE NOT NULL, user_id int REFERENCES users ON DELETE SET NULL,
  kind text NOT NULL CHECK (kind IN ('vin','part','compatibility','quote','bulk','delivery')),
  product_id int REFERENCES products ON DELETE SET NULL, full_name text, vin text, brand text, model text, year int, engine text,
  part_needed text NOT NULL, part_number text, phone text NOT NULL, whatsapp text,
  status text NOT NULL DEFAULT 'new' CHECK (status IN ('new','checking','quoted','closed')), admin_notes text, reply text,
  created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE quotations (
  id serial PRIMARY KEY, number text UNIQUE NOT NULL, request_id int REFERENCES vin_requests ON DELETE SET NULL, user_id int REFERENCES users ON DELETE SET NULL,
  details text NOT NULL, amount numeric(12,2) NOT NULL CHECK (amount >= 0), valid_until date,
  status text NOT NULL DEFAULT 'sent' CHECK (status IN ('sent','accepted','declined')), token text UNIQUE NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE wholesale_applications (
  id serial PRIMARY KEY, user_id int NOT NULL REFERENCES users ON DELETE CASCADE, business_name text NOT NULL,
  business_type text NOT NULL CHECK (business_type IN ('workshop','garage','mechanic','retailer','fleet','other')),
  governorate_code text NOT NULL REFERENCES governorates(code), address text NOT NULL, phone text NOT NULL, tax_id text, notes text,
  status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')), created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE customer_prices (user_id int REFERENCES users ON DELETE CASCADE, product_id int REFERENCES products ON DELETE CASCADE, price numeric(12,2) NOT NULL CHECK (price >= 0), PRIMARY KEY (user_id, product_id));
CREATE TABLE attachments (id serial PRIMARY KEY, owner_type text NOT NULL CHECK (owner_type IN ('request','wholesale')), owner_id int NOT NULL, stored_name text NOT NULL, original_name text NOT NULL, mime text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE reviews (id serial PRIMARY KEY, product_id int NOT NULL REFERENCES products ON DELETE CASCADE, user_id int NOT NULL REFERENCES users ON DELETE CASCADE, rating int NOT NULL CHECK (rating BETWEEN 1 AND 5), body text NOT NULL, status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')), created_at timestamptz NOT NULL DEFAULT now(), UNIQUE (product_id, user_id));
CREATE TABLE newsletter (id serial PRIMARY KEY, email text UNIQUE NOT NULL, lang text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE contact_messages (id serial PRIMARY KEY, name text NOT NULL, phone text NOT NULL, message text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE outbox (id bigserial PRIMARY KEY, recipient text NOT NULL, subject text NOT NULL, status text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
