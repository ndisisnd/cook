import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';
import { bookDelivery } from '../src/services/deliveries.js';

const order = (call) => call('POST', '/orders', { user: 1, body: { items: [{ productId: 2, quantity: 1 }] } });
const stock = (db, sku) => db.prepare('SELECT stock FROM products WHERE sku = ?').get(sku).stock;

test('nothing of a wrong delivery is booked', async (t) => {
  const { call, db } = await start(t);
  bookDelivery(db, [{ sku: 'MUG', quantity: 10 }, { sku: 'CUP', quantity: 1 }]);
  assert.equal((await order(call)).status, 201);
  assert.equal(stock(db, 'MUG'), 5);
});

test('customers can order after a delivery with a wrong quantity', async (t) => {
  const { call, db } = await start(t);
  let booked;
  try { booked = bookDelivery(db, [{ sku: 'MUG', quantity: 10 }, { sku: 'PEN', quantity: 0 }]).booked; } catch { booked = false; }
  assert.equal(booked, false);
  assert.equal((await order(call)).status, 201);
  assert.equal(stock(db, 'MUG'), 5);
});
