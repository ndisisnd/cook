import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

afterEach(cleanup);

it.each([
  ['pending', 'Waiting for payment', 'badge-amber'],
  ['paid', 'Ready to ship', 'badge-blue'],
  ['shipped', 'On its way', 'badge-green'],
  ['cancelled', 'Cancelled', 'badge-grey'],
] as const)('shows %s as a label', (status, label, color) => {
  render(<OrderTable orders={[order({ status })]} />);
  const badge = screen.getByText(label, { selector: 'td *' });
  expect([...badge.classList]).toEqual(expect.arrayContaining(['badge', color]));
});

it('leaves the filter alone', async () => {
  render(<OrderTable orders={[order({ id: 'o-1' }), order({ id: 'o-2', status: 'paid' })]} />);
  expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['all', 'pending', 'paid', 'shipped', 'cancelled']);
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'paid');
  expect(screen.getAllByRole('row')).toHaveLength(2);
});
