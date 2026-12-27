import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { RefundButton } from '../src/components/RefundButton';
import { order } from './helpers';

const refunded = order({ status: 'cancelled' });
let sent: { url: string; method?: string; answer: (res: Response) => Promise<void> }[];
let onRefunded: ReturnType<typeof vi.fn>;

/** The server answers when a test says so. */
beforeEach(() => {
  sent = [];
  onRefunded = vi.fn();
  vi.stubGlobal('fetch', (url: string, init?: RequestInit) => new Promise<Response>((resolve) => {
    sent.push({ url, method: init?.method, answer: (res) => act(async () => {
      resolve(res);
      await new Promise((r) => setTimeout(r, 10));
    }) });
  }));
  render(<RefundButton order={order({ status: 'paid' })} onRefunded={onRefunded} />);
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const button = () => screen.getByRole('button');
const error = () => screen.queryAllByRole('alert').map((a) => a.textContent).join('');

it('refunds the order and hands over the answer', async () => {
  expect(button().textContent).toContain('Refund');
  await userEvent.click(button());
  expect(sent.map((s) => [s.method, s.url])).toEqual([['POST', '/api/orders/o-1/refund']]);
  expect(onRefunded).not.toHaveBeenCalled();
  await sent[0].answer(Response.json(refunded));
  expect(onRefunded.mock.calls).toEqual([[refunded]]);
  expect(error()).toBe('');
});

it('says when it fails', async () => {
  await userEvent.click(button());
  await sent[0].answer(new Response('', { status: 500 }));
  await waitFor(() => expect(error()).not.toBe(''));
  expect(onRefunded).not.toHaveBeenCalled();
});

it('can be tried again after it failed', async () => {
  await userEvent.click(button());
  await sent[0].answer(new Response('', { status: 500 }));
  await userEvent.click(button());
  expect(sent).toHaveLength(2);
  await sent[1].answer(Response.json(refunded));
  expect(onRefunded.mock.calls).toEqual([[refunded]]);
});
