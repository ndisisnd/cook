import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { OrderSummary } from '../src/components/OrderSummary';
import { invoiceText } from '../src/lib/invoice';
import { needsApproval } from '../src/lib/refunds';
import { shippingCost } from '../src/lib/shipping';
import { order } from './helpers';

afterEach(cleanup);

const worth = (unitPrice: number) => order({ lines: [{ sku: 'A', name: 'Lamp', quantity: 1, unitPrice }] });

it('ships for free from €75', () => {
  expect([5000, 7499, 7500, 9000].map((cents) => shippingCost(worth(cents)))).toEqual([495, 495, 0, 0]);
});

it('uses the same limit on the invoice', () => {
  expect(invoiceText(worth(6000))).toBe('1 x Lamp  €60.00\nShipping  €4.95\nTo pay  €64.95');
  expect(invoiceText(worth(7500))).toBe('1 x Lamp  €75.00\nShipping  €0.00\nTo pay  €75.00');
});

it('tells how much is missing between the old and the new limit', () => {
  render(<OrderSummary order={worth(6000)} />);
  expect(screen.getByRole('note').textContent).toBe('Add €15.00 for free shipping');
});

it('counts to the new limit for a small order too', () => {
  render(<OrderSummary order={worth(1000)} />);
  expect(screen.getByRole('note').textContent).toBe('Add €65.00 for free shipping');
});

it('leaves the limit for refunds alone', () => {
  expect([5000, 5001, 7500].map(needsApproval)).toEqual([false, true, true]);
});
