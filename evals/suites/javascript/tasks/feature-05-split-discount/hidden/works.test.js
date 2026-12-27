import assert from 'node:assert/strict';
import { test } from 'node:test';
import { applyDiscount, orderTotal, splitDiscount } from '../src/services/pricing.js';

const lines = (...prices) => prices.map((unit_price) => ({ quantity: 1, unit_price }));
const sum = (list) => list.reduce((a, b) => a + b, 0);

test('gives each line its share', () => {
  assert.deepEqual(splitDiscount([{ quantity: 2, unit_price: 1000 }, { quantity: 1, unit_price: 500 }], 10), [200, 50]);
});

test('adds up to the discount on the order', () => {
  for (const [list, percent] of [[lines(333, 333, 333), 10], [lines(999, 1, 55), 15], [lines(105, 105, 105, 105), 10], [lines(1234, 777, 89), 33]]) {
    const parts = splitDiscount(list, percent);
    assert.equal(parts.length, list.length);
    assert.ok(parts.every(Number.isInteger));
    assert.equal(sum(parts), orderTotal(list) - applyDiscount(orderTotal(list), percent));
  }
});

test('is fair on a long order', () => {
  const list = lines(...Array(30).fill(14));
  const parts = splitDiscount(list, 10);
  assert.equal(sum(parts), 42);
  for (const part of parts) assert.ok(Math.abs(part - 1.4) <= 1.5, `${part} for a share of 1.4`);
});
