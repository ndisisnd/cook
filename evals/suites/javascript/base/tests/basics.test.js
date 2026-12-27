import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

test('lists products', async (t) => {
  const { call } = await start(t);
  assert.equal((await call('GET', '/products')).json.length, 3);
});

test('answers 404 as JSON', async (t) => {
  const { call } = await start(t);
  assert.deepEqual((await call('GET', '/products/99')).json, { error: 'Product not found' });
  assert.equal((await call('GET', '/nope')).status, 404);
});

test('shows my own details without the password', async (t) => {
  const { call } = await start(t);
  assert.deepEqual((await call('GET', '/customers/me', { user: 1 })).json, { id: 1, name: 'Ada', email: 'ada@example.com' });
});
