import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';

export function customerRoutes(db) {
  const router = Router();

  router.get('/me', (req, res) => {
    const customer = db.prepare('SELECT id, name, email FROM customers WHERE id = ?').get(requireUser(req));
    if (!customer) throw new HttpError(404, 'Customer not found');
    res.json(customer);
  });

  return router;
}
