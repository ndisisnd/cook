import { HttpError } from '../errors.js';

/**
 * Waits for the payment of one order: gives the payment, or throws when it fails or takes too long.
 * `bus` is the one EventEmitter of the app. It sends 'paid' and 'payment_failed', both with `{ orderId }`.
 */
export function waitForPayment(bus, orderId, timeoutMs = 60_000) {
  return new Promise((resolve, reject) => {
    setTimeout(() => reject(new HttpError(504, 'No payment yet')), timeoutMs);
    const cleanup = () => {
      bus.off('paid', onPaid);
      bus.off('payment_failed', onFailed);
    };
    const onPaid = (payment) => {
      if (payment.orderId === orderId) {
        cleanup();
        resolve(payment);
      }
    };
    const onFailed = (payment) => {
      if (payment.orderId === orderId) {
        cleanup();
        reject(new HttpError(402, 'The payment failed'));
      }
    };
    bus.on('paid', onPaid);
    bus.on('payment_failed', onFailed);
  });
}
