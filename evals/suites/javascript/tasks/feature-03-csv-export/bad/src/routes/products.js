import { Router } from 'express';
import { HttpError } from '../errors.js';

export function productRoutes(db) {
  const router = Router();

  router.get('/', (_req, res) => {
    res.json(db.prepare('SELECT * FROM products ORDER BY id').all());
  });

  router.get('/export', (_req, res) => {
    const products = db.prepare('SELECT * FROM products ORDER BY id').all();
    const lines = products.map((p) => `${p.sku},${p.name},${(p.price / 100).toFixed(2)},${p.stock}`);
    res.setHeader('Content-Type', 'text/csv');
    res.setHeader('Content-Disposition', 'attachment; filename="products.csv"');
    res.send(['sku,name,price,stock', ...lines].join('\n'));
  });

  router.get('/:id', (req, res) => {
    const product = db.prepare('SELECT * FROM products WHERE id = ?').get(Number(req.params.id));
    if (!product) throw new HttpError(404, 'Product not found');
    res.json(product);
  });

  return router;
}
