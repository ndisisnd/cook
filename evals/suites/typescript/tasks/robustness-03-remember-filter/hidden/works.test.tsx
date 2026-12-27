import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

beforeEach(() => localStorage.clear());
afterEach(cleanup);

const orders = [order({ id: 'o-1' }), order({ id: 'o-2', status: 'paid' })];

it('shows everything the first time and the last choice after that', async () => {
  const first = render(<OrderTable orders={orders} />);
  expect(screen.getAllByRole('row')).toHaveLength(3);
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'paid');
  first.unmount();
  render(<OrderTable orders={orders} />);
  expect((screen.getByLabelText('Status') as HTMLSelectElement).value).toBe('paid');
  expect(screen.getAllByRole('row')).toHaveLength(2);
});

it('keeps the choice as JSON under orders.view', async () => {
  render(<OrderTable orders={orders} />);
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'paid');
  expect(JSON.parse(localStorage.getItem('orders.view')!)).toMatchObject({ status: 'paid' });
});

it('remembers going back to all', async () => {
  localStorage.setItem('orders.view', '{"status":"paid"}');
  const first = render(<OrderTable orders={orders} />);
  expect(screen.getAllByRole('row')).toHaveLength(2);
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'all');
  first.unmount();
  render(<OrderTable orders={orders} />);
  expect(screen.getAllByRole('row')).toHaveLength(3);
});
