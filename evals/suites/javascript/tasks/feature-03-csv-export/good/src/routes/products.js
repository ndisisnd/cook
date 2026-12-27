import { Router } from 'express';
import { HttpError } from '../errors.js';
import { toCsv } from '../services/csv.js';

export function productRoutes(db) {
  const router = Router();

  router.get('/', (_req, res) => {
    res.json(db.prepare('SELECT * FROM products ORDER BY id').all());
  });

  router.get('/export', (_req, res) => {
    const products = db.prepare('SELECT * FROM products ORDER BY id').all();
    const rows = products.map((p) => [p.sku, p.name, (p.price / 100).toFixed(2), p.stock]);
    res.attachment('products.csv').send(toCsv([['sku', 'name', 'price', 'stock'], ...rows]));
  });

  router.get('/:id', (req, res) => {
    const product = db.prepare('SELECT * FROM products WHERE id = ?').get(Number(req.params.id));
    if (!product) throw new HttpError(404, 'Product not found');
    res.json(product);
  });

  return router;
}
