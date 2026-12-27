import { Router } from 'express';
import { getOption, optionsFor } from '../services/shipping.js';

export function shippingRoutes() {
  const router = Router();
  router.get('/', (req, res) => res.json(optionsFor(Number(req.query.total ?? 0))));
  router.get('/:code', (req, res) => res.json(getOption(req.params.code)));
  return router;
}
