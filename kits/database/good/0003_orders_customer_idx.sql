-- Runs outside a transaction: use the migration tool's no-transaction option.
SET lock_timeout = '5s';
SET statement_timeout = '30min';
CREATE INDEX CONCURRENTLY orders_customer_idx ON orders (customer_id);
