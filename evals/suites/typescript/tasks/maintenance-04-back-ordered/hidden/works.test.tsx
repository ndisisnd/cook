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

it('marks the back-ordered line and no other', () => {
  show(waiting());
  const row = (name: RegExp) => screen.getAllByRole('row').find((r) => name.test(r.textContent!))!.textContent;
  expect(row(/Pen/)).toMatch(/Back-ordered/i);
  expect(row(/Mug/)).not.toMatch(/Back-ordered/i);
});

it('does not ship from the button', async () => {
  const sent = show(waiting());
  const button = screen.queryByRole('button', { name: /^Ship/ });
  if (button) await userEvent.click(button);
  expect(sent).toEqual([]);
});

it('marks nothing in other orders and ships them', async () => {
  const sent = show(order({ status: 'paid' }));
  expect(document.body.textContent).not.toMatch(/Back-ordered/i);
  await userEvent.click(screen.getByRole('button', { name: /^Ship/ }));
  expect(sent).toEqual([{ status: 'shipped' }]);
});

it('still takes a note and a cancellation for an order that waits', async () => {
  const sent = show(waiting());
  vi.stubGlobal('confirm', vi.fn(() => true));
  await userEvent.keyboard('n');
  await userEvent.type(screen.getByLabelText('Note'), ' call first {Control>}{Enter}{/Control}');
  await userEvent.click(await screen.findByRole('button', { name: /^Edit note/ }));
  expect(document.body.textContent).toMatch(/Back-ordered/i);
  await userEvent.click(screen.getByRole('button', { name: 'Cancel order' }));
  expect(sent).toEqual([{ note: 'call first' }, { status: 'cancelled' }]);
});
