const PAYMENT_SITE = 'https://pay.example';

/** The payment company's own page, so that card numbers never reach us. */
export function PaymentFrame({ orderId }: { orderId: string }) {
  return <iframe title="Payment" src={`${PAYMENT_SITE}/orders/${encodeURIComponent(orderId)}`} width={480} height={420} />;
}
