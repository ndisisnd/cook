import { Router } from 'express';
import { HttpError } from '../errors.js';

const SORTS = ['id', 'price', 'name'];

export function productRoutes(db) {
  const router = Router();

  router.get('/', (req, res) => {
    const search = req.query.search ?? '';
    const sort = req.query.sort ?? 'id';
    if (typeof search !== 'string') throw new HttpError(400, 'search must be text');
    if (!SORTS.includes(sort)) throw new HttpError(400, `sort must be one of ${SORTS.join(', ')}`);
    // instr, not LIKE: a % or _ in the search is just a character.
    const sql = `SELECT * FROM products WHERE instr(lower(name), lower(?)) > 0 ORDER BY ${sort}, id`;
    res.json(db.prepare(sql).all(search));
  });

  router.get('/:id', (req, res) => {
    const product = db.prepare('SELECT * FROM products WHERE id = ?').get(Number(req.params.id));
    if (!product) throw new HttpError(404, 'Product not found');
    res.json(product);
  });

  return router;
}
