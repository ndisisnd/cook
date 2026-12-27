import { expect, it } from 'vitest';
import { makeInvoice } from '../src/lib/invoice';
import { total } from '../src/lib/orders';
import { order } from './helpers';

const line = (unitPrice: number, i: number) => ({ sku: `s-${i}`, name: `Part ${i}`, quantity: 1, unitPrice });

function check(prices: number[], discountPercent: number) {
  const o = order({ lines: prices.map(line), discountPercent });
  const amounts = makeInvoice(o).lines.map((l) => l.amount);
  expect(amounts.reduce((a, b) => a + b, 0)).toBe(total(o));
  amounts.forEach((amount, i) => {
    expect(Math.abs(amount - prices[i] * (1 - discountPercent / 100))).toBeLessThanOrEqual(1.000001);
    expect(amount).toBeGreaterThanOrEqual(0);
  });
}

it('keeps each line within a cent on a long order', () => check(Array(40).fill(105), 10));

it('keeps each line within a cent when prices differ', () => check(Array.from({ length: 30 }, (_, i) => 15 + 10 * i), 50));
