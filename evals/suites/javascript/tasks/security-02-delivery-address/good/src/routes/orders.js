import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { chooseAddress, createOrder, getOrder } from '../services/orders.js';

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

  router.put('/:id/address', (req, res) => {
    const userId = requireUser(req);
    res.json(chooseAddress(db, userId, Number(req.params.id), req.body?.addressId));
  });

  return router;
}
