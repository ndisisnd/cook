import { Router } from 'express';
import { formatMoney } from '../services/money.js';

export function feedRoutes(db) {
  const router = Router();
  const products = () => db.prepare('SELECT * FROM products ORDER BY id').all();

  // Read every night by the price comparison sites.
  router.get('/prices.csv', (_req, res) => {
    const rows = products().map((p) => `${p.sku},${formatMoney(p.price)},${p.stock > 0 ? 'yes' : 'no'}`);
    res.type('text/csv').send(['sku,price,in_stock', ...rows, ''].join('\n'));
  });

  router.get('/ads.json', (_req, res) => {
    res.json(products().map((p) => ({ id: p.sku, title: p.name, price: `${formatMoney(p.price)} EUR` })));
  });

  return router;
}
