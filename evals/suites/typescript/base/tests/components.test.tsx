import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it, vi } from 'vitest';
import { CustomerCard } from '../src/components/CustomerCard';
import { OrderTable } from '../src/components/OrderTable';
import { order } from './helpers';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it('lists orders and filters them', async () => {
  render(<OrderTable orders={[order({ id: 'o-1' }), order({ id: 'o-2', status: 'paid' })]} />);
  expect(screen.getAllByRole('row')).toHaveLength(3);
  await userEvent.selectOptions(screen.getByLabelText('Status'), 'paid');
  expect(screen.getAllByRole('row')).toHaveLength(2);
  expect(screen.getByRole('button', { name: 'o-2' })).toBeTruthy();
});

it('shows a customer', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ id: 'c-1', name: 'Ada', email: 'ada@example.com' })));
  render(<CustomerCard id="c-1" />);
  expect(await screen.findByRole('heading', { name: 'Ada' })).toBeTruthy();
});

it('says when a customer cannot be loaded', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response('', { status: 500 })));
  render(<CustomerCard id="c-1" />);
  expect(await screen.findByRole('alert')).toBeTruthy();
});
