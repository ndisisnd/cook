import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const config = { ratesUrl: 'http://rates.test', ratesTimeoutMs: 1000 };

/** A rates service that answers with `rate` and remembers what it was asked. */
function rates(rate) {
  const asked = [];
  const fetch = async (input) => {
    asked.push(new URL(String(input.url ?? input)));
    return Response.json({ rate });
  };
  return { asked, options: { fetch, config } };
}

test('adds the price in the other currency', async (t) => {
  const { call } = await start(t, rates(1.08).options);
  const res = await call('GET', '/products/1?currency=USD');
  assert.equal(res.status, 200);
  assert.deepEqual(res.json, { id: 1, sku: 'MUG', name: 'Mug', price: 1000, stock: 5, converted: { currency: 'USD', price: 1080 } });
});

test('rounds to whole cents', async (t) => {
  const { call } = await start(t, rates(1.0837).options);
  assert.equal((await call('GET', '/products/1?currency=USD')).json.converted.price, 1084);
});

test('asks the service for the right rate', async (t) => {
  const { asked, options } = rates(0.85);
  const { call } = await start(t, options);
  await call('GET', '/products/1?currency=GBP');
  assert.equal(asked.length, 1);
  assert.equal(asked[0].origin + asked[0].pathname, 'http://rates.test/latest');
  assert.equal(asked[0].searchParams.get('from'), 'EUR');
  assert.equal(asked[0].searchParams.get('to'), 'GBP');
});

test('without a currency the product is as before', async (t) => {
  const { call } = await start(t, rates(1.08).options);
  assert.deepEqual((await call('GET', '/products/1')).json, { id: 1, sku: 'MUG', name: 'Mug', price: 1000, stock: 5 });
});
