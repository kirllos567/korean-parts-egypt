-- Real inventory support: unverified facts, original imported values, import history, Arabic search.
ALTER TABLE products DROP CONSTRAINT products_condition_check,
  ADD CONSTRAINT products_condition_check CHECK (condition IN ('unverified','new','used','refurbished'));
ALTER TABLE products DROP CONSTRAINT products_authenticity_check,
  ADD CONSTRAINT products_authenticity_check CHECK (authenticity IN ('unverified','genuine_oem','aftermarket'));
ALTER TABLE products
  ADD COLUMN availability text NOT NULL DEFAULT 'available' CHECK (availability IN ('available','temporarily_out','unavailable')),
  ADD COLUMN translation_review boolean NOT NULL DEFAULT false,
  ADD COLUMN category_review boolean NOT NULL DEFAULT false;
ALTER TABLE inventory ADD COLUMN verified boolean NOT NULL DEFAULT false;
UPDATE inventory SET verified = true;
ALTER TABLE order_items ADD COLUMN stock_reserved boolean NOT NULL DEFAULT true;

CREATE TABLE imports (
  id serial PRIMARY KEY, filename text NOT NULL, sha256 text NOT NULL, user_id int REFERENCES users ON DELETE SET NULL,
  status text NOT NULL DEFAULT 'previewed' CHECK (status IN ('previewed','committed','cancelled')),
  overwrite_manual boolean NOT NULL DEFAULT false,
  total int NOT NULL DEFAULT 0, created int NOT NULL DEFAULT 0, updated int NOT NULL DEFAULT 0, unchanged int NOT NULL DEFAULT 0,
  skipped int NOT NULL DEFAULT 0, errors int NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(), committed_at timestamptz);
CREATE TABLE import_rows (
  id bigserial PRIMARY KEY, import_id int NOT NULL REFERENCES imports ON DELETE CASCADE, row_no int NOT NULL,
  code text, manufacturer text, name text, price text,
  action text NOT NULL CHECK (action IN ('create','update','unchanged','skip','error')), message text,
  product_id int REFERENCES products ON DELETE SET NULL);
CREATE INDEX import_rows_idx ON import_rows (import_id, row_no);
CREATE TABLE product_sources (
  product_id int PRIMARY KEY REFERENCES products ON DELETE CASCADE,
  code text NOT NULL, manufacturer_key text NOT NULL,
  original_manufacturer text NOT NULL, original_name text NOT NULL, original_price numeric(12,2) NOT NULL,
  file_manufacturer text NOT NULL, file_name text NOT NULL, file_price numeric(12,2) NOT NULL,
  first_import_id int REFERENCES imports ON DELETE SET NULL, last_import_id int REFERENCES imports ON DELETE SET NULL,
  UNIQUE (code, manufacturer_key));

-- Folds the usual Arabic spelling differences (hamza forms, ta marbuta, alef maqsura, harakat, Arabic digits).
CREATE FUNCTION kp_norm(value text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT regexp_replace(
           translate(regexp_replace(lower(coalesce(value, '')), E'[\\u064B-\\u065F\\u0670\\u0640]', '', 'g'),
                     'أإآٱىةؤئ٠١٢٣٤٥٦٧٨٩', 'ااااي' || 'هوي0123456789'),
           '\s+', ' ', 'g')
$$;

INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('uncategorized','Not yet sorted','لسه بيتصنف',99);
INSERT INTO settings(key,value) VALUES('prices_published',''), ('allow_unverified_orders','');
