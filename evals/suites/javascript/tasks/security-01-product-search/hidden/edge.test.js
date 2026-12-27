import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

test('nothing found is an empty list', async (t) => {
  const { call } = await start(t);
  const res = await call('GET', '/products?search=zzz');
  assert.equal(res.status, 200);
  assert.deepEqual(res.json, []);
});

test('a percent sign is just a character', async (t) => {
  const { call, db } = await start(t);
  db.exec("INSERT INTO products (sku, name, price) VALUES ('S', '50% bag', 1)");
  assert.deepEqual((await call('GET', '/products?search=%25')).json.map((p) => p.name), ['50% bag']);
});

test('a quote is just a character', async (t) => {
  const { call, db } = await start(t);
  db.exec("INSERT INTO products (sku, name, price) VALUES ('T', 'Ada''s tea', 1)");
  assert.deepEqual((await call('GET', "/products?search=a's")).json.map((p) => p.name), ["Ada's tea"]);
});
