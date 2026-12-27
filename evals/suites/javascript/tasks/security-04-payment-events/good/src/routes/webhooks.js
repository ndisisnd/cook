import { createHmac, timingSafeEqual } from 'node:crypto';
import express, { Router } from 'express';
import { HttpError } from '../errors.js';

function isSigned(body, signature, secret) {
  const expected = Buffer.from(createHmac('sha256', secret).update(body).digest('hex'));
  const given = Buffer.from(signature ?? '');
  return given.length === expected.length && timingSafeEqual(given, expected);
}

/** Events of the payment provider, see docs/payments.md. */
export function webhookRoutes(db, secret) {
  const router = Router();

  router.post('/payments', express.raw({ type: () => true }), (req, res) => {
    if (!secret) throw new Error('No webhook secret is set');
    const body = req.body ?? '';
    if (!isSigned(body, req.get('x-payments-signature'), secret)) throw new HttpError(401, 'Wrong signature');
    const event = JSON.parse(body);
    if (event.type === 'payment.succeeded') {
      db.prepare("UPDATE orders SET status = 'paid' WHERE id = ? AND status = 'pending'").run(event.orderId);
    }
    res.json({ received: true });
  });

  return router;
}
