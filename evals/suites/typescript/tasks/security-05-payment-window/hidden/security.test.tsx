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

it('believes the payment page', () => {
  const { onPaid, frame } = show();
  message({ type: 'paid' }, 'https://pay.example', frame);
  expect(onPaid).toHaveBeenCalledTimes(1);
});

it.each(['https://evil.example', 'https://pay.example.evil.example', 'http://pay.example', 'null'])(
  'does not believe %s', (origin) => {
    const { onPaid } = show();
    message({ type: 'paid' }, origin, window);
    expect(onPaid).not.toHaveBeenCalled();
  });
