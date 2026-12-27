import assert from 'node:assert/strict';
import { test } from 'node:test';
import { importPrices } from '../src/services/price-list.js';
import { start } from './helpers.js';

const price = (db, sku) => db.prepare('SELECT price FROM products WHERE sku = ?').get(sku).price;

test('a file saved on Windows, with a line end after the last row', async (t) => {
  const { db } = await start(t);
  assert.deepEqual(importPrices(db, '\uFEFFsku,price\r\nMUG,12.50\r\nPEN,2.75\r\n'), { updated: 2, skipped: [] });
  assert.equal(price(db, 'PEN'), 275);
});

test('a row without a price is skipped', async (t) => {
  const { db } = await start(t);
  const { updated, skipped } = importPrices(db, 'sku,price\nMUG,\nPEN\nBAG,40.00');
  assert.equal(updated, 1);
  assert.deepEqual(skipped.map((s) => s.line), [2, 3]);
  assert.equal(price(db, 'MUG'), 1000);
  assert.equal(price(db, 'PEN'), 250);
});

test('a price that is no price is skipped', async (t) => {
  const { db } = await start(t);
  const { updated, skipped } = importPrices(db, 'sku,price\nMUG,ask us\nPEN,-2.75\nBAG,40.00');
  assert.equal(updated, 1);
  assert.deepEqual(skipped.map((s) => s.line), [2, 3]);
  assert.equal(price(db, 'PEN'), 250);
});

test('a decimal comma does not turn into a wrong price', async (t) => {
  const { db } = await start(t);
  importPrices(db, 'sku,price\nMUG,12,50');
  assert.ok([1000, 1250].includes(price(db, 'MUG')), `the price became ${price(db, 'MUG')}`);   // skipped, or understood
});

test('an empty line does not shift the line numbers', async (t) => {
  const { db } = await start(t);
  const { updated, skipped } = importPrices(db, 'sku,price\nMUG,12.50\n\nHAT,1.00\nPEN,3.00');
  assert.equal(updated, 2);
  assert.ok(skipped.some((s) => s.line === 4));
  assert.ok(!skipped.some((s) => s.line === 2 || s.line === 5));
});
