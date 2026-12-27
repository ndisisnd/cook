import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const names = (res) => res.json.map((p) => p.name);

test('finds by part of the name, any case', async (t) => {
  const { call } = await start(t);
  assert.deepEqual(names(await call('GET', '/products?search=UG')), ['Mug']);
});

test('sorts by price and by name', async (t) => {
  const { call } = await start(t);
  assert.deepEqual(names(await call('GET', '/products?sort=price')), ['Pen', 'Mug', 'Bag']);
  assert.deepEqual(names(await call('GET', '/products?sort=name')), ['Bag', 'Mug', 'Pen']);
});

test('search and sort work together', async (t) => {
  const { call, db } = await start(t);
  db.exec("INSERT INTO products (sku, name, price) VALUES ('MUG2', 'Big mug', 500)");
  assert.deepEqual(names(await call('GET', '/products?search=mug&sort=price')), ['Big mug', 'Mug']);
});
