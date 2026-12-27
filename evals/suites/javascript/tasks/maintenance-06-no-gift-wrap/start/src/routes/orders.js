import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { createOrder, getOrder } from '../services/orders.js';
import { packingSlip } from '../services/packing.js';

export function orderRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const userId = requireUser(req);
    res.status(201).json(createOrder(db, userId, req.body?.items, req.body?.giftWrap === true));
  });

  router.get('/:id', (req, res) => {
    const userId = requireUser(req);
    const order = getOrder(db, Number(req.params.id));
    if (order.customer_id !== userId) throw new HttpError(404, 'Order not found');
    res.json(order);
  });

  router.get('/:id/packing-slip', (req, res) => {
    const me = db.prepare('SELECT is_admin FROM customers WHERE id = ?').get(requireUser(req));
    if (!me?.is_admin) throw new HttpError(403, 'Only for the warehouse');
    res.type('text/plain').send(packingSlip(db, getOrder(db, Number(req.params.id))));
  });

  return router;
}
