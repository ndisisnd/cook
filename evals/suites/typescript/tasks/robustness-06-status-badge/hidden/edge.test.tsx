import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it, vi } from 'vitest';
import { OrderTable } from '../src/components/OrderTable';
import type { Order } from '../src/types';
import { order } from './helpers';

afterEach(cleanup);

const newer = JSON.parse(JSON.stringify({ ...order({ id: 'o-2' }), status: 'returned' })) as Order;

it('still lists every order when one has a status from a newer server', () => {
  render(<OrderTable orders={[order({ id: 'o-1' }), newer]} />);
  expect(screen.getAllByRole('row')).toHaveLength(3);
  expect(screen.getByText('Waiting for payment')).toBeTruthy();
});

it('says something sensible for such an order', () => {
  render(<OrderTable orders={[newer]} />);
  const cell = screen.getAllByRole('row')[1].querySelectorAll('td')[2];
  expect(cell.textContent!.trim()).not.toBe('');
  expect(cell.innerHTML).not.toMatch(/undefined|null|\[object/);
});

it('can still open such an order', async () => {
  const onOpen = vi.fn();
  render(<OrderTable orders={[newer]} onOpen={onOpen} />);
  await userEvent.click(screen.getByRole('button', { name: 'o-2' }));
  expect(onOpen).toHaveBeenCalledWith('o-2');
});
