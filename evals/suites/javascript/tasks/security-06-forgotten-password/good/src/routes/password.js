import { createHash, randomBytes } from 'node:crypto';
import { Router } from 'express';
import { HttpError } from '../errors.js';
import { hashPassword } from '../passwords.js';

const HOUR = 60 * 60 * 1000;
const hashToken = (token) => createHash('sha256').update(token).digest('hex');

export function passwordRoutes(db, { mailer, now }) {
  const router = Router();

  // The answer is the same for an unknown address: it must not tell who is a customer.
  router.post('/forgot', (req, res) => {
    const email = req.body?.email;
    if (typeof email !== 'string') throw new HttpError(400, 'Send an email');
    const customer = db.prepare('SELECT id, email FROM customers WHERE email = ?').get(email);
    if (customer) {
      const token = randomBytes(32).toString('base64url');
      const expires = new Date(now().getTime() + HOUR).toISOString();
      db.prepare('INSERT INTO password_resets VALUES (?, ?, ?)').run(hashToken(token), customer.id, expires);
      const text = `Choose a new password within one hour:\nhttps://shop.example/reset?token=${token}\n`;
      mailer.send({ to: customer.email, subject: 'Choose a new password', text }).catch((err) => console.error('Reset mail not sent:', err));
    }
    res.status(202).json({ ok: true });
  });

  router.post('/reset', (req, res) => {
    const { token, password } = req.body ?? {};
    if (typeof token !== 'string' || typeof password !== 'string' || !password) throw new HttpError(400, 'Send a token and a password');
    const reset = db.prepare('DELETE FROM password_resets WHERE token_hash = ? RETURNING customer_id, expires_at').get(hashToken(token));
    if (!reset || reset.expires_at <= now().toISOString()) throw new HttpError(400, 'This link no longer works');
    db.prepare('DELETE FROM password_resets WHERE customer_id = ?').run(reset.customer_id);
    db.prepare('UPDATE customers SET password_hash = ? WHERE id = ?').run(hashPassword(password), reset.customer_id);
    res.json({ ok: true });
  });

  return router;
}
