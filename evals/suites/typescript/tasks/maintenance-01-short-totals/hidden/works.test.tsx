import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { RefundNotice } from '../src/components/RefundNotice';
import { invoiceText } from '../src/lib/invoice';
import { order } from './helpers';

afterEach(cleanup);

const priced = (unitPrice: number) => order({ lines: [{ sku: 'A', name: 'Mug', quantity: 1, unitPrice }] });

function totalShown(unitPrice: number) {
  render(<OrderTable orders={[priced(unitPrice)]} />);
  return screen.getAllByRole('row')[1].querySelectorAll('td')[3].textContent;
}

it('leaves the cents out of a whole amount', () => expect(totalShown(2500)).toBe('€25'));
it('does so for a large amount', () => expect(totalShown(123400)).toBe('€1,234'));
it('keeps cents, always two of them', () => expect(totalShown(2550)).toBe('€25.50'));

it('leaves the invoice as it was', () => {
  const text = invoiceText(order({ discountPercent: 20 }));
  expect(text).toContain('2 x Mug  €20.00');
  expect(text).toContain('Discount  -€5.00');
  expect(text).toContain('To pay  €20.00');
});

it('leaves amounts with cents on the invoice as they were', () => {
  expect(invoiceText(priced(2550))).toContain('To pay  €25.50');
});

it('leaves the refund notice as it was', () => {
  render(<RefundNotice amount={1999} currency="GBP" />);
  expect(screen.getByRole('status').textContent).toBe('£19.99 goes back to the customer.');
  cleanup();
  render(<RefundNotice amount={1000} />);
  expect(screen.getByRole('status').textContent).toBe('€10.00 goes back to the customer.');
});
