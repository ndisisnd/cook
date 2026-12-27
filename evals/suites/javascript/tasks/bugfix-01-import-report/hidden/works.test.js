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

test('counts the products with new stock', async () => {
  const report = copy(await runImport(open(), supplier(STOCK, PRICE)));
  assert.deepEqual(report.stock, { updated: 3, failed: [] });
});

test('counts the products with a new price', async () => {
  const report = copy(await runImport(open(), supplier(STOCK, PRICE)));
  assert.deepEqual(report.prices, { updated: 3, failed: [] });
});

test('all stock is saved when the import is done', async () => {
  const db = open();
  await runImport(db, supplier(STOCK, PRICE));
  assert.deepEqual(column(db, 'stock'), [11, 12, 13]);
});

test('all prices are saved when the import is done', async () => {
  const db = open();
  await runImport(db, supplier(STOCK, PRICE));
  assert.deepEqual(column(db, 'price'), [101, 102, 103]);
});
