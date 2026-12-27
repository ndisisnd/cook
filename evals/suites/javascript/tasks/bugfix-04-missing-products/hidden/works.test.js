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

test('one discontinued product does not end the list', async () => {
  const gone = (n) => n === 7;
  assert.deepEqual(await fetched(131, gone), skus(131, gone));
});

test('discontinued products on every page', async () => {
  const gone = (n) => n % 10 === 0;
  assert.deepEqual(await fetched(220, gone), skus(220, gone));
});

test('a last page that is exactly full, and an empty catalogue', async () => {
  assert.equal((await fetched(100)).length, 100);
  assert.deepEqual(await fetched(0), []);
});
