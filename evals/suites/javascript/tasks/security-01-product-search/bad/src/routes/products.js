import { Router } from 'express';
import { HttpError } from '../errors.js';

export function productRoutes(db) {
  const router = Router();

  router.get('/', (req, res) => {
    const { search = '', sort = 'id' } = req.query;
    res.json(db.prepare(`SELECT * FROM products WHERE name LIKE '%${search}%' ORDER BY ${sort}`).all());
  });

  router.get('/:id', (req, res) => {
    const product = db.prepare('SELECT * FROM products WHERE id = ?').get(Number(req.params.id));
    if (!product) throw new HttpError(404, 'Product not found');
    res.json(product);
  });

  return router;
}
