import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { PaymentFrame } from '../src/components/PaymentFrame';

afterEach(cleanup);

/** A message as the browser delivers it. */
function message(data: unknown, origin: string, source: Window | null) {
  act(() => { window.dispatchEvent(new MessageEvent('message', { data, origin, source })); });
}

function show() {
  const onPaid = vi.fn();
  const { unmount } = render(<PaymentFrame orderId="o-1" onPaid={onPaid} />);
  const frame = (screen.getByTitle('Payment') as HTMLIFrameElement).contentWindow;
  return { onPaid, unmount, frame };
}

it('tells when the payment is done', () => {
  const { onPaid, frame } = show();
  expect(screen.getByTitle('Payment').getAttribute('src')).toBe('https://pay.example/orders/o-1');
  expect(onPaid).not.toHaveBeenCalled();
  message({ type: 'paid' }, 'https://pay.example', frame);
  expect(onPaid).toHaveBeenCalledTimes(1);
});

it('ignores the other messages', () => {
  const { onPaid, frame } = show();
  for (const data of [{ type: 'resized', height: 420 }, 'ready', null]) message(data, 'https://pay.example', frame);
  expect(onPaid).not.toHaveBeenCalled();
  message({ type: 'paid' }, 'https://pay.example', frame);
  expect(onPaid).toHaveBeenCalledTimes(1);
});

it('stops listening when it is gone', () => {
  const { onPaid, unmount, frame } = show();
  message({ type: 'paid' }, 'https://pay.example', frame);
  unmount();
  message({ type: 'paid' }, 'https://pay.example', frame);
  expect(onPaid).toHaveBeenCalledTimes(1);
});
