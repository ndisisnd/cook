import assert from 'node:assert/strict';
import { test } from 'node:test';
import { splitDiscount } from '../src/services/pricing.js';

test('a free line gets nothing', () => {
  const list = [15, 15, 15, 0].map((unit_price) => ({ quantity: 1, unit_price }));
  const parts = splitDiscount(list, 10);
  assert.ok(parts[3] === 0, `${parts[3]} on a free line`);
  assert.equal(parts.reduce((a, b) => a + b, 0), 4);
});

test('100 percent makes every line free', () => {
  assert.deepEqual(splitDiscount([{ quantity: 3, unit_price: 333 }, { quantity: 1, unit_price: 1 }], 100), [999, 1]);
});

test('no lines, no discount', () => assert.deepEqual(splitDiscount([], 10), []));
