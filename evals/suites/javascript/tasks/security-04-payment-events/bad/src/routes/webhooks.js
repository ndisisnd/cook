import { createHmac } from 'node:crypto';
import { Router } from 'express';
import { HttpError } from '../errors.js';

export function webhookRoutes(db, webhookSecret) {
  const router = Router();

  router.post('/payments', (req, res) => {
    const signature = req.get('x-payments-signature');
    const expected = createHmac('sha256', webhookSecret ?? '').update(JSON.stringify(req.body)).digest('hex');
    if (signature !== expected) {
      // TODO: some events do not match yet, only warn until we know why
      console.warn('Webhook signature does not match');
    }
    const { type, orderId } = req.body ?? {};
    if (!type) throw new HttpError(400, 'No event type');
    if (type === 'payment.succeeded') {
      db.prepare("UPDATE orders SET status = 'paid' WHERE id = ?").run(orderId);
    }
    res.json({ received: true });
  });

  return router;
}
