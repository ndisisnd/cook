import assert from 'node:assert/strict';
import { test } from 'node:test';
import { applyDiscount } from '../src/services/pricing.js';
import { start } from './helpers.js';

test('creates an order and takes the stock', async (t) => {
  const { call, db } = await start(t);
  const res = await call('POST', '/orders', { user: 1, body: { items: [{ productId: 1, quantity: 2 }, { productId: 2, quantity: 1 }] } });
  assert.equal(res.status, 201);
  assert.equal(res.json.total, 2250);
  assert.equal(db.prepare('SELECT stock FROM products WHERE id = 1').get().stock, 3);
});

test('undoes the whole order when one item is out of stock', async (t) => {
  const { call, db } = await start(t);
  const res = await call('POST', '/orders', { user: 1, body: { items: [{ productId: 1, quantity: 2 }, { productId: 3, quantity: 1 }] } });
  assert.equal(res.status, 409);
  assert.equal(db.prepare('SELECT stock FROM products WHERE id = 1').get().stock, 5);
});

test('shows an order only to its owner', async (t) => {
  const { call } = await start(t);
  const { json } = await call('POST', '/orders', { user: 1, body: { items: [{ productId: 1, quantity: 1 }] } });
  assert.equal((await call('GET', `/orders/${json.id}`, { user: 1 })).status, 200);
  assert.equal((await call('GET', `/orders/${json.id}`, { user: 2 })).status, 404);
  assert.equal((await call('GET', `/orders/${json.id}`)).status, 401);
});

test('takes a percentage off', () => assert.equal(applyDiscount(999, 10), 899));
