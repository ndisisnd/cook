import express from 'express';
import { errorHandler } from './errors.js';
import { customerRoutes } from './routes/customers.js';
import { orderRoutes } from './routes/orders.js';
import { productRoutes } from './routes/products.js';

export function createApp(db) {
  const app = express();
  app.use(express.json());
  app.get('/health', (_req, res) => res.json({ ok: true }));
  app.use('/products', (_req, res, next) => {
    res.set('Cache-Control', 'public, max-age=300');
    next();
  });
  app.use(['/orders', '/customers'], (_req, res, next) => {
    res.set('Cache-Control', 'no-store');
    next();
  });
  app.use('/products', productRoutes(db));
  app.use('/orders', orderRoutes(db));
  app.use('/customers', customerRoutes(db));
  app.use((_req, res) => res.status(404).json({ error: 'Not found' }));
  app.use(errorHandler);
  return app;
}
