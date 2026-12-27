import assert from 'node:assert/strict';
import { test } from 'node:test';
import { summarise } from '../src/services/stats.js';

test('an odd number of amounts', () => {
  assert.deepEqual(summarise([1000, 250, 100]), { count: 3, total: 1350, average: 450, median: 250, lowest: 100, highest: 1000 });
});

test('an even number of amounts', () => {
  assert.deepEqual(summarise([900, 100, 400, 200]), { count: 4, total: 1600, average: 400, median: 300, lowest: 100, highest: 900 });
});

test('rounds the average to whole cents', () => assert.equal(summarise([100, 100, 101]).average, 100));

test('no amounts', () => {
  assert.deepEqual(summarise([]), { count: 0, total: 0, average: null, median: null, lowest: null, highest: null });
});
