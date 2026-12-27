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

it('only refreshes the customer on the screen when the window gets the focus back', async () => {
  const { rerender } = render(<CustomerOrders customerId="c-1" />);
  await during(10, () => rerender(<CustomerOrders customerId="c-2" />));
  await during(10, () => rerender(<CustomerOrders customerId="c-3" />));
  expect(await during(10, () => window.dispatchEvent(new Event('focus')))).toEqual([url('c-3')]);
});

it('asks nothing for a closed screen when the window gets the focus back', async () => {
  const { unmount } = render(<CustomerOrders customerId="c-1" />);
  await during(10);
  unmount();
  expect(await during(10, () => window.dispatchEvent(new Event('focus')))).toEqual([]);
});
