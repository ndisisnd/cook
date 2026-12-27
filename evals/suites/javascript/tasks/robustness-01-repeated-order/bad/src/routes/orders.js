import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { createOrder, getOrder } from '../services/orders.js';

export function orderRoutes(db) {
  const router = Router();
  const seen = new Map(); // idempotency key -> order id

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    const key = req.get('idempotency-key');
    if (key && seen.has(key)) return res.status(200).json(getOrder(db, seen.get(key)));
    const order = createOrder(db, userId, req.body?.items);
    if (key) seen.set(key, order.id);
    res.status(201).json(order);
  });

  router.get('/:id', (req, res) => {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    res.json(order);
  });

  return router;
}
