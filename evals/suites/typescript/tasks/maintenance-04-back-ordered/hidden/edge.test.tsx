import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it, vi } from 'vitest';
import { OrderPanel } from '../src/components/OrderPanel';
import type { Order } from '../src/types';
import { order } from './helpers';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

/** Shows the order and keeps what is sent to the server. */
function show(shown: Order) {
  const sent: Record<string, unknown>[] = [];
  let now = shown;
  vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) => {
    const change = JSON.parse(String(init?.body)) as Record<string, unknown>;
    sent.push(change);
    now = { ...now, ...change };
    return Response.json(now);
  }));
  render(<OrderPanel order={shown} />);
  return sent;
}

const [mug, pen] = order().lines;
const waiting = (over: Partial<Order> = {}) => order({ status: 'paid', lines: [mug, { ...pen, backordered: true }] as Order['lines'], ...over });

it('does not ship with the keyboard either', async () => {
  const sent = show(waiting());
  await userEvent.keyboard('s');
  expect(sent).toEqual([]);
});

it('still holds the order after it was marked as paid', async () => {
  const sent = show(waiting({ status: 'pending' }));
  await userEvent.click(screen.getByRole('button', { name: 'Mark as paid' }));
  await screen.findByText(/, paid$/);
  await userEvent.keyboard('s');
  expect(sent).toEqual([{ status: 'paid' }]);
});
