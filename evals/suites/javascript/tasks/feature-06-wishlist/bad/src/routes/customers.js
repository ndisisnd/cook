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

  router.get('/me/wishlist', (req, res) => {
    res.json(db.prepare(`
      SELECT p.* FROM wishes w JOIN products p ON p.id = w.product_id WHERE w.customer_id = ? ORDER BY p.name, p.id`).all(requireUser(req)));
  });

  router.put('/me/wishlist/:productId', (req, res) => {
    db.prepare('INSERT INTO wishes (customer_id, product_id) VALUES (?, ?)').run(requireUser(req), Number(req.params.productId));
    res.status(204).end();
  });

  router.delete('/me/wishlist/:productId', (req, res) => {
    db.prepare('DELETE FROM wishes WHERE customer_id = ? AND product_id = ?').run(requireUser(req), Number(req.params.productId));
    res.status(204).end();
  });

  return router;
}
