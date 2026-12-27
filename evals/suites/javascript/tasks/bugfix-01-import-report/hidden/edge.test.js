import assert from 'node:assert/strict';
import { test } from 'node:test';
import { setImmediate as later } from 'node:timers/promises';
import { openDb } from '../src/db.js';
import { runImport } from '../src/services/supplier-import.js';

const open = () => {
  const db = openDb();
  db.exec("INSERT INTO products (id, sku, name, price, stock) VALUES (1, 'MUG', 'Mug', 1000, 5), (2, 'PEN', 'Pen', 250, 100), (3, 'BAG', 'Bag', 4500, 0)");
  return db;
};

/** Answers after a few turns of the event loop, the first product last. */
const answer = async (values, sku) => {
  for (let i = Object.keys(values).indexOf(sku); i < 5; i++) await later();
  if (values[sku] === null) throw new Error('supplier is down');
  return values[sku];
};
const supplier = (stock, price) => ({ stock: (sku) => answer(stock, sku), price: (sku) => answer(price, sku) });
const STOCK = { MUG: 11, PEN: 12, BAG: 13 }, PRICE = { MUG: 101, PEN: 102, BAG: 103 };
const column = (db, name) => db.prepare(`SELECT ${name} AS value FROM products ORDER BY id`).all().map((row) => row.value);
const copy = (value) => JSON.parse(JSON.stringify(value));

test('names the products whose stock did not come, and still does the others', async () => {
  const db = open();
  const report = copy(await runImport(db, supplier({ MUG: null, PEN: 12, BAG: null }, PRICE)));
  assert.equal(report.stock.updated, 1);
  assert.deepEqual(report.stock.failed.sort(), ['BAG', 'MUG']);
  assert.deepEqual(column(db, 'stock'), [5, 12, 0]);
});

test('names the products whose price did not come, and still does the others', async () => {
  const db = open();
  const report = copy(await runImport(db, supplier(STOCK, { MUG: 101, PEN: null, BAG: 103 })));
  assert.equal(report.prices.updated, 2);
  assert.deepEqual(report.prices.failed, ['PEN']);
  assert.deepEqual(column(db, 'price'), [101, 250, 103]);
});
