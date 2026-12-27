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

  router.patch('/me', (req, res) => {
    const userId = requireUser(req);
    const changes = req.body ?? {};
    const fields = Object.keys(changes);
    if (fields.length > 0) {
      const sets = fields.map((field) => `${field} = ?`).join(', ');
      db.prepare(`UPDATE customers SET ${sets} WHERE id = ?`).run(...Object.values(changes), userId);
    }
    res.json(db.prepare('SELECT id, name, email FROM customers WHERE id = ?').get(userId));
  });

  return router;
}
