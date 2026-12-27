import express from 'express';
import { errorHandler } from './errors.js';
import { customerRoutes } from './routes/customers.js';
import { orderRoutes } from './routes/orders.js';
import { productRoutes } from './routes/products.js';
import { orderCounts } from './services/reports.js';

export function createApp(db) {
  const app = express();
  app.use(express.json());
  app.get('/health', (_req, res) => res.json({ ok: true }));
  app.use('/products', productRoutes(db));
  app.use('/orders', orderRoutes(db));
  app.use('/customers', customerRoutes(db));
  app.get('/reports/orders', (_req, res) => res.json(orderCounts(db)));
  app.use((_req, res) => res.status(404).json({ error: 'Not found' }));
  app.use(errorHandler);
  return app;
}
