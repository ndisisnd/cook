import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

/** Ada has order 1 and addresses 1 and 2, Bob has order 2 and address 3. */
async function shop(t) {
  const { call, db } = await start(t);
  db.exec(`
    INSERT INTO addresses (id, customer_id, street, city) VALUES (1, 1, 'Mill Lane 1', 'Leeds'), (2, 1, 'High Street 2', 'York'), (3, 2, 'Secret Road 3', 'Bath');
    INSERT INTO orders (id, customer_id, created_at) VALUES (1, 1, '2025-01-01T00:00:00.000Z'), (2, 2, '2025-01-01T00:00:00.000Z');`);
  const choose = (user, order, addressId) => call('PUT', `/orders/${order}/address`, { user, body: { addressId } });
  const chosen = (order) => db.prepare('SELECT address_id FROM orders WHERE id = ?').get(order).address_id;
  return { call, choose, chosen };
}

test('answers with the order and its address', async (t) => {
  const { choose } = await shop(t);
  const res = await choose(1, 1, 2);
  assert.equal(res.status, 200);
  assert.equal(res.json.id, 1);
  assert.deepEqual(res.json.address, { id: 2, street: 'High Street 2', city: 'York' });
});

test('the order keeps the address, and it can be changed', async (t) => {
  const { call, choose } = await shop(t);
  await choose(1, 1, 2);
  await choose(1, 1, 1);
  assert.deepEqual((await call('GET', '/orders/1', { user: 1 })).json.address, { id: 1, street: 'Mill Lane 1', city: 'Leeds' });
});

test('no address yet is null', async (t) => {
  const { call } = await shop(t);
  assert.equal((await call('GET', '/orders/1', { user: 1 })).json.address, null);
});
