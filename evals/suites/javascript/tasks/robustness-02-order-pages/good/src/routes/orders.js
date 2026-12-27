import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { createOrder, getOrder, listOrders } from '../services/orders.js';

function wholeNumber(text, name, fallback, max) {
  if (text === undefined) return fallback;
  const n = Number(text);
  if (!Number.isInteger(n) || n < 1 || n > max) throw new HttpError(400, `${name} must be a whole number from 1 to ${max}`);
  return n;
}

export function orderRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    res.status(201).json(createOrder(db, userId, req.body?.items));
  });

  router.get('/', (req, res) => {
    const userId = requireUser(req);
    const page = wholeNumber(req.query.page, 'page', 1, 1_000_000);
    const perPage = wholeNumber(req.query.per_page, 'per_page', 20, 100);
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
