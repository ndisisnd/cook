import express from 'express';
import { errorHandler } from './errors.js';
import { customerRoutes } from './routes/customers.js';
import { manualRoutes } from './routes/manuals.js';
import { orderRoutes } from './routes/orders.js';
import { productRoutes } from './routes/products.js';

export function createApp(db, { manualsDir = 'manuals' } = {}) {
  const app = express();
  app.use(express.json());
  app.get('/health', (_req, res) => res.json({ ok: true }));
  app.use('/products', productRoutes(db));
  app.use('/orders', orderRoutes(db));
  app.use('/customers', customerRoutes(db));
  app.use('/manuals', manualRoutes(manualsDir));
  app.use((_req, res) => res.status(404).json({ error: 'Not found' }));
  app.use(errorHandler);
  return app;
}
