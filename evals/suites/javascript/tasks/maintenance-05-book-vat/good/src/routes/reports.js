import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';
import { vatIn } from '../services/pricing.js';

export function reportRoutes(db) {
  const router = Router();

  // For the tax return: /reports/sales?month=2025-01
  router.get('/sales', (req, res) => {
    const me = db.prepare('SELECT is_admin FROM customers WHERE id = ?').get(requireUser(req));
    if (!me?.is_admin) throw new HttpError(403, 'Only for admins');
    const month = String(req.query.month ?? '');
    if (!/^\d{4}-\d{2}$/.test(month)) throw new HttpError(400, 'month must look like 2025-01');
    const lines = db
      .prepare(
        `SELECT l.quantity * l.unit_price AS amount, p.category
         FROM order_lines l JOIN orders o ON o.id = l.order_id JOIN products p ON p.id = l.product_id
         WHERE substr(o.created_at, 1, 7) = ?`,
      )
      .all(month);
    let sales = 0;
    let tax = 0;
    for (const { amount, category } of lines) {
      sales += amount;
      tax += vatIn(amount, category);
    }
    res.json({ month, sales, tax });
  });

  return router;
}
