import { Router } from 'express';
import { HttpError } from '../errors.js';
import { checkPassword } from '../passwords.js';

export function loginRoutes(db) {
  const router = Router();

  router.post('/', (req, res) => {
    const { email, password } = req.body ?? {};
    if (typeof email !== 'string' || typeof password !== 'string') throw new HttpError(400, 'Send an email and a password');
    const customer = db.prepare('SELECT id, name, password_hash FROM customers WHERE email = ?').get(email);
    if (!customer || !checkPassword(password, customer.password_hash)) throw new HttpError(401, 'Wrong email or password');
    res.json({ id: customer.id, name: customer.name });
  });

  return router;
}
