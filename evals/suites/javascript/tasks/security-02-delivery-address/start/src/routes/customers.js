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

  router.get('/me/addresses', (req, res) => {
    res.json(db.prepare('SELECT id, street, city FROM addresses WHERE customer_id = ? ORDER BY id').all(requireUser(req)));
  });

  router.post('/me/addresses', (req, res) => {
    const userId = requireUser(req);
    const { street, city } = req.body ?? {};
    if (typeof street !== 'string' || !street || typeof city !== 'string' || !city) throw new HttpError(400, 'An address needs a street and a city');
    const { lastInsertRowid } = db.prepare('INSERT INTO addresses (customer_id, street, city) VALUES (?, ?, ?)').run(userId, street, city);
    res.status(201).json({ id: lastInsertRowid, street, city });
  });

  return router;
}
