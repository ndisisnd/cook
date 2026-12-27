import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { createOrder, getOrder } from '../services/orders.js';
import { receiptText } from '../services/receipt.js';

export function orderRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    res.status(201).json(createOrder(db, userId, req.body?.items));
  });

  function ownOrder(req) {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    return order;
  }

  router.get('/:id', (req, res) => {
    res.json(ownOrder(req));
  });

  router.get('/:id/receipt', (req, res) => {
    res.type('text/plain').send(receiptText(db, ownOrder(req)));
  });

  return router;
}
