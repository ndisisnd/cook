import { useEffect } from 'react';

const PAYMENT_SITE = 'https://pay.example';

/** The payment company's own page, so that card numbers never reach us. */
export function PaymentFrame({ orderId, onPaid }: { orderId: string; onPaid: () => void }) {
  useEffect(() => {
    const listen = (event: MessageEvent) => {
      if (event.origin === PAYMENT_SITE && event.data?.type === 'paid') onPaid();
    };
    window.addEventListener('message', listen);
    return () => window.removeEventListener('message', listen);
  }, [onPaid]);

  return <iframe title="Payment" src={`${PAYMENT_SITE}/orders/${encodeURIComponent(orderId)}`} width={480} height={420} />;
}
