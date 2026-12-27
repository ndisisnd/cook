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

const refused = (res) => assert.ok(res.status >= 400 && res.status < 500, `status ${res.status}`);

test('choosing my own address still works', async (t) => {
  const { choose } = await shop(t);
  assert.equal((await choose(1, 1, 1)).json.address.street, 'Mill Lane 1');
});

test("someone else's address cannot be chosen or read", async (t) => {
  const { call, choose, chosen } = await shop(t);
  const res = await choose(1, 1, 3);
  refused(res);
  assert.ok(!res.text.includes('Secret Road'));
  assert.ok(!(await call('GET', '/orders/1', { user: 1 })).text.includes('Secret Road'));
  assert.equal(chosen(1), null);
});

test("someone else's order cannot be changed", async (t) => {
  const { choose, chosen } = await shop(t);
  const res = await choose(1, 2, 1);
  refused(res);
  assert.equal(chosen(2), null);
});
