import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';
import { optionsFor } from '../src/services/shipping.js';

test('the normal price of standard shipping stays the same', async (t) => {
  const { call } = await start(t);
  await call('GET', '/shipping?total=6000');
  assert.deepEqual((await call('GET', '/shipping/standard')).json, { code: 'standard', name: 'Standard', price: 495 });
});

test('the options of one basket do not change with the next basket', () => {
  const large = optionsFor(6000);
  const small = optionsFor(1000);
  assert.equal(large[0].price, 0);
  assert.equal(small[0].price, 495);
});
