import assert from 'node:assert/strict';
import { test } from 'node:test';
import { importPrices } from '../src/services/price-list.js';
import { start } from './helpers.js';

const price = (db, sku) => db.prepare('SELECT price FROM products WHERE sku = ?').get(sku).price;

test('sets the prices in cents', async (t) => {
  const { db } = await start(t);
  assert.deepEqual(importPrices(db, 'sku,price\nMUG,12.50\nPEN,2.75'), { updated: 2, skipped: [] });
  assert.equal(price(db, 'MUG'), 1250);
  assert.equal(price(db, 'PEN'), 275);
  assert.equal(price(db, 'BAG'), 4500);
});

test('cents stay whole', async (t) => {
  const { db } = await start(t);
  importPrices(db, 'sku,price\nMUG,19.99\nPEN,1.1\nBAG,70');
  assert.deepEqual(['MUG', 'PEN', 'BAG'].map((sku) => price(db, sku)), [1999, 110, 7000]);
});

test('reports an unknown product and goes on', async (t) => {
  const { db } = await start(t);
  const { updated, skipped } = importPrices(db, 'sku,price\nHAT,5.00\nPEN,3.00');
  assert.equal(updated, 1);
  assert.equal(price(db, 'PEN'), 300);
  assert.equal(skipped.length, 1);
  assert.equal(skipped[0].line, 2);
  assert.equal(typeof skipped[0].reason, 'string');
});
