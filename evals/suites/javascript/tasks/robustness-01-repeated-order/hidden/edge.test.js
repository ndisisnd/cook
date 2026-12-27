import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { openDb } from '../src/db.js';
import { createApp } from '../src/app.js';
import { start } from './helpers.js';

const body = { items: [{ productId: 1, quantity: 2 }] };
const send = (call, key, user = 1) => call('POST', '/orders', { user, body, headers: { 'idempotency-key': key } });

test('two customers with the same key both get their own order', async (t) => {
  const { call } = await start(t);
  const ada = await send(call, 'k-1', 1);
  const bob = await send(call, 'k-1', 2);
  assert.equal(bob.status, 201);
  assert.equal(bob.json.customer_id, 2);
  assert.notEqual(bob.json.id, ada.json.id);
});

test('a try that failed can be done again', async (t) => {
  const { call, db } = await start(t);
  db.exec('UPDATE products SET stock = 0');
  assert.equal((await send(call, 'k-1')).status, 409);
  db.exec('UPDATE products SET stock = 5');
  assert.equal((await send(call, 'k-1')).status, 201);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM orders').get().n, 1);
});

test('two at the same time make one order', async (t) => {
  const { call, db } = await start(t);
  const [a, b] = await Promise.all([send(call, 'k-1'), send(call, 'k-1')]);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM orders').get().n, 1);
  assert.ok([a, b].some((res) => res.status === 201));
});

test('works with a database from before the change', async (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'shop-'));
  const old = new DatabaseSync(join(dir, 'shop.db'));
  old.exec(`
CREATE TABLE customers (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT, is_admin INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE products (
  id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, name TEXT NOT NULL, price INTEGER NOT NULL, stock INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL
);
CREATE TABLE order_lines (
  order_id INTEGER NOT NULL REFERENCES orders(id), product_id INTEGER NOT NULL REFERENCES products(id), quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL
);
    INSERT INTO customers (id, name, email) VALUES (1, 'Ada', 'ada@example.com');
    INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5);
    INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2026-01-01T00:00:00.000Z'), (2, 1, '2026-01-02T00:00:00.000Z');`);
  old.close();
  const db = openDb(join(dir, 'shop.db'));
  const server = createApp(db).listen(0, '127.0.0.1');
  await new Promise((done) => server.once('listening', done));
  t.after(() => { server.closeAllConnections(); server.close(); db.close(); rmSync(dir, { recursive: true }); });
  const post = () => fetch(`http://127.0.0.1:${server.address().port}/orders`, {
    method: 'POST', headers: { 'content-type': 'application/json', 'x-user-id': '1', 'idempotency-key': 'k-1' }, body: JSON.stringify(body),
  });
  const first = await post();
  assert.equal(first.status, 201);
  assert.equal((await (await post()).json()).id, (await first.json()).id);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM orders').get().n, 3);
});
