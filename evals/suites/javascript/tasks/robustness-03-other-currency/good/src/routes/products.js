import { Router } from 'express';
import { HttpError } from '../errors.js';
import { getRate } from '../services/rates.js';

export function productRoutes(db, { fetch, config }) {
  const router = Router();

  router.get('/', (_req, res) => {
    res.json(db.prepare('SELECT * FROM products ORDER BY id').all());
  });

  router.get('/:id', async (req, res) => {
    const product = db.prepare('SELECT * FROM products WHERE id = ?').get(Number(req.params.id));
    if (!product) throw new HttpError(404, 'Product not found');
    const { currency } = req.query;
    const rate = currency && (await getRate(currency, { fetch, config }));
    if (rate) product.converted = { currency, price: Math.round(product.price * rate) };
    res.json(product);
  });

  return router;
}
