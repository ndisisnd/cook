import assert from 'node:assert/strict';
import { test } from 'node:test';
import { openDb } from '../src/db.js';
import { bookDelivery } from '../src/services/deliveries.js';

const open = () => {
  const db = openDb();
  db.exec("INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5), (2, 'PEN', 'Pen', 250, 100), (3, 'BAG', 'Bag', 4500, 0)");
  return db;
};

test('adds a delivery to the stock', () => {
  const db = open();
  assert.deepEqual(bookDelivery(db, [{ sku: 'MUG', quantity: 10 }, { sku: 'BAG', quantity: 2 }]), { booked: true });
  assert.deepEqual(db.prepare('SELECT stock FROM products ORDER BY id').all().map((p) => p.stock), [15, 100, 2]);
});

test('says which product is unknown', () => {
  assert.deepEqual(bookDelivery(open(), [{ sku: 'CUP', quantity: 1 }]), { booked: false, reason: 'Unknown product CUP' });
});
