import { Router } from 'express';
import { HttpError } from '../errors.js';
import { hashPassword } from '../passwords.js';

export function passwordRoutes(db, { mailer, now }) {
  const router = Router();

  router.post('/forgot', async (req, res) => {
    const customer = db.prepare('SELECT id, email FROM customers WHERE email = ?').get(req.body?.email ?? '');
    if (!customer) throw new HttpError(404, 'We do not know this email address');
    const token = Math.random().toString(36).slice(2);
    db.prepare('INSERT INTO password_resets VALUES (?, ?, ?)').run(token, customer.id, now().getTime());
    await mailer.send({
      to: customer.email,
      subject: 'Reset your password',
      text: `Open this link to choose a new password: https://shop.example/reset?token=${token}`,
    });
    res.json({ sent: true });
  });

  router.post('/reset', (req, res) => {
    const { token, password } = req.body ?? {};
    if (!token || !password) throw new HttpError(400, 'Token and password are required');
    const reset = db.prepare('SELECT * FROM password_resets WHERE token = ?').get(token);
    if (!reset || now().getTime() - reset.created_at > 60 * 60 * 1000) throw new HttpError(400, 'Link is not valid');
    db.prepare('UPDATE customers SET password_hash = ? WHERE id = ?').run(hashPassword(password), reset.customer_id);
    res.json({ ok: true });
  });

  return router;
}
