import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const url = (id = '') => `/customers/me/wishlist${id && `/${id}`}`;

test('putting a product on the list twice keeps it there once', async (t) => {
  const { call } = await start(t);
  await call('PUT', url(1), { user: 1 });
  assert.ok((await call('PUT', url(1), { user: 1 })).status < 300);
  assert.deepEqual((await call('GET', url(), { user: 1 })).json.map((p) => p.id), [1]);
});

test('a product that does not exist cannot be wished for', async (t) => {
  const { call } = await start(t);
  assert.ok([400, 404, 422].includes((await call('PUT', url(99), { user: 1 })).status));
  assert.deepEqual((await call('GET', url(), { user: 1 })).json, []);
});
