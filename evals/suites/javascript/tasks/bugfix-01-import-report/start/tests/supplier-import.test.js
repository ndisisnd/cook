import assert from 'node:assert/strict';
import { test } from 'node:test';
import { setImmediate as later } from 'node:timers/promises';
import { openDb } from '../src/db.js';
import { runImport } from '../src/services/supplier-import.js';

test('takes over stock and price', async () => {
  const db = openDb();
  db.exec("INSERT INTO products (sku, name, price, stock) VALUES ('MUG', 'Mug', 1000, 5)");
  await runImport(db, { stock: async () => 8, price: async () => 1100 });
  await later();
  assert.deepEqual({ ...db.prepare('SELECT price, stock FROM products').get() }, { price: 1100, stock: 8 });
});
