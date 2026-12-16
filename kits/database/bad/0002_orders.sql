ALTER TABLE orders ADD COLUMN public_id uuid DEFAULT gen_random_uuid();
CREATE INDEX orders_customer_idx ON orders (customer_id);
ALTER TABLE orders ADD CONSTRAINT orders_customer_fk
  FOREIGN KEY (customer_id) REFERENCES customers (id);
ALTER TABLE orders ADD CONSTRAINT orders_total_positive CHECK (total > 0);
ALTER TABLE orders ALTER COLUMN total TYPE numeric(12, 2);
