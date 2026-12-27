import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const url = (id = '') => `/customers/me/wishlist${id && `/${id}`}`;

test('starts empty, then lists the products by name', async (t) => {
  const { call } = await start(t);
  assert.deepEqual((await call('GET', url(), { user: 1 })).json, []);
  for (const id of [2, 1, 3]) assert.equal((await call('PUT', url(id), { user: 1 })).status, 204);
  const res = await call('GET', url(), { user: 1 });
  assert.equal(res.status, 200);
  assert.deepEqual(res.json.map((p) => p.name), ['Bag', 'Mug', 'Pen']);
  assert.deepEqual(res.json[1], (await call('GET', '/products/1')).json);
});

test('takes a product off again', async (t) => {
  const { call } = await start(t);
  await call('PUT', url(1), { user: 1 });
  await call('PUT', url(2), { user: 1 });
  assert.equal((await call('DELETE', url(1), { user: 1 })).status, 204);
  assert.deepEqual((await call('GET', url(), { user: 1 })).json.map((p) => p.id), [2]);
});

test('everyone has their own list', async (t) => {
  const { call } = await start(t);
  await call('PUT', url(1), { user: 1 });
  await call('PUT', url(1), { user: 2 });
  await call('DELETE', url(1), { user: 2 });
  assert.deepEqual((await call('GET', url(), { user: 1 })).json.map((p) => p.id), [1]);
  assert.deepEqual((await call('GET', url(), { user: 2 })).json, []);
});

test('needs a signed-in customer', async (t) => {
  const { call } = await start(t);
  for (const [method, path] of [['GET', url()], ['PUT', url(1)], ['DELETE', url(1)]]) assert.equal((await call(method, path)).status, 401);
});
