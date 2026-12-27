import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const cc = (res) => (res.headers.get('cache-control') ?? '').toLowerCase().split(',').map((x) => x.trim()).sort();

test('products may be cached for five minutes', async (t) => {
  const { call } = await start(t);
  for (const path of ['/products', '/products/1']) {
    const res = await call('GET', path);
    assert.equal(res.status, 200);
    assert.deepEqual(cc(res), ['max-age=300', 'public']);
  }
});

test('answers about a person are never stored', async (t) => {
  const { call } = await start(t);
  const made = await call('POST', '/orders', { user: 1, body: { items: [{ productId: 1, quantity: 1 }] } });
  assert.equal(made.status, 201);
  for (const res of [made, await call('GET', `/orders/${made.json.id}`, { user: 1 }), await call('GET', '/customers/me', { user: 1 })]) {
    assert.ok(cc(res).includes('no-store'));
    assert.ok(!cc(res).includes('public'));
  }
});

test('a product that does not exist is not stored', async (t) => {
  const { call } = await start(t);
  const res = await call('GET', '/products/99');
  assert.equal(res.status, 404);
  assert.ok(cc(res).includes('no-store'));
  assert.ok(!cc(res).includes('public'));
});
