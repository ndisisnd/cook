import assert from 'node:assert/strict';
import { test } from 'node:test';
import { fetchCatalogue } from '../src/services/catalogue.js';

/** A supplier with `count` products. The ones that `gone` picks are discontinued. */
const client = (count, gone = () => false) => {
  const all = Array.from({ length: count }, (_, i) => ({ sku: `S${i + 1}`, discontinued: gone(i + 1) }));
  return { page: async (n) => all.slice((n - 1) * 50, n * 50) };
};
const skus = (count, gone = () => false) => Array.from({ length: count }, (_, i) => i + 1).filter((n) => !gone(n)).map((n) => `S${n}`);
const fetched = async (...args) => (await fetchCatalogue(client(...args))).map((p) => p.sku);

test('a whole page of discontinued products in the middle', async () => {
  const gone = (n) => n > 50 && n <= 100;
  assert.deepEqual(await fetched(130, gone), skus(130, gone));
});

test('a first page of discontinued products', async () => {
  const gone = (n) => n <= 50;
  assert.deepEqual(await fetched(60, gone), skus(60, gone));
});
