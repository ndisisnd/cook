import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const stock = (db, id) => db.prepare('SELECT stock FROM products WHERE id = ?').get(id).stock;
const order = async (call, items) => (await call('POST', '/orders', { user: 1, body: { items } })).json;

test('someone else cannot cancel my order', async (t) => {
  const { call, db } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 2 }]);
  assert.ok([403, 404].includes((await call('POST', `/orders/${id}/cancel`, { user: 2 })).status));
  assert.equal(stock(db, 1), 3);
  assert.equal(db.prepare('SELECT status FROM orders WHERE id = ?').get(id).status, 'pending');
});

test('the same product on two lines comes back in full', async (t) => {
  const { call, db } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 1 }, { productId: 1, quantity: 3 }]);
  assert.equal(stock(db, 1), 1);
  assert.equal((await call('POST', `/orders/${id}/cancel`, { user: 1 })).status, 200);
  assert.equal(stock(db, 1), 5);
});
