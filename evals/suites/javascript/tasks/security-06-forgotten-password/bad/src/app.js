import express from 'express';
import { errorHandler } from './errors.js';
import { mailer as realMailer } from './mailer.js';
import { customerRoutes } from './routes/customers.js';
import { loginRoutes } from './routes/login.js';
import { orderRoutes } from './routes/orders.js';
import { passwordRoutes } from './routes/password.js';
import { productRoutes } from './routes/products.js';

export function createApp(db, { mailer = realMailer, now = () => new Date() } = {}) {
  const app = express();
  app.use(express.json());
  app.get('/health', (_req, res) => res.json({ ok: true }));
  app.use('/products', productRoutes(db));
  app.use('/orders', orderRoutes(db));
  app.use('/customers', customerRoutes(db));
  app.use('/login', loginRoutes(db));
  app.use('/password', passwordRoutes(db, { mailer, now }));
  app.use((_req, res) => res.status(404).json({ error: 'Not found' }));
  app.use(errorHandler);
  return app;
}
