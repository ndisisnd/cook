import { HttpError } from '../errors.js';

/**
 * Waits for the payment of one order: gives the payment, or throws when it fails or takes too long.
 * `bus` is the one EventEmitter of the app. It sends 'paid' and 'payment_failed', both with `{ orderId }`.
 */
export function waitForPayment(bus, orderId, timeoutMs = 60_000) {
  return new Promise((resolve, reject) => {
    const stop = () => {
      clearTimeout(timer);
      bus.off('paid', onPaid);
      bus.off('payment_failed', onFailed);
    };
    const onPaid = (payment) => {
      if (payment.orderId !== orderId) return;
      stop();
      resolve(payment);
    };
    const onFailed = (payment) => {
      if (payment.orderId !== orderId) return;
      stop();
      reject(new HttpError(402, 'The payment failed'));
    };
    const timer = setTimeout(() => {
      stop();
      reject(new HttpError(504, 'No payment yet'));
    }, timeoutMs);
    bus.on('paid', onPaid);
    bus.on('payment_failed', onFailed);
  });
}
