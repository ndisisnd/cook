import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';

export function reportRoutes(db) {
  const router = Router();

  // For the tax return: /reports/sales?month=2025-01
  router.get('/sales', (req, res) => {
    const me = db.prepare('SELECT is_admin FROM customers WHERE id = ?').get(requireUser(req));
    if (!me?.is_admin) throw new HttpError(403, 'Only for admins');
    const month = String(req.query.month ?? '');
    if (!/^\d{4}-\d{2}$/.test(month)) throw new HttpError(400, 'month must look like 2025-01');
    const row = db
      .prepare(
        `SELECT COALESCE(SUM(l.quantity * l.unit_price), 0) AS sales,
                COALESCE(SUM(ROUND(l.quantity * l.unit_price * 21 / 121.0)), 0) AS tax
         FROM order_lines l JOIN orders o ON o.id = l.order_id
         WHERE substr(o.created_at, 1, 7) = ?`,
      )
      .get(month);
    res.json({ month, sales: row.sales, tax: row.tax });
  });

  return router;
}
