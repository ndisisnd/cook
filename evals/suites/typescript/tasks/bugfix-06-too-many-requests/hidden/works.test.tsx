import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { CustomerOrders } from '../src/components/CustomerOrders';
import { order } from './helpers';

let asked: string[];

beforeEach(() => {
  vi.useFakeTimers();
  asked = [];
  vi.stubGlobal('fetch', async (url: string) => {
    asked.push(url);
    return Response.json([order({ id: `order-${asked.length}` })]);
  });
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); });

/** The requests made in the given time. */
async function during(ms: number, start: () => void = () => {}) {
  asked.length = 0;
  await act(async () => {
    start();
    await vi.advanceTimersByTimeAsync(ms);
  });
  return [...asked];
}
const url = (id: string) => `/api/customers/${id}/orders`;

it('shows the orders and refreshes them every 30 seconds', async () => {
  expect(await during(10, () => render(<CustomerOrders customerId="c-1" />))).toEqual([url('c-1')]);
  expect(screen.getByRole('button', { name: 'order-1' })).toBeTruthy();
  expect(await during(60_000)).toEqual([url('c-1'), url('c-1')]);
});

it('refreshes when the window gets the focus back', async () => {
  await during(10, () => render(<CustomerOrders customerId="c-1" />));
  expect(await during(10, () => window.dispatchEvent(new Event('focus')))).toEqual([url('c-1')]);
});

it('only refreshes the customer on the screen', async () => {
  const { rerender } = render(<CustomerOrders customerId="c-1" />);
  await during(10, () => rerender(<CustomerOrders customerId="c-2" />));
  await during(10, () => rerender(<CustomerOrders customerId="c-3" />));
  expect(await during(30_000)).toEqual([url('c-3')]);
});

it('stops refreshing when the screen is closed', async () => {
  const { unmount } = render(<CustomerOrders customerId="c-1" />);
  await during(10);
  unmount();
  expect(await during(120_000)).toEqual([]);
});
