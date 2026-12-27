import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { createOrder, getOrder, listOrders } from '../services/orders.js';
import { startPayment } from '../services/payments.js';

export function orderRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    res.status(201).json(createOrder(db, userId, req.body?.items));
  });

  router.get('/', (req, res) => {
    res.json(listOrders(db, requireUser(req), req.query.status));
  });

  router.get('/:id', (req, res) => {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    res.json(order);
  });

  router.post('/:id/payments', (req, res) => {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    res.status(201).json(startPayment(db, order));
  });

  return router;
}
