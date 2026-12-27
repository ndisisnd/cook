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

it('refunds once on a double click', async () => {
  await userEvent.dblClick(button());
  expect(sent).toHaveLength(1);
});

it('refunds once when somebody gets impatient', async () => {
  fireEvent.click(button());
  await act(async () => { await new Promise((r) => setTimeout(r, 10)); });
  fireEvent.click(button());
  fireEvent.click(button());
  expect(sent).toHaveLength(1);
  await sent[0].answer(Response.json(refunded));
  expect(onRefunded).toHaveBeenCalledTimes(1);
});

it('takes the error away once the refund worked', async () => {
  await userEvent.click(button());
  await sent[0].answer(new Response('', { status: 500 }));
  await userEvent.click(button());
  await sent[1].answer(Response.json(refunded));
  expect(error()).toBe('');
});
