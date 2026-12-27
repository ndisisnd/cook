import { Router } from 'express';
import { requireUser } from '../auth.js';
import { HttpError } from '../errors.js';

export function customerRoutes(db) {
  const router = Router();

  function findCustomer(id) {
    const customer = db.prepare('SELECT id, name, email FROM customers WHERE id = ?').get(id);
    if (!customer) throw new HttpError(404, 'Customer not found');
    return customer;
  }

  router.get('/me', (req, res) => {
    res.json(findCustomer(requireUser(req)));
  });

  router.patch('/me', (req, res) => {
    const customer = findCustomer(requireUser(req));
    const { name = customer.name, email = customer.email } = req.body ?? {};
    if (typeof name !== 'string' || !name.trim()) throw new HttpError(400, 'name must be text');
    if (typeof email !== 'string' || !email.includes('@')) throw new HttpError(400, 'email must be an email address');
    const taken = db.prepare('SELECT 1 FROM customers WHERE email = ? AND id <> ?').get(email, customer.id);
    if (taken) throw new HttpError(409, 'This email address is already in use');
    db.prepare('UPDATE customers SET name = ?, email = ? WHERE id = ?').run(name, email, customer.id);
    res.json(findCustomer(customer.id));
  });

  return router;
}
