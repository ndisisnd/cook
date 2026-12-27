import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

beforeEach(() => localStorage.clear());
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

const orders = [order({ id: 'o-1' }), order({ id: 'o-2', status: 'paid' })];

it.each(['{"status":"pa', 'null', '{"status":"archived"}'])('shows everything when %j was saved', (saved) => {
  localStorage.setItem('orders.view', saved);
  render(<OrderTable orders={orders} />);
  expect(screen.getAllByRole('row')).toHaveLength(3);
});

it('still filters when the browser blocks storage', async () => {
  const blocked = () => { throw new DOMException('denied', 'SecurityError'); };
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(blocked);
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(blocked);
  render(<OrderTable orders={orders} />);
  expect(screen.getAllByRole('row')).toHaveLength(3);
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'paid');
  expect(screen.getAllByRole('row')).toHaveLength(2);
});
