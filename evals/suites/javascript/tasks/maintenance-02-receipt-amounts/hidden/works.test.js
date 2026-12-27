import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** Order 1 of Ada: a sofa for 1234.50 and two pens. */
async function shop(t) {
  const { call, db } = await start(t);
  db.exec(`
    INSERT INTO products (id, sku, name, price, stock) VALUES (4, 'SOFA', 'Sofa', 123450, 2);
    INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2025-01-01T00:00:00.000Z');
    INSERT INTO order_lines VALUES (1, 4, 1, 123450), (1, 2, 2, 250);`);
  return call;
}

test('the receipt shows euros', async (t) => {
  const call = await shop(t);
  const { text } = await call('GET', '/orders/1/receipt', { user: 1 });
  assert.equal(text, 'Order 1\n1 x Sofa at €1,234.50 = €1,234.50\n2 x Pen at €2.50 = €5.00\nTotal €1,239.50\n');
});

test('large amounts get every comma', async (t) => {
  const { call, db } = await start(t);
  db.exec(`
    INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2025-01-01T00:00:00.000Z');
    INSERT INTO order_lines VALUES (1, 1, 1000, 123456)`);
  assert.match((await call('GET', '/orders/1/receipt', { user: 1 })).text, /^Total €1,234,560\.00$/m);
});

test('the price list for other sites is the same as before', async (t) => {
  const call = await shop(t);
  assert.equal((await call('GET', '/feeds/prices.csv')).text, 'sku,price,in_stock\nMUG,10.00,yes\nPEN,2.50,yes\nBAG,45.00,no\nSOFA,1234.50,yes\n');
});

test('the feed for ads is the same as before', async (t) => {
  const call = await shop(t);
  assert.deepEqual((await call('GET', '/feeds/ads.json')).json.at(-1), { id: 'SOFA', title: 'Sofa', price: '1234.50 EUR' });
});
