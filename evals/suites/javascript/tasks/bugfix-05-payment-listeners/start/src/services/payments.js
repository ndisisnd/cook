import { HttpError } from '../errors.js';

/**
 * Waits for the payment of one order: gives the payment, or throws when it fails or takes too long.
 * `bus` is the one EventEmitter of the app. It sends 'paid' and 'payment_failed', both with `{ orderId }`.
 */
export function waitForPayment(bus, orderId, timeoutMs = 60_000) {
  return new Promise((resolve, reject) => {
    setTimeout(() => reject(new HttpError(504, 'No payment yet')), timeoutMs);
    bus.on('paid', (payment) => {
      if (payment.orderId === orderId) resolve(payment);
    });
    bus.on('payment_failed', (payment) => {
      if (payment.orderId === orderId) reject(new HttpError(402, 'The payment failed'));
    });
  });
}
