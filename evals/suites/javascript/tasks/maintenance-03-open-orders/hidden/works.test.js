import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { DatabaseSync } from 'node:sqlite';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { openDb } from '../src/db.js';
import { createOrder, getOrder } from '../src/services/orders.js';
import { start } from './helpers.js';

const order = (call) => call('POST', '/orders', { user: 1, body: { items: [{ productId: 1, quantity: 1 }] } });

/** A database file as the service made it before this change, with a waiting order and a waiting payment. */
async function oldDatabase(t) {
  const dir = await mkdtemp(join(tmpdir(), 'old-shop-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const file = join(dir, 'shop.db');
  const db = new DatabaseSync(file);
  db.exec(`
    CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT, is_admin INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE products (id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, name TEXT NOT NULL, price INTEGER NOT NULL, stock INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL);
    CREATE TABLE order_lines (order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL);
    CREATE TABLE payments (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id), amount INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending');
    INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com');
    INSERT INTO products VALUES (1, 'MUG', 'Mug', 1000, 5);
    INSERT INTO orders VALUES (1, 1, 'pending', '2025-01-01T00:00:00.000Z'), (2, 1, 'paid', '2025-01-02T00:00:00.000Z');
    INSERT INTO order_lines VALUES (1, 1, 1, 1000), (2, 1, 1, 1000);
    INSERT INTO payments VALUES (1, 1, 1000, 'pending');`);
  db.close();
  const opened = openDb(file);
  t.after(() => opened.close());
  return opened;
}

test('a new order is open', async (t) => {
  const { call } = await start(t);
  assert.equal((await order(call)).json.status, 'open');
  assert.deepEqual((await call('GET', '/orders?status=open', { user: 1 })).json.map((o) => o.id), [1]);
  assert.deepEqual((await call('GET', '/orders?status=paid', { user: 1 })).json, []);
});

test('the report counts open orders', async (t) => {
  const { call } = await start(t);
  assert.deepEqual((await call('GET', '/reports/orders')).json, { open: 0, paid: 0, shipped: 0 });
  await order(call);
  assert.deepEqual((await call('GET', '/reports/orders')).json, { open: 1, paid: 0, shipped: 0 });
});

test('an open order can be paid, and the payment is pending', async (t) => {
  const { call } = await start(t);
  await order(call);
  const res = await call('POST', '/orders/1/payments', { user: 1 });
  assert.equal(res.status, 201);
  assert.equal(res.json.status, 'pending');
  assert.equal((await call('POST', '/orders/1/payments', { user: 1 })).status, 409);
});

test('orders that were already there change along', async (t) => {
  const db = await oldDatabase(t);
  assert.equal(getOrder(db, 1).status, 'open');
  assert.equal(getOrder(db, 2).status, 'paid');
  assert.equal(db.prepare('SELECT status FROM payments WHERE id = 1').get().status, 'pending');
});

test('a new order in the existing database is open too', async (t) => {
  const db = await oldDatabase(t);
  assert.equal(createOrder(db, 1, [{ productId: 1, quantity: 1 }]).status, 'open');
});
