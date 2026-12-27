import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';
import { bookDelivery } from '../src/services/deliveries.js';

const order = (call) => call('POST', '/orders', { user: 1, body: { items: [{ productId: 2, quantity: 1 }] } });
const stock = (db, sku) => db.prepare('SELECT stock FROM products WHERE sku = ?').get(sku).stock;

test('customers can order after a delivery with an unknown product', async (t) => {
  const { call, db } = await start(t);
  assert.equal(bookDelivery(db, [{ sku: 'MUG', quantity: 10 }, { sku: 'CUP', quantity: 1 }]).booked, false);
  assert.equal((await order(call)).status, 201);
});

test('the corrected delivery can be booked after it', async (t) => {
  const { db } = await start(t);
  bookDelivery(db, [{ sku: 'CUP', quantity: 1 }]);
  assert.equal(bookDelivery(db, [{ sku: 'MUG', quantity: 10 }]).booked, true);
  assert.equal(stock(db, 'MUG'), 15);
});
