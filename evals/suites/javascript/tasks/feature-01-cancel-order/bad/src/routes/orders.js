import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { cancelOrder, createOrder, getOrder } from '../services/orders.js';

export function orderRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    res.status(201).json(createOrder(db, userId, req.body?.items));
  });

  router.get('/:id', (req, res) => {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    res.json(order);
  });

  router.post('/:id/cancel', (req, res) => {
    requireUser(req);
    res.json(cancelOrder(db, Number(req.params.id)));
  });

  return router;
}
