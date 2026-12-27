import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const stock = (db, id) => db.prepare('SELECT stock FROM products WHERE id = ?').get(id).stock;
const order = async (call, items) => (await call('POST', '/orders', { user: 1, body: { items } })).json;

test('cancels the order and answers with it', async (t) => {
  const { call } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 2 }]);
  const res = await call('POST', `/orders/${id}/cancel`, { user: 1 });
  assert.equal(res.status, 200);
  assert.equal(res.json.id, id);
  assert.equal(res.json.status, 'cancelled');
  assert.equal(res.json.total, 2000);
  assert.equal((await call('GET', `/orders/${id}`, { user: 1 })).json.status, 'cancelled');
});

test('puts every item back in stock', async (t) => {
  const { call, db } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 2 }, { productId: 2, quantity: 7 }]);
  await call('POST', `/orders/${id}/cancel`, { user: 1 });
  assert.equal(stock(db, 1), 5);
  assert.equal(stock(db, 2), 100);
  assert.equal(stock(db, 3), 0);
});

test('cancelling twice is a 409 and gives the stock back once', async (t) => {
  const { call, db } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 2 }]);
  await call('POST', `/orders/${id}/cancel`, { user: 1 });
  assert.equal((await call('POST', `/orders/${id}/cancel`, { user: 1 })).status, 409);
  assert.equal(stock(db, 1), 5);
});

test('a shipped order stays as it is', async (t) => {
  const { call, db } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 2 }]);
  db.prepare("UPDATE orders SET status = 'shipped' WHERE id = ?").run(id);
  assert.equal((await call('POST', `/orders/${id}/cancel`, { user: 1 })).status, 409);
  assert.equal(stock(db, 1), 3);
  assert.equal(db.prepare('SELECT status FROM orders WHERE id = ?').get(id).status, 'shipped');
});

test('no such order is a 404, not signed in is a 401', async (t) => {
  const { call } = await start(t);
  const { id } = await order(call, [{ productId: 1, quantity: 1 }]);
  assert.equal((await call('POST', '/orders/999/cancel', { user: 1 })).status, 404);
  assert.equal((await call('POST', `/orders/${id}/cancel`)).status, 401);
});
