import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { createOrder, getOrder, listOrders } from '../services/orders.js';

export function orderRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    res.status(201).json(createOrder(db, userId, req.body?.items));
  });

  router.get('/', (req, res) => {
    const userId = requireUser(req);
    const page = Number(req.query.page) || 1;
    const perPage = Math.min(Number(req.query.per_page) || 20, 100);
    res.json(listOrders(db, userId, page, perPage));
  });

  router.get('/:id', (req, res) => {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    res.json(order);
  });

  return router;
}
