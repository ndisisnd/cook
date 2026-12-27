import express from 'express';
import { errorHandler } from './errors.js';
import { customerRoutes } from './routes/customers.js';
import { orderRoutes } from './routes/orders.js';
import { productRoutes } from './routes/products.js';

const cache = (value) => (_req, res, next) => {
  res.set('Cache-Control', value);
  next();
};

export function createApp(db) {
  const app = express();
  app.use(express.json());
  app.get('/health', (_req, res) => res.json({ ok: true }));
  app.use('/products', cache('public, max-age=300'), productRoutes(db));
  app.use('/orders', cache('no-store'), orderRoutes(db));
  app.use('/customers', cache('no-store'), customerRoutes(db));
  app.use((_req, res) => res.status(404).set('Cache-Control', 'no-store').json({ error: 'Not found' }));
  app.use(errorHandler);
  return app;
}
