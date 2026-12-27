import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

const prices = async (call, total) => (await call('GET', `/shipping?total=${total}`)).json.map((o) => o.price);

test('a small basket pays for shipping after a large one', async (t) => {
  const { call } = await start(t);
  assert.deepEqual(await prices(call, 6000), [0, 1295, 0]);
  assert.deepEqual(await prices(call, 1000), [495, 1295, 0]);
});

test('every basket gets its own price, in any order', async (t) => {
  const { call } = await start(t);
  const found = [];
  for (const total of [5000, 4999, 9000, 0]) found.push((await prices(call, total))[0]);
  assert.deepEqual(found, [0, 495, 0, 495]);
});
