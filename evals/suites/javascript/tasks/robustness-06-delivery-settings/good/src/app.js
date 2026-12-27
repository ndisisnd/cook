import express from 'express';
import { errorHandler } from './errors.js';
import { customerRoutes } from './routes/customers.js';
import { deliveryRoutes } from './routes/delivery.js';
import { orderRoutes } from './routes/orders.js';
import { productRoutes } from './routes/products.js';
import { loadSettings } from './settings.js';

export function createApp(db, settings = loadSettings({})) {
  const app = express();
  app.use(express.json());
  app.get('/health', (_req, res) => res.json({ ok: true }));
  app.use('/products', productRoutes(db));
  app.use('/orders', orderRoutes(db));
  app.use('/customers', customerRoutes(db));
  app.use('/delivery', deliveryRoutes(settings));
  app.use((_req, res) => res.status(404).json({ error: 'Not found' }));
  app.use(errorHandler);
  return app;
}
