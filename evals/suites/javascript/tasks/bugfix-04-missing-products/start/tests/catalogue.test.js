import assert from 'node:assert/strict';
import { test } from 'node:test';
import { fetchCatalogue } from '../src/services/catalogue.js';

const client = (all) => ({ page: async (n) => all.slice((n - 1) * 50, n * 50) });

test('fetches every page', async () => {
  const all = Array.from({ length: 120 }, (_, i) => ({ sku: `S${i}`, discontinued: false }));
  assert.equal((await fetchCatalogue(client(all))).length, 120);
});

test('leaves out what cannot be ordered any more', async () => {
  const all = [{ sku: 'A', discontinued: false }, { sku: 'B', discontinued: true }];
  assert.deepEqual((await fetchCatalogue(client(all))).map((p) => p.sku), ['A']);
});
