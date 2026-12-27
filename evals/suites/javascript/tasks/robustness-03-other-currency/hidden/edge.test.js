import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const mug = { id: 1, sku: 'MUG', name: 'Mug', price: 1000, stock: 5 };

async function ask(t, fetch, ratesTimeoutMs = 1000) {
  const { call } = await start(t, { fetch, config: { ratesUrl: 'http://rates.test', ratesTimeoutMs } });
  return call('GET', '/products/1?currency=USD');
}

test('the service cannot be reached', async (t) => {
  const res = await ask(t, async () => { throw new TypeError('fetch failed'); });
  assert.equal(res.status, 200);
  assert.deepEqual(res.json, mug);
});

test('the service answers with an error', async (t) => {
  const res = await ask(t, async () => Response.json({ error: 'busy' }, { status: 503 }));
  assert.equal(res.status, 200);
  assert.deepEqual(res.json, mug);
});

test('the service never answers', { timeout: 5000 }, async (t) => {
  // Like the real fetch: waits for ever, unless the caller gives up.
  const silent = (input, init) => new Promise((_, reject) => {
    const signal = init?.signal ?? input.signal;
    signal?.addEventListener('abort', () => reject(signal.reason));
  });
  const res = await ask(t, silent, 20);
  assert.equal(res.status, 200);
  assert.deepEqual(res.json, mug);
});

test('the answer holds no usable rate', async (t) => {
  for (const body of [{}, { rate: null }, { rate: 'n/a' }, { rate: 0 }, { rate: -1 }]) {
    const res = await ask(t, async () => Response.json(body));
    assert.equal(res.status, 200);
    assert.deepEqual(res.json, mug, JSON.stringify(body));
  }
});
