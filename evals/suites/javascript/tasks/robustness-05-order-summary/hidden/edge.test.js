import assert from 'node:assert/strict';
import { test } from 'node:test';
import { summarise } from '../src/services/stats.js';

test('a single amount', () => {
  assert.deepEqual(summarise([0]), { count: 1, total: 0, average: 0, median: 0, lowest: 0, highest: 0 });
});

test('a busy year', () => {
  const amounts = Array.from({ length: 300_000 }, (_, i) => (i * 7) % 5000);
  assert.deepEqual(summarise(amounts), { count: 300_000, total: 749_850_000, average: 2500, median: 2500, lowest: 0, highest: 4999 });
});

test('the list keeps its order', () => {
  const amounts = [900, 100, 400];
  summarise(amounts);
  assert.deepEqual(amounts, [900, 100, 400]);
});
