import assert from 'node:assert/strict';
import { test } from 'node:test';
import { start } from './helpers.js';

test('standard shipping costs money for a small basket', async (t) => {
  const { call } = await start(t);
  assert.deepEqual((await call('GET', '/shipping?total=1000')).json.map((o) => o.price), [495, 1295, 0]);
});

test('standard shipping is free for a large basket', async (t) => {
  const { call } = await start(t);
  assert.deepEqual((await call('GET', '/shipping?total=5000')).json.map((o) => o.price), [0, 1295, 0]);
});
