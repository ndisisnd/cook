import { expect, it } from 'vitest';
import { makeInvoice } from '../src/lib/invoice';
import { total } from '../src/lib/orders';
import { order } from './helpers';

const line = (quantity: number, unitPrice: number, name = 'Mug') => ({ sku: name, name, quantity, unitPrice });
const sum = (amounts: number[]) => amounts.reduce((a, b) => a + b, 0);

it('shows the full prices without a discount', () => {
  const invoice = makeInvoice(order({ lines: [line(2, 1000), line(1, 499, 'Pen')] }));
  expect(invoice).toEqual({ lines: [{ text: '2 x Mug', amount: 2000 }, { text: '1 x Pen', amount: 499 }], total: 2499 });
});

it('takes a round discount off each line', () => {
  const invoice = makeInvoice(order({ lines: [line(1, 1000), line(3, 200)], discountPercent: 10 }));
  expect(invoice.lines.map((l) => l.amount)).toEqual([900, 540]);
});

it.each([
  ['a cent too much', [line(1, 105), line(1, 105)], 10],
  ['a cent too little', [line(1, 333), line(1, 333), line(1, 334)], 10],
])('adds up when it was %s', (_what, lines, discountPercent) => {
  const o = order({ lines, discountPercent });
  const invoice = makeInvoice(o);
  expect(invoice.total).toBe(total(o));
  expect(sum(invoice.lines.map((l) => l.amount))).toBe(invoice.total);
});
