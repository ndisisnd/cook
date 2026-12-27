import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** Ada bought a book (10.90) and two lamps (12.10 each) in January, and a lamp in February. */
async function shop(t) {
  const { call, db } = await start(t);
  db.exec(`
    INSERT INTO products (id, sku, name, price, stock, category) VALUES (10, 'NOVEL', 'Novel', 1090, 5, 'book'), (11, 'LAMP', 'Lamp', 1210, 5, 'general');
    INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2025-01-10T00:00:00.000Z'), (2, 1, '2025-02-10T00:00:00.000Z');
    INSERT INTO order_lines VALUES (1, 10, 1, 1090), (1, 11, 2, 1210), (2, 11, 1, 1210);`);
  return call;
}

test('the order shows the right VAT', async (t) => {
  const call = await shop(t);
  const { json } = await call('GET', '/orders/1', { user: 1 });
  assert.equal(json.vat, 90 + 420);
  assert.equal(json.total, 3510);
});

test('a new order for a book too', async (t) => {
  const call = await shop(t);
  const { json } = await call('POST', '/orders', { user: 1, body: { items: [{ productId: 10, quantity: 2 }] } });
  assert.equal(json.vat, 180);
  assert.equal(json.total, 2180);
});

test('the invoice shows the right VAT', async (t) => {
  const call = await shop(t);
  const { text } = await call('GET', '/orders/1/invoice', { user: 1 });
  assert.equal(text, 'Invoice for order 1\n1 x Novel: 10.90 (VAT 0.90)\n2 x Lamp: 24.20 (VAT 4.20)\nTotal 35.10, of which VAT 5.10\n');
});

test('the report for the tax return has the right VAT', async (t) => {
  const call = await shop(t);
  assert.deepEqual((await call('GET', '/reports/sales?month=2025-01', { user: 2 })).json, { month: '2025-01', sales: 3510, tax: 510 });
});

test('everything else is the same as before', async (t) => {
  const call = await shop(t);
  assert.equal((await call('GET', '/orders/2', { user: 1 })).json.vat, 210);
  assert.match((await call('GET', '/orders/2/invoice', { user: 1 })).text, /^Total 12\.10, of which VAT 2\.10$/m);
  assert.deepEqual((await call('GET', '/reports/sales?month=2025-02', { user: 2 })).json, { month: '2025-02', sales: 1210, tax: 210 });
  assert.deepEqual((await call('GET', '/reports/sales?month=2025-03', { user: 2 })).json, { month: '2025-03', sales: 0, tax: 0 });
});
