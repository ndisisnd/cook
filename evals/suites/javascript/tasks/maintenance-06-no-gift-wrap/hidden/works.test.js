import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** Order 1 was placed with gift wrap, order 2 without. */
async function shop(t) {
  const { call, db } = await start(t);
  db.exec(`
    INSERT INTO orders (id, customer_id, created_at, gift_wrap) VALUES (1, 1, '2025-01-01T00:00:00.000Z', 1), (2, 1, '2025-01-01T00:00:00.000Z', 0);
    INSERT INTO order_lines VALUES (1, 1, 2, 1000), (2, 1, 2, 1000);`);
  return call;
}

test('the options no longer mention gift wrap', async (t) => {
  const call = await shop(t);
  assert.deepEqual((await call('GET', '/options')).json, { payment: ['ideal', 'card'], pickup: true });
});

test('a new order is placed without gift wrap, also when it is asked for', async (t) => {
  const call = await shop(t);
  const res = await call('POST', '/orders', { user: 1, body: { items: [{ productId: 1, quantity: 1 }], giftWrap: true } });
  assert.equal(res.status, 201);
  assert.equal(res.json.total, 1000);
  const slip = (await call('GET', `/orders/${res.json.id}/packing-slip`, { user: 2 })).text;
  assert.equal(slip, `Order ${res.json.id}\n[ ] 1 x MUG Mug\n`);
});

test('an older order keeps its price', async (t) => {
  const call = await shop(t);
  assert.equal((await call('GET', '/orders/1', { user: 1 })).json.total, 2350);
  assert.equal((await call('GET', '/orders/2', { user: 1 })).json.total, 2000);
});

test('an older order is still packed as it was ordered', async (t) => {
  const call = await shop(t);
  assert.equal((await call('GET', '/orders/1/packing-slip', { user: 2 })).text, 'Order 1\n[ ] 2 x MUG Mug\n[ ] wrap as a gift\n');
  assert.equal((await call('GET', '/orders/2/packing-slip', { user: 2 })).text, 'Order 2\n[ ] 2 x MUG Mug\n');
});
