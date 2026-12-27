import { Router } from 'express';
import { HttpError } from '../errors.js';
import { deliveryCost } from '../services/delivery.js';

export function deliveryRoutes(settings) {
  const router = Router();

  router.get('/', (req, res) => {
    const total = Number(req.query.total);
    if (!Number.isInteger(total) || total < 0) throw new HttpError(400, 'total must be a whole number of cents');
    res.json({ cost: deliveryCost(total, settings) });
  });

  return router;
}
